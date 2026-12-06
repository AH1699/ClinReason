"""S86 approval, dispatch, raw replay and accounting tests; synthetic only."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock
from uuid import uuid4

from scripts import broad_run_s86 as s

ROOT = Path(__file__).resolve().parents[1]


def settle(core, raw=None):
    request = core.prepare()
    if request is None: return None
    context = request["context"]
    raw = s.fixture_raw(core) if raw is None else raw
    account = s.capture.account(raw, core.model_specs[context["provider"], context["model"]], context["payload"])
    parsed = core.decode(raw)
    return core.consume({"accepted": True, "category": "accepted", "result": parsed, "accounting": account},
                        s.guard._json_bytes(raw), http_status=200)


class DurableBroadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.freeze = s.snapshot(ROOT)
        cls.now = datetime.now(timezone.utc)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="clinreason-s86-tests-", dir="/private/tmp")
        self.addCleanup(self.tmp.cleanup)
        self.directory = Path(self.tmp.name) / "run"
        for patcher in (patch.object(s, "checked_freeze", return_value=deepcopy(self.freeze)),
                        patch.object(s.prior, "read_setting", side_effect=AssertionError("Credential access forbidden")),
                        patch("socket.socket", side_effect=AssertionError("External connection forbidden"))):
            patcher.start(); self.addCleanup(patcher.stop)

    def session(self):
        return s.Session(ROOT, self.directory, mode="offline_fixture")

    def approval(self):
        now = self.now
        return {**{k: True for k in s.FLAGS}, "approval_id": str(uuid4()), "run_id": str(uuid4()),
            "protocol_sha256": s.package.sha(self.freeze), "approved_at": now.isoformat().replace("+00:00", "Z"),
            "expires_at": (now + timedelta(hours=1)).isoformat().replace("+00:00", "Z"),
            "approved_by": "UNIT_TEST_FIXTURE_NOT_HUMAN_CONSENT", "authorization_evidence": "SYNTHETIC TEST ONLY",
            "maximum_new_attempts": 1236, "maximum_cumulative_attempts": 2352,
            "stop_threshold_usd": "35.00", "starting_monitoring_usd": "14.269913"}

    def test_no_approval_blocks_before_secrets_or_io(self):
        with self.assertRaisesRegex(ValueError, "No fresh approval"):
            s.Session(ROOT, self.directory, mode="live")
        self.assertFalse(self.directory.exists())
        s.prior.read_setting.assert_not_called()

    def test_approval_exact_scope_and_flags(self):
        approval = self.approval()
        s.validate_approval(self.freeze, approval, self.now)
        for field, value in [("maximum_new_attempts", 1237), ("maximum_new_attempts", True),
                ("maximum_cumulative_attempts", 1116), ("stop_threshold_usd", "55.00"),
                ("starting_monitoring_usd", "0"), ("protocol_sha256", "0" * 64)]:
            with self.assertRaises(ValueError): s.validate_approval(self.freeze, {**approval, field: value}, self.now)
        for field in s.FLAGS:
            with self.assertRaises(ValueError): s.validate_approval(self.freeze, {**approval, field: False}, self.now)

    def test_approval_expiry_and_price_freshness(self):
        a = self.approval()
        for when in (self.now - timedelta(days=1), self.now + timedelta(days=2)):
            with self.assertRaises(ValueError): s.validate_approval(self.freeze, a, when)

    def test_approval_consumed_once_and_protocol_claim_once(self):
        a = self.approval()
        with patch.object(s.subprocess, "run", return_value=Mock(returncode=0)):
            s.consume_approval(Path(self.tmp.name), a, self.freeze)
            s.verify_receipts(Path(self.tmp.name), a)
            with self.assertRaises(ValueError): s.consume_approval(Path(self.tmp.name), a, self.freeze)
            b = {**a, "approval_id": str(uuid4()), "run_id": str(uuid4())}
            with self.assertRaises(ValueError): s.consume_approval(Path(self.tmp.name), b, self.freeze)

    def test_fixture_cannot_carry_approval(self):
        with self.assertRaises(ValueError):
            s.Session(ROOT, self.directory, mode="offline_fixture", approval=self.approval())

    def test_rehearsal_admission_rejects_open_or_incomplete_fixture(self):
        record = {"full_rehearsal": {"directory": "work/s86-rehearsals/synthetic", "summary_sha256": "0" * 64}}
        with patch.object(s.package, "read", return_value=record), patch.object(s, "replay", return_value={
                "report_verified": False, "incomplete_tail": None}), patch.object(s, "summary", return_value={}):
            with self.assertRaises(ValueError): s.require_rehearsal(ROOT, self.freeze)

    def test_only_builtin_fake_transport(self):
        session = self.session()
        with self.assertRaises(ValueError): session.step(lambda: None)
        self.assertEqual(session.event, 0)

    def test_fresh_directory_no_resume(self):
        self.session()
        with self.assertRaises(ValueError): self.session()

    def test_whole_fixed_schedule_engine_and_separate_judges(self):
        core = s.engine.Engine(ROOT)
        count = 0
        while settle(core) is not None: count += 1
        self.assertEqual(count, 1236)
        self.assertEqual(core.terminal, "new_request_cap")
        report = core.report("offline_fixture")
        self.assertEqual(report["accepted_by_kind"], s.package.EXPECTED)
        self.assertEqual(report["complete_judge_conversations"], {
            "judge_first:gemini-3.8-flash": 160, "judge_first:MiniMax-M3": 160,
            "judge_repeat:gemini-3.8-flash": 40, "judge_repeat:MiniMax-M3": 40})
        # Independent arithmetic for the mechanical usage fixture, NOT benchmark spending.
        self.assertEqual(Decimal(report["known_estimated_usd"]), Decimal("10.269913") + Decimal("1.861750"))
        self.assertEqual(Decimal(report["monitoring_usd"]), Decimal("16.131663"))
        self.assertEqual(report["live_calls"], 0)
        self.assertFalse(report["measured_model_scores"])
        self.assertTrue(all(p["score"] is None for p in report["pairs"]))
        for row in core.rows:
            if "repeat_of" in row:
                self.assertEqual(core.first_payloads[row["id"]], core.first_payloads[row["repeat_of"]])
        self.assertFalse(any(b"SYNTHETIC_PRIVATE_REASONING" in v for v in core.first_payloads.values()))

    def test_actual_dispatch_two_judges_and_open_read_only_replay(self):
        session = self.session()
        for _ in range(32): session.step(s.fixture_for(session.core))
        self.assertEqual({r["model"] for r in session.core.rows[:32] if r["kind"] == "judge_first"},
                         {"gemini-3.8-flash", "MiniMax-M3"})
        before = self.tree()
        replay = s.replay(ROOT, self.directory)
        self.assertEqual(replay["events"], 32)
        self.assertFalse(replay["report_verified"])
        self.assertTrue(replay["journal_open_or_incomplete"])
        self.assertEqual(before, self.tree())
        self.assertEqual(replay["report"]["settled_attempts"], 32)
        s.prior.read_setting.assert_not_called()

    def tree(self):
        return {str(p.relative_to(self.directory)): s.digest(p.read_bytes()) for p in self.directory.rglob("*") if p.is_file()}

    def test_raw_retained_and_auth_not_serialized(self):
        session = self.session()
        fixture = s.fixture_for(session.core)
        session.step(fixture)
        self.assertEqual((self.directory / "events/0001/transport/0001.raw.bin").read_bytes(), fixture.body)
        for p in self.directory.rglob("*"):
            if p.is_file(): self.assertNotIn(b"S86-SYNTHETIC-NOT-A-KEY", p.read_bytes())

    def test_known_cost_invalid_candidate_preserved_dependencies_missing(self):
        session = self.session()
        raw = s.capture.strict_json(s.fixture_for(session.core).body)
        raw["status"] = "in_progress"
        result = session.step(s.Fixture(s.guard._json_bytes(raw)))
        self.assertEqual(result["outcome"]["status"], "rejected")
        self.assertIsNone(result["terminal"])
        for _ in range(35): session.step(s.fixture_for(session.core))
        replay = s.replay(ROOT, self.directory)
        self.assertIn("skipped", replay["report"]["logical_outcomes"])
        self.assertEqual(replay["report"]["new_unknown_charge_attempts"], 0)
        rejected = next(v for v in replay["report"]["outcomes"].values() if v["status"] == "rejected")
        self.assertIsNone(rejected["numeric_score"])

    def test_unknown_usage_stops_reserves_and_replays(self):
        session = self.session()
        raw = s.capture.strict_json(s.fixture_for(session.core).body)
        raw.pop("usage")
        session.step(s.Fixture(s.guard._json_bytes(raw)))
        self.assertTrue(session.closed)
        value = s.replay(ROOT, self.directory)
        self.assertTrue(value["report_verified"])
        self.assertEqual(value["report"]["unknown_charge_reserves_usd"], "5")
        self.assertEqual(value["report"]["new_unknown_charge_attempts"], 1)
        self.assertEqual(value["report"]["known_estimated_usd"], "10.269913")

    def test_http_permission_stops_no_retry(self):
        session = self.session()
        session.step(s.Fixture(b'{"error":"synthetic"}', status=403))
        self.assertIsNone(session.step(s.Fixture()))
        value = s.replay(ROOT, self.directory)
        self.assertEqual(value["events"], 1)
        self.assertEqual(value["report"]["terminal"], "authentication_funding_permission_or_rate_limit")
        self.assertEqual(value["report"]["unknown_charge_reserves_usd"], "5")

    def test_response_timeout_stops_unknown_delivery(self):
        session = self.session()
        session.step(s.Fixture(fault="response_timeout"))
        value = s.replay(ROOT, self.directory)
        self.assertTrue(value["report_verified"])
        self.assertEqual(value["report"]["terminal"], "unknown_delivery_or_cost")

    def test_keyboard_interruption_no_resume_partial_replay(self):
        session = self.session()
        fixture = s.fixture_for(session.core)
        with self.assertRaises(KeyboardInterrupt):
            session.step(s.Fixture(fixture.body, fault="interrupt"))
        with self.assertRaises(ValueError): session.step(s.Fixture())
        value = s.replay(ROOT, self.directory)
        self.assertFalse(value["report_verified"])
        self.assertEqual(value["incomplete_tail"], "capture_replayed_without_settlement")
        self.assertEqual(value["report"]["unknown_charge_reserves_usd"], "5")

    def test_interruption_before_transport_leaves_reservation(self):
        session = self.session()
        with patch.object(s.capture, "CaptureJournal", side_effect=OSError("synthetic disk failure")):
            with self.assertRaises(OSError): session.step(s.fixture_for(session.core))
        with self.assertRaises(ValueError): session.step(s.Fixture())
        value = s.replay(ROOT, self.directory)
        self.assertEqual(value["incomplete_tail"], "before_complete_capture")
        self.assertEqual(value["unsettled_reservation_reserve_usd"], "1")
        self.assertEqual(value["reserves_including_unsettled_usd"], "5")
        self.assertEqual(value["monitoring_including_unsettled_reserve_usd"], "15.269913")
        self.assertFalse(value["report_verified"])

    def test_actual_accounting_overrun_last_request_then_stops(self):
        session = self.session()
        raw = s.capture.strict_json(s.fixture_for(session.core).body)
        # Deliberate impossible-size usage exercises defensive settlement, not a forecast.
        raw["usage"].update(total_output_tokens=10000000, total_thought_tokens=0, total_tokens=10001000)
        session.step(s.Fixture(s.guard._json_bytes(raw)))
        value = s.replay(ROOT, self.directory)
        self.assertTrue(value["report_verified"])
        self.assertEqual(value["report"]["terminal"], "cumulative_monitoring_stop")
        self.assertGreater(Decimal(value["report"]["monitoring_usd"]), 35)
        self.assertIsNone(session.step(s.Fixture()))
        self.assertEqual(value["events"], 1)

    def test_input_usage_outside_scope_stops_unknown(self):
        session = self.session()
        raw = s.capture.strict_json(s.fixture_for(session.core).body)
        raw["usage"].update(total_input_tokens=16001, total_tokens=16401)
        session.step(s.Fixture(s.guard._json_bytes(raw)))
        value = s.replay(ROOT, self.directory)
        self.assertEqual(value["report"]["terminal"], "unrecognized_usage_accounting")
        self.assertEqual(value["report"]["unknown_charge_reserves_usd"], "5")

    def test_minimax_default_echo_conservative_cost(self):
        core = s.engine.Engine(ROOT)
        while core.rows[core.index]["model"] != "MiniMax-M3": settle(core)
        req = core.prepare(); raw = s.fixture_raw(core); raw["service_tier"] = "default"
        result = s.capture.account(raw, core.model_specs["minimax", "MiniMax-M3"], req["context"]["payload"])
        self.assertEqual(result["undiscounted_token_estimate_microusd"], 405)
        self.assertFalse(result["invoice_or_tier_verified"])

    def test_wrong_model_unknown_cost_no_score(self):
        session = self.session()
        raw = s.capture.strict_json(s.fixture_for(session.core).body); raw["model"] = "wrong-model"
        session.step(s.Fixture(s.guard._json_bytes(raw)))
        value = s.replay(ROOT, self.directory)
        self.assertEqual(value["report"]["terminal"], "unexpected_model_identity")
        self.assertEqual(value["report"]["new_unknown_charge_attempts"], 1)

    def test_minimax_invalid_evidence_is_rejected_not_repaired(self):
        session = self.session()
        while not (session.core.rows[session.core.index]["kind"] == "judge_first" and
                   session.core.rows[session.core.index]["model"] == "MiniMax-M3"):
            session.step(s.fixture_for(session.core))
        raw = s.capture.strict_json(s.fixture_for(session.core).body)
        value = json.loads(raw["choices"][0]["message"]["content"])
        value["criterion_assessments"][0]["response_evidence_ref"]["first"] = "UNKNOWN"
        raw["choices"][0]["message"]["content"] = json.dumps(value)
        result = session.step(s.Fixture(s.guard._json_bytes(raw)))
        self.assertEqual(result["outcome"]["status"], "rejected")
        self.assertIsNone(result["terminal"])
        value = s.replay(ROOT, self.directory)
        self.assertEqual(value["report"]["new_unknown_charge_attempts"], 0)

    def test_corrupt_payload_or_raw_replay_rejects(self):
        session = self.session(); session.step(s.fixture_for(session.core))
        path = self.directory / "events/0001/transport/0001.raw.bin"
        path.write_bytes(path.read_bytes() + b" ")  # Owned temporary fault injection only.
        with self.assertRaises(ValueError): s.replay(ROOT, self.directory)

    def test_untrusted_saved_result_not_accepted_without_raw(self):
        session = self.session(); session.step(s.fixture_for(session.core))
        path = self.directory / "events/0001/result.json"
        value = s.read(path); value["monitored_ticks"] += 1
        path.write_bytes(s.guard._json_bytes(value))
        with self.assertRaises(ValueError): s.replay(ROOT, self.directory)

    def test_failed_pin_check_stops_before_transport(self):
        session = self.session()
        session.pins["config/broad_test_s85_plan_v1.json"] = "0" * 64
        with self.assertRaises(ValueError): session.step(s.fixture_for(session.core))
        self.assertEqual(session.event, 0)
        self.assertTrue(session.poisoned)

    def test_byte_limit_skips_without_spending_and_does_not_zero(self):
        core = s.engine.Engine(ROOT)
        context = s.package.context
        def oversize(root, bundle, cells, row, answers):
            if row["kind"] == "candidate":
                raise ValueError("Payload exceeds preserved byte guard; no dispatch")
            return context(root, bundle, cells, row, answers)
        with patch.object(s.package, "context", side_effect=oversize):
            while settle(core) is not None: pass
        self.assertEqual(core.attempts, 96)  # Authored controls only; all candidate-dependent jobs skipped.
        self.assertEqual(core.report("offline_fixture")["complete_judge_conversations"]["judge_first:MiniMax-M3"], 0)

    def test_proposal_preserves_prior_freezes_and_has_zero_authority(self):
        s85 = s.package.verify(ROOT)
        self.assertEqual(s85["historical_frozen_files_unchanged"], 395)
        self.assertEqual(self.freeze["live_call_allowance"], 0)
        self.assertFalse(self.freeze["live_authorized"])
        self.assertEqual(self.freeze["counts"], s.package.EXPECTED)


if __name__ == "__main__": unittest.main()
