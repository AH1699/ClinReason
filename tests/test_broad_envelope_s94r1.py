"""Bounded renewal tests: saved source data and mock transport, no live calls."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import broad_envelope_s94r1 as r

s = r.s
ROOT = Path(__file__).resolve().parents[1]


class RenewalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with s.base.prior.offline_only():
            cls.f = r.checked_freeze(ROOT)
            cls.original = s.checked_freeze(ROOT)
            cls.source = r.seed(ROOT, cls.f)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="s94r1-test-", dir="/private/tmp")
        self.addCleanup(self.tmp.cleanup)
        self.directory = Path(self.tmp.name)/"journal"
        guard = s.base.fixture_only()
        guard.__enter__()
        self.addCleanup(guard.__exit__, None, None, None)
        self.at = "2026-11-02T19:32:00Z"
        for obj, key, value in ((r, "checked_freeze", self.f), (r, "now", self.at), (s, "now", self.at)):
            p = patch.object(obj, key, return_value=value)
            p.start()
            self.addCleanup(p.stop)
        self.a = s.fixture_consent(self.f, 6, self.source, self.f["renewal"]["previous"], self.at)

    def session(self, directory=None, approval=None):
        return r.Session(ROOT, directory or self.directory, mode="offline_fixture",
                         approval=approval or self.a, source=self.source)

    def replay(self, directory=None):
        return s._replay_one(ROOT, directory or self.directory, self.source,
                             self.a["previous"], self.f)[0]

    def test_price_only_plan_and_shared_writer(self):
        plan = deepcopy(self.f["plan"])
        plan["price_evidence"] = self.original["plan"]["price_evidence"]
        self.assertEqual(plan, self.original["plan"])
        self.assertIs(r.Session.step, s.Session.step)
        self.assertIs(r.Session.finish, s.Session.finish)
        self.assertEqual(self.f["plan"]["price_evidence"]["models"],
                         self.original["plan"]["price_evidence"]["models"])
        self.assertEqual(s.usd(self.source.monitored), "26.074684")
        self.assertEqual(1116+self.source.attempts, 2126)
        self.assertEqual(self.f["renewal"]["starting_state_sha256"], s.state_hash(self.source))

    def test_only_window6_no_old_or_later_consent(self):
        r.validate(self.f, self.a, "offline_fixture", self.at)
        for n in (1, 5, 7, 8, 9):
            a = s.fixture_consent(self.f, n, self.source, self.a["previous"], self.at)
            with self.subTest(window=n), self.assertRaises(ValueError):
                r.validate(self.f, a, "offline_fixture", self.at)
        old = deepcopy(self.a)
        old["protocol_sha256"] = s.sha(self.original)
        with self.assertRaises(ValueError):
            r.validate(self.f, old, "offline_fixture", self.at)

    def test_exact_start_limits_and_required_flags(self):
        changes = {"starting_monitoring_usd": "26", "starting_state_sha256": "0"*64,
                   "scope_sha256": "0"*64, "previous": [], "maximum_new_attempts": 61,
                   "maximum_cumulative_attempts": 2187, "maximum_elapsed_seconds": 3601,
                   "stop_threshold_usd": "36"}
        changes.update({flag: False for flag in s.FLAGS})
        for key, value in changes.items():
            a = deepcopy(self.a)
            a[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                r.validate(self.f, a, "offline_fixture", self.at)

    def test_expiry_is_not_silently_extended(self):
        for expiry in ("2026-11-03T18:48:20Z", "2026-11-02T16:07:23Z"):
            a = deepcopy(self.a)
            a["expires_at"] = expiry
            with self.subTest(expiry=expiry), self.assertRaises(ValueError):
                r.validate(self.f, a, "offline_fixture", self.at)
        with self.assertRaises(ValueError):
            r.validate(self.f, self.a, "offline_fixture", r.DEADLINE)

    def test_no_synthetic_live_authority_or_injected_seed(self):
        with self.assertRaises(ValueError):
            r.Session(ROOT, self.directory, mode="live", approval=self.a)
        with self.assertRaisesRegex(ValueError, "injected"):
            r.Session(ROOT, self.directory, mode="live", approval=self.a, source=self.source)
        s.old.prior.read_setting.assert_not_called()
        s.old.prior.tls.assert_not_called()
        self.assertFalse(self.directory.exists())

    def test_cross_protocol_duplicate_scope_claim(self):
        original = deepcopy(self.a)
        original["protocol_sha256"] = s.sha(self.original)
        self.assertEqual(s.claim_paths(ROOT, self.directory, original, "offline_fixture")[0],
                         s.claim_paths(ROOT, self.directory, self.a, "offline_fixture")[0])
        q = self.session()
        with self.assertRaisesRegex(ValueError, "already claimed"):
            self.session(self.directory.parent/"other")
        self.assertEqual(q.core.new_attempts, 0)

    def test_frozen_file_and_claim_tampering_stop(self):
        q = self.session()
        q.pins["scripts/broad_envelope_s94r1.py"] = "0"*64
        with self.assertRaisesRegex(ValueError, "Frozen"):
            q.step(s.base.fixture_for(q.core))
        self.assertEqual(q.core.new_attempts, 0)
        with self.assertRaisesRegex(ValueError, "Interrupted"):
            q.step(s.old.Fixture())

    def test_full_60_request_order_raw_replay_and_preservation(self):
        q = self.session()
        while q.step(s.base.fixture_for(q.core)) is not None:
            pass
        v = self.replay()
        self.assertTrue(v["report_verified"])
        self.assertIsNone(v["incomplete_tail"])
        self.assertEqual(q.core.sent, self.f["plan"]["windows"][5]["job_ids"])
        self.assertEqual(v["report"]["new_settled_attempts"], 60)
        self.assertEqual(v["report"]["cumulative_reserved_attempts"], 2186)
        self.assertEqual(v["report"]["live_calls"], 0)
        self.assertEqual(v["report"]["terminal"], "declared_window_complete")
        q.core.preserved()
        self.assertIsNone(q.step(s.old.Fixture()))
        s.old.prior.read_setting.assert_not_called()
        s.old.prior.tls.assert_not_called()

    def test_hour_and_expiry_stops_between_requests(self):
        q = self.session()
        q.step(s.base.fixture_for(q.core), elapsed=3599)
        q.step(s.old.Fixture(), elapsed=3601)
        self.assertEqual(q.core.new_attempts, 1)
        self.assertEqual(q.core.terminal, "one_hour_between_request_boundary")
        self.assertTrue(self.replay()["report_verified"])
        with tempfile.TemporaryDirectory(prefix="s94r1-expiry-", dir="/private/tmp") as td:
            q = self.session(Path(td)/"journal")
            q.step(s.old.Fixture(), at=r.DEADLINE)
            self.assertEqual(q.core.new_attempts, 0)
            self.assertEqual(q.core.terminal, "authority_or_evidence_expired")

    def test_threshold_and_final_request_overrun(self):
        q = self.session()
        q.core.known = 30*s.old.engine.TICKS-1
        q.core.monitored = q.core.known+q.core.reserve
        q.step(s.base.fixture_for(q.core))
        self.assertGreater(q.core.monitored, 35*s.old.engine.TICKS)
        self.assertEqual(q.core.terminal, "cumulative_monitoring_stop")
        self.assertIsNone(q.step(s.old.Fixture()))

    def test_unknown_request_stops_without_retry(self):
        q = self.session()
        q.step(s.old.Fixture(fault="response_timeout"))
        self.assertEqual(q.core.reserve, 6*s.old.engine.TICKS)
        self.assertIsNone(q.step(s.old.Fixture()))
        self.assertTrue(self.replay()["report_verified"])

    def test_interruption_is_not_resumable_or_complete(self):
        q = self.session()
        def interrupted(phase):
            if phase == "after_send_no_response":
                raise KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt):
            q.step(s.base.fixture_for(q.core), checkpoint=interrupted)
        with self.assertRaisesRegex(ValueError, "Interrupted"):
            q.step(s.old.Fixture())
        value = self.replay()
        self.assertFalse(value["report_verified"])
        self.assertTrue(value["journal_open_or_incomplete"])


if __name__ == "__main__":
    unittest.main()
