"""Offline additive-report invariants; original scoring fixtures run separately."""
from collections import Counter
from copy import deepcopy
from decimal import Decimal
from pathlib import Path
import socket
import sys
import unittest
from unittest.mock import patch

from scripts import case_category_report_s95 as r

ROOT = Path(__file__).resolve().parents[1]


def cell(fid, language, point, *, interval=False, hard_fail=False):
    score = None if point is None and not interval else {
        "point_score": point, "criterion_score_interval": [60, 80] if interval else [point, point],
        "hard_fail": hard_fail, "provisional_pass": None if interval else point >= 70,
        "score_version": "s36-v1-variable-criteria-provisional"}
    row = {"family_id": fid, "language": language, "candidate_model": "candidate", "judge": "judge",
        "cell_id": "__".join((fid, language, "candidate")), "split": "development", "score": score,
        "stage_status": {"initial": "accepted", "update": "accepted" if score is not None else "rejected"}}
    return {"canonical": row, "availability": r.availability(row), "category": "triage",
            "source_pointer": "/fixture/"+fid+language,
            "missing_reasons": [] if point is not None else [{"reason": "fixture_interval" if interval else "fixture_missing"}]}


class SliceTests(unittest.TestCase):
    def test_missing_not_zero_actual_zero_usable(self):
        result = r.language_slice([cell("a", "en", 100), cell("b", "en", None), cell("c", "en", 0)])
        self.assertEqual(result["planned_families"], 3)
        self.assertEqual(result["usable_denominator"], 2)
        self.assertEqual(Decimal(result["point_sum"]), 100)
        self.assertEqual(result["available_case_mean_display"], "50.00")
        self.assertEqual(result["missing_scores"], 1)

    def test_interval_preserved_not_midpoint(self):
        rows = [cell("a", "en", None, interval=True), cell("b", "en", 80)]
        original = deepcopy(rows)
        result = r.language_slice(rows)
        self.assertEqual(rows, original)
        self.assertEqual(result["complete_scores"], 2)
        self.assertEqual(result["interval_only_scores"], 1)
        self.assertEqual(result["usable_denominator"], 1)
        self.assertEqual(result["available_case_mean_display"], "80.00")

    def test_empty_and_all_missing_mean_unavailable(self):
        for rows in ([], [cell("a", "en", None)]):
            result = r.language_slice(rows)
            self.assertEqual(result["point_sum"], "0")
            self.assertIsNone(result["available_case_mean_display"])
            self.assertEqual(result["usable_denominator"], 0)

    def test_duplicate_family_rejected(self):
        with self.assertRaises(ValueError):
            r.language_slice([cell("a", "en", 100)]*2)

    def test_bilingual_no_single_language_substitution(self):
        rows = [cell("a", "en", 100), cell("a", "zh-Hans", 0),
                cell("b", "en", 100), cell("b", "zh-Hans", None)]
        result = r.bilingual_slice(rows, ["en", "zh-Hans"])
        self.assertEqual(result["planned_families"], 2)
        self.assertEqual(result["paired_usable_families"], 1)
        self.assertEqual(result["available_case_mean_display"], "50.00")
        self.assertEqual(result["omitted_families"][0]["usable_unpaired_languages"], ["en"])
        self.assertEqual(list(result["omitted_families"][0]["unavailable_languages"]), ["zh-Hans"])

    def test_bilingual_no_intermediate_rounding(self):
        result = r.bilingual_slice([cell("a", "en", 91.25), cell("a", "zh-Hans", 76.67)], ["en", "zh-Hans"])
        self.assertEqual(result["paired_families"][0]["exact_family_average"], "83.96")
        result = r.bilingual_slice([cell("a", "en", 100), cell("a", "zh-Hans", 76.67)], ["en", "zh-Hans"])
        self.assertEqual(result["paired_families"][0]["exact_family_average"], "88.335")
        self.assertEqual(result["available_case_mean_display"], "88.34")

    def test_bilingual_duplicate_and_absent_language_fail(self):
        with self.assertRaises(ValueError):
            r.bilingual_slice([cell("a", "en", 100)]*2, ["en", "zh-Hans"])
        with self.assertRaises(ValueError):
            r.bilingual_slice([cell("a", "en", 100)], ["en", "zh-Hans"])

    def test_nonfinite_invalid_and_bool_points_rejected(self):
        for value in (float("nan"), float("inf"), -1, 101, True, "80"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                r.availability({"score": {"point_score": value}})

    def test_original_flags_are_not_recalculated(self):
        row = cell("a", "en", 20, hard_fail=True)
        before = deepcopy(row)
        result = r.language_slice([row])
        self.assertEqual(row, before)
        self.assertEqual(result["stored_flag_counts"], {"provisional_pass_true": 0, "hard_fail_true": 1})

    def test_reporting_blocks_network_credentials_and_scorer(self):
        from scripts.broad_partial_s89 import run
        with r.reporting_only():
            for fn, args in ((socket.create_connection, (("example.invalid", 443),)),
                             (run.prior.read_setting, ("unused",)), (r.scoring_s36.combine, ()),
                             (r.scoring_s26.score, ())):
                with self.assertRaises(AssertionError):
                    fn(*args)


class SavedCategoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = r.read(ROOT/r.SOURCE)
        cls.report = r.read(ROOT/r.OUTPUT)
        cls.plan = r.read(ROOT/r.PLAN)
        cls.split = r.read(ROOT/cls.plan["split"])

    def test_canonical_identity_all_fields(self):
        self.assertEqual([x["canonical"] for x in self.report["cells"]], self.source["first_score_records"])
        self.assertTrue(self.report["canonical_output_identity_verified"])
        self.assertEqual(r.sha(self.source["first_score_records"]), self.report["canonical_first_records_sha256"])
        self.assertTrue(all(r.sha(x["canonical"]) == x["canonical_sha256"] for x in self.report["cells"]))

    def test_exact_categories_not_prefix_inferred(self):
        counts = Counter(x["category"] for x in self.report["family_catalog"].values())
        self.assertEqual(counts, {"triage": 5, "medication_safety": 5, "clinical_reasoning": 6})
        for fid, record in self.report["family_catalog"].items():
            data = r.read(ROOT/record["source_path"])
            index = int(record["source_pointer"].split("/")[-1])
            self.assertEqual(data["families"][index]["family_id"], fid)
            self.assertEqual(data["families"][index]["category"], record["category"])
            self.assertEqual(r.sha(data["families"][index]), record["family_sha256"])

    def test_conservation_and_each_denominator(self):
        v = self.report
        self.assertEqual(v["coverage_totals"], {"planned_score_cells": 320, "usable_point": 293, "missing": 27})
        self.assertEqual(len(v["language_slices"]), 60)
        self.assertEqual(len(v["paired_bilingual_slices"]), 30)
        self.assertEqual(sum(x["planned_families"] for x in v["language_slices"]), 320)
        self.assertEqual(sum(x["usable_denominator"] for x in v["language_slices"]), 293)
        for x in v["language_slices"]:
            self.assertEqual(x["planned_families"], x["usable_denominator"]+x["missing_scores"]+x["interval_only_scores"])
            self.assertEqual(x["planned_families"], len(x["planned_family_ids"]))
            self.assertEqual(len(x["unavailable"]), x["missing_scores"]+x["interval_only_scores"])
            self.assertEqual(sum(y["planned"] for y in x["split_coverage"].values()), x["planned_families"])
        for judge, expected in (("gemini-3.8-flash", 159), ("MiniMax-M3", 134)):
            self.assertEqual(sum(x["usable_denominator"] for x in v["language_slices"] if x["judge"] == judge), expected)

    def test_bilingual_conservation_omitted_families(self):
        rows = self.report["paired_bilingual_slices"]
        for judge, expected in (("gemini-3.8-flash", 79), ("MiniMax-M3", 55)):
            selected = [x for x in rows if x["judge"] == judge]
            self.assertEqual(sum(x["planned_families"] for x in selected), 80)
            self.assertEqual(sum(x["paired_usable_families"] for x in selected), expected)
            self.assertEqual(sum(x["omitted_families_count"] for x in selected), 80-expected)
        for x in rows:
            self.assertEqual(x["planned_families"], len(x["paired_families"])+len(x["omitted_families"]))
            self.assertEqual(x["usable_denominator"], x["paired_usable_families"])

    def test_explicit_missing_reasons_and_unknown470(self):
        missing = [x for x in self.report["cells"] if x["availability"] == "missing"]
        reasons = [reason for x in missing for reason in x["missing_reasons"]]
        self.assertEqual(Counter(x["status"] for x in reasons), {"rejected": 26, "excluded": 1})
        for reason in reasons:
            _, field, index = reason["source_pointer"].split("/")
            self.assertEqual(self.source[field][int(index)]["job_id"], reason["job_id"])
        self.assertEqual(next(x for x in reasons if x["status"] == "excluded")["job_id"], self.source["excluded_unknown"][0]["job_id"])

    def test_B_holds_controls_repeats_remain_separate(self):
        for key, binding in self.report["preserved"].items():
            self.assertEqual(binding["sha256"], r.sha(self.source[key]))
        self.assertEqual(self.report["holds"], self.source["holds"])
        self.assertEqual(self.report["confirmation_exposure"], self.source["confirmation_exposure"])
        for key in ("B_arm_included", "controls_or_repeats_included", "dimensions_added", "clinical_validation"):
            self.assertFalse(self.report[key])
        self.assertIsNone(self.report["model_overall_score"])
        self.assertIsNone(self.report["ranking"])
        self.assertEqual(self.report["new_paid_calls"], 0)
        self.assertEqual(self.report["regraded_answers"], 0)

    def test_rebuild_is_pure_and_semantically_identical(self):
        before = deepcopy(self.source)
        with r.reporting_only():
            rebuilt = r.build(self.source, self.report["family_catalog"], self.plan, self.split)
        self.assertEqual(self.source, before)
        for key, value in rebuilt.items():
            self.assertEqual(value, self.report[key])

    def test_grid_loss_duplicates_and_split_mutation_fail(self):
        for kind in ("missing", "duplicate", "split"):
            value = deepcopy(self.source)
            if kind == "missing": value["first_score_records"].pop()
            elif kind == "duplicate": value["first_score_records"].append(value["first_score_records"][0])
            else: value["first_score_records"][0]["split"] = "confirmation"
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                r.build(value, self.report["family_catalog"], self.plan, self.split)

    def test_score_stage_contradiction_fails(self):
        source = deepcopy(self.source)
        source["first_score_records"][0]["score"] = None
        with self.assertRaises(ValueError):
            r.build(source, self.report["family_catalog"], self.plan, self.split)

    def test_export_reproducibility_and_no_overwrite(self):
        for language, path in r.DOCS.items():
            self.assertEqual((ROOT/path).read_text(), r.render(self.report, language))
        with patch.object(sys, "argv", ["category", "--save"]), patch.object(r, "generate", side_effect=AssertionError("Must refuse first")):
            with self.assertRaisesRegex(ValueError, "Refusing to overwrite"):
                r.main()

    def test_unchanged_live_and_frozen_snapshot(self):
        check = self.report["verification"]
        self.assertEqual(check["snapshot_before"], check["snapshot_after"])
        self.assertEqual(check["snapshot_after"]["frozen_files"], 522)
        self.assertEqual(len(check["snapshot_after"]["journal_trees"]), 9)
        self.assertEqual(r.digest(ROOT/r.SOURCE), r.SOURCE_SHA256)


if __name__ == "__main__":
    unittest.main()
