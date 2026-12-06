"""Final saved-data accounting, denominators and no-promotion safeguards."""
from copy import deepcopy
from decimal import Decimal
from pathlib import Path
import socket
import unittest

from scripts import broad_readout_s94_window9 as r

ROOT = Path(__file__).resolve().parents[1]


class Window9ReadoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v = r.s.read(ROOT/r.OUTPUT)
        cls.old = r.s.read(ROOT/"data/audit/s94_window8_closed_readout.json")

    def test_terminal_conservation(self):
        v = self.v
        r.prior.closed(v["replay"] | {"report": r.s.read(ROOT/r.DIRECTORY/"report.json")})
        self.assertEqual(v["new_outcomes"], {"accepted": 40, "rejected": 1, "skipped": 1})
        self.assertEqual(v["combined_outcomes"], {"accepted": 1195, "rejected": 29, "excluded": 1, "skipped": 11})
        self.assertEqual(v["new_by_kind"], {"judge_repeat": 21, "sensitivity_B": 20})
        self.assertEqual(v["remaining_original_jobs"], 0)
        self.assertEqual(v["replay"]["cumulative_reserved_attempts"], 2341)
        self.assertEqual(v["verification"]["journal_tree_sha256"], r.TREE)
        self.assertEqual(v["verification"]["live_path_counts_before"], v["verification"]["live_path_counts_after"])

    def test_incomplete_journal_is_not_final(self):
        value = self.v["replay"] | {"report": r.s.read(ROOT/r.DIRECTORY/"report.json")}
        for key, bad in (("report_verified", False), ("journal_open_or_incomplete", True), ("incomplete_tail", "pending")):
            changed = deepcopy(value)
            changed[key] = bad
            with self.subTest(key=key), self.assertRaises(ValueError):
                r.prior.closed(changed)

    def test_fixed_denominators_and_missingness(self):
        v = self.v
        self.assertEqual([v["judge_profiles"][j]["complete"] for j in r.JUDGES], [159, 134])
        self.assertEqual([v["repeat_profiles"][j]["complete"] for j in r.JUDGES], [38, 29])
        self.assertEqual([len(v["missing_scores"][kind]) for kind in ("first", "repeat")], [27, 13])
        for rows in v["missing_scores"].values():
            self.assertTrue(all(x["permanent_under_no_retry_design"] for x in rows))
        self.assertEqual(sum(x["planned"] for x in v["job_coverage"].values()), 1236)
        for item in v["job_coverage"].values():
            self.assertEqual(item["planned"], sum(n for k, n in item.items() if k != "planned"))
        for prefix, profiles, total in (("", v["judge_profiles"], 160), ("repeat_", v["repeat_profiles"], 40)):
            for name in ("by_model", "by_language", "by_family", "by_split"):
                rows = v[prefix+name]
                self.assertEqual(sum(x["planned_conversations"] for x in rows), total)
                for j in r.JUDGES:
                    self.assertEqual(sum(x["judges"][j]["complete"] for x in rows), profiles[j]["complete"])

    def test_inherited_results_not_repaired(self):
        for key in ("excluded_unknown", "holds", "candidate_conversations", "candidate_by_split", "first_score_records", "confirmation_exposure"):
            self.assertEqual(self.v[key], self.old[key])
        self.assertEqual(self.v["all_rejections"][:-1], self.old["all_rejections"])
        self.assertEqual(len(self.v["all_dependency_skips"]), 11)
        self.assertTrue(all(x["missing_dependencies"] for x in self.v["all_dependency_skips"]))
        self.assertEqual(len(self.v["new_rejections"]), 1)
        x = self.v["new_rejections"][0]
        self.assertEqual(x["kind"], "sensitivity_B")
        self.assertIsNone(x["numeric_score"])
        self.assertFalse(x["repair_or_rejudge"])
        self.assertFalse(x["semantic_disagreement_proven"])
        self.assertEqual(x["first_failure"], "malformed_judgment_json")
        self.assertEqual((x["line"], x["column"], x["character_offset"]), (1, 2195, 2194))

    def test_repeat_bindings_and_full_control_pairs(self):
        v = self.v["repeat_stability"]
        self.assertEqual(len(v["candidate_pairs"]), 67)
        self.assertEqual(len(v["control_pairs"]), 16)
        self.assertTrue(all(x["same_request_bytes"] and x["same_answer_and_reference_packet"] for x in v["payload_bindings"]))
        for stats in [*v["candidate_by_judge"].values(), v["control_summary"]]:
            self.assertFalse(stats["prefix_only"])
            self.assertTrue(stats["fixed_scope_closed"])
            self.assertLessEqual(stats["exact_scores"], stats["complete_pairs"])
            self.assertFalse(stats["clinical_reliability_validated"])
        self.assertFalse(v["full_repeatability_complete"])

    def test_sensitivity_not_confused_with_repeats_or_A(self):
        v = self.v["sensitivity_B"]
        rows = v["records"]
        self.assertEqual(len(rows), 20)
        self.assertEqual(sum(x["status"] == "accepted" for x in rows), 19)
        self.assertTrue(all(x["same_saved_answers"] and x["changed_update_criterion_indices"] == [4] for x in rows))
        first = {(x["cell_id"], x["judge"]): x for x in self.v["first_score_records"]}
        for item in rows:
            self.assertEqual(item["A_score"], first[item["cell_id"], item["judge"]]["score"])
            if item["status"] == "rejected":
                self.assertIsNone(item["B_score"])
                self.assertIsNone(item["comparison"])
            if item["A_stage_status"]["initial"] != "accepted":
                self.assertIsNone(item["B_score"])
            if item["comparison"] is not None:
                self.assertIsNotNone(item["A_score"])
                self.assertIsNotNone(item["B_score"])
        for key in ("anchor_choice_adopted", "canonical_A_replaced", "clinical_construct_resolved"):
            self.assertFalse(v[key])
        bindings = self.v["new_payload_bindings"]
        self.assertEqual(sum(x["same_as_first_request"] for x in bindings.values()), 21)
        self.assertEqual(sum(x["kind"] == "sensitivity_B" and x["no_new_anchor_edit"] for x in bindings.values()), 20)

    def test_exact_B_denominators_and_boundary_flip(self):
        v = self.v["sensitivity_B"]
        stats = [v["by_judge"][j] for j in r.JUDGES]
        self.assertEqual([x["accepted_B_updates"] for x in stats], [10, 9])
        self.assertEqual([x["full_B_scores"] for x in stats], [10, 9])
        self.assertEqual([x["complete_pairs"] for x in stats], [10, 7])
        self.assertEqual([x["exact_scores"] for x in stats], [5, 5])
        self.assertEqual([x["pass_flips"] for x in stats], [1, 0])
        for row in v["records"]:
            if row["comparison"] is not None and not row["comparison"]["same_point_score"]:
                self.assertEqual(row["A_score"]["point_score"]-row["B_score"]["point_score"], 8.75)
                self.assertEqual([x["requirement_index"] for x in row["stage_comparison"]["changed_criterion_statuses"]], [4])
        flipped = [x for x in v["records"] if x["comparison"] is not None and x["comparison"]["pass_changed"]]
        self.assertEqual([(x["judge"], x["language"], x["candidate_model"]) for x in flipped],
                         [("gemini-3.8-flash", "zh-Hans", "gemini-3.5-flash-lite")])

    def test_controls_separate_and_preserved(self):
        self.assertEqual(self.v["controls"]["combined_scores"], self.old["controls"]["inherited_first_readout"]["combined_scores"])
        self.assertEqual(len(self.v["controls"]["combined_scores"]), 48)
        self.assertEqual(self.v["control_summary"]["planned_triplets"], 16)
        self.assertFalse(self.v["control_summary"]["pooled_with_candidate_performance"])
        self.assertTrue(all("origin" not in x for x in self.v["controls"]["records"]))

    def test_descriptive_comparison_denominators(self):
        for category, total in (("candidate_pairs", 32), ("language_pairs", 80)):
            for row in self.v["comparisons"][category]:
                self.assertEqual(row["planned_pairs"], total)
                self.assertEqual(row["numeric_pairs"]+len(row["missing_or_interval_pairs"]), total)
                self.assertEqual(row["left_higher"]+row["equal"]+row["right_higher"], row["numeric_pairs"])
                self.assertIsNone(row["ranking"])

    def test_physical_spending_separate_from_logical(self):
        sp = self.v["spending"]
        self.assertEqual(sp["historical_physical_requests"]+sp["fixed_study_physical_requests"], 2341)
        self.assertEqual(sp["fixed_study_physical_requests"], 1236-11)
        self.assertEqual(Decimal(sp["incremental_W9_known_estimate_usd"]), Decimal("0.758636"))
        self.assertEqual(Decimal(sp["known_cumulative_estimate_usd"]), Decimal("24.112546"))
        self.assertEqual(Decimal(sp["unknown_reserves_usd"]), Decimal(5))
        self.assertEqual(Decimal(sp["monitored_usd"]), Decimal("29.112546"))
        for key in ("provider_invoice_verified", "reserve_is_charge_bound", "hard_billing_cap"):
            self.assertFalse(sp[key])

    def test_no_promotion_tuning_or_successor(self):
        self.assertTrue(self.v["finite_execution_closed"])
        for key in ("strict_all_planned_cells_valid", "calibration_complete", "clinical_validation", "scoring_changed",
                    "score_fitting", "missing_scores_are_zero", "successor_authorized", "mean80_completion_gate", "category_patch_implemented"):
            self.assertFalse(self.v[key])
        self.assertEqual(self.v["new_paid_requests"], 0)
        self.assertEqual(self.v["holds_released"], 0)
        self.assertEqual(len(self.v["verification"]["nine_journal_chain"]), 9)
        self.assertEqual(self.v["verification"]["frozen_file_count"], 522)
        self.assertIsNone(self.v["headline_mean"])
        self.assertIsNone(self.v["ranking"])


class ComparisonSafetyTests(unittest.TestCase):
    def row(self, identity, point):
        return {"id": identity, "score": None if point is None else {"point_score": point, "provisional_pass": point >= 70}}

    def test_missing_is_not_zero_and_zero_is_valid(self):
        result = r.paired_points([self.row("a", None), self.row("b", 0)],
                                 [self.row("a", 50), self.row("b", 0)], ("id",))
        self.assertEqual(result["numeric_pairs"], 1)
        self.assertEqual(result["equal"], 1)
        self.assertEqual(result["missing_or_interval_pairs"], [{"id": "a"}])

    def test_interval_only_excluded_from_point_comparison(self):
        left = self.row("a", 50)
        left["score"]["point_score"] = None
        result = r.paired_points([left], [self.row("a", 50)], ("id",))
        self.assertEqual(result["numeric_pairs"], 0)
        self.assertIsNone(result["minimum_signed_gap"])

    def test_duplicate_or_mismatched_keys_fail(self):
        with self.assertRaises(ValueError):
            r.paired_points([self.row("a", 5)]*2, [self.row("a", 5)], ("id",))
        with self.assertRaises(ValueError):
            r.paired_points([self.row("a", 5)], [self.row("b", 5)], ("id",))

    def test_network_credentials_and_transport_fail_closed(self):
        with r.s.base.prior.offline_only():
            with self.assertRaises(AssertionError):
                socket.create_connection(("example.invalid", 443))
            with self.assertRaises(AssertionError):
                r.s.old.prior.read_setting("not-a-real-setting")


if __name__ == "__main__":
    unittest.main()
