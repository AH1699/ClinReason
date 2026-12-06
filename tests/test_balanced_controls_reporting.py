"""Current closed controls remain separate from historical score displays."""
import json,unittest
from benchmark.partner_beta import workflow_views as views, model_report, score_display

class BalancedReportingTests(unittest.TestCase):
    def test_closed_snapshot_budget_and_fixed_coverage(self):
        view=views.build();run=view['balanced_controls']
        self.assertTrue(run['final_verification']);self.assertEqual(run['counts']['accepted'],24)
        self.assertEqual(run['analysis']['grade_histogram'],{'0':8,'2':8,'4':8})
        self.assertEqual(run['analysis']['ordering_counts'],{'ordered':24})
        self.assertEqual(run['analysis']['judge_pair_counts'],{'matching':12})
        self.assertEqual((view['previous_balanced_budget']['total_retained_usd'],view['previous_balanced_budget']['available_usd']),('27.82','22.18'))
        self.assertFalse(view['previous_balanced_budget']['old_unknown_resolved']);self.assertFalse(view['previous_balanced_budget']['holds_released'])
        self.assertEqual((view['previous_case_preparation']['collected_answers'],view['previous_case_preparation']['collected_reviews']),(0,0))

    def test_old_numeric_scores_unchanged_and_bilingual_findings_present(self):
        value=model_report.build();prior=json.loads((model_report.ROOT/'reports/model_comparison_beta_v1/report.json').read_text())
        # Existing model/category values come from the same historical report.
        self.assertEqual(value['model_profiles'],prior['model_profiles'])
        display=score_display.project(value)
        self.assertNotIn('balanced_controls',display)
        for lang in ('en','zh-Hans'):
            text=views.render(value['current_workflow'],lang)
            self.assertIn('27.82',text);self.assertIn('22.18',text)
            self.assertIn('TRIAGE-019/initial/1',text);self.assertIn('MEDSAFE-019/initial/1',text)
