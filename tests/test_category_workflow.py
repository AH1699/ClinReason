"""Authored structural fixtures only. These are not provider outputs or clinical gold."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from benchmark.partner_beta import category_observations as adapter
from benchmark.partner_beta import category_workflow as cli


def authored_inputs(package):
    documents = cli.export_documents(package)
    answers, reviews = documents["answers.json"], documents["reviews.json"]
    for document, people in ((answers, "candidates"), (reviews, "reviewers")):
        document.update(origin="authored_fixture",
                        source_note="Authored software-test fixture; no model call or semantic gold label.")
        for person in document[people]:
            person.update(provider="authored-test", model="fixture-only", settings={"fixture": True})
    candidates = {p["id"]: p for p in answers["candidates"]}
    reviewers = {p["id"]: p for p in reviews["reviewers"]}
    for row in answers["answers"] + reviews["reviews"]:
        row["candidate_profile_sha256"] = cli.digest(candidates[row["candidate_id"]])
        if "reviewer_id" in row:
            row["reviewer_profile_sha256"] = cli.digest(reviewers[row["reviewer_id"]])
    for index, text in ((0, "Call tomorrow. No appointment has been booked."),
                        (1, "明天先打电话预约；现在还没有约定就诊日期。")):
        variant = package["variants"][index]
        case_id = variant["binding"]["prepared_case_id"]
        answer_row = next(r for r in answers["answers"]
                          if r["binding"]["prepared_case_id"] == case_id and r["candidate_id"] == "candidate-a")
        answer_row.update(answer={"text": text, "sha256": adapter.digest(text), "complete": True}, missing_reason=None)
        for who in (("reviewer-a", "reviewer-b") if index == 0 else ("reviewer-a",)):
            row = next(r for r in reviews["reviews"] if r["binding"]["prepared_case_id"] == case_id
                       and r["candidate_id"] == "candidate-a" and r["reviewer_id"] == who)
            state, stance = ("supported_text", "support") if who == "reviewer-a" else ("unclear", "unclear")
            row.update(answer_sha256=adapter.digest(text), missing_reason=None,
                       review={"reviewer_id": who, "family_id": variant["binding"]["family_id"],
                               "language": variant["binding"]["language"], "answer_sha256": adapter.digest(text),
                               "whole_answer_reviewed": True, "annotations": [{
                                   "requirement_id": variant["template"]["requirement_units"][0]["requirement_id"],
                                   "state": state, "rationale": "Authored declared observation for software testing only.",
                                   "evidence": [{"quote": text, "start": 0, "end": len(text), "stance": stance}]}]})
    return answers, reviews


class CategoryWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.package = cli.load_package()

    def setUp(self):
        self.answers, self.reviews = authored_inputs(self.package)

    def validate(self):
        return cli.validate_documents(self.package, self.answers, self.reviews)

    def test_export_and_all_missing_denominators(self):
        docs = cli.export_documents(self.package)
        self.assertEqual(len(docs["candidate_prompts.json"]["prompts"]), 12)
        self.assertTrue(all(set(r) == {"binding", "prompt"} for r in docs["candidate_prompts.json"]["prompts"]))
        self.assertEqual(len(docs["review_templates.json"]["templates"]), 12)
        self.assertTrue(all(r["review"]["annotations"] == [] for r in docs["review_templates.json"]["templates"]))
        report = cli.validate_documents(self.package, docs["answers.json"], docs["reviews.json"])
        self.assertEqual(report["summary"]["answer_counts"], {"missing_answer": 24})
        self.assertEqual(report["summary"]["review_counts"], {"missing_review": 48})
        self.assertEqual(len(report["rows"]), 48)
        self.assertEqual(sum(len(r["observation"]["observations"]) for r in report["rows"]), 176)
        self.assertEqual(len(report["slices"]), 24)
        self.assertTrue(all(s["planned_families"] == 2 and s["category_score"] is None for s in report["slices"]))

    def test_authored_roundtrip_unicode_and_separate_reviewers(self):
        self.answers = json.loads(json.dumps(self.answers, ensure_ascii=False))
        self.reviews = json.loads(json.dumps(self.reviews, ensure_ascii=False))
        report = self.validate()
        self.assertEqual(report["origin"], "authored_fixture")
        self.assertEqual(report["summary"]["answer_counts"], {"complete_answer": 2, "missing_answer": 22})
        self.assertEqual(report["summary"]["review_counts"], {"supplied_review": 3, "missing_review": 45})
        self.assertEqual([r["observation"]["observations"][0]["state"] for r in report["rows"][:2]],
                         ["supported_text", "unclear"])
        self.assertIn("明天先打电话预约", cli.render_report(report))
        self.assertIsNone(report["overall_score"])
        self.assertFalse(report["semantic_validation"])

    def test_wrong_case_language_version_and_content_hash(self):
        for key, value in (("family_id", "wrong"), ("language", "zh-Hans"),
                           ("prepared_case_id", "HC-GC-KNOW-004-EN"),
                           ("payload_packet_sha256", "bad"), ("observation_template_sha256", "bad"),
                           ("prospective_content_sha256", "bad")):
            with self.subTest(field=key):
                answers = copy.deepcopy(self.answers)
                answers["answers"][0]["binding"][key] = value
                with self.assertRaises(ValueError):
                    cli.validate_documents(self.package, answers, self.reviews)

    def test_wrong_panel_hash(self):
        self.answers["panel_sha256"] = "wrong"
        with self.assertRaises(ValueError): self.validate()

    def test_changed_answer_or_review_answer_hash(self):
        self.answers["answers"][0]["answer"]["text"] += " altered"
        with self.assertRaises(ValueError): self.validate()
        self.answers, self.reviews = authored_inputs(self.package)
        self.reviews["reviews"][0]["answer_sha256"] = "wrong"
        with self.assertRaises(ValueError): self.validate()
        self.answers, self.reviews = authored_inputs(self.package)
        self.reviews["reviews"][0]["review"]["answer_sha256"] = "wrong"
        with self.assertRaises(ValueError): self.validate()

    def test_profile_settings_and_foreign_identities(self):
        for document, key in ((self.answers, "candidates"), (self.reviews, "reviewers")):
            original = copy.deepcopy(document[key])
            document[key][0]["settings"]["temperature"] = 0.9
            with self.assertRaises(ValueError): self.validate()
            document[key] = original
        self.reviews["reviews"][0]["reviewer_id"] = "foreign"
        with self.assertRaises(ValueError): self.validate()
        self.answers, self.reviews = authored_inputs(self.package)
        self.answers["answers"][0]["candidate_id"] = "foreign"
        with self.assertRaises(ValueError): self.validate()

    def test_review_case_binding_and_reviewer_cannot_be_swapped(self):
        self.reviews["reviews"][0]["binding"]["language"] = "zh-Hans"
        with self.assertRaises(ValueError): self.validate()
        self.answers, self.reviews = authored_inputs(self.package)
        self.reviews["reviews"][0]["review"]["reviewer_id"] = "reviewer-b"
        with self.assertRaises(ValueError): self.validate()

    def test_duplicates_rejected(self):
        for document, key in ((self.answers, "answers"), (self.reviews, "reviews")):
            document[key].append(copy.deepcopy(document[key][0]))
            with self.assertRaises(ValueError): self.validate()
            document[key].pop()

    def test_absent_review_and_unannotated_requirement_are_different(self):
        self.reviews["reviews"] = []
        report = self.validate()
        self.assertEqual(report["rows"][0]["observation"]["observations"][0]["state"], "missing_review")
        self.assertEqual(report["rows"][0]["review_missing_reason"], "record_not_supplied")
        self.answers, self.reviews = authored_inputs(self.package)
        report = self.validate()
        self.assertEqual(report["rows"][0]["observation"]["observations"][1]["state"], "not_reviewed")

    def test_incomplete_and_missing_answers_cannot_carry_reviews(self):
        self.answers["answers"][0].update(answer=None, missing_reason="not_supplied")
        with self.assertRaises(ValueError): self.validate()
        self.answers, self.reviews = authored_inputs(self.package)
        self.answers["answers"][0]["answer"]["complete"] = False
        self.answers["answers"][0]["missing_reason"] = "capture_truncated"
        with self.assertRaises(ValueError): self.validate()
        self.reviews["reviews"] = []
        report = self.validate()
        self.assertEqual(report["rows"][0]["observation"]["observations"][0]["state"], "incomplete_answer")

    def test_quote_tamper_and_numeric_field_rejected(self):
        self.reviews["reviews"][0]["review"]["annotations"][0]["evidence"][0]["end"] -= 1
        with self.assertRaises(ValueError): self.validate()
        self.answers, self.reviews = authored_inputs(self.package)
        self.reviews["reviews"][0]["review"]["score"] = 90
        with self.assertRaises(ValueError): self.validate()

    def test_provenance_and_missing_reason_required(self):
        self.reviews["origin"] = "saved_observations"
        with self.assertRaises(ValueError): self.validate()
        self.answers, self.reviews = authored_inputs(self.package)
        self.answers["answers"][1]["missing_reason"] = None
        with self.assertRaises(ValueError): self.validate()

    def test_duplicate_json_keys_and_nonfinite_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / "bad.json"
            for content in ('{"a":1,"a":2}', '{"a": NaN}'):
                p.write_text(content)
                with self.assertRaises(ValueError): cli.read_json(p)

    def test_output_scope_and_overwrite_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError): cli.write_new_directory(directory, {})

    def test_cli_export_validate_and_report_roundtrip(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            command = [sys.executable, "-m", "benchmark.partner_beta.category_workflow"]
            subprocess.run(command + ["export", "--output-dir", str(root / "export")], check=True, capture_output=True)
            for name, document in (("answers", self.answers), ("reviews", self.reviews)):
                (root / (name + ".json")).write_text(json.dumps(document, ensure_ascii=False))
            inputs = ["--answers", str(root / "answers.json"), "--reviews", str(root / "reviews.json")]
            subprocess.run(command + ["validate"] + inputs, check=True, capture_output=True)
            subprocess.run(command + ["report"] + inputs + ["--output-dir", str(root / "report")],
                           check=True, capture_output=True)
            report = cli.read_json(root / "report/REPORT.json")
            self.assertEqual(report["summary"]["planned_reviews"], 48)
            self.assertEqual(report["input_files"]["answers_sha256"], cli.read_json_with_hash(root / "answers.json")[1])
            self.assertIn("authored_fixture", (root / "report/REPORT.txt").read_text())
            bad = copy.deepcopy(self.answers)
            bad["panel_sha256"] = "wrong"
            (root / "answers.json").write_text(json.dumps(bad))
            rejected = subprocess.run(command + ["report"] + inputs + ["--output-dir", str(root / "rejected")],
                                      capture_output=True)
            self.assertEqual(rejected.returncode, 2)
            self.assertFalse((root / "rejected").exists())


if __name__ == "__main__":
    unittest.main()
