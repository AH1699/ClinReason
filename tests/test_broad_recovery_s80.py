from copy import deepcopy
from datetime import timedelta
from functools import lru_cache
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import broad_continue_s80 as run
from tests.test_broad_recovery_s73 import parent as previous_parent, approval as previous_approval
from tests.test_broad_recovery_s71 import deliver, AT

recovery, old = run.recovery, run.old
ROOT = Path(__file__).resolve().parents[1]
INVALID_JOBS = {
    "judge_first__HC-MT-TRIAGE-020__zh-Hans__MiniMax-M3.1-Flash__update",
    "judge_first__HC-MT-REASON-015__zh-Hans__gemini-3.5-flash-lite__update",
    "judge_first__HC-MT-REASON-020__en__gemini-3.5-flash-lite__update",
    "judge_first__HC-MT-REASON-020__zh-Hans__gemini-3.5-flash-lite__update",
}


@lru_cache(maxsize=1)
def parent():
    """Synthetic answers with the exact historical schedule/failure positions."""
    core = recovery.previous.recovery.previous.adopt(previous_parent())
    while not core.terminal:
        job = core.rows[core.index]["id"]
        deliver(core, status=402 if job == recovery.FAILED_JOB else 200,
                category="response_validation" if job in INVALID_JOBS else None)
    if len(core.physical) != 722: raise AssertionError("Synthetic seed schedule drifted")
    return core


def approval(frozen):
    return {**previous_approval(frozen), "maximum_new_attempts": 394,
        "maximum_cumulative_attempts": 1116, "historical_402_reserve_usd": "1.00",
        "confirm_google_funding_restored": True,
        "accept_one_historical_402_resubmission_and_reserve": True,
        "accept_five_judge_rejections_and_two_dependency_skips": True}


class RecoveryTests(unittest.TestCase):
    def seed(self): return recovery.adopt(parent())

    def test_adoption_preserves_history_banks_scores_and_counters(self):
        source = parent(); before = deepcopy(source.__dict__)
        c = self.seed()
        self.assertEqual(source.__dict__, before)
        for name in ("answers", "judgments", "first_payloads", "tries", "total_invalid", "consecutive_invalid"):
            self.assertEqual(getattr(c, name), getattr(source, name))
        self.assertEqual([(x["first"], x["repeat"]) for x in c.report()["conversations"]],
                         [(x["first"], x["repeat"]) for x in source.report()["conversations"]])
        self.assertEqual(c.report()["source_attempts"], 722)
        self.assertEqual(c.reserve_ticks, 3*recovery.TICKS)
        self.assertEqual(c.monitored, source.monitored+recovery.TICKS)
        self.assertEqual(c.unknown, 3)
        self.assertEqual(sum(c.total_invalid.values()), 4)
        self.assertEqual(c.report()["logical_outcomes"], {"accepted": 715, "rejected": 5})
        self.assertNotIn(recovery.FAILED_JOB, c.outcomes)
        self.assertEqual(c.index, source.index-1)

    def test_only_named_closed_stop_can_be_adopted(self):
        for mutate in (lambda c: setattr(c, "terminal", None), lambda c: c.physical.pop(),
                lambda c: setattr(c, "in_flight", True), lambda c: c.physical[-1].update(http_status=503),
                lambda c: c.tries.update({recovery.FAILED_JOB: 1}), lambda c: c.closed_lanes.add("judge")):
            c = deepcopy(parent()); mutate(c)
            with self.assertRaises(ValueError): recovery.adopt(c)

    def test_named_resubmission_uses_identical_payload_without_resetting_try_count(self):
        c = self.seed()
        expected = parent().context(parent().rows[parent().index-1])["payload"]
        request = c.prepare_at(AT)
        self.assertEqual(request["row"]["id"], recovery.FAILED_JOB)
        self.assertEqual(request["context"]["payload"], expected)
        self.assertEqual(c.tries[recovery.FAILED_JOB], 1)
        with self.assertRaisesRegex(ValueError, "in flight"): c.prepare_at(AT)

    def test_new_402_and_incomplete_or_other_failure_still_stop(self):
        for status, eof in [(402, True), (400, False), (503, False), (403, True), (500, True)]:
            c = self.seed(); deliver(c, status=status, eof=eof)
            self.assertEqual(c.terminal, "unknown_delivery_or_cost")
            self.assertIsNone(c.retry_at)
            self.assertIsNone(c.prepare_at(AT))
            self.assertEqual(len(c.physical), 723)
            self.assertEqual(c.tries[recovery.FAILED_JOB], 2)

    def test_success_keeps_historical_402_reserve(self):
        c = self.seed(); deliver(c)
        self.assertEqual(c.tries[recovery.FAILED_JOB], 2)
        self.assertEqual(c.reserve_ticks, 3*recovery.TICKS)
        self.assertEqual(c.monitored, c.known_ticks+c.reserve_ticks)
        self.assertEqual(c.unknown, 3)

    def test_invalid_judge_counter_is_not_reset(self):
        c = self.seed()
        while c.rows[c.index]["kind"] != "judge_first": deliver(c)
        lane = c.lane(c.rows[c.index])
        self.assertEqual(c.total_invalid[lane], 4)
        deliver(c, category="response_validation")
        self.assertEqual(c.total_invalid[lane], 5)

    def test_second_503_on_resubmission_exhausts_old_three_attempt_cap(self):
        c = self.seed(); deliver(c, status=503); deliver(c, status=503)
        self.assertEqual(c.tries[recovery.FAILED_JOB], 3)
        self.assertEqual(c.outcomes[recovery.FAILED_JOB]["category"], "http_503_exhausted")
        self.assertIsNone(c.retry_at)

    def test_503_keeps_exact_payload_delay_and_prior_attempt(self):
        c = self.seed(); deliver(c, status=503)
        payload = deepcopy(c.contexts[recovery.FAILED_JOB]["payload"])
        self.assertEqual(c.tries[recovery.FAILED_JOB], 2)
        self.assertEqual((old.stamp(c.retry_at)-old.stamp(AT)).total_seconds(), 45)
        with self.assertRaisesRegex(ValueError, "delay"): c.prepare_at(AT)
        deliver(c)
        self.assertEqual(c.contexts[recovery.FAILED_JOB]["payload"], payload)
        self.assertEqual(c.tries[recovery.FAILED_JOB], 3)
        self.assertEqual(c.reserve_ticks, 4*recovery.TICKS)

    def test_complete_400_and_combined_unknown_cap_carry_forward(self):
        c = self.seed()
        for _ in range(3): deliver(c, status=400)
        self.assertEqual(c.terminal, "unknown_http_limit")
        self.assertEqual(c.unknown_400+c.unknown_503, 5)
        self.assertEqual(c.unknown, 6)  # Includes the separately reserved historical 402.
        self.assertEqual(c.reserve_ticks, 6*recovery.TICKS)
        self.assertIsNone(c.retry_at)
        self.assertEqual(c.tries[recovery.FAILED_JOB], 2)

    def test_threshold_includes_reserves_and_stops_after_final_overrun(self):
        for status in (200, 400, 503):
            c = self.seed(); c.known_ticks = c.threshold-c.reserve_ticks-1
            c.monitored = c.threshold-1
            deliver(c, status=status)
            self.assertEqual(c.terminal, "spend_threshold_reached")
            self.assertGreater(c.monitored, c.threshold)
            self.assertIsNone(c.prepare_at(AT))

    def test_full_394_call_schedule_preserves_scores_and_missingness(self):
        c = self.seed()
        with patch.object(old.prior, "read_setting", side_effect=AssertionError("No keys")), \
                patch.object(old.prior, "tls", side_effect=AssertionError("No network")):
            while not c.terminal: deliver(c)
        r = c.report()
        self.assertEqual(len(c.physical), 1116)
        self.assertEqual(sum(p["origin"] == "continuation" for p in c.physical), 394)
        self.assertEqual(r["logical_outcomes"], {"accepted": 1109, "rejected": 5, "skipped": 2})
        self.assertEqual(r["unreached_jobs"], 0)
        self.assertEqual(sum(x["first"]["score"] is not None for x in r["conversations"]), 211)
        self.assertEqual(sum(x["repeat"]["score"] is not None for x in r["conversations"]), 70)
        self.assertEqual(r["controls"]["accepted_records"], 108)
        self.assertTrue(all(c.answers[k] == v for k, v in parent().answers.items()))
        self.assertTrue(all(c.judgments[k] == v for k, v in parent().judgments.items()))
        self.assertEqual(len(r["inherited_review_mask"]), 348)
        self.assertTrue(all(x["clinical_review_pending"] for x in r["conversations"]))
        self.assertTrue(all(x["mean"] is None and x["rank"] is None for x in r["distributions"]))
        self.assertEqual(r["new_live_calls"], 0)
        self.assertFalse(r["clinical_validation"])

    def test_retry_uses_existing_cap_not_extra_attempt(self):
        c = self.seed(); deliver(c, status=503)
        while not c.terminal: deliver(c)
        self.assertEqual(len(c.physical), 1116)
        self.assertEqual(c.report()["unreached_jobs"], 1)
        self.assertEqual(c.report()["source_attempts"], 722)


class AdmissionTests(unittest.TestCase):
    def frozen(self):
        return {"pricing_verified_at": "2026-10-31T00:47:29Z", "source": {"tree_sha256": "a"*64}}

    def test_fresh_funding_and_exact_scope_required(self):
        f = self.frozen(); a = approval(f); at = old.stamp(a["approved_at"])
        run.validate_approval(f, a, at)
        for key, value in [("confirm_google_funding_restored", False),
                ("accept_one_historical_402_resubmission_and_reserve", False),
                ("accept_five_judge_rejections_and_two_dependency_skips", False),
                ("maximum_new_attempts", 395), ("maximum_cumulative_attempts", 1117),
                ("historical_402_reserve_usd", "0.00"), ("stop_threshold_usd", "36.00"),
                ("source_tree_sha256", "b"*64), ("protocol_sha256", "x")]:
            with self.subTest(key=key), self.assertRaises(ValueError): run.validate_approval(f, {**a, key: value}, at)
        for wrong in (None, previous_approval(f)):
            with self.assertRaises(ValueError): run.validate_approval(f, wrong, at)

    def test_expired_approval_or_pricing_blocks(self):
        f = self.frozen(); a = approval(f)
        for at in (old.stamp(a["expires_at"]), old.stamp(a["approved_at"])+timedelta(days=2)):
            with self.assertRaises(ValueError): run.validate_approval(f, a, at)

    def test_source_claim_prevents_duplicate_live_descendant(self):
        f = self.frozen(); a = approval(f)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            def private(root, relative, **kwargs):
                path = root/relative
                if kwargs.get("create"): path.mkdir(parents=True, exist_ok=True)
                return path
            with patch.object(old.prior, "_private_path", side_effect=private), patch.object(run.subprocess, "run") as ignored:
                ignored.return_value.returncode = 0
                run.consume_approval(root, a); run.verify_receipts(root, a)
                with self.assertRaises(ValueError): run.consume_approval(root, approval(f))
                run.consent_paths(root, a)[0].write_text("{}")
                with self.assertRaises(ValueError): run.verify_receipts(root, a)


class DurableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.seed = recovery.adopt(parent())

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        (self.root/"config").mkdir()
        (self.root/recovery.FREEZE).write_text("{}")
        (self.root/old.capture.POLICY).write_bytes((ROOT/old.capture.POLICY).read_bytes())
        self.directory = self.root/"rehearsal"
        self.frozen = {"pricing_verified_at": "2026-10-31T00:47:29Z", "source": {"tree_sha256": "a"*64}, "files": {}}
        self.patches = [patch.object(recovery, "checked_seed", side_effect=lambda _: (self.frozen, deepcopy(self.seed))),
            patch.object(recovery, "tree_binding", return_value=self.frozen["source"]),
            patch.object(old.capture.workflow, "design", return_value=old.capture.workflow.design(ROOT)),
            patch.object(old.prior, "read_setting", side_effect=AssertionError("No keys")),
            patch.object(old.prior, "tls", side_effect=AssertionError("No network"))]
        for p in self.patches: p.start()

    def tearDown(self):
        for p in reversed(self.patches): p.stop()
        self.tmp.cleanup()

    def session(self): return run.Session(self.root, self.directory, mode="offline_fixture")

    def test_success_then_new_402_durable_replay(self):
        s = self.session(); s.step(run.fixture_for(s.core))
        s.step(old.Fixture(b'{"error":"credits depleted"}', status=402))
        checked = run.replay(self.root, self.directory)
        self.assertTrue(checked["report_verified"])
        self.assertEqual(checked["events"], 2)
        self.assertEqual(checked["report"]["cumulative_attempts"], 724)
        self.assertEqual(checked["report"]["unknown_charge_reserve_usd"], "3")
        self.assertEqual(checked["report"]["unknown_cost_attempts"], 4)
        self.assertEqual(checked["report"]["new_live_calls"], 0)

    def test_interruption_never_resumes_or_claims_final_verification(self):
        s = self.session()
        with self.assertRaises(KeyboardInterrupt): s.step(old.Fixture(b"partial", fault="interrupt"))
        with self.assertRaisesRegex(ValueError, "Interrupted"): s.step(run.fixture_for(self.seed))
        checked = run.replay(self.root, self.directory)
        self.assertIsNotNone(checked["incomplete_tail"])
        self.assertFalse(checked["report_verified"])
        with self.assertRaisesRegex(ValueError, "Fresh output"): self.session()

    def test_source_tampering_blocks_before_credentials_or_reservation(self):
        s = self.session()
        with patch.object(recovery, "tree_binding", return_value={}):
            with self.assertRaisesRegex(ValueError, "source changed"): s.step(run.fixture_for(s.core))
        self.assertEqual(len(s.core.physical), 722)
        self.assertEqual(list((self.directory/"events").iterdir()), [])

    def test_payload_tampering_fails_replay(self):
        s = self.session(); s.step(old.Fixture(b"no credit", status=402))
        (self.directory/"events/0001/payload.json").write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, "Payload differs"): run.replay(self.root, self.directory)

    def test_active_journal_does_not_claim_terminal_verification(self):
        s = self.session(); s.step(run.fixture_for(s.core))
        checked = run.replay(self.root, self.directory)
        self.assertFalse(checked["report_verified"])
        self.assertIsNone(checked["incomplete_tail"])
        self.assertIsNone(checked["report"]["terminal"])

    def test_offline_cannot_use_approval_or_custom_transport(self):
        s = self.session()
        with self.assertRaisesRegex(ValueError, "built-in"): s.step(lambda: None)
        with self.assertRaises(ValueError): run.Session(self.root, self.root/"other", mode="offline_fixture", approval={})

    def test_no_approval_no_live_dispatch(self):
        with self.assertRaisesRegex(ValueError, "Fresh explicit"): run.Session(self.root, self.directory, mode="live")


if __name__ == "__main__": unittest.main()
