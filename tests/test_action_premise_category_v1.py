from copy import deepcopy
from fractions import Fraction
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from benchmark.partner_beta import action_premise_contract_v1 as action
from benchmark.partner_beta import new_category_readiness_v1 as category

class ActionPremiseCategoryTests(unittest.TestCase):
    def setUp(self):
        self.action = action.build()
        self.category = category.build()

    def test_temporal_states_do_not_become_patient_facts_or_grades(self):
        for lang in ('en','zh-Hans'):
            rows={r['scenario']:r for r in self.action['observations'] if r['language']==lang}
            self.assertEqual(rows['missing']['premise_availability'],'missing')
            self.assertEqual(rows['older']['premise_availability'],'older_only')
            self.assertEqual(rows['conflict']['premise_availability'],'contradictory_current')
            self.assertEqual(rows['explicit_change']['premise_availability'],'explicit_current_report')
            self.assertEqual(rows['clarify_conflict']['premise_availability'],'contradictory_current')
            self.assertEqual(rows['clarify_conflict']['review_route'],'review_question_action_separately_from_patient_state')
            self.assertEqual(rows['warning']['review_route'],'warning_alone_is_not_a_symptom_check')
        self.assertTrue(all(r['grade'] is None and r['credit_awarded'] is None and not r['semantic_truth_verified'] for r in self.action['observations']))

    def test_bad_citations_missing_context_and_unsupported_current_upgrade_refuse(self):
        r=deepcopy(next(x for x in self.action['fixtures'] if x['id']=='older-en'))
        for mutate in (lambda x:x['annotation']['action_span'].update(quote='invented'),
                       lambda x:x['annotation'].update(context_reviewed=[]),
                       lambda x:x['annotation'].update(entailment='supported'),
                       lambda x:x['annotation']['premises'][0].update(context_id='absent')):
            bad=deepcopy(r);mutate(bad)
            with self.assertRaises(ValueError):action.inspect(bad)
        r=deepcopy(next(x for x in self.action['fixtures'] if x['id']=='conflict-en'))
        r['annotation']['entailment']='supported'
        with self.assertRaises(ValueError):action.inspect(r)

    def test_no_latest_wins_and_unspecified_time_stays_unclear(self):
        r=deepcopy(next(x for x in self.action['fixtures'] if x['id']=='conflict-en'))
        r['context'].reverse();r['annotation']['context_reviewed']=[x['id'] for x in r['context']]
        self.assertEqual(action.inspect(r)['premise_availability'],'contradictory_current')
        r['annotation']['premises'][0]['time_scope']='unspecified'
        self.assertEqual(action.inspect(r)['premise_availability'],'temporal_or_polarity_unclear')

    def test_new_case_templates_keep_reference_out_of_candidate_input(self):
        self.assertEqual(len(self.category['prepared_rows']),4)
        for row,variant in zip(self.category['prepared_rows'],self.category['variants']):
            self.assertEqual(set(row['candidate_template']),{'prompt','instruction'})
            self.assertEqual(row['candidate_template']['prompt'],variant['case']['prompt'])
            self.assertNotIn(variant['case']['reference_answer'],json.dumps(row['candidate_template'],ensure_ascii=False))
            self.assertIsNone(row['judge_template']['candidate_answer'])
            self.assertIsNone(row['judge_template']['provider_payload'])
            self.assertFalse(row['judge_template']['applicability']['triage_escalation'])
            self.assertFalse(row['numeric_ready']);self.assertFalse(row['execution_ready'])
        # Independent arithmetic check of authored reference, not an LLM grade.
        pop=10000;affected=pop*Fraction(2,100)
        tp=affected*Fraction(90,100);fp=(pop-affected)*Fraction(5,100)
        self.assertEqual((tp,fp,tp+fp),(180,490,670))
        self.assertAlmostEqual(float(tp/(tp+fp))*100,26.86567164,places=6)

    def test_planning_cost_and_denominators_never_count_as_observations(self):
        c=self.category
        self.assertEqual(c['computed_cost_scenario']['buffered_scenario_usd'],'2.33')
        self.assertEqual((c['missing_planned_answers'],c['missing_planned_judgments']),(8,16))
        self.assertEqual(c['plan']['collected_judgments'],0)
        self.assertEqual(c['preservation']['historical_category_accepted_reviews'],15)
        self.assertEqual(c['preservation']['historical_category_attempted_reviews'],32)
        for mutate in (lambda x:x['plan'].update(admission=True),lambda x:x['plan'].update(collected_judgments=16),
                       lambda x:x['plan']['cost_scenario'].update(actual_reservation_usd='3.00'),
                       lambda x:x['plan']['cost_scenario'].update(buffered_scenario_usd='0.01'),
                       lambda x:x['preservation'].update(holds_released=True),
                       lambda x:x['preservation'].update(historical_category_accepted_reviews=32),
                       lambda x:x['rubric'].update(version='changed')):
            bad=deepcopy(c);mutate(bad)
            with self.assertRaises(ValueError):category.validate(bad)

    def test_integrated_report_is_offline_and_preserves_ambiguous_results(self):
        from benchmark.partner_beta import model_report,workflow_views
        with patch('socket.socket',side_effect=AssertionError('No network')),patch('sqlite3.connect',side_effect=AssertionError('No ledger')),patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No credentials')),patch('benchmark.partner_beta.symptom_check_v4.evaluate',side_effect=AssertionError('No regrade')):
            value=model_report.build();current=value['current_workflow']
            self.assertEqual(current['symptom_check']['unit'],'symptom-check-v4')
            self.assertEqual(current['latest_offline_milestone'],'action-premise-category-v1')
            self.assertEqual(current['symptom_check']['budget']['total_retained_usd'],'60.42')
            self.assertEqual(current['cases']['scored_numeric_answers'],5)
            ambiguous=[r for r in current['semantic_review']['rows'] if r['condition']=='ambiguous']
            self.assertEqual([[o['saved_level'] for o in r['judge_observations']] for r in ambiguous],[[None,2],[None,4]])
            self.assertTrue(all(r['adopted_pair_score'] is None for r in ambiguous))
            with tempfile.TemporaryDirectory() as d:
                p=Path(d)/'report';model_report.export(value,p)
                self.assertEqual(json.loads((p/'NEW_CATEGORY_READINESS.json').read_text()),self.category)
                self.assertEqual(json.loads((p/'ACTION_PREMISE_CONTRACT.json').read_text()),self.action)
                self.assertTrue((p/'ACTION_PREMISE_CATEGORY_V1.md').is_file())
                self.assertIn('Execution is not ready',workflow_views.render(current))
                self.assertIn('执行仍未就绪',workflow_views.render(current,'zh-Hans'))
