import unittest
from benchmark.partner_beta import five_level_boundary_native_v3 as n
from benchmark.partner_beta import five_level_boundary_bridge_v3 as b
from benchmark.partner_beta import five_level_boundary_analysis_v3 as a
from tests.test_five_level_boundary_v3 import alter_reply

class AnalysisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.bundle=n.read(n.WORK/'PREPARATION.json')['bundles'][0]
    def test_absent_null_zero_and_judge_gap_remain_distinct(self):
        captures=[]
        for r in self.bundle['requests'][1:]:
            d=b.software_envelope(r,0 if r['judge']=='google' else 4)
            d=alter_reply(r,d,lambda v:v['examples']['e0'].update(level=None,status='unresolved'))
            captures.append(b.capture(self.bundle,r['id'],200,b.encoded(d)))
        result=a.summarize(self.bundle,captures)
        self.assertEqual(result['observation_counts'],{'missing_review':10,'reviewed_null':7,'reviewed_numeric':63})
        self.assertTrue(any(p['gap_at_least_two'] for p in result['judge_pairs']))
        self.assertTrue(any(r['state']=='reviewed_numeric' and r['level']==0 for r in result['rows']))
        self.assertEqual(len(result['comparisons']),44)
        self.assertIsNone(result['category_score']);self.assertIsNone(result['overall_score'])
        self.assertFalse(result['rubric_activated']);self.assertFalse(result['candidate_model_performance'])
    def test_critical_wrong_reason_rationale_and_negative_verdict_survive(self):
        captures=[]
        for r in self.bundle['requests']:
            d=b.software_envelope(r,3)
            def critique(v):
                v['verdict']='needs_revision'
                v['critique']['3_4_boundary']={'status':'needs_revision','rationale':'Incorrect reason is not an omission; proposed equal credit remains disputed.'}
            captures.append(b.capture(self.bundle,r['id'],200,b.encoded(alter_reply(r,d,critique))))
        result=a.summarize(self.bundle,captures)
        self.assertTrue(all(s['verdict']=='needs_revision' for s in result['slices']))
        self.assertTrue(all('disputed' in s['critique']['3_4_boundary']['rationale'] for s in result['slices']))
        self.assertEqual(result['category_readiness']['unresolved_slots'],74)
        self.assertEqual(result['category_readiness']['operational_slots_promoted'],0)
        self.assertEqual(sum(sum(v.values()) for v in result['category_readiness']['by_group'].values()),84)
    def test_empty_reviews_preserve_all_planned_counts(self):
        result=a.summarize(self.bundle,[])
        self.assertEqual(result['observation_counts'],{'missing_review':80})
        self.assertEqual(result['judge_pair_counts'],{'missing_review':40})
        self.assertEqual(result['language_pair_counts'],{'missing_review':40})
