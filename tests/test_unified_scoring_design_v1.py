from copy import deepcopy
import unittest
from benchmark.partner_beta import unified_scoring_design_v1 as d
class UnifiedScoringDesignTests(unittest.TestCase):
    def test_same_records_keep_six_group_language_denominators_without_adopting_arithmetic(self):
        v=d.example();a=v['audit'];self.assertEqual(len(a['slices']),12);self.assertEqual(sum(x['planned_judgments'] for x in a['slices']),24)
        self.assertEqual(sum(x['numeric_judgments'] for x in a['slices']),22);self.assertEqual(sum(x['unscored_judgments'] for x in a['slices']),2)
        for field in ('overall_score','group_weights','ordinal_to_100','judge_aggregation','safety_numeric_gate'):self.assertIsNone(a[field])
    def test_duplicates_cross_group_double_count_wrong_answer_and_unknown_grades_rejected(self):
        v=d.example()
        for mutate in (lambda p,j:j.append(deepcopy(j[1])),lambda p,j:p['criteria'][1].update(group='triage'),lambda p,j:j[1].update(answer_sha256='c'*64),lambda p,j:j[0].update(level=0),lambda p,j:p.update(numerical_policy_adopted=True)):
            p,j=deepcopy(v['plan']),deepcopy(v['judgments']);mutate(p,j)
            with self.assertRaises(ValueError):d.audit_layout(p,j)
