"""Saved archives only; mechanical boundary variants are never executed runs."""
from contextlib import redirect_stdout
from copy import deepcopy
from fractions import Fraction
import io
import json
import unittest
from unittest.mock import patch

from benchmark.partner_beta import offline_comparison_v1 as c
from scripts import offline_comparison_v1 as cli

RESULTS = {}
MECHANICAL = {}


class OfflineComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.loaded = {alias: c.load(alias) for alias in c.ALIASES}
        cls.comparisons = {}
        for left, right in (('complete', 'unknown'), ('complete', 'interval'), ('unknown', 'interval')):
            value = c._compose(cls.loaded[left], cls.loaded[right])
            cls.comparisons[left, right] = value
            RESULTS[left+'__'+right] = {
                'left_receipt_sha256': value['identity']['left']['source']['receipt']['file_sha256'],
                'right_receipt_sha256': value['identity']['right']['source']['receipt']['file_sha256'],
                'original_left_complete': value['original']['left']['aggregation']['complete'],
                'original_right_complete': value['original']['right']['aggregation']['complete'],
                'common_complete': value['common']['common_complete'], 'planned': value['common']['planned'],
                'common_ids': value['common_ids'], 'overall_difference': value['common']['overall_difference'],
                'category_differences': value['common']['category_differences'], 'new_dispatches': 0}

    def test_01_independent_receipt_pins_and_post_context_archive_load(self):
        expected = {'complete': '23e847a3ead75dd8938c0993b9110ed73821154e48c9a05c7596eb3478158644',
                    'unknown': '93b23d32f721071e2541fbb1e2a04694109bf23ddbe5ed8b9257c26530cc18d2',
                    'interval': '43ac092cf2440c6b0d7f0290c3dfead2ef714c30296ff676e595b9681fdb9b8d'}
        self.assertEqual(c.g._FIXTURES, {})
        for alias, loaded in self.loaded.items():
            self.assertEqual(loaded['source']['receipt']['file_sha256'], expected[alias])
            self.assertEqual(loaded['report']['run_id'], 'offline-acceptance-v1-'+alias)
            self.assertTrue(loaded['report']['closed_verified']); self.assertFalse(loaded['report']['runtime_reenrolled'])
            self.assertEqual(loaded['record']['pre_admission_claims'], 0)
            self.assertEqual(loaded['record_json_sha256'], c.p.sha(loaded['record']))

    def test_02_saved_intersections_withhold_overall_and_every_topic(self):
        for value in self.comparisons.values():
            common = value['common']
            self.assertEqual((common['common_complete'], common['planned']), (1, 68))
            self.assertEqual(value['common_ids'], [['HC-MT-MEDSAFE-013', 'en']])
            self.assertFalse(common['comparison_eligible']); self.assertIsNone(common['overall_difference'])
            self.assertTrue(all(v is None for v in common['category_differences'].values()))
            self.assertIsNone(common['left']['overall']); self.assertIsNone(common['right']['overall'])
            self.assertIsNone(value['ranking']); self.assertFalse(value['measured_model_scores'])
        self.assertEqual(self.comparisons['complete', 'unknown']['left_unmatched_complete'], 67)
        self.assertEqual(self.comparisons['unknown', 'interval']['left_unmatched_complete'], 0)

    def test_03_original_unknown_missing_and_interval_states_not_replaced(self):
        value = self.comparisons['complete', 'interval']
        right = value['original']['right']; common = value['common']
        self.assertEqual(right, {k: self.loaded['interval']['report'][k] for k in right})
        score = next(x['score'] for x in common['right']['units'] if x['complete'])
        self.assertIsNone(score['point_score']); self.assertEqual(score['criterion_score_interval'], [45.0, 55.0])
        self.assertEqual(right['aggregation']['missing'], 67)
        self.assertTrue(all(x['score'] is None for x in right['aggregation']['units'] if not x['complete']))
        unknown = self.comparisons['complete', 'unknown']['original']['right']
        self.assertEqual(unknown['request_states'], {'accepted': 5, 'unknown': 1})
        self.assertEqual(sum(not x['attempts'] for x in unknown['request_outcomes']), 266)
        self.assertEqual(len(unknown['request_outcomes']), 272)
        self.assertEqual(len(unknown['stage_safety']), 136)
        self.assertTrue(any('unknown' in reason for reason in unknown['missing_reasons']))
        self.assertTrue(value['selection_is_not_new_delivery_failure'])
        self.assertEqual({r['reasons'][0] for r in common['left']['units'] if not r['complete']}, {'not_in_common_complete_subset'})
        self.assertEqual(value['original']['left']['missing_reasons'], {})

    def test_04_original_per_topic_language_denominators_remain_fixed(self):
        for value in self.comparisons.values():
            for side in ('left', 'right'):
                self.assertEqual(value['common'][side]['planned'], 68)
                for cat, planned, minimum in (('triage', 7, 7), ('medication_safety', 13, 12), ('clinical_reasoning', 14, 13)):
                    for lang in c.g.policy.m.LANGUAGES:
                        row = value['common'][side]['categories'][cat]['languages'][lang]
                        self.assertEqual((row['planned'], row['minimum']), (planned, minimum))
                        self.assertEqual(minimum, (9*planned+9)//10)
                        self.assertIsNone(row['value'])

    def test_05_separately_labelled_mechanical_interval_difference_and_asymmetric_floor(self):
        # In-memory arithmetic ONLY: not archive outcomes or new fixture runs.
        left = deepcopy(self.loaded['complete']['report']['aggregation']['units']); right = deepcopy(left)
        cfg = self.loaded['complete']['record']['policy_binding']['config']
        row = next(u for u in right if (u['category'], u['language']) == ('medication_safety', 'en'))
        row['score'].update(point_score=None, criterion_score_interval=[40, 60])
        result = c.g.common_subset(left, right, cfg)
        self.assertTrue(result['comparison_eligible']); self.assertEqual(result['common_complete'], 68)
        difference = result['overall_difference']
        self.assertIsNone(difference['point_exact'])
        self.assertEqual(difference['lower_exact'], c.g.policy.m.exact(Fraction(-5, 39)))
        self.assertEqual(difference['upper_exact'], c.g.policy.m.exact(Fraction(5, 39)))
        category = result['category_differences']['medication_safety']
        self.assertEqual(category['lower_exact'], c.g.policy.m.exact(Fraction(-5, 13)))
        self.assertEqual(category['upper_exact'], c.g.policy.m.exact(Fraction(5, 13)))
        self.assertEqual(result['category_differences']['triage']['point_exact'], c.g.policy.m.exact(Fraction(0)))
        MECHANICAL['interval_bounds_not_an_archive_result'] = {'label': 'pure_arithmetic_not_executed_outcomes',
                                                             'overall': difference, 'medication_safety': category}
        right = deepcopy(left)
        group = [i for i, u in enumerate(left) if (u['category'], u['language']) == ('medication_safety', 'en')]
        for units, index in ((left, group[0]), (right, group[1])):
            units[index].update(complete=False, score=None, reasons=['mechanical_missing'])
            self.assertTrue(c.g.policy.aggregate(units, cfg)['overall_eligible'])
        result = c.g.common_subset(left, right, cfg)
        self.assertEqual((result['common_complete'], result['planned']), (66, 68))
        self.assertFalse(result['comparison_eligible']); self.assertIsNone(result['overall_difference'])
        group = result['left']['categories']['medication_safety']['languages']['en']
        self.assertEqual((group['complete'], group['planned'], group['minimum']), (11, 13, 12))
        MECHANICAL['asymmetric_floor_not_an_archive_result'] = {'label': 'pure_arithmetic_not_executed_outcomes',
                                                             'common_complete': 66, 'group': group}

    def test_06_identity_source_mapping_policy_and_protocol_mismatch_denied(self):
        left = self.loaded['complete']['record']; original = self.loaded['unknown']['record']
        for field in ('original_plan', 'original_plan_sha256', 'measurement_sources_sha256', 'mapping_sha256', 'config', 'policy_sha256'):
            right = deepcopy(original)
            if field == 'original_plan': right['policy_binding'][field][0]['case_hash'] = '0'*64
            elif field == 'config': right['policy_binding'][field]['minimum_each_language']['triage']['en'] = 1
            else: right['policy_binding'][field] = '0'*64
            with self.subTest(field=field), self.assertRaises(ValueError): c._compatible(left, right)
        for field in c.g.policy.m.PROTOCOL_FIELDS - {'candidate_model'}:
            right = deepcopy(original); right['policy_binding']['protocol'][field] = 'changed'
            with self.subTest(field=field), self.assertRaises(ValueError): c._compatible(left, right)
        changed = deepcopy(self.loaded['unknown']); changed['record']['unit_id'] = 'wrong-origin'
        with self.assertRaises(ValueError): c._compose(self.loaded['complete'], changed)

    def test_07_actual_settings_model_and_implementation_are_not_relaxed(self):
        a, b = self.loaded['complete']['record'], self.loaded['unknown']['record']
        for fault in ('settings', 'candidate', 'source', 'real_model'):
            left, right = deepcopy(a), deepcopy(b)
            if fault == 'settings': right['manifest']['config']['adapter']['timeout_seconds'] = 241
            elif fault == 'candidate': right['policy_binding']['protocol']['candidate_model'] = 'fixture-generic-wrong'
            elif fault == 'source': right['implementation_sha256'] = {'changed': '0'*64}
            else:
                for r in (left, right):
                    r['policy_binding']['protocol']['candidate_model'] = 'real-provider-model'
                    r['manifest']['config']['adapter']['model'] = 'real-provider-model'
            with self.subTest(fault=fault), self.assertRaises(ValueError): c._compatible(left, right)
        compatible = c._compatible(a, b)
        self.assertTrue(compatible['candidate_settings_exactly_equal'])
        self.assertFalse(compatible['real_model_compatibility_verified'])

    def test_08_wrong_receipts_unlisted_partial_and_self_comparison_denied(self):
        wrong = self.loaded['unknown']['source']['receipt']['file_sha256']
        with self.assertRaises(ValueError): c.load('complete', wrong)
        with self.assertRaises(ValueError): c.load('interval', '0'*64)
        with patch.object(c, 'parent', side_effect=AssertionError('No file reads for an unlisted alias')):
            for alias in ('interrupted', '../escape', 'historical-live-run'):
                with self.assertRaises(ValueError): c.load(alias)
            with self.assertRaises(ValueError): c.compare('complete', 'complete')
        value = deepcopy(self.loaded['interval']['report']); value['closed_verified'] = False
        with patch.object(c.saved, 'report', return_value=value):
            with self.assertRaises(ValueError): c.load('interval')

    def test_09_malformed_and_tampered_archives_fail_without_modifying_them(self):
        folder = c.saved.directory('acceptance-v1-unknown'); digest = c.p.digest
        with patch.object(c.p, 'digest', side_effect=lambda path: '0'*64 if path == folder/'archive/execution.sqlite' else digest(path)):
            with self.assertRaises(ValueError): c.load('unknown')
        read = c.p.read
        def malformed(path):
            if path == folder/'receipt.json': raise json.JSONDecodeError('Controlled malformed receipt', '{', 0)
            return read(path)
        with patch.object(c.p, 'read', side_effect=malformed):
            with self.assertRaises(json.JSONDecodeError): c.load('unknown')
        def altered(path):
            value = read(path)
            if path == folder/'registration.json': value['policy_binding']['original_plan'].pop()
            return value
        with patch.object(c.p, 'read', side_effect=altered):
            with self.assertRaises(ValueError): c.load('unknown')

    def test_10_end_to_end_comparison_cannot_enroll_write_or_dispatch(self):
        with patch.object(c.saved, 'run', side_effect=AssertionError('No execution')) as run, \
             patch.object(c.g, 'fixture_enrollment', side_effect=AssertionError('No enrollment')) as enroll, \
             patch.object(c.g.operator.atomic.AdmissionWriter, '__init__', side_effect=AssertionError('No writer')) as writer:
            value = c.compare('complete', 'unknown')
        self.assertEqual(value, self.comparisons['complete', 'unknown'])
        self.assertEqual((run.call_count, enroll.call_count, writer.call_count), (0, 0, 0))
        self.assertEqual(c.g._FIXTURES, {}); self.assertEqual(c.g.operator._ENROLLED, {})
        self.assertEqual(c.g.operator._EXECUTING, {})

    def test_11_bilingual_json_roundtrip_preserves_exact_values_and_rejects_tampering(self):
        for value in self.comparisons.values():
            restored = json.loads(json.dumps(value, ensure_ascii=False, sort_keys=True))
            self.assertEqual(restored, value)
            for lang in ('en', 'zh'):
                text = c.render(restored, lang)
                self.assertEqual(text, c.render(value, lang))
                self.assertIn('1/68', text)
                self.assertIn('不出分' if lang == 'zh' else 'withheld', text)
                for side in ('left', 'right'):
                    self.assertIn(value['identity'][side]['source']['receipt']['file_sha256'], text)
                if value['identity']['right']['alias'] == 'interval': self.assertIn('[45.0, 55.0]', text)
        changed = deepcopy(self.comparisons['complete', 'interval']); changed['common']['planned'] = 1
        with self.assertRaises(ValueError): c.render(changed)
        with self.assertRaises(ValueError): c.render(self.comparisons['complete', 'interval'], 'invalid')

    def test_12_actual_json_cli_and_language_format_paths_with_unchanged_cost(self):
        output = io.StringIO()
        with redirect_stdout(output): cli.main(['--left', 'complete', '--right', 'interval', '--language', 'json'])
        decoded = json.loads(output.getvalue())
        self.assertEqual(decoded, self.comparisons['complete', 'interval'])
        # Language formatter paths reuse this authenticated value, not new runs.
        for lang in ('en', 'zh'):
            output = io.StringIO()
            with patch.object(c, 'compare', return_value=decoded), redirect_stdout(output):
                cli.main(['--language', lang])
            self.assertEqual(output.getvalue(), c.render(decoded, lang))
        for value in self.comparisons.values():
            self.assertEqual(value['new_provider_calls'], 0); self.assertEqual(value['new_fixture_dispatches'], 0)
            self.assertEqual(value['current_project_budget']['estimated_reserved_total_usd'], '39.923258')
            self.assertEqual(value['current_project_budget']['remaining_usd'], '10.076742')
            self.assertTrue(value['current_project_budget']['original_five_dollar_reservation_retained'])
            self.assertFalse(value['holds_released']); self.assertFalse(value['clinical_validation'])
            self.assertFalse(value['new_policy_adoption']); self.assertFalse(value['historical_regrade'])


if __name__ == '__main__': unittest.main()
