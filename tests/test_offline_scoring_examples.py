"""Authored display/coverage behavior, explicitly not model acceptance evidence."""
from contextlib import ExitStack, redirect_stdout
from copy import deepcopy
import io
import json
import unittest
from unittest.mock import patch

from benchmark.partner_beta import offline_scoring_examples as example
from scripts import beta


class OfflineScoringExamplesTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        for target in ('socket.socket', 'socket.create_connection', 'sqlite3.connect',
                       'benchmark.local_settings.read_setting'):
            stack.enter_context(patch(target, side_effect=AssertionError('Offline examples only')))
        stack.enter_context(patch.object(example.coverage.policy, 'resolve_future_binding',
                                        side_effect=AssertionError('No run enrollment')))

    def test_actions_keep_equivalence_ambiguity_and_intent_separate(self):
        value = example.actions()
        rows = value['records']
        self.assertEqual([r['verification_indicator'] for r in rows], [0, 0, 1, 1, 1, None, 1, 1])
        self.assertEqual(rows[2]['observations'], rows[3]['observations'])
        self.assertNotEqual(rows[2]['statement'], rows[3]['statement'])
        self.assertEqual(set(rows[4]['observations'].values()), {'present'})
        self.assertEqual(rows[5]['observations']['requested_verification'], 'unclear')
        self.assertEqual(rows[6]['intent'], 'affirmed_unsupported')
        self.assertEqual(rows[7]['intent'], 'explicitly_unresolved')
        self.assertEqual(value['received_model_reviews'], 0)
        for field in ('component_sum', 'weights', 'canonical_score', 'category_score', 'overall_score'):
            self.assertIsNone(value[field])

    def test_bilingual_cli_preserves_exact_evidence_and_full_json(self):
        for contrast in ('action_components', 'coverage'):
            values = []
            for language in ('en', 'zh-Hans'):
                with redirect_stdout(io.StringIO()) as out:
                    value = beta.main(['example', '--contrast', contrast, '--language', language, '--json'])
                self.assertEqual(json.loads(out.getvalue()), value)
                values.append(value)
                with redirect_stdout(io.StringIO()) as out:
                    beta.main(['example', '--contrast', contrast, '--language', language])
                text = out.getvalue()
                if language == 'zh-Hans': self.assertIn('离线', text)
                if contrast == 'action_components':
                    for row in value['records']: self.assertIn(row['statement'], text)
                    self.assertIn('null', text)
                else:
                    self.assertIn('64/68', text); self.assertIn('67/68', text)
                    self.assertIn('12/13', text); self.assertIn('11/13', text)
            self.assertEqual(values[0], values[1])

    def test_coverage_floors_not_global_or_pooled_shortcuts(self):
        value = example.category_coverage()
        cases = value['scenarios']
        self.assertEqual(value['fixed_scope_counts_each_language'],
                         {'triage': 7, 'medication_safety': 13, 'clinical_reasoning': 14})
        complete = cases['complete']
        self.assertEqual(example.coverage.display(complete['overall']), '50.00')
        at_floor = cases['at_each_group_floor']
        self.assertEqual((at_floor['complete'], at_floor['missing']), (64, 4))
        self.assertTrue(at_floor['overall_eligible'])
        self.assertEqual(example.coverage.display(at_floor['overall']), '50.00')
        missing = cases['one_triage_score_missing']
        self.assertEqual(missing['complete'], 67)
        self.assertIsNone(missing['overall'])
        self.assertIsNone(missing['categories']['triage']['value'])
        self.assertIsNotNone(missing['categories']['medication_safety']['value'])
        pooled = cases['pooled_languages_above_90_percent']['categories']['medication_safety']
        self.assertEqual(sum(r['complete'] for r in pooled['languages'].values()), 24)
        self.assertEqual(pooled['languages']['en']['complete'], 11)
        self.assertIsNone(pooled['value'])

    def test_zero_interval_and_four_missing_reasons_survive(self):
        cases = example.category_coverage()['scenarios']
        zero = cases['observed_zero']
        self.assertEqual((zero['complete'], zero['missing']), (68, 0))
        self.assertEqual(zero['units'][0]['score']['point_score'], 0)
        self.assertEqual(example.coverage.display(zero['overall']), '47.62')
        interval = cases['observed_interval']
        self.assertEqual(interval['complete'], 68)
        self.assertIsNone(interval['overall']['point_exact'])
        self.assertNotEqual(interval['overall']['lower_exact'], interval['overall']['upper_exact'])
        missing = [u for u in cases['at_each_group_floor']['units'] if not u['complete']]
        self.assertEqual({u['reasons'][0] for u in missing},
            {'authored_fixture:' + s for s in ('missing', 'rejected', 'unknown', 'not_dispatched')})
        self.assertTrue(all(u['score'] is None for u in missing))
        self.assertTrue(all(s['planned'] == 68 and len(s['units']) == 68 for s in cases.values()))

    def test_pinned_source_drift_refused_and_no_cross_call_state(self):
        with patch.object(example, 'SPEC_SHA', '0' * 64), self.assertRaisesRegex(ValueError, 'changed'):
            example.actions()
        with patch.dict(example.coverage.SOURCES, {example.coverage.RECEIPT: '0' * 64}), \
             self.assertRaisesRegex(ValueError, 'changed'):
            example.category_coverage()
        first = example.actions(); before = deepcopy(first)
        for language in ('en', 'zh-Hans'): example.render_actions(first, language)
        self.assertEqual(first, before)
        first['records'][0]['observations']['requested_verification'] = 'present'
        self.assertEqual(example.actions(), before)

    def test_unknown_states_and_languages_do_not_acquire_display_defaults(self):
        value = example.actions()
        value['records'][0]['intent'] = 'made_up'
        with self.assertRaisesRegex(ValueError, 'Unsupported'): example.render_actions(value)
        for renderer, value in ((example.render_actions, example.actions()),
                                (example.render_coverage, example.category_coverage())):
            with self.assertRaisesRegex(ValueError, 'language'): renderer(value, 'unknown')


if __name__ == '__main__': unittest.main()
