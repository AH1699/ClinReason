from copy import deepcopy
from pathlib import Path
import unittest

from scripts import broad_result_s70 as audit
from tests.test_broad_run_s69 import deliver

ROOT = Path(__file__).resolve().parents[1]


class ReadoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        core = audit.run.engine.Engine(ROOT)
        while core.prepare() is not None:
            deliver(core)
        cls.replayed = {"protocol_sha256": "fixture", "report_verified": True, "incomplete_tail": None,
                        "events": 1116, "report": core.report()}

    def test_complete_fixture_remains_simulation(self):
        value = audit.describe(self.replayed)
        self.assertEqual(value["complete_first_conversations"], 216)
        self.assertEqual(value["repeats"]["exact_point_pairs"], 72)
        self.assertTrue(value["simulation_only"])
        self.assertEqual(value["live_calls_created_by_audit"], 0)
        self.assertEqual(sum(g["attempts"] for g in value["usage_by_provider_model_job_kind"]), 1116)

    def test_no_ranking_mean_or_clinical_clearance(self):
        value = audit.describe(self.replayed)
        self.assertFalse(value["clinical_validation"])
        self.assertFalse(value["rankings"])
        self.assertIsNone(value["headline_mean"])
        self.assertTrue(all(d["mean"] is None and d["rank"] is None for d in value["distributions"]))
        self.assertFalse(value["review"]["ai_content_review_completed_by_this_audit"])

    def test_missing_rows_refused(self):
        value = deepcopy(self.replayed)
        value["report"]["conversations"].pop()
        with self.assertRaises(ValueError): audit.describe(value)

    def test_removed_hold_refused(self):
        value = deepcopy(self.replayed)
        value["report"]["conversations"][0]["clinical_review_pending"] = False
        with self.assertRaises(ValueError): audit.describe(value)

    def test_missing_not_zero(self):
        core = audit.run.engine.Engine(ROOT)
        value = audit.describe({"protocol_sha256": "fixture", "report_verified": False,
            "incomplete_tail": None, "events": 0, "report": core.report()})
        self.assertEqual(value["numeric_first_conversations"], 0)
        self.assertEqual(len(value["missing_first_conversations"]), 216)
        self.assertEqual(value["repeats"]["numeric_point_pairs"], 0)

    def test_bad_denominator_refused(self):
        value = deepcopy(self.replayed)
        value["report"]["settled_attempts"] -= 1
        with self.assertRaises(ValueError): audit.describe(value)


if __name__ == "__main__":
    unittest.main()
