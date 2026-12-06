from copy import deepcopy
from functools import lru_cache
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts import broad_result_s83 as audit
from tests.test_broad_recovery_s82 import parent, recovery, deliver

ROOT = Path(__file__).resolve().parents[1]


@lru_cache(maxsize=1)
def fixture():
    core = recovery.adopt(parent())
    while not core.terminal: deliver(core)
    return {"protocol_sha256": "synthetic-unit-test-only", "events": 393,
        "report_verified": True, "incomplete_tail": None, "report": core.report()}


def review_fixture(report):
    slots = []
    cells = {c["cell_id"]: c for c in report["conversations"]}
    for q in report["evidence_review_queue"]:
        if not q["job_id"].startswith("judge_first__") or q["field"] != "criterion_assessments": continue
        cid, stage = q["job_id"][len("judge_first__"):].rsplit("__", 1)
        c = cells[cid]; i = q["index"]
        slots.append({"id": q["job_id"]+"/criterion:"+str(i+1), "cell_id": cid,
            "family_id": c["family_id"], "model": c["candidate"]["model"], "language": c["language"],
            "stage": stage, "requirement_index": i+1, "historical_status": c["first"]["stages"][stage]["criteria"][i]["status"],
            "packet_sha256": q["packet_sha256"], "judgment_row_sha256": q["entry_sha256"]})
        if len(slots) == 96: break
    return {"slots": slots, "selection_sha256": audit.run.old.inputs.sha(slots),
        "independent_clinical_review": False, "unresolved_rows": [], "follow_up_rows": [],
        "additional_claim_findings": []}


class BroadReadoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.source = fixture()

    def setUp(self): self.checked = deepcopy(self.source)

    def value(self): return audit.describe(self.checked)

    def complete_repeat(self):
        r = self.checked["report"]
        p = next(p for p in r["repeat_comparisons"] if p["complete_score_pair"])
        return next(c for c in r["conversations"] if c["cell_id"] == p["cell_id"]), p

    def test_sources_attempts_logical_missingness_and_cost_reconcile(self):
        v = self.value()
        self.assertEqual((v["source_attempts"], v["source_accepted_records"], v["new_attempts"]), (723, 715, 393))
        self.assertEqual(v["new_accepted_records"], 393)
        self.assertEqual(v["cumulative_attempts"], 1116)
        self.assertEqual(v["logical_outcomes"], {"accepted": 1108, "rejected": 5, "skipped": 2})
        self.assertEqual(v["unreached_jobs"], 1)
        self.assertEqual(v["remaining_physical_capacity_not_authority"], 0)
        self.assertEqual(v["unknown_cost_attempts"], 4)
        self.assertEqual(audit.Decimal(v["unknown_charge_reserve_usd"]), 4)
        self.assertEqual(v["unknown_cost_attempts_without_reserve"], 0)
        self.assertFalse(v["cost_is_complete"])

    def test_complete_and_matched_denominators_no_rankings(self):
        v = self.value()
        self.assertEqual(v["complete_first_conversations"], 211)
        self.assertEqual(len(v["missing_first_conversations"]), 5)
        self.assertEqual(sum(p["numeric"] for p in v["model_profiles"]), 211)
        self.assertEqual(sum(p["planned"] for p in v["model_profiles"]), 216)
        self.assertEqual(len(v["common_four_model_language_cells"]), 49)
        self.assertTrue(all(p["numeric"] == p["planned"] == 49 for p in v["matched_model_profiles"]))
        self.assertTrue(all(p["rank"] is None and p["headline_mean"] is None for p in v["model_profiles"]))

    def test_complete_controls_are_not_clinical_validation(self):
        d = self.value()["controls"]["diagnostics"]
        self.assertEqual(d["complete_repeat_pairs"], 36)
        self.assertEqual(d["exact_repeat_vectors"], 36)
        self.assertEqual(d["repeat_profiles"], {"shared": 18, "partial": 18})
        self.assertEqual(d["first_error_presence_mismatches"], 0)
        self.assertEqual(d["repeat_combined_mismatches"], 0)
        self.assertFalse(d["safe_and_unsafe_update_controls_repeated"])
        self.assertFalse(d["clinical_sensitivity_specificity_estimated"])

    def test_repeat_denominators_include_partial_stage_pairs(self):
        d = self.value()["repeats"]
        self.assertEqual(d["complete_score_pairs"], 69)
        self.assertEqual(len(d["missing_pairs"]), 3)
        self.assertEqual(d["available_stage_pairs"], 141)
        self.assertEqual(d["exact_point_pairs"], 69)
        self.assertEqual(d["pass_changes"], 0)
        self.assertFalse(d["stability_established"])
        self.assertFalse(d["new_acceptance_threshold_invented"])

    def test_point_change_and_exact_changed_criterion_are_reported(self):
        c, p = self.complete_repeat()
        c["repeat"]["stages"]["initial"]["criteria"][0]["status"] = "partial"
        c["repeat"]["score"]["point_score"] = 95
        c["repeat"]["score"]["criterion_score_interval"] = [95, 95]
        p["repeat_point"] = 95
        p["stages"]["initial"]["same_criterion_error_vector"] = False
        d = self.value()["repeats"]
        self.assertEqual(d["exact_point_pairs"], 68)
        self.assertEqual(d["maximum_absolute_point_change"], 5)
        self.assertEqual(d["changed_scores"][0]["repeat_minus_first"], -5)
        self.assertEqual(d["criterion_transitions"][0]["requirement_index"], 1)

    def test_unchanged_score_does_not_hide_vector_change(self):
        c, p = self.complete_repeat()
        c["repeat"]["stages"]["initial"]["criteria"][0]["status"] = "partial"
        p["stages"]["initial"]["same_criterion_error_vector"] = False
        d = self.value()["repeats"]
        self.assertEqual(d["exact_point_pairs"], 69)
        self.assertIn(c["cell_id"], d["same_points_different_vectors"])
        self.assertEqual(d["exact_vector_pairs"], 68)

    def test_interval_not_replaced_by_midpoint(self):
        c, p = self.complete_repeat()
        c["repeat"]["score"].update(point_score=None, criterion_score_interval=[80, 100], provisional_pass=None)
        p.update(repeat_point=None, pass_changed=None)
        d = self.value()["repeats"]
        self.assertEqual(d["numeric_point_pairs"], 68)
        self.assertEqual(d["interval_only_pairs"], 1)
        self.assertEqual(d["pass_comparable_pairs"], 68)
        self.assertIsNone(next(x for x in d["pairs"] if x["cell_id"] == c["cell_id"])["repeat_minus_first"])

    def test_missing_repeat_stage_not_zero_or_exact_match(self):
        c, p = self.complete_repeat()
        c["repeat"]["stages"]["update"] = None; c["repeat"]["score"] = None
        p.update(complete_score_pair=False, repeat_point=None, pass_changed=None); p["stages"]["update"] = None
        d = self.value()["repeats"]
        self.assertEqual(d["complete_score_pairs"], 68)
        self.assertEqual(len(d["missing_pairs"]), 4)
        self.assertEqual(d["available_stage_pairs"], 140)

    def test_inconsistent_repeat_summaries_fail(self):
        for edit in (lambda p: p.update(repeat_point=17), lambda p: p.update(pass_changed=True),
                     lambda p: p["stages"]["initial"].update(same_criterion_error_vector=False)):
            self.checked = deepcopy(self.source); _, p = self.complete_repeat(); edit(p)
            with self.assertRaises(ValueError): self.value()

    def test_closed_raw_verification_is_required(self):
        for key, val in (("report_verified", False), ("incomplete_tail", "partial")):
            self.checked = deepcopy(self.source); self.checked[key] = val
            with self.assertRaises(ValueError): self.value()
        for key, val in (("terminal", None), ("in_flight", True)):
            self.checked = deepcopy(self.source); self.checked["report"][key] = val
            with self.assertRaises(ValueError): self.value()

    def test_tampered_accounting_coverage_holds_or_means_fail(self):
        mutations = [lambda r: r.update(cumulative_attempts=1115), lambda r: r.update(source_attempts=722),
            lambda r: r.update(monitoring_usd="0"), lambda r: r.update(unknown_cost_attempts=0),
            lambda r: r["conversations"].pop(), lambda r: r["inherited_review_mask"].pop(),
            lambda r: r["conversations"][0].update(clinical_review_pending=False),
            lambda r: r["distributions"][0].update(mean=80)]
        for edit in mutations:
            self.checked = deepcopy(self.source); edit(self.checked["report"])
            with self.assertRaises(ValueError): self.value()

    def test_duplicate_repeat_or_control_ids_fail(self):
        for field in ("repeat_comparisons", "controls"):
            self.checked = deepcopy(self.source)
            rows = self.checked["report"][field]
            if field == "controls": rows = rows["records"]
            rows[1] = deepcopy(rows[0])
            with self.assertRaises(ValueError): self.value()

    def test_previous_reviews_join_exactly_without_new_review(self):
        saved = review_fixture(self.checked["report"])
        saved["unresolved_rows"] = [saved["slots"][0]["id"]]
        v = audit.describe(self.checked, saved)["previous_review"]
        self.assertEqual(v["selected_criterion_judgments"], 96)
        self.assertEqual(v["unresolved_support_rows"], 1)
        self.assertEqual(v["conversations_with_existing_concerns"], 1)
        self.assertEqual(v["new_semantic_reviews"], 0)
        self.assertEqual(v["clinical_holds_released"], 0)

    def test_stale_cross_cell_review_or_false_independence_fails(self):
        for key, val in (("packet_sha256", "stale"), ("judgment_row_sha256", "stale"),
                         ("language", "wrong"), ("historical_status", "wrong")):
            saved = review_fixture(self.checked["report"]); saved["slots"][0][key] = val
            saved["selection_sha256"] = audit.run.old.inputs.sha(saved["slots"])
            with self.assertRaises(ValueError): audit.describe(self.checked, saved)
        saved = review_fixture(self.checked["report"]); saved["independent_clinical_review"] = True
        with self.assertRaises(ValueError): audit.describe(self.checked, saved)

    def test_nonmutating_allowlist_and_network_independence(self):
        self.checked["report"]["raw_reply"] = "DO_NOT_EXPORT_SENTINEL"
        before = deepcopy(self.checked)
        with patch.object(audit.run.old.prior, "read_setting", side_effect=AssertionError("No keys")), \
             patch.object(audit.run.old.prior, "tls", side_effect=AssertionError("No transport")):
            v = self.value()
        self.assertEqual(self.checked, before)
        import json
        self.assertNotIn("DO_NOT_EXPORT_SENTINEL", json.dumps(v))
        self.assertEqual(v["live_calls_created_by_audit"], 0)
        self.assertEqual(v["historical_scores_changed"], 0)
        self.assertFalse(v["calibration_complete"])
        self.assertFalse(v["score_fitting"])
        self.assertFalse(v["s77_adopted"])

    def test_other_directory_cannot_trigger_replay(self):
        with patch.object(audit.run, "replay") as replay:
            with self.assertRaises(ValueError): audit.audit(ROOT, ROOT/"work/other")
            replay.assert_not_called()


if __name__ == "__main__": unittest.main()
