from copy import deepcopy
import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from benchmark.partner_beta import symptom_semantic_review_v1 as audit

class SymptomSemanticReviewTests(unittest.TestCase):
    def test_complete_traceable_inventory_and_grounding_distinction(self):
        value=audit.build()
        self.assertEqual(value['counts'],{'answers':8,'domain_records':24,'saved_judge_reviews':16,'saved_judge_basis_observations':48,'ambiguous_pairs':2})
        for row in value['rows']:
            for domain in row['domains']:
                self.assertEqual(bool(domain['patient_premise_evidence']),row['condition']=='equivalent_assessment')
            self.assertIsNone(row['new_grade']);self.assertIsNone(row['adopted_pair_score'])
        ambiguous=[r for r in value['rows'] if r['condition']=='ambiguous']
        self.assertEqual([[o['saved_level'] for o in r['judge_observations']] for r in ambiguous],[[None,2],[None,4]])
        self.assertTrue(all(r['semantic_review_required'] for r in ambiguous))
    def test_wrong_citation_or_saved_grade_fails_instead_of_repairing(self):
        value=audit.build()
        for mutate in (lambda v:v['rows'][0]['domains'][0]['target_evidence'].update(quote='invented'),
                       lambda v:v['rows'][2]['domains'][0]['patient_premise_evidence'][0].update(turn_index=0),
                       lambda v:v['rows'][0]['judge_observations'][0].update(saved_level=0),
                       lambda v:v['rows'][-1].update(adopted_pair_score=4),
                       lambda v:v['rows'][-1]['domains'][0].update(context_review_scope=[])):
            bad=deepcopy(value);mutate(bad)
            with self.assertRaises(ValueError):audit.validate(bad)
    def test_dropped_missingness_spending_or_clinical_adoption_fails(self):
        value=audit.build()
        for mutate in (lambda v:v['category_preservation'].update(paired_numeric_answers=16),
                       lambda v:v['category_preservation'].update(observation_only_variants=0),
                       lambda v:v['budget_snapshot'].update(new_hold_usd='1.00'),
                       lambda v:v.update(new_paid_calls=1),lambda v:v.update(clinical_validation=True)):
            bad=deepcopy(value);mutate(bad)
            with self.assertRaises(ValueError):audit.validate(bad)
    def test_integrated_offline_report_never_invokes_scoring_or_authority(self):
        from benchmark.partner_beta import model_report,workflow_views
        with patch('socket.socket',side_effect=AssertionError('No network')),patch('sqlite3.connect',side_effect=AssertionError('No ledger')),patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No keys')),patch('benchmark.partner_beta.symptom_check_v4.evaluate',side_effect=AssertionError('No regrading')):
            value=model_report.build();current=value['current_workflow']
            self.assertEqual(current['symptom_check']['unit'],'symptom-check-v4')
            self.assertEqual(current['semantic_review']['counts']['saved_judge_reviews'],16)
            self.assertEqual(current['cases']['scored_numeric_answers'],5)
            self.assertEqual(current['symptom_check']['budget']['total_retained_usd'],'60.42')
            with tempfile.TemporaryDirectory() as d:
                path=Path(d)/'report';model_report.export(value,path)
                exported=json.loads((path/'SEMANTIC_REVIEW.json').read_text())
                self.assertEqual(exported,audit.build());self.assertTrue((path/'SEMANTIC_REVIEW_V1.md').exists())
                self.assertIn('Technical boundary',workflow_views.render(current))
                self.assertIn('技术界线',workflow_views.render(current,'zh-Hans'))
