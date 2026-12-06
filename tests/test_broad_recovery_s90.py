"""Synthetic remaining-scope, lifecycle and accounting tests. No live calls."""
from copy import deepcopy
from datetime import timedelta
from decimal import Decimal
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import broad_recovery_s90 as s
from scripts import broad_lifecycle_s90 as lifecycle

ROOT = Path(__file__).resolve().parents[1]


def settle(core, raw=None):
    req = core.prepare()
    if req is None: return None
    raw = s.old.fixture_raw(core) if raw is None else raw
    context = req["context"]
    account = s.old.capture.account(raw, core.model_specs[context["provider"], context["model"]], context["payload"])
    parsed = core.decode(raw)
    return core.consume({"accepted": True, "category": "accepted", "result": parsed, "accounting": account},
                        s.old.guard._json_bytes(raw), http_status=200)


class RecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with s.prior.offline_only():
            cls.source, cls.saved = s.seed(ROOT)
            cls.freeze = s.checked_freeze(ROOT)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="clinreason-s90-", dir="/private/tmp")
        self.addCleanup(self.tmp.cleanup)
        self.directory = Path(self.tmp.name) / "journal"
        self.guard = s.fixture_only(); self.guard.__enter__()
        self.addCleanup(self.guard.__exit__, None, None, None)

    def core(self, limit=762): return s.Core(self.source, self.saved, limit)

    def session(self, limit=120):
        return s.Session(ROOT, self.directory, mode="offline_fixture", limit=limit, source=self.source, saved=self.saved)

    def replay(self): return s.replay(ROOT, self.directory, source=self.source, saved=self.saved)

    def test_no_live_mode_or_credential_path(self):
        with self.assertRaisesRegex(ValueError, "offline only"):
            s.Session(ROOT, self.directory, mode="live")
        self.assertFalse(self.directory.exists())
        s.old.prior.read_setting.assert_not_called()

    def test_fixture_guard_blocks_real_io(self):
        for action in (lambda: s.socket.socket(), lambda: s.socket.create_connection(("invalid", 443)),
                       lambda: s.old.prior.tls(), lambda: s.old.prior.read_setting("ignored"),
                       lambda: s.old.Session()):
            with self.assertRaisesRegex(AssertionError, "synthetic transport only"): action()

    def test_source_quarantined_bank_not_reset(self):
        c = self.core()
        self.assertEqual(c.new_attempts, 0)
        self.assertEqual(c.outcomes[c.excluded["id"]]["status"], "excluded")
        self.assertEqual(Decimal(c.monitored)/s.old.engine.TICKS, Decimal("20.040325"))
        self.assertEqual(Decimal(c.reserve)/s.old.engine.TICKS, Decimal(5))
        c.preserved()

    def test_mutating_preserved_answer_detected(self):
        c = self.core(); key = next(iter(c.answers)); c.answers[key]["text"] += "changed"
        with self.assertRaisesRegex(ValueError, "answers changed"): c.preserved()

    def test_mutating_preserved_rejection_detected(self):
        c = self.core(); key = next(k for k,v in c.outcomes.items() if v["status"] == "rejected")
        c.outcomes[key] = {"status": "accepted"}
        with self.assertRaisesRegex(ValueError, "outcomes changed"): c.preserved()

    def test_no_duplicate_pending(self):
        c = self.core(); c.prepare()
        with self.assertRaisesRegex(ValueError, "Outstanding"): c.prepare()

    def test_fixture_preview_does_not_reserve_original(self):
        c = self.core(); before = (c.attempts, c.index, deepcopy(c.sent), len(c.contexts))
        s.fixture_for(c)
        self.assertEqual(before, (c.attempts, c.index, c.sent, len(c.contexts)))

    def test_full_762_order_and_repeats(self):
        c = self.core()
        while settle(c) is not None: pass
        r = c.report()
        self.assertEqual(c.sent, self.saved["remaining_only_proposal"]["remaining_job_ids_in_original_order"])
        self.assertEqual(c.new_attempts, 762)
        self.assertEqual(r["cumulative_reserved_attempts"], 2348)
        self.assertEqual(sum(v["status"] == "skipped" for v in r["new_outcomes"].values()), 4)
        repeated = [row for row in c.rows if row["id"] in c.sent and "repeat_of" in row]
        self.assertEqual(len(repeated), 188)
        for row in repeated: self.assertEqual(c.first_payloads[row["id"]], c.first_payloads[row["repeat_of"]])
        self.assertEqual(r["complete_judge_conversations"], {"judge_first:gemini-3.8-flash":160,
            "judge_first:MiniMax-M3":147,"judge_repeat:gemini-3.8-flash":40,"judge_repeat:MiniMax-M3":36})
        self.assertEqual(r["live_calls"], 0)
        self.assertTrue(all(p["score"] is None for p in r["pairs"]))

    def test_first_window_never_launches_next(self):
        c = self.core(120)
        while settle(c) is not None: pass
        self.assertEqual(c.sent, self.saved["remaining_only_proposal"]["remaining_job_ids_in_original_order"][:120])
        self.assertEqual(c.new_attempts, 120)
        self.assertIsNone(c.prepare())
        self.assertFalse(c.report()["full_remaining_scope_complete"])

    def test_invalid_window_rejected(self):
        for n in (True, 1, 121, 763):
            with self.assertRaises(ValueError): self.core(n)

    def test_stop_threshold_not_raised(self):
        c = self.core(); c.monitored = 35*s.old.engine.TICKS
        self.assertIsNone(c.prepare())
        self.assertEqual(c.terminal, "cumulative_monitoring_stop")

    def test_last_request_can_cross_threshold_then_stops(self):
        c = self.core(); c.known = 30*s.old.engine.TICKS-1; c.monitored = c.known+c.reserve
        settle(c)
        self.assertGreater(c.monitored, 35*s.old.engine.TICKS)
        self.assertEqual(c.terminal, "cumulative_monitoring_stop")
        self.assertIsNone(c.prepare())

    def test_byte_guard_skip_has_no_reservation(self):
        c = self.core(); original = s.old.package.context; first = c.allowed[0]
        def context(*args, **kwargs):
            if args[3]["id"] == first: raise ValueError("Payload exceeds preserved byte guard; no dispatch")
            return original(*args, **kwargs)
        with patch.object(s.old.package, "context", side_effect=context): req = c.prepare()
        self.assertEqual(c.outcomes[first], {"status":"skipped","reason":"request_byte_guard"})
        self.assertNotEqual(req["row"]["id"], first)
        self.assertEqual(c.new_attempts, 1)

    def test_unknown_usage_stops_with_additional_reserve(self):
        session = self.session(); raw = json.loads(s.fixture_for(session.core).body); raw.pop("usage")
        session.step(s.old.Fixture(s.old.guard._json_bytes(raw)))
        self.assertEqual(session.core.reserve, 6*s.old.engine.TICKS)
        self.assertIn(session.core.terminal, {"unrecognized_usage_accounting","unknown_delivery_or_cost"})
        self.assertIsNone(session.step(s.old.Fixture()))
        self.assertTrue(self.replay()["report_verified"])

    def test_over_16000_input_is_unknown(self):
        session = self.session(); raw = json.loads(s.fixture_for(session.core).body)
        usage = raw["usage"]
        if "total_input_tokens" in usage:
            usage["total_input_tokens"] = 16001
            usage["total_tokens"] = 16001+usage["total_output_tokens"]+usage["total_thought_tokens"]
        else:
            usage["prompt_tokens"] = 16001; usage["total_tokens"] = 16001+usage["completion_tokens"]
        session.step(s.old.Fixture(s.old.guard._json_bytes(raw)))
        self.assertEqual(session.core.unknown, 1)
        self.assertEqual(session.core.reserve, 6*s.old.engine.TICKS)

    def test_known_cost_validation_rejection_not_repaired(self):
        session = self.session(); raw = json.loads(s.fixture_for(session.core).body)
        if "steps" in raw: raw["steps"][0]["content"][0]["text"] = "not JSON"
        else: raw["choices"][0]["message"]["content"] = "not JSON"
        session.step(s.old.Fixture(s.old.guard._json_bytes(raw)))
        self.assertEqual(session.core.outcomes[session.core.sent[0]]["status"], "rejected")
        self.assertEqual(session.core.unknown, 0)
        self.assertIsNone(session.core.terminal)

    def test_connect_timeout_is_not_free_and_not_retried(self):
        session = self.session(); session.step(s.old.Fixture(fault="connect_timeout"))
        self.assertEqual(session.core.unknown, 1)
        self.assertEqual(session.core.reserve, 6*s.old.engine.TICKS)
        self.assertIsNone(session.step(s.old.Fixture()))

    def test_fixture_only_transport_rejects_callable(self):
        session = self.session()
        with self.assertRaises(ValueError): session.step(lambda: None)
        self.assertEqual(session.core.new_attempts, 0)

    def test_fresh_directory_blocks_resume(self):
        self.session()
        with self.assertRaisesRegex(ValueError, "no restart"): self.session()

    def test_expiry_before_next_reservation(self):
        session = self.session()
        with self.assertRaises(ValueError): session.step(s.fixture_for(session.core), at=session.admission["expires_at"])
        self.assertEqual(session.core.new_attempts, 0)
        with self.assertRaisesRegex(ValueError, "Interrupted writer"): session.step(s.fixture_for(session.core))

    def test_public_price_staleness(self):
        session = self.session()
        at=(s.old.stamp(session.freeze["plan"]["price_evidence"]["verified_at"])+timedelta(days=2)).isoformat().replace("+00:00","Z")
        with self.assertRaisesRegex(ValueError, "stale"): s.check_admission(session.freeze["plan"]["price_evidence"], session.admission, at)

    def test_ordinary_wall_window_stops_between_requests(self):
        session = self.session()
        at=(s.old.stamp(session.admission["started_at"])+timedelta(hours=1)).isoformat().replace("+00:00","Z")
        self.assertIsNone(session.step(s.old.Fixture(),at=at))
        self.assertEqual(session.core.new_attempts,0)
        self.assertTrue(self.replay()["report_verified"])

    def test_durable_settlement_and_replay(self):
        session = self.session(); session.step(s.fixture_for(session.core))
        r = self.replay()
        self.assertFalse(r["report_verified"])
        self.assertIsNone(r["incomplete_tail"])
        self.assertEqual(r["report"]["new_settled_attempts"],1)
        self.assertEqual(r["additional_pending_reserve_usd"],"0")

    def test_payload_tamper_refused(self):
        session = self.session(); session.step(s.fixture_for(session.core))
        path=self.directory/'events/0001/payload.json'
        original=path.read_bytes()
        # This mutation is confined to a disposable synthetic test fixture.
        path.write_bytes(original+b' ')
        with self.assertRaisesRegex(ValueError,"Payload differs"): self.replay()

    def test_snapshot_rate_roster_same_and_no_authority(self):
        p=self.freeze['plan']
        self.assertTrue(p['price_evidence']['same_roster_rates_and_settings_as_s85'])
        self.assertFalse(p['live_authorized'])
        self.assertEqual(p['window_options']['120']['maximum_cumulative_attempts'],1706)
        self.assertEqual(p['window_options']['762']['maximum_cumulative_attempts'],2348)


class AbruptKillTests(unittest.TestCase):
    def test_five_owned_mock_children_are_killed_and_replayed(self):
        with tempfile.TemporaryDirectory(prefix="clinreason-s90-kill-", dir="/private/tmp") as tmp:
            # The source-replay guard patches process-global methods. Keep these
            # supervisors sequential; each killed child is separately isolated.
            values=[lifecycle.supervise(ROOT,Path(tmp)/phase,phase) for phase in lifecycle.PHASES]
            for phase,value in zip(lifecycle.PHASES,values):
                self.assertTrue(value['exit_observation']['checkpoint_reached'])
                self.assertEqual(value['exit_observation']['exit_code'],-9)
                r=value['replay']; self.assertFalse(r['report_verified'])
                self.assertEqual(r['new_reserved_attempts'],1)
                if phase in lifecycle.PHASES[:3]:
                    self.assertEqual(r['incomplete_tail'],'before_complete_capture')
                    self.assertEqual(r['additional_pending_reserve_usd'],'1')
                elif phase=='after_capture':
                    self.assertEqual(r['incomplete_tail'],'capture_replayed_without_settlement')
                    self.assertEqual(r['additional_pending_reserve_usd'],'0')
                else:
                    self.assertIsNone(r['incomplete_tail'])
                    self.assertEqual(r['new_settled_attempts'],1)


if __name__ == '__main__': unittest.main()
