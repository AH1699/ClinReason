"""Pure mocked report contract checks; no transport or cost mutations."""
from copy import deepcopy
import unittest
from scripts import partner_beta_coverage_summary_v3 as s


class SummaryTests(unittest.TestCase):
    def setUp(self):
        agg=lambda n,k:{'point_display':None,'point_cells':k,'planned_cells':n}
        self.r={'fixture_only':False,'terminal_reason':'complete_bounded_coverage','new_dispatches':48,
            'new_outcomes':{'accepted':48},'never_dispatched_in_unit':0,'dispatched_without_validated_outcome':0,
            'reference_accepted_jobs':83,'reference_never_dispatched_jobs':324,'all_post_boundary_token_estimate_usd':'0.675830',
            'prior_rejected_preserved':1,'budget':{'old_retained_usd':'23.000000','prior_practical_exposure_usd':'0.691346',
                'base_exposure_usd':'23.691346','unit_exposure_usd':'0.870000','total_estimated_reserved_usd':'24.561346',
                'remaining_usd':'25.438654','unit_token_estimate_usd':'0.300000'},
            'measured_model_scores':[{'candidate':'MiniMax-M3.1-Flash','judge':j,'headline':agg(68,k),
                'categories':{c:{'bilingual':agg(n,2)} for c,n in [('triage',14),('medication_safety',26),('clinical_reasoning',28)]},
                'case_cells':[{'family_id':'HC-MT-MEDSAFE-014','language':'en','eligible':j.startswith('gemini'),
                    'score':{'point_score':85} if j.startswith('gemini') else None,'reasons':[] if j.startswith('gemini') else ['missing_accepted_prospective_stage']}]}
                for j,k in [('gemini-3.8-flash',18),('MiniMax-M3',5)]]}
        self.m={'original_manifest_sha256':'fixture'}

    def test_cumulative_exposure_includes_both_prior_ledgers(self):
        v=s.build(self.r,self.m);self.assertEqual(v['budget']['total_estimated_reserved_usd'],'24.561346')
        self.assertEqual(v['budget']['base_exposure_usd'],'23.691346')

    def test_deferred_minimax_not_dropped(self):
        v=s.build(self.r,self.m)
        self.assertEqual(v['minimax_selected_positions_still_planned'],24)
        self.assertEqual(v['coverage'][1]['overall']['planned_cells'],68)
        self.assertIsNone(v['coverage'][1]['overall']['point_display'])

    def test_null_not_clinical_zero(self):
        v=s.build(self.r,self.m)
        self.assertIsNone(v['selected_conversations'][1]['score'])
        self.assertEqual(v['prior_rejected_preserved'],1)

    def test_active_or_fixture_not_final_evidence(self):
        for key,value in [('fixture_only',True),('terminal_reason',None)]:
            r=deepcopy(self.r);r[key]=value
            with self.assertRaises(ValueError):s.build(r,self.m)

    def test_no_mutation_and_bilingual_render(self):
        original=deepcopy(self.r);v=s.build(self.r,self.m)
        self.assertIn('Unavailable (18/68)',s.render(v));self.assertIn('未齐备 (18/68)',s.render(v,True))
        self.assertEqual(original,self.r)

    def test_no_overclaim(self):
        v=s.build(self.r,self.m)
        self.assertFalse(v['calibration_complete']);self.assertFalse(v['clinical_validation']);self.assertFalse(v['automatic_successor'])

    def test_consumed_gemini_rejection_is_not_a_future_dispatch_gap(self):
        self.r['new_outcomes']={'accepted':47,'rejected':1}
        v=s.build(self.r,self.m)
        self.assertTrue(v['gemini_full_headline_blocked_by_consumed_rejection'])
        self.assertTrue(v['minimax_full_headline_blocked_by_consumed_rejection'])
        self.assertIn('alone can no longer',s.render(v))
        self.assertIn('已无法满足',s.render(v,True))

    def test_intact_gemini_mock_does_not_claim_a_new_rejection(self):
        v=s.build(self.r,self.m)
        self.assertFalse(v['gemini_full_headline_blocked_by_consumed_rejection'])
        self.assertNotIn('A new Gemini result was rejected',s.render(v))

if __name__=='__main__':unittest.main()
