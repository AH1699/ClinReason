"""Closed measured coverage and prospective grades; no native writer imported."""
from copy import deepcopy
from decimal import Decimal
import json,unittest,tempfile,hashlib
from pathlib import Path
from unittest.mock import patch
from benchmark.partner_beta import workflow_views as v,model_report,score_display
from benchmark.partner_beta import measured_category_analysis_v2 as ca,finer_clarification_analysis_v3 as fa

class CategoryFinerReportingTests(unittest.TestCase):
    def test_current_budget_preserves_each_historical_hold(self):
        x=v.build();b=x['previous_finer_budget']
        self.assertEqual(x['finer_clarification']['unit'],'finer-clarification-v3')
        self.assertEqual(b['total_retained_usd'],'49.82');self.assertEqual(b['available_usd'],'0.18')
        self.assertEqual(Decimal(b['total_retained_usd'])+Decimal(b['available_usd']),50)
        self.assertFalse(b['holds_released'] or b['invoice_verified'] or b['old_unknown_resolved'])
        self.assertEqual(x['previous_generalization_budget']['total_retained_usd'],'35.82')
        self.assertEqual(x['previous_category_budget']['total_retained_usd'],'44.82')
        self.assertEqual(x['previous_case_preparation']['collected_reviews'],0)

    def test_observation_only_and_missing_keep_original_denominators(self):
        x=v.build();c=x['measured_category'];a=c['analysis'];case=x['cases']
        self.assertEqual((case['planned_answers'],case['planned_reviews']),(24,48))
        self.assertEqual(case['collected_answers']+case['missing_answers'],24)
        self.assertEqual(case['collected_reviews']+case['missing_reviews'],48)
        self.assertEqual(case['scored_numeric_answers']+case['missing_numeric_scores'],16)
        self.assertEqual(case['observation_only_variants'],4);self.assertTrue(case['observation_only_collection_deferred'])
        self.assertIsNone(case['overall_score']);self.assertEqual(sum(c['counts'].values()),72)
        obs=[r for r in a['cases'] if r['mode']=='observation_only'];self.assertEqual(len(obs),8)
        self.assertTrue(all(r['numeric_score'] is None and r['candidate_state']=='skipped' for r in obs))
        for r in a['cases']:
            self.assertEqual(len(r['judges']),2)
            self.assertEqual(sum(j['self_judge'] for j in r['judges']),1)
            if r['usable_numeric_reviews']<2:self.assertIsNone(r['numeric_score'])
        for r in a['categories']:
            if r['status']!='complete_provisional':self.assertIsNone(r['category_score'])
        self.assertEqual(ca.analyze(c),a)

    def test_new_finer_rules_remain_separate_from_historical_scores(self):
        x=model_report.build();f=x['current_workflow']['finer_clarification'];a=f['analysis']
        self.assertEqual(fa.analyze(f),a)
        self.assertTrue(a['grade_rule_changed_prospectively']);self.assertFalse(a['historical_regrading'])
        self.assertEqual(a['numeric_grades']+a['missing_or_unresolved_grades'],32)
        self.assertEqual(sum(r['planned'] for r in a['judge_language_slices']),32)
        self.assertEqual((a['planned_order_contrasts'],a['planned_judge_pairs']),(16,16))
        self.assertIsNone(a['category_score']);self.assertIsNone(a['overall_score'])
        old=json.loads((model_report.ROOT/'reports/model_comparison_beta_v1/report.json').read_text())
        self.assertEqual(x['model_profiles'],old['model_profiles'])
        self.assertNotIn('finer_clarification',score_display.project(x))
        self.assertFalse(x['historical_scores_changed'])

    def test_portable_readout_and_export_use_only_saved_files(self):
        with patch('socket.socket',side_effect=AssertionError('No network')),patch('sqlite3.connect',side_effect=AssertionError('No authority')),patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No keys')):
            x=model_report.build()
            with tempfile.TemporaryDirectory() as temp:
                dest=Path(temp)/'report';m=model_report.export(x,dest)
                for name in ('MEASURED_CATEGORY_CLOSEOUT.json','MEASURED_CATEGORY_ANALYSIS.json','MEASURED_CATEGORY_MATERIAL.json','FINER_CLARIFICATION_CLOSEOUT.json','FINER_CLARIFICATION_ANALYSIS.json','FINER_CLARIFICATION_MATERIAL.json','CATEGORY_FINER_READOUT.md'):
                    self.assertEqual(hashlib.sha256((dest/name).read_bytes()).hexdigest(),m['files'][name])
                self.assertTrue(all(r['answer'] is None for r in json.loads((dest/'answers.json').read_text())['answers']))
            for lang in ('en','zh-Hans'):
                text=v.render(x['current_workflow'],lang)
                self.assertIn('49.82',text);self.assertIn('0.18',text);self.assertIn('MiniMax-M3',text)
        self.assertEqual(x['new_paid_calls'],0)
