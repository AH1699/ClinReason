from copy import deepcopy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts import score_review_report_s78 as report

ROOT = Path(__file__).resolve().parents[1]


def fixture():
    """Fabricated scores with real public ID/schema metadata, never measured results.

    Only pure join/render tests use this fixture. The raw verifier is mocked
    explicitly; the separate integration test uses the actual read-only replay.
    """
    saved = report.contract.read(ROOT, report.contract.READOUT)
    ledger = report.contract.read(ROOT, report.contract.LEDGER)
    ready = report.contract.read(ROOT, "data/audit/s77_review_contract_readiness.json")
    inputs = report.evidence.run.old.inputs
    spec, catalog, _, records, _ = inputs.load(ROOT)
    cells, _ = inputs.schedule(spec, catalog, records)
    slots = {s["id"]: s for s in saved["slots"]}
    rows, queue = [], []
    for cell in cells.values():
        row = deepcopy(cell)
        stages = {}
        for stage in report.STAGES:
            job = inputs.job_id("judge_first", row["cell_id"], stage)
            criteria = []
            for i in range(1, 4):
                slot = slots.get(job+"/criterion:"+str(i))
                criteria.append({"stage_id": stage, "requirement_index": i,
                                 "status": slot["historical_status"] if slot else "met"})
                queue.append({"job_id": job, "field": "criterion_assessments", "index": i-1,
                    "entry_sha256": slot["judgment_row_sha256"] if slot else "fixture-entry",
                    "packet_sha256": slot["packet_sha256"] if slot else "fixture-packet",
                    "local_review_required": slot["original_local_review_required"] if slot else False})
            stages[stage] = {"criteria": criteria}
        score = {"point_score": 100.0, "criterion_score_interval": [100.0, 100.0],
            "clinical_review_status": "unreviewed", "provisional_pass": True, "hard_fail": False,
            "score_version": "UNIT-TEST-ONLY", "unclear_criterion": False, "independent_dimension_review": []}
        row.update(first={"score": score, "stages": stages},
            repeat={"score": None, "planned": row["repeated"]},
            candidate_stages={s: {"status": "accepted", "category": "accepted"} for s in report.STAGES},
            control_review_hold=False, known_issue_ids=[], clinical_review_pending=True)
        rows.append(row)
    # These cells are outside the fixed S76 selection.
    rows[-1]["first"] = {"score": None, "stages": {s: None for s in report.STAGES}}
    rows[-2]["first"]["score"].update(point_score=None, criterion_score_interval=[65.0, 80.0])
    summary = {"mode": "live", "simulation_only": False, "planned_conversations": 216,
        "complete_first_conversations": 215, "numeric_first_conversations": 214,
        "interval_only_first_conversations": 1, "missing_first_conversations": [rows[-1]["cell_id"]],
        "accepted_record_kinds": {"fixture": 715}, "cumulative_attempts": 722,
        "controls": {"accepted": 48, "planned": 108},
        "repeats": {"complete_score_pairs": 0, "planned_conversations": 72},
        "review": {"evidence_entries": 1593, "criterion_language_positions": 348},
        "known_estimated_usd": "6.112859", "unknown_charge_reserve_usd": "2.00",
        "monitoring_usd": "8.112859", "unknown_cost_attempts": 3, "unknown_cost_attempts_without_reserve": 1,
        "cost_is_complete": False, "provider_invoice_verified": False,
        "reserve_is_not_a_charge_or_verified_bound": True, "stop_threshold_usd": "35.00", "hard_ceiling": False}
    checked = {"protocol_sha256": saved["protocol_sha256"],
               "report": {"conversations": rows, "evidence_review_queue": queue}}
    return checked, ledger, saved, deepcopy(saved["source_trees"]), ready, summary


class ScoreReviewReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = fixture()

    def setUp(self):
        self.checked, self.ledger, self.saved, self.trees, self.ready, self.summary = deepcopy(self.base)

    def compose(self):
        with patch.object(report.evidence.readout, "describe", return_value=self.summary):
            return report.compose(self.checked, self.ledger, self.saved, self.trees, self.ready)

    def test_all_original_scores_retained_without_mutation(self):
        before = deepcopy((self.checked, self.ledger, self.saved))
        value = self.compose()
        self.assertEqual(len(value["rows"]), 216)
        for old, new in zip(self.checked["report"]["conversations"], value["rows"]):
            self.assertEqual(old["first"]["score"], new["original_first_score"])
            self.assertEqual(old["repeat"]["score"], new["original_repeat_score"])
        value["rows"][0]["original_first_score"]["point_score"] = -1
        self.assertEqual((self.checked, self.ledger, self.saved), before)

    def test_missing_is_not_zero_interval_is_not_midpoint(self):
        value = self.compose()
        self.assertEqual(value["rows"][-1]["score_availability"], "missing")
        self.assertIsNone(value["rows"][-1]["original_first_score"])
        self.assertEqual(value["rows"][-1]["missing_first_judge_stages"], ["initial", "update"])
        self.assertEqual(value["rows"][-2]["score_availability"], "interval_only")
        self.assertIn("Missing (not zero)", report.markdown(value))
        self.assertIn("Interval only 65–80", report.markdown(value))
        self.assertIn("缺失（不计零分）", report.markdown(value, "zh-Hans"))

    def test_perfect_score_can_keep_source_checked_concern(self):
        value = self.compose()
        row = next(r for r in value["rows"] if r["cell_id"] == "HC-MT-REASON-024__zh-Hans__MiniMax-M3")
        self.assertEqual(row["original_first_score"]["point_score"], 100)
        self.assertEqual(row["review"]["state"], "preliminary_concerns")
        self.assertEqual(row["review"]["additional_claim_findings"][0]["id"], "S76-C01")
        self.assertIsNone(row["review"]["score_adjustment"])

    def test_review_counts_are_not_a_whole_answer_pass(self):
        value = self.compose()
        self.assertEqual(value["review_coverage"]["selected_criteria"], 96)
        self.assertEqual(value["review_coverage"]["unresolved_support_rows"], 26)
        self.assertEqual(value["review_coverage"]["follow_up_rows"], 29)
        self.assertEqual(value["review_coverage"]["additional_claim_findings"], 1)
        self.assertEqual(sum(r["review"]["selected_criteria"] for r in value["rows"]), 96)
        self.assertEqual(value["rows"][-1]["review"]["state"], "not_reviewed")
        self.assertEqual(value["rows"][-1]["review"]["available_first_criteria"], 0)
        self.assertTrue(all(r["review"]["clinical_review_pending"] for r in value["rows"]))
        self.assertTrue(any(r["review"]["state"] == "no_objection_in_selected_scope" for r in value["rows"]))

    def test_provenance_mismatch_rejected(self):
        self.trees["different"] = "changed"
        with self.assertRaises(ValueError): self.compose()

    def test_cross_language_stage_model_and_status_joins_rejected(self):
        for field, value in (("language", "wrong"), ("stage", "initial-wrong"), ("model", "other"),
                             ("historical_status", "wrong"), ("judgment_row_sha256", "stale")):
            self.saved = deepcopy(self.base[2])
            self.saved["slots"][0][field] = value
            with self.assertRaises(ValueError): self.compose()

    def test_duplicate_or_missing_selection_rejected(self):
        self.saved["slots"][1] = deepcopy(self.saved["slots"][0])
        with self.assertRaises(ValueError): self.compose()
        self.saved = deepcopy(self.base[2])
        self.saved["slots"].pop()
        with self.assertRaises(ValueError): self.compose()

    def test_packet_binding_or_duplicate_queue_rejected(self):
        queue = self.checked["report"]["evidence_review_queue"]
        queue.append(deepcopy(queue[0]))
        with self.assertRaises(ValueError): self.compose()
        queue.pop()
        target = next(q for q in queue if q["entry_sha256"] == self.saved["slots"][0]["judgment_row_sha256"])
        target["packet_sha256"] = "wrong-packet"
        with self.assertRaises(ValueError): self.compose()

    def test_ledger_edit_or_false_clinical_approval_rejected(self):
        self.ledger["rows"][0]["note"] = "altered"
        with self.assertRaises(ValueError): self.compose()
        self.ledger = deepcopy(self.base[1])
        self.ledger["independent_clinical_review"] = True
        with self.assertRaises(ValueError): self.compose()

    def test_s77_does_not_silently_become_reviewed_or_adopted(self):
        for key, value in (("completed_semantic_reviews", 48), ("pending_fixture_reviews", 0),
                           ("adopted_by_default", True)):
            self.ready = deepcopy(self.base[4])
            self.ready[key] = value
            with self.assertRaises(ValueError): self.compose()

    def test_filters_change_only_view_not_run_denominators(self):
        value = self.compose()
        before = deepcopy(value)
        text = report.markdown(value, family="HC-MT-REASON-024", model="MiniMax-M3", case_language="zh-Hans")
        self.assertIn("Showing 1/216", text)
        self.assertIn("215/216", text)
        self.assertIn("$8.112859", text)
        self.assertNotIn("### HC-MT-REASON-024&#95;&#95;en", text)
        self.assertEqual(value, before)
        self.assertIn("Showing 0/216", report.markdown(value, model="missing-model"))

    def test_report_strings_are_not_active_markup(self):
        value = self.compose()
        value["rows"][0]["candidate"]["model"] = '<script>bad()</script>|[link](https://x)\n# heading'
        text = report.markdown(value)
        self.assertNotIn("<script>", text)
        self.assertNotIn("[link]", text)
        self.assertIn("&#124;", text)
        self.assertNotIn("\n# heading", text)

    def test_no_raw_text_author_hypotheses_or_silent_rescoring_export(self):
        self.checked["report"]["private_raw"] = "RAW_SENTINEL"
        value = self.compose()
        text = json.dumps(value)
        self.assertNotIn("RAW_SENTINEL", text)
        self.assertNotIn("author_review_flags", text)
        self.assertNotIn('"note":', text)
        self.assertEqual(value["new_semantic_reviews"], 0)
        self.assertEqual(value["historical_scores_changed"], 0)
        self.assertFalse(value["rankings"])
        self.assertIsNone(value["headline_mean"])
        self.assertFalse(value["resume_authorized"])

    def test_unknown_costs_and_holds_preserved(self):
        value = self.compose()
        self.assertEqual(value["cost"]["unknown_cost_attempts"], 3)
        self.assertEqual(value["cost"]["unknown_cost_attempts_without_reserve"], 1)
        self.assertEqual(value["cost"]["unknown_charge_reserve_usd"], "2.00")
        self.assertFalse(value["cost"]["cost_is_complete"])
        self.assertEqual(value["review_coverage"]["inherited_clinical_language_holds"], 348)
        self.assertEqual(value["clinical_holds_released"], 0)

    def test_cannot_skip_failed_raw_verification(self):
        with patch.object(report.evidence.readout, "describe", side_effect=ValueError("Active or unverified")):
            with self.assertRaises(ValueError):
                report.compose(self.checked, self.ledger, self.saved, self.trees, self.ready)

    def test_only_exact_local_run_is_accepted(self):
        for folder in ("../outside", "work/unrelated-run"):
            with self.assertRaises(ValueError): report.audit(ROOT, folder)


class LocalReplayIntegrationTests(unittest.TestCase):
    @unittest.skipUnless((ROOT/report.DIRECTORY/"report.json").exists(), "Private local journal not distributed")
    def test_saved_run_with_network_credentials_and_writer_blocked(self):
        with patch.object(report.evidence.run.old.prior, "tls", side_effect=AssertionError("No network")), \
                patch.object(report.evidence.run.old.prior, "read_setting", side_effect=AssertionError("No credentials")), \
                patch.object(report.evidence.run, "Session", side_effect=AssertionError("No writer")), \
                patch("socket.socket", side_effect=AssertionError("No sockets")):
            value = report.audit(ROOT)
        self.assertEqual(value["coverage"]["complete_first_conversations"], 163)
        self.assertEqual(value["coverage"]["missing_first_conversations"], 53)
        self.assertEqual(value["coverage"]["accepted_records"], 715)
        self.assertEqual(value["frozen_files_verified"], 366)
        self.assertEqual(value["review_coverage"]["available_first_criteria"], 1039)
        self.assertEqual(len(value["rows"]), 216)
        self.assertEqual(value["new_model_calls"], 0)
        saved = report.contract.read(ROOT, "data/audit/s78_score_review_report_readiness.json")
        self.assertEqual(saved["full_report_sha256"], report.sha(value))
        self.assertEqual({k: v for k, v in saved.items() if k not in {"full_report_sha256", "local_view_sha256"}},
                         {k: v for k, v in value.items() if k != "rows"})
        for language, path in (("en", "work/s78-report/score_review_en.md"),
                               ("zh-Hans", "work/s78-report/score_review_zh.md")):
            rendered = report.markdown(value, language)
            self.assertEqual((ROOT/path).read_text(encoding="utf-8"), rendered)
            self.assertEqual(report.contract.file_digest(ROOT/path), saved["local_view_sha256"][path])


if __name__ == "__main__":
    unittest.main()
