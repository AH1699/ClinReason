from copy import deepcopy
from datetime import timedelta
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

from scripts import broad_continue_s71 as run

recovery, old = run.recovery, run.old
ROOT = Path(__file__).resolve().parents[1]
AT = "2026-10-29T00:30:00.000000Z"


def deliver(core, *, status=200, eof=True, category=None, mutation=None, origin="continuation"):
    at = core.retry_at or AT
    if core.prepare_at(at) is None: return None
    context = core.contexts[core.pending["id"]]
    raw = old.fixture_raw(core)
    if mutation: mutation(raw)
    account = old.capture.account(raw if status == 200 else None,
        core.model_specs[context["provider"], context["model"]], context["payload"])
    parsed = None
    if category is None:
        category = "http_status" if status != 200 else "usage_accounting" if account["status"] == "unknown" else "accepted"
    if category == "accepted": parsed = core.decode(raw)
    result = {"accepted": category == "accepted", "category": category, "result": parsed, "accounting": account}
    meta = {"status": status, "body_eof": eof, "delivery": "response_received"}
    return core.settle(result, old.guard._json_bytes(raw), meta, at, origin=origin)


def synthetic_parent():
    core = recovery.Core(ROOT)
    for _ in range(54): deliver(core, origin="source")
    deliver(core, status=503, origin="source")
    return core


def approval(frozen):
    at = old.stamp(frozen["pricing_verified_at"])+timedelta(minutes=5)
    return {"approval_id": str(uuid4()), "run_id": str(uuid4()), "protocol_sha256": old.inputs.sha(frozen),
        "source_tree_sha256": frozen["source"]["tree_sha256"], "approved_at": at.isoformat().replace("+00:00", "Z"),
        "expires_at": (at+timedelta(hours=1)).isoformat().replace("+00:00", "Z"),
        "approved_by": "OFFLINE TEST", "authorization_evidence": "SIMULATED NOT HUMAN APPROVAL",
        "maximum_new_attempts": 1061, "stop_threshold_usd": "35.00", "accept_paid_calls": True,
        "accept_public_synthetic_disclosure": True, "accept_threshold_overrun": True,
        "accept_bounded_503_retries_and_reserves": True, "accept_cumulative_attempt_limit_and_missing_jobs": True,
        "accept_exploratory_holds_and_failure_policy": True}


class RecoveryTests(unittest.TestCase):
    def test_frozen_parent_is_not_changed(self):
        self.assertEqual(old.inputs.sha(old.checked_freeze(ROOT)),
            "b0c8771f4deff30ace071ec5c7f5a0b286cb68de1dbb863813506998c1a26910")

    def test_503_retries_identical_payload_after_delay(self):
        core = recovery.Core(ROOT)
        deliver(core, status=503)
        payload = deepcopy(core.contexts[core.pending["id"]]["payload"])
        with self.assertRaisesRegex(ValueError, "delay"):
            core.prepare_at(AT)
        request = core.prepare_at(core.retry_at)
        self.assertEqual(request["context"]["payload"], payload)
        with self.assertRaisesRegex(ValueError, "in flight"):
            core.prepare_at(core.retry_at)

    def test_success_does_not_release_unknown_reserve(self):
        core = recovery.Core(ROOT)
        deliver(core, status=503)
        deliver(core)
        self.assertEqual(len(core.physical), 2)
        self.assertEqual(len(core.accounts), 1)
        self.assertEqual(core.unknown, 1)
        self.assertEqual(core.reserve_ticks, recovery.TICKS)
        self.assertEqual(core.monitored, core.known_ticks+core.reserve_ticks)
        self.assertEqual(core.report()["logical_outcomes"], {"accepted": 1})

    def test_exhausted_job_skips_dependents_not_other_models(self):
        core = recovery.Core(ROOT)
        job = core.rows[0]
        for _ in range(3): deliver(core, status=503)
        self.assertEqual(core.outcomes[job["id"]]["category"], "http_503_exhausted")
        self.assertIsNone(core.terminal)
        for _ in range(20): deliver(core)
        dependents = [r for r in core.rows if job["id"] in r["dependencies"]]
        reached = [r for r in dependents if r["id"] in core.outcomes]
        self.assertTrue(reached)
        self.assertTrue(all(core.outcomes[r["id"]]["status"] == "skipped" for r in reached))

    def test_fifth_unknown_503_stops_cumulatively(self):
        core = recovery.Core(ROOT)
        for _ in range(5): deliver(core, status=503)
        self.assertEqual(core.terminal, "unknown_503_limit")
        self.assertEqual(core.reserve_ticks, 5*recovery.TICKS)
        self.assertIsNone(core.prepare_at(AT))

    def test_threshold_includes_reserves_and_prior_spend(self):
        core = recovery.Core(ROOT)
        core.known_ticks = core.monitored = 34*recovery.TICKS
        deliver(core, status=503)
        self.assertEqual(core.terminal, "spend_threshold_reached")
        self.assertEqual(core.monitored, 35*recovery.TICKS)
        self.assertIsNone(core.prepare_at(AT))

    def test_known_cost_can_cross_threshold_no_next_request(self):
        core = recovery.Core(ROOT)
        core.known_ticks = core.monitored = 35*recovery.TICKS-1
        deliver(core)
        self.assertEqual(core.terminal, "spend_threshold_reached")
        self.assertGreater(core.monitored, 35*recovery.TICKS)
        self.assertIsNone(core.prepare_at(AT))

    def test_no_retry_other_status_or_incomplete_503(self):
        for status, eof in [(401, True), (403, True), (429, True), (500, True), (502, True), (504, True), (503, False)]:
            with self.subTest(status=status, eof=eof):
                core = recovery.Core(ROOT)
                deliver(core, status=status, eof=eof)
                self.assertEqual(core.terminal, "unknown_delivery_or_cost")
                self.assertEqual(core.reserve_ticks, 0)
                self.assertIsNone(core.prepare_at(AT))

    def test_unknown_success_usage_and_identity_still_stop(self):
        for category in ("usage_accounting", "model_identity"):
            core = recovery.Core(ROOT)
            deliver(core, category=category, mutation=lambda r: r.pop("usage"))
            self.assertIsNotNone(core.terminal)
            self.assertIsNone(core.retry_at)

    def test_invalid_response_is_not_retried(self):
        core = recovery.Core(ROOT)
        deliver(core, category="response_validation")
        self.assertEqual(core.index, 1)
        self.assertIsNone(core.retry_at)
        self.assertEqual(core.total_invalid[core.lane(core.rows[0])], 1)

    def test_complete_continuation_respects_cumulative_cap(self):
        core = synthetic_parent()
        saved_answers, saved_judgments = deepcopy(core.answers), deepcopy(core.judgments)
        with patch.object(old.prior, "read_setting", side_effect=AssertionError("key")), \
                patch.object(old.prior, "tls", side_effect=AssertionError("network")):
            while not core.terminal: deliver(core)
        report = core.report()
        self.assertEqual(len(core.physical), 1116)
        self.assertEqual(sum(p["origin"] == "continuation" for p in core.physical), 1061)
        self.assertEqual(core.terminal, "cumulative_attempt_limit")
        self.assertEqual(report["logical_outcomes"], {"accepted": 1115})
        self.assertEqual(report["unreached_jobs"], 1)
        self.assertEqual(sum(c["first"]["score"] is not None for c in report["conversations"]), 216)
        self.assertEqual(sum(c["repeat"]["score"] is not None for c in report["conversations"]), 71)
        self.assertEqual(report["controls"]["accepted_records"], 108)
        self.assertTrue(all(core.answers[k] == v for k, v in saved_answers.items()))
        self.assertTrue(all(core.judgments[k] == v for k, v in saved_judgments.items()))
        self.assertEqual(report["new_live_calls"], 0)
        self.assertEqual(len(report["inherited_review_mask"]), 348)
        self.assertTrue(all(c["clinical_review_pending"] for c in report["conversations"]))
        self.assertTrue(all(d["mean"] is None and d["rank"] is None for d in report["distributions"]))

    def test_conservation_while_waiting_and_after_settlement(self):
        core = recovery.Core(ROOT)
        for status in (503, 200, 503, 503, 503):
            deliver(core, status=status)
            report = core.report()
            self.assertEqual(sum(report["logical_outcomes"].values())+report["retry_pending_jobs"]+
                             report["unreached_jobs"]+int(report["in_flight"]), 1116)
            self.assertEqual(core.monitored, core.known_ticks+core.reserve_ticks)


class ApprovalTests(unittest.TestCase):
    def frozen(self):
        return {"pricing_verified_at": "2026-10-28T23:10:36Z", "source": {"tree_sha256": "a"*64}, "policy": recovery.POLICY}

    def test_approval_exact_new_scope(self):
        frozen = self.frozen(); consent = approval(frozen)
        run.validate_approval(frozen, consent, old.stamp(consent["approved_at"]))
        for field, value in [("maximum_new_attempts", 1062), ("stop_threshold_usd", "36.00"),
                ("source_tree_sha256", "b"*64), ("accept_bounded_503_retries_and_reserves", False),
                ("accept_cumulative_attempt_limit_and_missing_jobs", False), ("protocol_sha256", "x")]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                run.validate_approval(frozen, {**consent, field: value}, old.stamp(consent["approved_at"]))

    def test_stale_prices_expiry_and_old_consent_rejected(self):
        frozen = self.frozen(); consent = approval(frozen)
        for at in (old.stamp(consent["expires_at"]), old.stamp(consent["approved_at"])+timedelta(days=2)):
            with self.assertRaises(ValueError): run.validate_approval(frozen, consent, at)
        with self.assertRaises(ValueError): run.validate_approval(frozen, None)
        consent["accept_no_retry_or_resume"] = True
        with self.assertRaises(ValueError): run.validate_approval(frozen, consent, old.stamp(consent["approved_at"]))

    def test_source_claim_prevents_second_approval(self):
        frozen = self.frozen(); consent = approval(frozen)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            def private(root, relative, **kwargs):
                result = root/relative
                if kwargs.get("create"): result.mkdir(parents=True, exist_ok=True)
                return result
            with patch.object(old.prior, "_private_path", side_effect=private), \
                    patch.object(run.subprocess, "run") as ignored:
                ignored.return_value.returncode = 0
                run.consume_approval(root, consent)
                run.verify_receipts(root, consent)
                with self.assertRaises(ValueError): run.consume_approval(root, consent)
                with self.assertRaises(ValueError): run.consume_approval(root, approval(frozen))


class DurableRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.directory = Path(self.temporary.name).resolve()/"rehearsal"
        self.parent = synthetic_parent()
        self.frozen = {"pricing_verified_at": "2026-10-28T23:10:36Z",
            "source": {"tree_sha256": "a"*64}, "files": {}}
        self.patches = [patch.object(recovery, "checked_freeze", return_value=self.frozen),
            patch.object(recovery, "load_parent", side_effect=lambda _: deepcopy(self.parent)),
            patch.object(recovery, "tree_binding", return_value=self.frozen["source"]),
            patch.object(old.prior, "read_setting", side_effect=AssertionError("No key")),
            patch.object(old.prior, "tls", side_effect=AssertionError("No network"))]
        for p in self.patches: p.start()

    def tearDown(self):
        for p in reversed(self.patches): p.stop()
        self.temporary.cleanup()

    def session(self):
        return run.Session(ROOT, self.directory, mode="offline_fixture")

    def test_503_success_then_403_durable_replay(self):
        session = self.session()
        session.step(old.Fixture(b'{"error":"unavailable"}', status=503))
        session.step(run.fixture_for(session.core))
        session.step(old.Fixture(b'{"error":"denied"}', status=403))
        self.assertTrue(session.closed)
        report = run.replay(ROOT, self.directory)
        self.assertTrue(report["report_verified"])
        self.assertEqual(report["events"], 3)
        self.assertEqual(report["report"]["cumulative_attempts"], 58)
        self.assertEqual(report["report"]["unknown_cost_attempts"], 3)
        self.assertEqual(report["report"]["unknown_charge_reserve_usd"], "2")
        first = run.read(self.directory/"events/0001/reservation.json")
        second = run.read(self.directory/"events/0002/reservation.json")
        self.assertEqual(first["payload_sha256"], second["payload_sha256"])
        self.assertEqual(first["job_attempt"], 2)
        self.assertEqual(second["job_attempt"], 3)

    def test_incomplete_503_body_does_not_retry(self):
        session = self.session()
        session.step(old.Fixture(b'{"error":"unavailable"}', status=503, fault="read_timeout"))
        self.assertEqual(session.core.terminal, "unknown_delivery_or_cost")
        self.assertTrue(run.replay(ROOT, self.directory)["report_verified"])
        self.assertEqual(session.core.reserve_ticks, recovery.TICKS)

    def test_interruption_has_no_retry_or_resume(self):
        session = self.session()
        with self.assertRaises(KeyboardInterrupt):
            session.step(old.Fixture(b"partial", fault="interrupt"))
        with self.assertRaisesRegex(ValueError, "Interrupted"):
            session.step(run.fixture_for(self.parent))
        report = run.replay(ROOT, self.directory)
        self.assertIsNotNone(report["incomplete_tail"])
        self.assertFalse(report["report_verified"])
        with self.assertRaisesRegex(ValueError, "Fresh output"):
            self.session()

    def test_tampered_payload_rejected(self):
        session = self.session()
        session.step(old.Fixture(b"denied", status=403))
        (self.directory/"events/0001/payload.json").write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, "Payload differs"):
            run.replay(ROOT, self.directory)

    def test_changed_source_blocks_before_credential(self):
        session = self.session()
        with patch.object(recovery, "tree_binding", return_value={"tree_sha256": "changed"}):
            with self.assertRaisesRegex(ValueError, "source changed"):
                session.step(run.fixture_for(session.core))
        self.assertEqual(len(session.core.physical), 55)
        self.assertEqual(list((self.directory/"events").iterdir()), [])

    def test_fixture_never_accepts_external_factory_or_approval(self):
        session = self.session()
        with self.assertRaisesRegex(ValueError, "built-in"):
            session.step(lambda: None)
        with self.assertRaises(ValueError):
            run.Session(ROOT, Path(self.temporary.name).resolve()/"other", mode="offline_fixture", approval={})

    def test_live_missing_approval_blocks_without_keys(self):
        with self.assertRaisesRegex(ValueError, "Fresh explicit"):
            run.Session(ROOT, self.directory, mode="live")


if __name__ == "__main__": unittest.main()
