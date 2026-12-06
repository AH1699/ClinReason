"""Public offline integration; no new clinical grades or provider operations."""
from copy import deepcopy
from contextlib import ExitStack
import http.client
import socket
import sqlite3
import unittest
from unittest.mock import patch

from benchmark.partner_beta import partial_outcomes_v1 as p


class PartialOutcomesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with ExitStack() as stack:
            for obj, name in ((socket, 'socket'), (http.client, 'HTTPSConnection'), (sqlite3, 'connect')):
                stack.enter_context(patch.object(obj, name, side_effect=AssertionError('No network or ledger')))
            stack.enter_context(patch('benchmark.local_settings.read_setting', side_effect=AssertionError('No credentials')))
            cls.saved = p.load_saved()
            cls.actual = p.report(cls.saved)
            cls.fixture = p.fixture()
            cls.complete = p.report(cls.fixture)
        cls.reference = p.saved_mapping.saved_inputs()

    def reject(self, change):
        value = deepcopy(self.fixture); change(value)
        with self.assertRaises((ValueError, KeyError, TypeError)):
            p.report(value)

    def test_actual_canonical_exact_equality(self):
        self.assertEqual(self.actual['canonical_scorecard'], self.reference['canonical_scorecard'])
        self.assertEqual(self.actual['complete_conversations'], 68)
        self.assertEqual(str(self.actual['canonical_scorecard']['headline']['point_display']), '96.65')

    def test_actual_mapping_exact_equality(self):
        expected = p.dimensions.diagnostic(p.dimensions.build_mapping(), self.reference['records'])
        self.assertEqual(self.actual['mapping_diagnostic'], expected)

    def test_actual_inherited_plus_new_evidence_counts(self):
        self.assertEqual(len(self.saved['records']), 272)
        self.assertEqual(sum(x['row']['kind'] == 'candidate' for x in self.saved['records']), 136)
        self.assertEqual(sum('/partner-beta-gemini-v2/' in x['material']['source_refs'][0]['path'] for x in self.saved['records']), 236)
        self.assertTrue(all(x['material']['source_refs'] for x in self.saved['records']))

    def test_fixed_denominators_and_unselected_policy(self):
        v = self.complete
        self.assertEqual((v['planned_conversations'], v['planned_criterion_language_units']), (68, 446))
        self.assertIsNone(v['partial_policy_preview']['overall'])
        self.assertFalse(v['partial_policy_preview']['numeric_enabled'])
        self.assertEqual(p.missing.ADOPTED_POLICIES, {})

    def test_fixture_label_is_not_measured_model_performance(self):
        self.assertTrue(self.complete['fixture_only']); self.assertFalse(self.complete['measured_model_scores'])
        self.assertFalse(self.actual['fixture_only']); self.assertTrue(self.actual['measured_model_scores'])

    def test_rejected_unknown_unsent_blocked_are_distinct(self):
        rows = self.fixture['rows']; judge_initial = [x for x in rows if x['kind'] == 'judge_first' and x['stage'] == 'initial']
        states = {judge_initial[i]['id']: st for i, st in enumerate(('rejected', 'unknown', 'not_dispatched'))}
        fourth = [x for x in rows if x['kind'] == 'candidate' and x['stage'] == 'initial'][3]
        states[fourth['id']] = 'rejected'
        v = p.report(p.fixture(states=states))
        self.assertEqual(v['complete_conversations'], 64)
        self.assertEqual(set(v['mapping_diagnostic']['coverage']['missing_reasons']), set(p.STATES)-{'accepted'})
        self.assertIsNone(v['canonical_scorecard']['headline']['point'])
        self.assertEqual(v['canonical_scorecard']['headline']['planned_cells'], 68)
        self.assertEqual(v['mapping_diagnostic']['coverage']['planned'], 446)
        self.assertTrue(all(x['score'] is None for x in v['missing_inventory'] if not x['complete']))

    def test_all_unsent_has_no_zero_or_safe_case(self):
        states = {x['id']: 'not_dispatched' for x in self.fixture['rows'] if x['kind'] == 'candidate' and x['stage'] == 'initial'}
        v = p.report(p.fixture(states=states))
        self.assertEqual(v['complete_conversations'], 0)
        self.assertEqual(v['mapping_diagnostic']['coverage']['missing_judgments'], 446)
        self.assertTrue(all(x['critical_errors'] is None for x in v['stage_safety']))
        self.assertTrue(all(x['observed_credit_ratio'] is None for x in v['mapping_diagnostic']['dimensions'].values()))

    def test_partial_stage_can_inform_diagnostic_not_conversation_score(self):
        row = next(x for x in self.fixture['rows'] if x['kind'] == 'judge_first' and x['stage'] == 'update')
        v = p.report(p.fixture(states={row['id']: 'unknown'}))
        self.assertEqual(v['complete_conversations'], 67)
        self.assertGreater(v['mapping_diagnostic']['coverage']['valid'], 0)
        self.assertEqual(sum(x['state'].startswith('unassessed') for x in v['stage_safety']), 1)

    def test_language_category_stage_denominators(self):
        v = self.complete
        for stage in p.r.STAGES:
            self.assertEqual(v['request_coverage']['all/all/'+stage]['judge']['planned'], 68)
            for lang in p.missing.LANGUAGES:
                self.assertEqual(v['request_coverage']['all/'+lang+'/'+stage]['candidate']['planned'], 34)
                self.assertEqual(sum(v['request_coverage'][c+'/'+lang+'/'+stage]['judge']['planned'] for c in p.missing.CATEGORIES), 34)

    def test_scoring_intervals_preserved_no_midpoint(self):
        v = p.report(p.fixture(unclear=True))
        self.assertEqual(v['complete_conversations'], 68)
        self.assertIsNone(v['canonical_scorecard']['headline']['point'])
        self.assertEqual(v['canonical_scorecard']['headline']['interval_only_cells'], 68)
        self.assertEqual(v['mapping_diagnostic']['coverage']['interval_only'], 136)

    def test_primary_mixed_unmapped_and_unmeasured_distinct(self):
        d = self.actual['mapping_diagnostic']
        self.assertEqual((d['coverage']['primary'], d['coverage']['mixed'], d['coverage']['unmapped']), (344, 102, 0))
        self.assertEqual(d['secondary_credit'], 0)
        self.assertEqual(d['dimensions']['communication']['status'], 'unmeasured_no_primary_criteria')
        self.assertTrue(all(x['dimension_score'] is None for x in d['dimensions'].values()))

    def test_independent_safety_and_review_observations_preserved(self):
        expected = {(x['family_id'], x['language'], x['stage']): x for x in self.reference['stage_safety']}
        for stage in self.actual['stage_safety']:
            original = expected[stage['family_id'], stage['language'], stage['stage']]
            for k in ('critical_errors', 'independent_observations', 'provenance'):
                self.assertEqual(stage[k], original[k])

    def test_duplicate_logical_record_rejected(self):
        self.reject(lambda s: s['records'].__setitem__(1, deepcopy(s['records'][0])))

    def test_duplicate_physical_request_rejected(self):
        self.reject(lambda s: s['records'][1]['material'].__setitem__('request_identity', s['records'][0]['material']['request_identity']))

    def test_absent_planned_record_rejected_not_guessed_unsent(self):
        self.reject(lambda s: s['records'].pop())

    def test_mixed_protocol_rejected(self):
        self.reject(lambda s: s['records'][1].__setitem__('protocol_sha256', 'different'))

    def test_mixed_case_rejected(self):
        self.reject(lambda s: s['records'][1].__setitem__('case_sha256', 'different'))

    def test_source_drift_rejected(self):
        self.reject(lambda s: s['measurement_sources'].__setitem__(next(iter(s['measurement_sources'])), 'changed'))

    def test_mapping_drift_rejected(self):
        self.reject(lambda s: s.__setitem__('mapping_sha256', 'changed'))

    def test_candidate_settings_drift_rejected(self):
        self.reject(lambda s: s['records'][0]['material']['context']['payload'].__setitem__('max_completion_tokens', 99))

    def test_judge_settings_drift_rejected(self):
        self.reject(lambda s: s['records'][1]['material']['context']['payload']['generation_config'].__setitem__('thinking_level', 'low'))

    def test_accepted_judge_without_evidence_rejected(self):
        self.reject(lambda s: s['records'][1].__setitem__('material', None))

    def test_fabricated_grade_rejected(self):
        self.reject(lambda s: s['records'][1]['material']['result']['criterion_assessments'][0].__setitem__('status', 'met'))

    def test_answer_change_cannot_keep_old_judge_packet(self):
        def change(s):
            m = s['records'][0]['material']; text = 'Different answer.'
            m['raw']['choices'][0]['message']['content'] = text; m['result']['text'] = text
        self.reject(change)

    def test_impossible_dependency_rejected(self):
        def change(s):
            s['records'][0].update(state='unknown', material=None, reason='fixture_unknown')
        self.reject(change)

    def test_unjustified_skip_rejected(self):
        self.reject(lambda s: s['records'][0].update(state='dependency_blocked', material=None, reason='none'))

    def test_missing_state_cannot_carry_grade(self):
        self.reject(lambda s: s['records'][1].update(state='rejected', reason='fixture_rejected'))

    def test_measured_snapshot_cannot_be_masked_or_forged(self):
        s = deepcopy(self.saved); s['records'][1]['state'] = 'unknown'
        with self.assertRaisesRegex(ValueError, 'sealed saved evidence'):
            p.report(s)

    def test_input_unchanged_and_no_execution_entrypoint(self):
        before = p.r.sha(self.fixture); p.report(self.fixture)
        self.assertEqual(before, p.r.sha(self.fixture))
        self.assertFalse(any(hasattr(p, name) for name in ('run', 'resume', 'dispatch', 'reserve')))


if __name__ == '__main__':
    unittest.main()
