from copy import deepcopy
import unittest
from scripts import gemini_primary_v2_summary as s

class SummaryTests(unittest.TestCase):
    def setUp(self):
        a={'point_display':None,'point_cells':0,'planned_cells':68,'missing_cells':68,'interval_only_cells':0}
        self.r={'version':'gemini-primary-v2','fixture_only':False,'terminal_reason':'provider_failure_no_retry','pilot_passed':False,
            'physical_calls':1,'primary_calls':1,'recoveries':0,'new_valid_candidate_answers':0,'valid_new_judgments':0,
            'never_dispatched_primary_slots':235,'dispatched_without_validated_outcome':0,'counts':{'rejected':1},
            'budget':{'meta':{'closed':'true'},'base_exposure_usd':'24.571483','version_token_estimate_usd':'0.01',
                      'version_exposure_usd':'0.44','pilot_exposure_usd':'0.44','total_estimated_reserved_usd':'25.011483','remaining_usd':'24.988517'},
            'gemini_primary_scorecard':{'candidate':'MiniMax-M3.1-Flash','judge':'gemini-3.8-flash','headline':deepcopy(a),
                'categories':{cat:{lang:deepcopy(a) for lang in ('bilingual','en','zh-Hans')} for cat in s.u.runner.reporting.CATEGORIES}}}
    def test_closed_only(self):
        self.r['terminal_reason']=None
        with self.assertRaises(ValueError):s.build(self.r)
    def test_no_fixture_claim(self):
        self.r['fixture_only']=True
        with self.assertRaises(ValueError):s.build(self.r)
    def test_missing_is_not_zero(self):
        self.assertIn('**Unavailable**',s.render(s.build(self.r)))
        self.assertIn('**未齐备**',s.render(s.build(self.r),True))
    def test_full_score_not_withheld(self):
        self.r['gemini_primary_scorecard']['headline'].update(point_display=85.2,point_cells=68,missing_cells=0)
        self.assertIn('**85.2**',s.render(s.build(self.r)))
    def test_carry_current_base_and_remaining(self):
        text=s.render(s.build(self.r));self.assertIn('24.571483',text);self.assertIn('24.988517',text)
    def test_no_mutation_or_mixed_ranking(self):
        before=deepcopy(self.r);text=s.render(s.build(self.r));self.assertEqual(self.r,before)
        self.assertIn('not a basis for a pooled model ranking',text)
    def test_original_interval_is_not_a_missing_or_midpoint_score(self):
        self.r['gemini_primary_scorecard']['headline'].update(status='complete_interval',
            scoring_interval={'lower_display':'81.20','upper_display':'83.70'},missing_cells=0,
            point_cells=67,interval_only_cells=1)
        self.assertIn('**81.20–83.70**',s.render(s.build(self.r)))
        self.assertIn('**81.20–83.70**',s.render(s.build(self.r),True))
        self.assertNotIn('82.45',s.render(s.build(self.r)))
    def test_partial_does_not_display_an_interval(self):
        self.r['gemini_primary_scorecard']['headline'].update(status='partial',
            scoring_interval={'lower_display':'0.00','upper_display':'100.00'})
        self.assertIn('**Unavailable**',s.render(s.build(self.r)))
    def test_language_difference_requires_both_complete_points(self):
        cat=self.r['gemini_primary_scorecard']['categories'][s.u.runner.reporting.CATEGORIES[0]]
        cat['en']['point_display']='85.25'
        self.assertIn('Not calculated',s.render(s.build(self.r)))
        cat['zh-Hans']['point_display']='82.00'
        self.assertIn('+3.25',s.render(s.build(self.r)))
        self.assertIn('+3.25',s.render(s.build(self.r),True))
    def test_zero_is_a_valid_score_not_missing(self):
        cat=self.r['gemini_primary_scorecard']['categories'][s.u.runner.reporting.CATEGORIES[0]]
        cat['en']['point_display']='0.00';cat['zh-Hans']['point_display']='10.00'
        self.assertIn('-10.00',s.render(s.build(self.r)))
    def test_language_comparison_is_descriptive_only(self):
        self.assertIn('not statistical significance',s.render(s.build(self.r)))
        self.assertIn('不代表差异显著',s.render(s.build(self.r),True))
    def test_unsent_recovery_reservation_is_not_reported_as_a_call(self):
        self.r['recoveries']=1
        self.assertIn('including 0 linked validation recoveries',s.render(s.build(self.r)))

if __name__=='__main__':unittest.main()
