import copy
import json
from pathlib import Path
import unittest

from scripts import broad_test_plan_s68 as plan

ROOT = Path(__file__).resolve().parents[1]


class BroadPlanTests(unittest.TestCase):
    def setUp(self):
        self.spec = json.loads((ROOT / plan.PLAN).read_text())

    def test_counts(self):
        report = plan.build(ROOT)
        self.assertEqual(report["counts"], {"families": 27, "language_variants": 54,
            "conversations": 216, "candidate_turns": 432, "first_candidate_judgments": 432,
            "repeated_candidate_judgments": 144, "first_controls": 72,
            "repeated_controls": 36, "all_judge_requests": 684, "maximum_requests": 1116})
        self.assertEqual(report["live_calls"], 0)

    def test_budget(self):
        b = plan.build(ROOT)["budget_scenarios"]
        self.assertEqual(b["central"]["total_usd"], "13.9833")
        self.assertEqual(b["high_usage"]["total_usd"], "29.1168")
        self.assertEqual(b["conditional_full_token_envelope"]["total_usd"], "123.3384192")
        self.assertEqual(b["high_usage"]["total_with_m3_priority_monitoring_usd"], "30.4776")

    def test_no_approval(self):
        for key, value in [("live_call_allowance", 1116), ("private_records", True),
                           ("grok_calls", 1), ("default_registry_changes", True)]:
            p = copy.deepcopy(self.spec); p[key] = value
            with self.assertRaises(ValueError):
                plan.build(ROOT, p)
        self.spec["budget"]["approved_stop_threshold_usd"] = "35"
        with self.assertRaises(ValueError):
            plan.build(ROOT, self.spec)

    def test_no_duplicate_family(self):
        self.spec["batches"].append(copy.deepcopy(self.spec["batches"][0]))
        with self.assertRaises(ValueError):
            plan.build(ROOT, self.spec)

    def test_no_duplicate_repeat(self):
        self.spec["repeat_and_control_families"][0] = self.spec["repeat_and_control_families"][1]
        with self.assertRaises(ValueError):
            plan.build(ROOT, self.spec)

    def test_no_silent_model_change(self):
        self.spec["candidates"][0]["model"] = "replacement"
        with self.assertRaises(ValueError):
            plan.build(ROOT, self.spec)

    def test_no_family_dropped(self):
        self.spec["batches"][0]["families"].pop()
        with self.assertRaises(ValueError):
            plan.build(ROOT, self.spec)

    def test_public_paths_only(self):
        for path in (".env.local", "/etc/passwd", "data/../work/private.json"):
            with self.assertRaises(ValueError):
                plan.public_file(ROOT, path)

    def test_missing_control_sources(self):
        self.spec["batches"][1]["controls"] = None
        with self.assertRaises(ValueError):
            plan.build(ROOT, self.spec)

    def test_existing_revision_and_hashes(self):
        result = plan.build(ROOT)
        self.assertEqual(result["families"]["HC-MT-REASON-024"]["revision"], "s52_materialized_0.2.0")
        self.assertEqual(len(result["families"]["HC-MT-REASON-027"]["case_hashes"]), 2)
        self.assertIn("config/multiturn_criterion_anchors_batch_g_s35_draft_v1.json", result["source_file_hashes"])


if __name__ == "__main__":
    unittest.main()
