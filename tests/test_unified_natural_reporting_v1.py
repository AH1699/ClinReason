from copy import deepcopy
import unittest
from benchmark.partner_beta import unified_natural_reporting_v1 as r


class UnifiedNaturalReportingTests(unittest.TestCase):
    def test_original_targets_remain_excluded_in_both_languages(self):
        v=r.build(); a=v['analysis']
        self.assertEqual(a['saved_candidates'],104)
        self.assertEqual(a['eligible_saved_candidates'],0)
        self.assertEqual(set(a['candidate_counts_by_language']),{'en','zh-Hans'})
        self.assertIn('zero eligible',r.render(v))
        self.assertIn('可复用数量为0',r.render(v,'zh-Hans'))
    def test_unresolved_material_is_not_zero_or_dropped(self):
        v=r.build();a=v['analysis']
        self.assertEqual(a['planned_judge_observations'],168)
        self.assertEqual(a['unreviewable_observations'],148)
        self.assertEqual(len(a['groups']),6)
        self.assertTrue(all(g['category_score'] is None for g in a['groups'].values()))
    def test_duplicate_or_wrong_judge_identity_fails(self):
        original=r.build()
        for kind in ('duplicate','wrong_model','eligible'):
            v=deepcopy(original)
            if kind=='duplicate': v['saved_answer_rows'][1]=deepcopy(v['saved_answer_rows'][0])
            if kind=='wrong_model':v['saved_answer_rows'][0]['model']='different-model'
            if kind=='eligible':v['saved_answer_rows'][0]['dispatch_authorized']=True
            with self.assertRaises(ValueError):r.analyze(v)
    def test_missing_denominator_and_invented_score_fail(self):
        for kind in ('removed','zero','aggregate','mixed'):
            v=r.build();m=v['material']
            if kind=='removed':m['rows'][0]['requirements'].pop()
            if kind=='zero':m['rows'][0]['requirements'][0]['unified_score']=0
            if kind=='aggregate':m['overall_score']=90
            if kind=='mixed':m['mixed_level_adopted']=True
            with self.assertRaises(ValueError):r.analyze(v)
