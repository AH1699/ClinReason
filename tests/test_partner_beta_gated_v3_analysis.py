from copy import deepcopy
import unittest
from scripts import partner_beta_gated_v3_analysis as a


class AnalysisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result=a.u.report(a.u.p.ROOT/'work/partner-beta-gated-v3/rehearsal-002')

    def test_exact_saved_scorecards_no_new_scoring(self):
        r=a.build(self.result)
        self.assertEqual(r['scorecards'],self.result['scorecards'])
        self.assertFalse(r['model_performance_measured']);self.assertFalse(r['live_gate_enabled'])

    def test_overall_categories_and_languages_rendered(self):
        self.assertIn('Mechanical overall: 50.00',a.render(self.result))
        self.assertIn('用药安全 | 50.00 | 50.00 | 50.00',a.render(self.result,'zh'))

    def test_incomplete_or_real_report_cannot_be_relabelled(self):
        for key in ('fixture_only','final_closed_replay'):
            r=deepcopy(self.result);r[key]=False
            with self.assertRaises(ValueError):a.build(r)

    def test_interval_not_midpoint_and_missing_not_zero(self):
        r=deepcopy(self.result);h=r['scorecards'][0]['fixture_scorecard']['headline']
        h.update(point_display=None,status='complete_interval',scoring_interval={'lower_display':'45.00','upper_display':'55.00'})
        self.assertIn('Mechanical overall: 45.00–55.00',a.render(r))
        h.update(status='incomplete',scoring_interval=None)
        self.assertIn('Mechanical overall: Withheld',a.render(r))


if __name__=='__main__':unittest.main()
