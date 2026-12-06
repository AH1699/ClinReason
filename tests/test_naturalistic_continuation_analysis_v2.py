import unittest
from benchmark.partner_beta import naturalistic_continuation_native_v2 as n
from benchmark.partner_beta import naturalistic_continuation_bridge_v2 as b
from benchmark.partner_beta import naturalistic_continuation_analysis_v2 as a

class AnalysisTests(unittest.TestCase):
    def test_recovery_keeps_original_denominator_and_excluded_first_missing(self):
        bundle=n.read(n.WORK/'PREPARATION.json')['bundles'][0]
        cs=[b.capture(bundle,r['id'],200,b.encoded(b.software_envelope(r))) for r in bundle['requests']]
        result=a.summarize(bundle,cs)
        self.assertEqual(result['observation_counts'],{'missing_review':10,'reviewed_numeric':70})
        excluded=[r for r in result['rows'] if r['judge']=='google' and r['language']=='en' and 'MEDSAFE' in r['criterion_id']]
        self.assertEqual(len(excluded),10);self.assertTrue(all(r['state']=='missing_review' for r in excluded))
        self.assertEqual(len(result['comparisons']),32);self.assertEqual(len(result['judge_pairs']),40)
        self.assertIsNone(result['category_score']);self.assertFalse(result['candidate_model_performance'])
    def test_absent_receipts_never_become_zero(self):
        bundle=n.read(n.WORK/'PREPARATION.json')['bundles'][0]
        self.assertEqual(a.summarize(bundle,[])['observation_counts'],{'missing_review':80})
