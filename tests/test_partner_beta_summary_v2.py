"""Pure report tests: synthetic inputs, no network or production modifications."""
from copy import deepcopy
import unittest
from scripts import partner_beta_summary_v2 as s


class SummaryTests(unittest.TestCase):
    def setUp(self):
        def agg(n,k):return {'point_display':None,'point_cells':k,'planned_cells':n,'missing_cells':n-k}
        cards=[]
        for j in ('gemini-3.8-flash','MiniMax-M3'):
            cards.append({'candidate':'MiniMax-M3.1-Flash','judge':j,'headline':agg(68,2),
                'categories':{c:{'bilingual':agg(n,2 if c=='medication_safety' else 0)}
                              for c,n in [('triage',14),('medication_safety',26),('clinical_reasoning',28)]},
                'case_cells':[{'family_id':'fixture','language':l,'eligible':True,'category':'medication_safety',
                               'score':{'point_score':75,'hard_fail':False,'unclear_criterion':False}}
                              for l in ('en','zh-Hans')]})
        self.current={'fixture_only':False,'terminal_reason':'complete_bounded_traversal','measured_model_scores':cards,
            'new_dispatches':30,'recorded_new_jobs':30,'new_outcomes':{'accepted':30},
            'budget':{'old_retained_usd':'23.000000','new_estimated_reserved_usd':'0.500000',
                      'total_estimated_reserved_usd':'23.500000','remaining_usd':'26.500000','new_token_estimate_usd':'0.200000'}}
        self.old={'scorecards':[{'candidate_model':'historical-fixture','judge_model':'judge-fixture','headline':agg(68,12),'categories':{}}]}

    def test_no_imputation_or_shrunk_denominators(self):
        v=s.build(self.current,self.old);h=v['current_scorecards'][0]['overall']
        self.assertIsNone(h['point_display']);self.assertEqual(h['planned_cells'],68)
        self.assertFalse(v['missing_scores_are_zero'])

    def test_fixtures_cannot_be_claimed_as_measured(self):
        self.current['fixture_only']=True
        with self.assertRaises(ValueError):s.build(self.current,self.old)

    def test_active_run_not_final_report(self):
        self.current['terminal_reason']=None
        with self.assertRaises(ValueError):s.build(self.current,self.old)

    def test_old_estimate_is_not_added_to_reserved_exposure_twice(self):
        v=s.build(self.current,self.old)
        self.assertEqual(v['budget']['total_estimated_reserved_usd'],'23.500000')
        self.assertEqual(v['all_post_authorization_token_estimate_usd'],'0.274805')
        self.assertFalse(v['estimate_is_invoice'])

    def test_judges_remain_separate(self):
        v=s.build(self.current,self.old);self.assertEqual(len(v['current_scorecards']),2)
        self.assertEqual(v['diagnostics']['judge_matched_cells'],2)
        self.assertNotIn('pooled_score',v)

    def test_historical_reference_is_not_new_ranking(self):
        v=s.build(self.current,self.old)
        self.assertEqual(v['historical_reference']['scorecards'][0]['candidate'],'historical-fixture')
        self.assertIn('do not pool',v['historical_reference']['comparison'])

    def test_english_and_chinese_render(self):
        v=s.build(self.current,self.old)
        self.assertIn('Unavailable (2/68)',s.render(v))
        self.assertIn('未齐备 (2/68)',s.render(v,True))
        self.assertIn('26.500000',s.render(v,True))

    def test_no_input_mutation(self):
        before=deepcopy((self.current,self.old));v=s.build(self.current,self.old)
        v['current_scorecards'][0]['overall']['point_cells']=99
        self.assertEqual((self.current,self.old),before)

    def test_no_clinical_or_partner_claim(self):
        v=s.build(self.current,self.old)
        self.assertFalse(v['clinical_validation']);self.assertFalse(v['partner_compatibility']);self.assertFalse(v['scoring_changed'])

    def test_uncertain_attempt_is_not_called_unsent(self):
        self.current.update(new_dispatches=30,recorded_new_jobs=29,new_outcomes={'accepted':28,'rejected':1})
        v=s.build(self.current,self.old)
        self.assertEqual(v['never_dispatched_jobs'],0)
        self.assertEqual(v['dispatched_without_validated_outcome'],1)

if __name__=='__main__':unittest.main()
