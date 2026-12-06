"""Saved generalization results stay separate from canonical scores and fixtures."""
import json,unittest
from unittest.mock import patch
from benchmark.partner_beta import workflow_views as views,model_report,score_display

class GeneralizationReportingTests(unittest.TestCase):
    def test_latest_budget_and_preserved_parent_snapshot(self):
        value=views.build();run=value['generalization']
        self.assertEqual(run['planned'],36);self.assertTrue(run['final_verification'])
        self.assertEqual(sum(run['counts'].values()),36)
        self.assertEqual(value['previous_generalization_budget'],run['budget'])
        self.assertEqual(value['previous_balanced_budget'],value['balanced_controls']['budget'])
        self.assertEqual(value['previous_balanced_budget']['total_retained_usd'],'27.82')
        self.assertFalse(run['budget']['holds_released'] or run['budget']['old_unknown_resolved'])
        analysis=run['analysis']
        self.assertEqual((analysis['planned_ordering_contrasts'],analysis['planned_judge_pairs'],len(analysis['boundary_probes'])),(12,18,12))
        self.assertEqual(analysis['accepted_numeric_grades']+analysis['missing_or_unresolved_grades'],36)
        for row in run['results']:
            if row['state']!='accepted':self.assertIsNone(row['level'])

    def test_original_report_and_scores_do_not_inherit_new_ordinals(self):
        current=model_report.build()
        # Portable source: the original model/profile evidence remains unchanged.
        original=json.loads((model_report.ROOT/'reports/model_comparison_beta_v1/report.json').read_bytes())
        self.assertEqual(current['model_profiles'],original['model_profiles'])
        display=score_display.project(current)
        self.assertNotIn('generalization',display);self.assertNotIn('category_score_bridge',display)
        self.assertEqual((current['current_workflow']['previous_case_preparation']['collected_answers'],current['current_workflow']['previous_case_preparation']['collected_reviews']),(0,0))
        for language in ('en','zh-Hans'):
            rendered=views.render(current['current_workflow'],language)
            self.assertIn('REASON-029/update/3',rendered)
            self.assertIn('null',rendered)

    def test_saved_report_requires_no_network_credentials_or_authority(self):
        with patch('socket.socket',side_effect=AssertionError('No network')), \
             patch('sqlite3.connect',side_effect=AssertionError('No authority')), \
             patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No credentials')):
            value=model_report.build()
        self.assertEqual(value['new_paid_calls'],0)
        self.assertFalse(value['historical_scores_changed'] or value['missing_scores_filled'])

if __name__=='__main__':unittest.main()
