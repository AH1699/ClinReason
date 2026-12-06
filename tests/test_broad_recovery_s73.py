from copy import deepcopy
from datetime import timedelta
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import broad_continue_s73 as run
from tests.test_broad_recovery_s71 import deliver, synthetic_parent, approval as old_approval

recovery, old = run.recovery, run.old
ROOT = Path(__file__).resolve().parents[1]
AT = "2026-10-29T00:30:00.000000Z"


def parent():
    core = synthetic_parent()
    for _ in range(102): deliver(core)
    deliver(core, status=400)
    return core


def approval(frozen):
    value = old_approval(frozen)
    value["maximum_new_attempts"] = 958
    value["accept_complete_400_quarantine_and_combined_unknown_cap"] = True
    return value


class QuarantineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.parent = parent()

    def test_historical_freezes_and_results_unchanged(self):
        self.assertEqual(old.inputs.sha(recovery.prior.checked_freeze(ROOT)),
            "11eed86f09cce45c8a97db464e0abee4cacfc712a4b9786027f31894ccb9fe1d")
        before = deepcopy(self.parent.__dict__)
        c = recovery.adopt(self.parent)
        self.assertEqual(self.parent.__dict__, before)
        self.assertEqual(c.answers, self.parent.answers)
        self.assertEqual(c.judgments, self.parent.judgments)
        self.assertEqual(c.outcomes, self.parent.outcomes)
        self.assertEqual(c.report()["conversations"], self.parent.report()["conversations"])
        self.assertEqual(c.monitored, self.parent.monitored+recovery.TICKS)
        self.assertEqual(c.reserve_ticks, 2*recovery.TICKS)
        self.assertEqual(c.report()["source_attempts"], 158)

    def test_only_exact_historical_stop_can_be_adopted(self):
        for change in (lambda c: setattr(c, "terminal", None), lambda c: c.physical.pop(),
                lambda c: setattr(c, "in_flight", True), lambda c: c.physical[-1].update(http_status=503)):
            c = deepcopy(self.parent); change(c)
            with self.assertRaises(ValueError): recovery.adopt(c)

    def test_complete_400_is_missing_not_retried_and_dependencies_skip(self):
        c = recovery.Core(ROOT)
        first = c.rows[0]["id"]
        deliver(c, status=400)
        self.assertEqual(c.tries[first], 1)
        self.assertEqual(c.outcomes[first]["category"], "http_400_quarantined")
        self.assertIsNone(c.terminal)
        self.assertIsNone(c.retry_at)
        for _ in range(20): deliver(c)
        self.assertEqual(c.tries[first], 1)
        dependencies = [r for r in c.rows if first in r["dependencies"] and r["id"] in c.outcomes]
        self.assertTrue(dependencies)
        self.assertTrue(all(c.outcomes[r["id"]]["status"] == "skipped" for r in dependencies))
        self.assertEqual(c.unknown_400, 1)
        self.assertEqual(c.monitored, c.known_ticks+c.reserve_ticks)

    def test_combined_unknown_cap_closes_pending_retry(self):
        c = recovery.adopt(self.parent)
        deliver(c, status=400)
        deliver(c, status=503)
        job = c.pending["id"]
        deliver(c, status=503)
        self.assertEqual(c.terminal, "unknown_http_limit")
        self.assertEqual(c.unknown, 5)
        self.assertEqual(c.reserve_ticks, 5*recovery.TICKS)
        self.assertIsNone(c.pending)
        self.assertIsNone(c.retry_at)
        self.assertEqual(c.outcomes[job]["category"], "http_503_stopped")
        r = c.report()
        self.assertEqual(sum(r["logical_outcomes"].values())+r["unreached_jobs"], 1116)
        self.assertIsNone(c.prepare_at(AT))

    def test_three_new_400s_stop_given_two_historical_unknowns(self):
        c = recovery.adopt(self.parent)
        for _ in range(3): deliver(c, status=400)
        self.assertEqual(len(c.physical), 161)
        self.assertEqual(c.terminal, "unknown_http_limit")
        self.assertEqual(c.unknown_400, 4)

    def test_other_or_incomplete_failures_still_stop(self):
        for status, eof in [(400, False), (503, False), (401, True), (403, True), (429, True), (500, True)]:
            c = recovery.Core(ROOT)
            deliver(c, status=status, eof=eof)
            self.assertEqual(c.terminal, "unknown_delivery_or_cost")
            self.assertEqual(c.reserve_ticks, 0)

    def test_unknown_usage_is_not_quarantined(self):
        c = recovery.Core(ROOT)
        deliver(c, category="usage_accounting", mutation=lambda r: r.pop("usage"))
        self.assertEqual(c.terminal, "unknown_delivery_or_cost")
        self.assertEqual(c.unknown_400, 0)

    def test_400_requires_confirmed_response_delivery(self):
        r = {"accepted": False, "category": "http_status"}
        meta = {"status": 400, "body_eof": True, "delivery": "unknown"}
        self.assertFalse(recovery.complete_400(r, meta, None))

    def test_503_still_retries_identical_bytes_with_delays(self):
        c = recovery.adopt(self.parent)
        deliver(c, status=503)
        payload = deepcopy(c.contexts[c.pending["id"]]["payload"])
        with self.assertRaisesRegex(ValueError, "delay"): c.prepare_at(AT)
        request = c.prepare_at(c.retry_at)
        self.assertEqual(request["context"]["payload"], payload)
        with self.assertRaisesRegex(ValueError, "in flight"): c.prepare_at(c.retry_at)

    def test_reserves_threshold_and_last_request_overrun(self):
        for status in (200, 400, 503):
            c = recovery.Core(ROOT)
            c.known_ticks = c.monitored = 35*recovery.TICKS-1
            deliver(c, status=status)
            self.assertEqual(c.terminal, "spend_threshold_reached")
            self.assertGreater(c.monitored, 35*recovery.TICKS)
            self.assertIsNone(c.prepare_at(AT))

    def test_full_continuation_cap_preservation_and_holds(self):
        c = recovery.adopt(self.parent)
        while not c.terminal: deliver(c)
        r = c.report()
        self.assertEqual(len(c.physical), 1116)
        self.assertEqual(sum(p["origin"] == "continuation" for p in c.physical), 958)
        self.assertEqual(c.tries[recovery.FAILED_JOB], 1)
        self.assertEqual(r["logical_outcomes"], {"accepted": 1114, "rejected": 1})
        self.assertEqual(r["unreached_jobs"], 1)
        self.assertEqual(sum(x["first"]["score"] is not None for x in r["conversations"]), 215)
        self.assertEqual(sum(x["repeat"]["score"] is not None for x in r["conversations"]), 71)
        self.assertEqual(r["controls"]["accepted_records"], 108)
        self.assertTrue(all(c.answers[k] == v for k, v in self.parent.answers.items()))
        self.assertTrue(all(c.judgments[k] == v for k, v in self.parent.judgments.items()))
        self.assertEqual(len(r["inherited_review_mask"]), 348)
        self.assertTrue(all(x["clinical_review_pending"] for x in r["conversations"]))
        self.assertTrue(all(x["mean"] is None and x["rank"] is None for x in r["distributions"]))
        self.assertEqual(r["new_live_calls"], 0)


class AdmissionTests(unittest.TestCase):
    def frozen(self):
        return {"pricing_verified_at": "2026-10-28T23:10:36Z", "source": {"tree_sha256": "a"*64}, "policy": recovery.POLICY}

    def test_new_explicit_scope_required(self):
        f = self.frozen(); consent = approval(f)
        run.validate_approval(f, consent, old.stamp(consent["approved_at"]))
        for field, value in [("maximum_new_attempts", 959), ("stop_threshold_usd", "36.00"),
                ("accept_complete_400_quarantine_and_combined_unknown_cap", False), ("source_tree_sha256", "b"*64)]:
            with self.assertRaises(ValueError): run.validate_approval(f, {**consent, field: value}, old.stamp(consent["approved_at"]))
        for wrong in (None, old_approval(f)):
            with self.assertRaises(ValueError): run.validate_approval(f, wrong, old.stamp(consent["approved_at"]))

    def test_expired_pricing_or_approval_blocked(self):
        f = self.frozen(); consent = approval(f)
        for at in (old.stamp(consent["expires_at"]), old.stamp(consent["approved_at"])+timedelta(days=2)):
            with self.assertRaises(ValueError): run.validate_approval(f, consent, at)

    def test_source_claim_prevents_duplicate_live_children(self):
        f = self.frozen(); consent = approval(f)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            def private(root, relative, **kwargs):
                path = root/relative
                if kwargs.get("create"): path.mkdir(parents=True, exist_ok=True)
                return path
            with patch.object(old.prior, "_private_path", side_effect=private), patch.object(run.subprocess, "run") as ignored:
                ignored.return_value.returncode = 0
                run.consume_approval(root, consent)
                run.verify_receipts(root, consent)
                with self.assertRaises(ValueError): run.consume_approval(root, approval(f))


class DurableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.seed = recovery.adopt(parent())

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.directory = Path(self.tmp.name).resolve()/"rehearsal"
        self.frozen = {"pricing_verified_at": "2026-10-28T23:10:36Z", "source": {"tree_sha256": "a"*64}, "files": {}}
        self.patches = [patch.object(recovery, "checked_freeze", return_value=self.frozen),
            patch.object(recovery, "load_parent", side_effect=lambda _: deepcopy(self.seed)),
            patch.object(recovery, "tree_binding", return_value=self.frozen["source"]),
            patch.object(old.prior, "read_setting", side_effect=AssertionError("No keys")),
            patch.object(old.prior, "tls", side_effect=AssertionError("No network"))]
        for p in self.patches: p.start()

    def tearDown(self):
        for p in reversed(self.patches): p.stop()
        self.tmp.cleanup()

    def session(self): return run.Session(ROOT, self.directory, mode="offline_fixture")

    def test_quarantine_success_then_stop_durable_replay(self):
        s = self.session()
        s.step(old.Fixture(b'{"error":"invalid argument"}', status=400))
        s.step(run.fixture_for(s.core))
        s.step(old.Fixture(b'{"error":"denied"}', status=403))
        checked = run.replay(ROOT, self.directory)
        self.assertTrue(checked["report_verified"])
        self.assertEqual(checked["events"], 3)
        self.assertEqual(checked["report"]["cumulative_attempts"], 161)
        self.assertEqual(checked["report"]["unknown_charge_reserve_usd"], "3")
        self.assertEqual(checked["report"]["unknown_cost_attempts"], 4)
        self.assertNotEqual(run.read(self.directory/"events/0001/reservation.json")["row"]["id"],
            run.read(self.directory/"events/0002/reservation.json")["row"]["id"])

    def test_interruption_never_resumes(self):
        s = self.session()
        with self.assertRaises(KeyboardInterrupt): s.step(old.Fixture(b"partial", fault="interrupt"))
        with self.assertRaisesRegex(ValueError, "Interrupted"): s.step(run.fixture_for(self.seed))
        checked = run.replay(ROOT, self.directory)
        self.assertIsNotNone(checked["incomplete_tail"])
        self.assertFalse(checked["report_verified"])
        with self.assertRaisesRegex(ValueError, "Fresh output"): self.session()

    def test_source_tampering_blocks_before_credentials(self):
        s = self.session()
        with patch.object(recovery, "tree_binding", return_value={}):
            with self.assertRaisesRegex(ValueError, "source changed"): s.step(run.fixture_for(s.core))
        self.assertEqual(len(s.core.physical), 158)
        self.assertEqual(list((self.directory/"events").iterdir()), [])

    def test_payload_tampering_fails_replay(self):
        s = self.session()
        s.step(old.Fixture(b"denied", status=403))
        (self.directory/"events/0001/payload.json").write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, "Payload differs"): run.replay(ROOT, self.directory)

    def test_fixtures_cannot_carry_paid_consent_or_network_factory(self):
        s = self.session()
        with self.assertRaisesRegex(ValueError, "built-in"): s.step(lambda: None)
        with self.assertRaises(ValueError): run.Session(ROOT, self.directory.parent/"other", mode="offline_fixture", approval={})

    def test_no_approval_no_live_dispatch(self):
        with self.assertRaisesRegex(ValueError, "Fresh explicit"): run.Session(ROOT, self.directory, mode="live")


if __name__ == "__main__": unittest.main()
