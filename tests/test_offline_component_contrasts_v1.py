from copy import deepcopy
import unittest
from unittest.mock import patch

from benchmark.partner_beta import offline_component_contrasts_v1 as r


class ComponentContrastTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.value = r.build()
        cls.examples = {x['id']: x for x in cls.value['contrasts']['examples']}
        cls.pairs = {x['id']: x for x in cls.value['contrasts']['pairs']}
        cls.demo = cls.value['synthetic_availability']

    def test_exact_small_bilingual_scope(self):
        self.assertEqual(len(self.examples), 24)
        self.assertEqual(len(self.pairs), 14)
        self.assertEqual(self.value['contrasts']['definition'], r.c.definition())
        self.assertEqual({x['language'] for x in self.pairs.values()}, {'en', 'zh-Hans'})

    def test_each_supplied_annotation_passes_original_binding_checks(self):
        for example in self.examples.values():
            self.assertEqual(example['observed_components'], r.c.inspect(
                self.value['contrasts']['definition'], example['input']))
            self.assertTrue(example['synthetic'] and example['self_authored'])
            self.assertFalse(example['clinical_gold'])

    def test_two_supports_do_not_imply_equal_function_or_quality(self):
        for language in ('en', 'zh-Hans'):
            a, b = [self.examples[language+'/'+name]['observed_components']
                    for name in ('hypothesis_and_direct', 'direct_and_limit')]
            self.assertEqual(a['state_counts_descriptive_only'], b['state_counts_descriptive_only'])
            self.assertEqual(a['state_counts_descriptive_only']['supported_text'], 2)
            self.assertNotEqual(a['components'], b['components'])
            self.assertIsNone(a['quality_score'])
            self.assertIsNone(self.pairs[language+'/same_count_different_function']['score_difference'])

    def test_omission_opposition_and_conflict_differ(self):
        states = [self.examples['en/'+name]['observed_components']['components'][1]['state']
                  for name in ('hypothesis_only', 'opposing_text', 'conflict')]
        self.assertEqual(states, ['not_observed', 'opposing_text', 'conflicting_text'])

    def test_same_text_partial_review_is_not_omission(self):
        for language in ('en', 'zh-Hans'):
            pair = self.pairs[language+'/omission_vs_unreviewed']
            self.assertTrue(pair['same_answer_bytes'])
            self.assertEqual([x['right'] for x in pair['changed_observations']], ['not_reviewed', 'not_reviewed'])

    def test_same_text_uncertain_review_stays_uncertain(self):
        pair = self.pairs['en/omission_vs_unclear']
        self.assertTrue(pair['same_answer_bytes'])
        self.assertEqual(pair['changed_observations'], [
            {'component_id': 'direct_measurement', 'left': 'not_observed', 'right': 'unclear'}])

    def test_incomplete_capture_does_not_establish_whole_answer_review(self):
        for language in ('en', 'zh-Hans'):
            self.assertTrue(self.pairs[language+'/complete_vs_incomplete_capture']['same_answer_bytes'])
            row = self.examples[language+'/incomplete_capture']['observed_components']
            self.assertFalse(row['whole_answer_reviewed'])
            self.assertEqual({x['state'] for x in row['components']}, {'incomplete_answer'})

    def test_missing_review_not_missing_behavior(self):
        pair = self.pairs['en/reviewed_vs_missing_review']
        self.assertTrue(pair['same_answer_bytes'])
        self.assertEqual({x['right'] for x in pair['changed_observations']}, {'missing_review'})

    def test_no_severity_or_confirmation_claim(self):
        for pair in self.pairs.values():
            self.assertIsNone(pair['severity_order'])
            self.assertIsNone(pair['score_difference'])
            self.assertFalse(pair['resolved'])
            self.assertTrue(pair['development_only'])
        for key in ('feeds_scorer', 'confirmation_evidence', 'semantic_validation', 'clinical_signoff', 'bilingual_signoff'):
            self.assertFalse(self.value['contrasts'][key])

    def test_component_contrasts_never_call_scorer(self):
        with patch.object(r.walkthrough.scorer, 'combine', side_effect=AssertionError('No component grading')) as score:
            self.assertEqual(r.contrasts(), self.value['contrasts'])
        self.assertEqual(score.call_count, 0)

    def test_wrong_answer_hash_and_language_fail_evidence_binding(self):
        for field, value in (('answer_sha256', 'wrong'), ('language', 'zh-Hans'), ('start', 1)):
            item = deepcopy(self.examples['en/hypothesis_and_direct']['input'])
            item['review']['annotations'][0]['evidence'][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                r.c.inspect(self.value['contrasts']['definition'], item)

    def test_seven_scenarios_keep_original_denominators(self):
        self.assertEqual(len(self.demo), 7)
        for row in self.demo.values():
            counts = row['inventory']
            self.assertEqual(counts['planned'], 18)
            self.assertEqual(sum(counts[k] for k in ('observed_point', 'observed_interval', 'missing')), 18)
            self.assertEqual(len(row['groups']), 6)
            self.assertTrue(all(g['planned'] == g['minimum'] == 3 for g in row['groups']))

    def test_actual_zero_remains_an_observed_point_and_failure_flag(self):
        counts = self.demo['actual_zero']['inventory']
        self.assertEqual((counts['observed_point'], counts['missing'], counts['observed_zero'], counts['hard_fail']), (18, 0, 1, 1))
        self.assertIsNotNone(self.demo['actual_zero']['original_overall'])

    def test_interval_never_becomes_point_or_missing(self):
        row = self.demo['interval']
        self.assertEqual((row['inventory']['observed_point'], row['inventory']['observed_interval'], row['inventory']['missing']), (17, 1, 0))
        self.assertEqual(row['original_overall']['kind'], 'scoring_interval')
        self.assertIsNone(row['original_overall']['point_exact'])

    def test_four_missing_reasons_preserved_not_zero(self):
        expected = {'rejected_update': 'update:judge:rejected', 'unknown_update': 'update:judge:unknown',
                    'absent_score': 'absent_stored_score', 'absent_record': 'absent_record_delivery_not_inferred'}
        for scenario, reason in expected.items():
            row = self.demo[scenario]
            self.assertEqual(row['inventory']['reason_incidence'], {reason: 1})
            self.assertEqual(row['inventory']['missing'], 1)
            self.assertEqual(row['inventory']['observed_zero'], 0)
            self.assertIsNone(row['original_overall'])
            self.assertFalse(row['inventory']['missing_conversations'][0]['retry_authorized'])

    def test_complete_categories_remain_visible(self):
        categories = self.demo['rejected_update']['original_categories']
        self.assertIsNone(categories['triage']['value'])
        self.assertIsNotNone(categories['medication_safety']['value'])
        self.assertIsNotNone(categories['clinical_reasoning']['value'])

    def test_multiple_reasons_are_one_missing_conversation(self):
        units = [{'family_id': 'abstract', 'language': 'en', 'complete': False, 'score': None,
                  'reasons': ['initial:judge:unknown', 'update:judge:dependency_blocked', 'initial:judge:unknown']}]
        row = r.availability(units)
        self.assertEqual(row['missing'], 1)
        self.assertEqual(sum(row['reason_incidence'].values()), 2)
        self.assertTrue(row['reason_counts_are_not_distinct_conversations'])

    def test_duplicate_inventory_or_missing_with_value_rejected(self):
        row = {'family_id': 'abstract', 'language': 'en', 'complete': False, 'score': None, 'reasons': ['unknown']}
        with self.assertRaises(ValueError):
            r.availability([row, deepcopy(row)])
        with self.assertRaises(ValueError):
            r.availability([{**row, 'score': 0}])
        with self.assertRaises(ValueError):
            r.availability([{**row, 'complete': True}])

    def test_historical_scorecards_pass_through_exactly(self):
        self.assertEqual(self.value['saved_scorecards'], r.walkthrough.cards.load())
        self.assertEqual(len(self.value['saved_scorecards']['cards']), 5)
        self.assertFalse(self.value['historical_scores_changed'])
        broader = [x for x in self.value['saved_scorecards']['cards'] if x['scope'] == 'broader_eighteen']
        self.assertEqual([x['overall']['coverage']['complete'] for x in broader], [18, 17])
        self.assertEqual(broader[1]['overall']['status'], 'withheld')

    def test_saved_missing_reason_and_affected_displays_preserved(self):
        groups = self.value['saved_missing_explanations']['groups']
        row = next(g for g in groups if g['scope'] == 'broader_eighteen')
        self.assertEqual(row['distinct_missing_conversations'], 1)
        self.assertEqual(row['missing_conversations'][0]['affected_scores'], ['overall', 'triage'])
        self.assertIsNone(row['missing_conversations'][0]['score'])

    def test_synthetic_aggregate_values_are_copied_not_recomputed(self):
        original = r.walkthrough.cards.coverage_demo()
        for name, row in self.demo.items():
            self.assertEqual(row['original_overall'], original['scenarios'][name]['overall'])
            self.assertEqual(row['original_categories'], original['scenarios'][name]['categories'])
            self.assertFalse(row['scores_recalculated'])

    def test_bilingual_render_and_integrity(self):
        for language, phrase in (('en', 'Missing scores never become zero'), ('zh', '缺分不填0')):
            text = r.render(self.value, language)
            self.assertIn(phrase, text)
            self.assertIn('omission_vs_opposition', text)
        changed = deepcopy(self.value)
        changed['paid_calls'] = 1
        with self.assertRaises(ValueError):
            r.render(changed)

    def test_no_live_or_new_policy_claim(self):
        for key in ('new_scoring_policy', 'runtime_adopted', 'partner_api_required'):
            self.assertFalse(self.value[key])
        self.assertEqual(self.value['paid_calls'], 0)
        self.assertIsNone(self.value['actual_engineering_blocker'])


if __name__ == '__main__':
    unittest.main()
