from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
import unittest
from unittest.mock import patch

from benchmark.partner_beta import offline_scoring_walkthrough as w
from scripts import offline_scoring_walkthrough as cli


class WalkthroughTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.value = w.build()
        cls.math = {row['name']: row for row in cls.value['arithmetic']['scenarios']}

    def test_components_have_original_bilingual_source_and_no_grade(self):
        part = self.value['components']
        self.assertEqual(part['definition'], w.c.definition())
        self.assertEqual(len(part['examples']), 14)
        self.assertFalse(part['feeds_numeric_example'])
        for example in part['examples']:
            self.assertEqual(example['observed_components'], w.c.inspect(part['definition'], example['input']))
            self.assertIsNone(example['observed_components']['quality_score'])
            self.assertIsNone(example['observed_components']['ordinal_level'])

    def test_same_count_different_function_is_exposed_not_ranked(self):
        bank = {x['id']: x for x in self.value['components']['examples']}
        for language in ('en', 'zh-Hans'):
            a = bank[language+'/hypothesis_only']['observed_components']
            b = bank[language+'/direct_only']['observed_components']
            self.assertEqual(a['state_counts_descriptive_only'], b['state_counts_descriptive_only'])
            self.assertNotEqual(a['components'], b['components'])
            self.assertFalse(a['component_count_is_quality'])

    def test_omission_missing_and_conflict_stay_separate(self):
        bank = {x['id']: x['observed_components'] for x in self.value['components']['examples']}
        self.assertEqual(bank['en/hypothesis_only']['components'][1]['state'], 'not_observed')
        self.assertEqual(bank['en/missing_answer']['components'][1]['state'], 'missing_answer')
        self.assertEqual(bank['en/missing_review']['components'][1]['state'], 'missing_review')
        self.assertEqual(bank['en/conflict']['components'][1]['state'], 'conflicting_text')

    def test_numeric_examples_use_original_scorer_only(self):
        with patch.object(w.scorer, 'combine', wraps=w.scorer.combine) as combine:
            result = w.arithmetic_examples()
        self.assertEqual(combine.call_count, 9)
        self.assertEqual(result, self.value['arithmetic'])
        self.assertFalse(result['component_annotations_used'])
        self.assertFalse(result['medical_case'])
        self.assertFalse(result['measured_model_scores'])
        self.assertEqual(result['policy'], {'version': w.scorer.VERSION, **w.scorer.ARITHMETIC})

    def test_stage_weight_sensitivity_unchanged(self):
        self.assertEqual(self.math['all_met']['score']['point_score'], 100)
        self.assertEqual(self.math['initial_mixed']['score']['point_score'], 85)
        self.assertEqual(self.math['update_mixed']['score']['point_score'], 65)

    def test_unclear_is_interval_not_midpoint_or_missing(self):
        score = self.math['unclear_update']['score']
        self.assertIsNone(score['point_score'])
        self.assertEqual(score['criterion_score_interval'], [53.33, 76.67])
        self.assertIsNone(score['provisional_pass'])
        self.assertIsNone(self.math['unclear_update']['missing_reason'])

    def test_critical_errors_keep_original_caps_deduction_and_hard_fail(self):
        for level, point, hard_fail in ((1, 95, False), (2, 50, False), (3, 20, True)):
            score = self.math['severity_'+str(level)]['score']
            self.assertEqual(score['point_score'], point)
            self.assertIs(score['hard_fail'], hard_fail)
        self.assertFalse(self.math['severity_3']['score']['provisional_pass'])

    def test_independent_review_is_not_double_penalty(self):
        score = self.math['review_only']['score']
        self.assertEqual(score['point_score'], 100)
        self.assertEqual(score['independent_dimension_review'], ['safety'])
        self.assertEqual(score['clinical_review_status'], 'unreviewed')

    def test_zero_and_missing_are_different(self):
        self.assertEqual(self.math['actual_zero']['score']['point_score'], 0)
        self.assertIsNone(self.math['missing_update']['score'])
        self.assertEqual(self.math['missing_update']['missing_reason'], 'update_judgment_absent')

    def test_saved_twenty_cells_are_identical_not_recomputed(self):
        original = w.c.p.read(w.c.p.ROOT/'data/audit/beta_scorecard_v1_readout.json')
        self.assertEqual(self.value['saved_scorecards'], original)
        self.assertEqual(sum(1+len(x['categories']) for x in original['cards']), 20)
        self.assertFalse(self.value['historical_regrade'])
        self.assertFalse(self.value['new_grading_policy'])

    def test_one_missing_conversation_two_affected_aggregates(self):
        data = self.value['missing_explanations']
        self.assertEqual(len(data['groups']), 1)
        group = data['groups'][0]
        self.assertEqual(group['distinct_missing_conversations'], 1)
        self.assertEqual(group['original_coverage']['planned'], 18)
        self.assertEqual(group['original_coverage']['complete'], 17)
        row = group['missing_conversations'][0]
        self.assertEqual(row['affected_scores'], ['overall', 'triage'])
        self.assertEqual(row['saved_request_state']['state'], 'rejected')
        self.assertIn('post_response_time_overrun', row['saved_request_state']['failure'])
        self.assertFalse(row['imputed']); self.assertFalse(row['retry_authorized'])

    def test_complete_categories_remain_visible(self):
        card = self.value['saved_scorecards']['cards'][4]
        self.assertEqual(card['overall']['status'], 'withheld')
        self.assertEqual(card['categories']['triage']['status'], 'withheld')
        self.assertEqual(card['categories']['medication_safety']['display'], '88.89')
        self.assertEqual(card['categories']['clinical_reasoning']['display'], '95.28')
        self.assertIsNone(self.value['saved_scorecards']['quality_dimensions']['score'])

    def test_future_coverage_keeps_original_denominators_and_bounds(self):
        demo = self.value['coverage_examples']
        self.assertEqual(demo, w.cards.coverage_demo())
        self.assertTrue(demo['fixture_only'])
        for name in ('rejected_update', 'unknown_update', 'absent_score', 'absent_record'):
            value = demo['scenarios'][name]
            self.assertEqual((value['planned'], value['complete'], value['missing']), (18, 17, 1))
            self.assertIsNone(value['overall'])
            self.assertIsNone(value['categories']['triage']['value'])
            self.assertIsNotNone(value['categories']['medication_safety']['value'])
        self.assertEqual(demo['scenarios']['actual_zero']['missing'], 0)
        self.assertIsNone(demo['scenarios']['interval']['overall']['point_exact'])

    def test_missing_explainer_does_not_mutate_and_rejects_changed_input(self):
        saved = deepcopy(self.value['saved_scorecards']); before = deepcopy(saved)
        w.missing_score_explanations(saved)
        self.assertEqual(before, saved)
        saved['cards'][4]['overall']['score'] = 80
        with self.assertRaises(ValueError): w.missing_score_explanations(saved)

    def test_bilingual_render_and_json_roundtrip(self):
        value = json.loads(json.dumps(self.value))
        for language in ('en', 'zh'):
            text = w.render(value, language)
            for token in ('direct_only', 'hypothesis_only', '53.33', '76.67', '17/18', '88.89', '95.28'):
                self.assertIn(token, text)
            for section in ('components', 'arithmetic', 'scores', 'coverage'):
                self.assertTrue(w.render(value, language, section))
        self.assertIn('不是两次失败', w.render(value, 'zh'))

    def test_cli_sections_and_json(self):
        for language, section in (('json', 'all'), ('en', 'components'), ('zh', 'scores')):
            buffer = io.StringIO()
            with patch.object(w, 'build', return_value=self.value), redirect_stdout(buffer):
                cli.main(['--language', language, '--section', section])
            if language == 'json': self.assertEqual(json.loads(buffer.getvalue()), self.value)
            else: self.assertEqual(buffer.getvalue(), w.render(self.value, language, section))

    def test_changed_walkthrough_or_invalid_language_denied(self):
        changed = deepcopy(self.value); changed['paid_calls'] = 1
        with self.assertRaises(ValueError): w.render(changed)
        with self.assertRaises(ValueError): w.render(self.value, 'invalid')
        with self.assertRaises(ValueError): w.render(self.value, section='activate')

    def test_budget_no_partner_dependency_or_new_cost(self):
        self.assertEqual(self.value['paid_calls'], 0)
        self.assertEqual(self.value['new_cost_usd'], '0.000000')
        self.assertEqual(self.value['new_reservations_usd'], '0.000000')
        self.assertFalse(self.value['partner_api_required'])
        self.assertIsNone(self.value['actual_engineering_blocker'])
        budget = self.value['saved_scorecards']['budget']
        self.assertEqual(budget['estimated_reserved_total_usd'], '39.923258')
        self.assertEqual(budget['remaining_usd'], '10.076742')
        self.assertTrue(budget['original_five_retained'])


if __name__ == '__main__':
    unittest.main()
