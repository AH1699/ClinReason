from copy import deepcopy
from datetime import timedelta
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import broad_continue_s74 as run
from scripts import broad_continue_s73 as original_run
from tests.test_broad_recovery_s73 import parent, approval
from tests.test_broad_recovery_s71 import approval as old_approval

recovery, old = run.recovery, run.old
ROOT = Path(__file__).resolve().parents[1]


class PriceRefreshTests(unittest.TestCase):
    def test_exact_runtime_except_version_paths_and_shared_claim(self):
        before = (ROOT/"scripts/broad_continue_s73.py").read_text()
        expected = before.replace("s73", "s74").replace("S73", "S74").replace("work/s74-source-claims", "work/s73-source-claims")
        self.assertEqual(expected, (ROOT/"scripts/broad_continue_s74.py").read_text())
        self.assertIs(recovery.Core, recovery.previous.Core)
        self.assertIs(recovery.load_parent, recovery.previous.load_parent)
        self.assertEqual(recovery.POLICY, recovery.previous.POLICY)

    def test_price_refresh_matches_every_accounting_rate(self):
        spec = old.read(ROOT/"config/broad_test_s68_plan_v1.json")
        price = old.read(ROOT/recovery.PRICES)
        self.assertEqual(recovery.check_prices(price, spec), price)
        for mutate in (
            lambda p: p["models"][0].update(input_per_million="0.31"),
            lambda p: p["m3_default_echo_monitoring_rates"].update(output_per_million="1.79"),
            lambda p: p.update(cache_discount_used=True),
            lambda p: p.update(verified_at=spec["budget"]["pricing_checked_at"]),
            lambda p: p.update(sources=["https://unverified.example"]),
        ):
            wrong = deepcopy(price); mutate(wrong)
            with self.assertRaises(ValueError): recovery.check_prices(wrong, spec)

    def test_refreshed_frozen_scope_preserves_earlier_freeze(self):
        original = recovery.previous.checked_freeze(ROOT)
        fresh = recovery.snapshot(ROOT)
        for field in ("policy", "source", "request_audit", "imported_answers_sha256",
                "imported_judgments_sha256", "initial_monitored_usd", "remaining_monitored_headroom_usd"):
            self.assertEqual(fresh[field], original[field])
        self.assertEqual(fresh["s73_protocol_sha256"], old.inputs.sha(original))
        self.assertFalse(fresh["scope_changed"])
        self.assertFalse(fresh["accounting_rates_changed"])
        self.assertTrue(set(original["files"]) < set(fresh["files"]))

    def test_old_freshness_is_not_extended(self):
        frozen = old.read(ROOT/recovery.previous.FREEZE)
        consent = approval(frozen)
        with self.assertRaises(ValueError):
            original_run.validate_approval(frozen, consent, old.stamp("2026-10-30T01:38:56Z"))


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
    def setUpClass(cls): cls.seed = recovery.previous.adopt(parent())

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
