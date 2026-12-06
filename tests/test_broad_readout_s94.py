"""Minimal saved-readout/next-decision checks; no repeated execution rehearsal."""
from copy import deepcopy
from decimal import Decimal
from pathlib import Path
import unittest

from scripts import broad_readout_s94 as r

ROOT = Path(__file__).resolve().parents[1]


class SavedWindowDecisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v = r.s.read(ROOT/"data/audit/s94_window1_closed_readout.json")
        cls.p = r.s.read(ROOT/"data/audit/s94_window2_decision_packet.json")
        cls.f = r.s.read(ROOT/r.s.FREEZE)

    def test_verified_closed_and_preserved(self):
        v = self.v
        r.closed(v["replay"] | {"report": r.s.read(ROOT/r.DIRECTORY/"report.json")})
        self.assertEqual(v["verification"]["journal_tree_sha256"], r.TREE)
        self.assertEqual(v["verification"]["frozen_file_count"], 462)
        self.assertTrue(v["verification"]["historical_sources_unchanged"])
        self.assertTrue(v["verification"]["prior_readiness_evidence_unchanged"])
        self.assertEqual(v["combined_outcomes"], {"accepted": 752, "rejected": 17, "excluded": 1})
        self.assertEqual(v["new_outcomes"], {"accepted": 60})

    def test_active_or_incomplete_readout_refused(self):
        value = self.v["replay"] | {"report": r.s.read(ROOT/r.DIRECTORY/"report.json")}
        for field, bad in (("report_verified", False), ("journal_open_or_incomplete", True), ("incomplete_tail", "pending")):
            changed = deepcopy(value); changed[field] = bad
            with self.assertRaises(ValueError): r.closed(changed)

    def test_group_denominators_and_missingness(self):
        v = self.v
        self.assertEqual(sum(x["planned"] for x in v["job_coverage"].values()), 1236)
        self.assertEqual(sum(v["candidate_conversations"].values()), 160)
        for group in ("by_model", "by_language", "by_family", "by_split"):
            self.assertEqual(sum(x["planned_conversations"] for x in v[group]), 160)
            self.assertEqual(sum(x["matched_complete"] for x in v[group]), v["matched_summary"]["matched"])
        self.assertEqual([(v["judge_profiles"][j]["complete"], v["judge_profiles"][j]["missing"]) for j in r.JUDGES], [(120, 40), (102, 58)])
        self.assertEqual(len(v["historical_rejections"]), 17)
        self.assertTrue(all(x["numeric_score"] is None for x in v["historical_rejections"]))
        self.assertFalse(v["missing_scores_are_zero"])

    def test_controls_and_no_future_evidence(self):
        v = self.v
        self.assertEqual(len(v["controls"]["new_records"]), 4)
        self.assertTrue(all(x["stage"] == "initial" and x["origin"] == "S94 window 1" for x in v["controls"]["new_records"]))
        self.assertEqual(next(x for x in v["by_split"] if x["split"] == "confirmation")["matched_complete"], 0)
        for kind in ("judge_repeat", "control_repeat", "sensitivity_B"):
            self.assertEqual(v["job_coverage"][kind].get("accepted", 0), 0)
        self.assertEqual(v["holds_released"], 0)

    def test_next_exact_original_scope_and_source(self):
        p = self.p; spec = self.f["plan"]["windows"][1]
        self.assertEqual(p, self.v["window2_decision"])
        self.assertEqual(p["job_ids"], spec["job_ids"])
        self.assertEqual(len(set(p["job_ids"])), 60)
        self.assertEqual(p["maximum_cumulative_attempts"], 1946)
        self.assertEqual(p["by_kind"], {"candidate": 12, "judge_first": 36, "control_first": 12})
        self.assertEqual(p["previous"][0]["tree_sha256"], r.TREE)
        self.assertEqual(p["remaining_original_rows"], p["remaining_conditionally_eligible"]+len(p["blocked_dependencies"]))
        self.assertEqual(p["remaining_conditionally_eligible"], 462)

    def test_cost_conservation_and_expiry(self):
        p = self.p; v = self.v["spending"]
        self.assertEqual(Decimal(v["known_cumulative_estimate_usd"]), Decimal("17.591073")+Decimal(v["incremental_known_estimate_usd"]))
        self.assertEqual(Decimal(p["starting_monitoring_usd"]), Decimal("18.271661")+Decimal("5"))
        self.assertEqual(Decimal(p["monitoring_headroom_usd"]), Decimal("35")-Decimal(p["starting_monitoring_usd"]))
        for scope in ("cost_scenarios", "remaining_cost_scenarios"):
            for c in p[scope].values():
                self.assertEqual(Decimal(c["cumulative_monitored_scenario_usd"]), Decimal(p["starting_monitoring_usd"])+Decimal(c["incremental_estimated_usd"]))
        self.assertEqual(p["latest_expiry"], "2026-11-02T16:07:23Z")
        self.assertFalse(v["reserve_is_charge_bound"])

    def test_packet_cannot_authorize_writer_or_promote_scores(self):
        for k in ("paid_authority", "approval_created", "writer_started", "automatic_next_window"):
            self.assertFalse(self.p[k])
        with self.assertRaises(ValueError): r.s.validate(self.f, self.p, "live", self.p["prepared_at"])
        self.assertEqual(self.p["live_allowance"], 0)
        for k in ("calibration_complete", "clinical_validation", "score_fitting", "scoring_changed", "successor_authorized"):
            self.assertFalse(self.v[k])
        self.assertIsNone(self.v["headline_mean"]); self.assertIsNone(self.v["ranking"])


if __name__ == "__main__":
    unittest.main()
