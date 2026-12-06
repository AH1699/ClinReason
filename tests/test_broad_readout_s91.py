"""Bounded offline readout consistency checks; no live transport."""
from decimal import Decimal
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts import broad_readout_s91 as r

ROOT = Path(__file__).resolve().parents[1]


class ReadoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.value = r.audit(ROOT)

    def test_raw_replay_closed_and_preserved(self):
        v = self.value
        self.assertTrue(v["replay"]["report_verified"])
        self.assertIsNone(v["replay"]["incomplete_tail"])
        self.assertTrue(v["verification"]["unchanged"])
        self.assertEqual(v["verification"]["before_after_binding"]["s91_tree_sha256"], r.TREE)
        self.assertEqual(sorted(x["file_count"] for x in v["verification"]["before_after_binding"]["frozen_bindings"].values()), [421, 430, 435])

    def test_counts_conserve(self):
        c = self.value["counts"]
        self.assertEqual(c["new_accepted"] + c["new_rejected"], 120)
        self.assertEqual(c["combined_accepted"], 457+c["new_accepted"])
        self.assertEqual(c["combined_rejected"], 12+c["new_rejected"])
        self.assertEqual(sum(c["candidate_conversations"].values()), 160)
        self.assertEqual(c["candidate_conversations"], {"complete": 90, "initial_only": 10, "unreached": 60})

    def test_missing_not_zero(self):
        p = r.profile([{"score": None}, {"score": {"point_score": 100, "hard_fail": False, "provisional_pass": True}}])
        self.assertEqual((p["planned"], p["numeric"], p["missing"], p["minimum"]), (2, 1, 1, 100))
        self.assertIsNone(p["headline_mean"])
        self.assertIsNone(p["rank"])

    def test_interval_only_not_zero(self):
        p = r.profile([{"score": {"point_score": None, "hard_fail": False, "provisional_pass": None}}])
        self.assertEqual((p["complete"], p["numeric"], p["interval_only"]), (1, 0, 1))
        self.assertIsNone(p["minimum"])

    def test_judge_and_matched_denominators(self):
        v = self.value
        self.assertEqual([v["judge_profiles"][j]["complete"] for j in r.JUDGES], [90, 74])
        self.assertEqual([v["judge_profiles"][j]["missing"] for j in r.JUDGES], [70, 86])
        self.assertEqual(v["matched_summary"]["complete"], 74)
        self.assertEqual(v["matched_summary"]["exact_points"], 54)
        self.assertEqual(v["matched_summary"]["gap_at_least_10"], 9)
        self.assertEqual(v["matched_summary"]["pass_differences"], 6)
        for field in ("by_model", "by_language", "by_family", "by_split"):
            self.assertEqual(sum(x["planned_conversations"] for x in v[field]), 160)
            self.assertEqual(sum(x["matched_complete"] for x in v[field]), 74)
            for j in r.JUDGES:
                self.assertEqual(sum(x["judges"][j]["complete"] for x in v[field]), v["judge_profiles"][j]["complete"])

    def test_rejections_not_repaired(self):
        v = self.value["rejections"]
        self.assertEqual((len(v["inherited"]), len(v["new"])), (12, 3))
        for x in v["inherited"] + v["new"]:
            self.assertIsNone(x["numeric_score"])
            self.assertFalse(x["repair_or_rejudge"])
        self.assertEqual(sum(v["new_first_failures"].values()), 3)

    def test_cost_conservation_and_unknown_reserves(self):
        v = self.value["spending"]
        self.assertEqual(Decimal(v["new_estimated_usd"]), Decimal("1.185265"))
        self.assertEqual(Decimal(v["new_rejected_estimated_usd"]), Decimal("0.041968"))
        self.assertEqual(Decimal(v["known_cumulative_estimated_usd"])+Decimal(v["unknown_reserves_usd"]), Decimal(v["cumulative_monitoring_usd"]))
        self.assertEqual(Decimal(v["unknown_reserves_usd"]), 5)
        self.assertEqual(v["new_unknown"], 0)
        self.assertFalse(v["reserves_bound_charge"])
        self.assertFalse(v["provider_invoice_verified"])
        self.assertEqual(v["http_status"], {"200": 120})

    def test_unrun_evidence_remains_missing(self):
        v = self.value
        for kind in ("judge_repeat", "control_repeat", "sensitivity_B"):
            self.assertEqual(v["job_coverage"][kind].get("accepted", 0), 0)
        conf = next(x for x in v["by_split"] if x["split"] == "confirmation")
        self.assertEqual(conf["matched_complete"], 0)
        self.assertTrue(all(x["complete"] == 0 for x in conf["judges"].values()))

    def test_controls_and_no_validation_claim(self):
        v = self.value
        self.assertEqual(sum(x["status"] == "accepted" for x in v["controls"]["records"]), 32)
        self.assertEqual(sum(x["origin"] == "S91" and x["status"] == "accepted" for x in v["controls"]["records"]), 12)
        for key in ("calibration_complete", "clinical_validation", "score_fitting", "score_rules_changed", "new_window_authorized", "historical_records_changed"):
            self.assertFalse(v[key])
        self.assertIsNone(v["headline_mean"])
        self.assertIsNone(v["ranking"])
        self.assertEqual(v["holds"]["released"], 0)

    def test_active_journal_refused(self):
        check = {"report": {}, "report_verified": False, "journal_open_or_incomplete": True, "incomplete_tail": None, "mode": "live"}
        with self.assertRaisesRegex(ValueError, "Verified closed"):
            r.analyze(ROOT, check, None)

    def test_changed_tree_refused(self):
        with patch.object(r.prior, "tree_hash", return_value="0"*64):
            with self.assertRaisesRegex(ValueError, "journal changed"):
                r.closed_binding(ROOT)

    def test_offline_guard_blocks_credentials_transport(self):
        with r.prior.offline_only():
            with self.assertRaises(AssertionError):
                r.w.old.prior.read_setting("unused")
            with self.assertRaises(AssertionError):
                r.w.old.prior.tls("unused")

    def test_saved_report_matches_fresh_replay(self):
        saved = r.w.read(ROOT/"data/audit/s91_consolidated_readout.json")
        self.assertEqual(r.w.sha(saved), r.w.sha(self.value))


if __name__ == "__main__":
    unittest.main()
