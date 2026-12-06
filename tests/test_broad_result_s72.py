from copy import deepcopy
from pathlib import Path
import unittest

from scripts import broad_result_s72 as audit
from tests.test_broad_recovery_s71 import synthetic_parent, deliver


class CombinedReadoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        core = synthetic_parent()
        while not core.terminal: deliver(core)
        cls.checked = {"protocol_sha256": "fixture", "events": 1061, "report_verified": True,
                       "incomplete_tail": None, "report": core.report()}

    def test_attempts_and_jobs_are_separate(self):
        value = audit.describe(self.checked)
        self.assertEqual(value["cumulative_attempts"], 1116)
        self.assertEqual(value["logical_outcomes"], {"accepted": 1115})
        self.assertEqual(value["unreached_jobs"], 1)
        self.assertEqual(value["source_accepted_records"], 54)
        self.assertEqual(value["new_accepted_records"], 1061)
        self.assertEqual(value["complete_first_conversations"], 216)
        self.assertEqual(value["repeats"]["complete_score_pairs"], 71)
        self.assertEqual(sum(g["attempts"] for g in value["usage_by_origin_provider_model_kind"]), 1116)

    def test_unknown_cost_stays_unknown_after_successful_retry(self):
        value = audit.describe(self.checked)
        self.assertEqual(value["unknown_cost_attempts"], 1)
        self.assertEqual(value["unknown_charge_reserve_usd"], "1.00")
        self.assertFalse(value["cost_is_complete"])
        self.assertEqual(list(value["retried_jobs"].values()), [2])

    def test_simulation_and_holds_not_promoted(self):
        value = audit.describe(self.checked)
        self.assertTrue(value["simulation_only"])
        self.assertFalse(value["clinical_validation"])
        self.assertFalse(value["rankings"])
        self.assertIsNone(value["headline_mean"])
        self.assertEqual(value["live_calls_created_by_audit"], 0)
        self.assertFalse(value["review"]["ai_content_review_completed_by_this_audit"])

    def test_partial_run_cannot_be_certified(self):
        for field, value in (("report_verified", False), ("incomplete_tail", "interrupted")):
            data = deepcopy(self.checked); data[field] = value
            with self.assertRaises(ValueError): audit.describe(data)

    def test_changed_cost_or_count_or_hold_refused(self):
        mutations = [lambda r: r.update(monitoring_usd="0"), lambda r: r.update(cumulative_attempts=1115),
            lambda r: r["conversations"].pop(), lambda r: r["conversations"][0].update(clinical_review_pending=False),
            lambda r: r["physical_attempt_accounting"][55].update(origin="source")]
        for mutate in mutations:
            data = deepcopy(self.checked); mutate(data["report"])
            with self.assertRaises(ValueError): audit.describe(data)

    def test_missing_scores_are_not_zero(self):
        core = synthetic_parent()
        deliver(core, status=403)
        value = audit.describe({"protocol_sha256": "fixture", "events": 1, "report_verified": True,
                               "incomplete_tail": None, "report": core.report()})
        self.assertEqual(value["complete_first_conversations"], 8)
        self.assertEqual(value["missing_first_conversations"], 208)
        self.assertEqual(value["repeats"]["numeric_point_pairs"], 0)


if __name__ == "__main__": unittest.main()
