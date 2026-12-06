"""New count/eligibility/public-route checks; no historical suite or live calls."""
from contextlib import ExitStack
from copy import deepcopy
import http.client
import io
import json
import socket
import unittest
from unittest.mock import patch

from benchmark.partner_beta import coverage_sensitivity_v1 as c
from scripts import coverage_sensitivity_v1 as cli, archived_operator_report_v1 as saved_archive


class CoverageSensitivityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snapshot = c.p.fixture(model='coverage-test-fixture')
        cls.fixture = c.p.report(cls.snapshot)
        cls.measured = c.p.report(c.p.load_saved())
        cls.examples = c.fixture_scenarios()
        cls.cases = {x['scenario_id']: x for x in cls.examples['scenarios']}
        cls.refpath = c.p.r.ROOT/saved_archive.REFERENCE
        cls.refsha = c.p.r.digest(cls.refpath)

    def test_default_public_saved_is_unselected_and_authenticated(self):
        with patch.object(c.p, 'report', wraps=c.p.report) as auth:
            value = c.preview_saved()
        auth.assert_called_once()
        self.assertEqual(value['mode'], 'authenticated_measured_reference')
        self.assertEqual(value['policy'], 'unselected')
        self.assertIsNone(value['count_preview']['all_strata_count_requirements_met'])
        self.assertFalse(value['count_preview']['numeric_enabled'])

    def test_cli_default_routes_unselected(self):
        with patch.object(c, 'preview_saved', return_value={'offline': True}) as call, patch('sys.stdout', new_callable=io.StringIO) as out:
            cli.main([])
        call.assert_called_once_with('unselected')
        self.assertEqual(json.loads(out.getvalue()), {'offline': True})

    def test_exact_complete_and_ceiling_floors(self):
        for policy, expected in [('complete_coverage', {'triage': 7, 'medication_safety': 13, 'clinical_reasoning': 14}),
                                 ('per_language_90', {'triage': 7, 'medication_safety': 12, 'clinical_reasoning': 13})]:
            config = c.config_for(policy, self.fixture['planned'])
            self.assertTrue(c.p.missing.validate_config(config, self.fixture['planned']))
            for category, n in expected.items():
                self.assertEqual(config['minimum_each_language'][category], {'en': n, 'zh-Hans': n})

    def test_unknown_policy_panel_and_nonempty_registry_fail_closed(self):
        with self.assertRaises(ValueError): c.config_for('pooled_only', self.fixture['planned'])
        with self.assertRaises(ValueError): c.config_for('per_language_90', self.fixture['planned'][:-1])
        with patch.object(c.p.missing, 'ADOPTED_POLICIES', {'fake': ['run']}):
            with self.assertRaises(ValueError): c.config_for('unselected', self.fixture['planned'])

    def test_fixed_identity_based_scenarios(self):
        specs = c._scenario_specs(self.fixture['planned'])
        self.assertEqual(len(specs), 12)
        self.assertEqual(specs, c._scenario_specs(list(reversed(self.fixture['planned']))))
        for name, ids in specs:
            self.assertEqual(ids, sorted(ids))
            if name.startswith('missing_one'): self.assertEqual(len(ids), 1)
            if name.startswith('missing_two'): self.assertEqual(len(ids), 2)

    def test_six_single_missing_boundaries(self):
        for category in c.p.missing.CATEGORIES:
            for language in c.p.missing.LANGUAGES:
                case = self.cases['missing_one__'+category+'__'+language]['alternatives']
                self.assertFalse(case['complete_coverage']['all_strata_count_requirements_met'])
                self.assertEqual(case['per_language_90']['all_strata_count_requirements_met'], category != 'triage')
                self.assertEqual(case['per_language_90']['observed_complete'], 67)

    def test_two_missing_boundaries_and_pooled_caution(self):
        for category in ('medication_safety', 'clinical_reasoning'):
            for language in c.p.missing.LANGUAGES:
                value = self.cases['missing_two__'+category+'__'+language]['alternatives']['per_language_90']
                self.assertEqual(value['observed_complete'], 66)
                self.assertFalse(value['all_strata_count_requirements_met'])
                caution = value['categories'][category]['pooled_90_caution_only']
                self.assertTrue(caution['meets_pooled_count'])
                self.assertFalse(caution['per_language_90_all_met'])

    def test_triage_13_of_14_is_not_language_balanced(self):
        value = self.cases['missing_one__triage__en']['alternatives']['per_language_90']['categories']['triage']
        self.assertEqual((value['planned'], value['observed_complete']), (14, 13))
        self.assertEqual(value['languages']['en']['complete'], 6)
        self.assertEqual(value['languages']['zh-Hans']['complete'], 7)
        self.assertTrue(value['pooled_90_caution_only']['meets_pooled_count'])
        self.assertFalse(value['all_language_floors_met'])

    def test_all_complete_and_empty_no_zero_or_numeric_aggregate(self):
        for name, complete in [('all_complete', 68), ('empty', 0)]:
            for policy, value in self.cases[name]['alternatives'].items():
                self.assertEqual(value['observed_complete'], complete)
                self.assertIsNone(value['prospective_overall'])
                self.assertIsNone(value['formal_dimension_scores'])
                self.assertFalse(value['operational_score_eligible'])
                if policy != 'unselected': self.assertEqual(value['all_strata_count_requirements_met'], complete == 68)

    def test_fixed_weights_original_denominators_and_no_global_gate(self):
        for case in self.examples['scenarios']:
            for value in case['alternatives'].values():
                self.assertEqual((value['planned_conversations'], value['planned_criterion_language_units']), (68, 446))
                self.assertEqual(value['category_weights'], {c: '1/3' for c in c.p.missing.CATEGORIES})
                self.assertEqual(value['language_weights'], {'en': '1/2', 'zh-Hans': '1/2'})
                self.assertIsNone(value['global_percentage_gate'])
                self.assertEqual(sum(x['planned'] for x in value['categories'].values()), 68)

    def test_original_fixture_inventory_remains_complete_beside_exclusions(self):
        original = self.examples['source_fixture']
        self.assertTrue(original['fixture_only']);self.assertFalse(original['measured_model_scores'])
        self.assertEqual(original['complete_conversations'], 68)
        self.assertTrue(all(x['complete'] for x in original['missing_inventory']))
        empty = self.cases['empty']
        self.assertTrue(all(x['reasons'] == ['simulated_coverage_exclusion_not_delivery_failure'] for x in empty['decision_inventory']))
        self.assertFalse(empty['scenario_exclusions_imply_delivery'])

    def test_measured_reference_cannot_be_masked_or_relabelled_scenario(self):
        first = self.measured['planned'][0];key = (first['family_id'], first['language'])
        before = c.p.r.sha(self.measured)
        with self.assertRaisesRegex(ValueError, 'Never mask'): c._preview(self.measured, excluded=[key], scenario_id='fake')
        with self.assertRaisesRegex(ValueError, 'Scenarios require'): c._preview(self.measured, scenario_id='fake')
        self.assertEqual(c.p.r.sha(self.measured), before)

    def test_unknown_scenario_identity_rejected(self):
        with self.assertRaises(ValueError): c._preview(self.fixture, excluded=[('invented', 'en')], scenario_id='bad')

    def test_actual_reference_score_is_unchanged_and_separate(self):
        before = c.p.r.sha(self.measured)
        for policy in c.POLICIES:
            value = c._preview(self.measured, policy)
            self.assertFalse(value['original_source']['fixture_only'])
            self.assertTrue(value['original_source']['measured_model_scores'])
            self.assertEqual(value['original_source']['canonical_reference_unchanged']['headline'], self.measured['canonical_scorecard']['headline'])
            self.assertIsNone(value['count_preview']['prospective_overall'])
        self.assertEqual(before, c.p.r.sha(self.measured))

    def test_intervals_are_complete_but_never_midpoint_points(self):
        view = self.examples['interval_scenario']['alternatives']['per_language_90']
        strata = [v for cat in view['categories'].values() for v in cat['languages'].values()]
        self.assertEqual(sum(v['interval_only'] for v in strata), 68)
        self.assertEqual(sum(v['point'] for v in strata), 0)
        self.assertTrue(view['all_strata_count_requirements_met'])
        self.assertIsNone(view['prospective_overall'])

    def test_common_subset_rechecks_original_floors(self):
        result = self.examples['asymmetric_overlap']['alternatives']['per_language_90']
        self.assertEqual((result['left_observed_complete'], result['right_observed_complete'], result['common_complete']), (67, 67, 66))
        self.assertEqual(result['left_common_counts']['categories']['medication_safety']['languages']['en']['complete'], 11)
        self.assertFalse(result['left_common_counts']['all_strata_count_requirements_met'])
        self.assertEqual(result['left_common_counts']['planned_conversations'], 68)
        excluded = [x for x in result['common_inventory'] if not x['complete']]
        self.assertTrue(all(x['reasons'] == ['not_in_common_complete_subset'] for x in excluded))
        self.assertFalse(result['comparison_numeric_eligible']);self.assertIsNone(result['ranking'])

    def test_public_comparison_authenticates_both_snapshots(self):
        with patch.object(c.p, 'report', wraps=c.p.report) as auth:
            result = c.compare_snapshots(self.snapshot, self.snapshot)
        self.assertEqual(auth.call_count, 2)
        self.assertEqual(result['alternatives']['per_language_90']['common_complete'], 68)
        self.assertFalse(result['comparison_numeric_eligible'])

    def test_injected_public_snapshot_score_fails(self):
        bad = deepcopy(self.snapshot)
        judge = next(x for x in bad['records'] if x['row']['kind'] == 'judge_first')
        judge['material']['result']['criterion_assessments'][0]['status'] = 'invented'
        with self.assertRaises(ValueError): c.preview_snapshot(bad, 'per_language_90')

    def test_both_stages_required(self):
        row = next(r for r in self.snapshot['rows'] if r['kind'] == 'judge_first' and r['stage'] == 'update')
        partial = c.p.fixture(states={row['id']: 'unknown'}, model=self.snapshot['protocol']['candidate_model'])
        value = c.preview_snapshot(partial, 'per_language_90')
        self.assertEqual(value['count_preview']['observed_complete'], 67)
        unit = next(x for x in value['decision_inventory'] if not x['complete'])
        self.assertIn('update:judge:unknown', unit['reasons'])
        self.assertEqual(len(value['original_source']['uncertain_requests']), 1)

    def test_real_archived_interruption_preserves_uncertainty_and_nulls(self):
        with patch.object(c.archive, 'report_archive', wraps=c.archive.report_archive) as auth:
            value = c.preview_archive(self.refpath, self.refsha, 'per_language_90')
        auth.assert_called_once()
        self.assertEqual(value['mode'], 'authenticated_archive_fixture')
        self.assertEqual(value['count_preview']['observed_complete'], 0)
        self.assertEqual(value['original_source']['unassessed_stage_count'], 136)
        uncertain = value['original_source']['uncertain_requests']
        self.assertEqual(len(uncertain), 1);self.assertEqual(uncertain[0]['journal_state'], 'unknown')
        self.assertFalse(uncertain[0]['safe_to_resend'])
        self.assertIsNone(value['count_preview']['prospective_overall'])

    def test_archive_requires_exact_hash_before_loading(self):
        with patch.object(c.archive, 'report_archive', side_effect=AssertionError('must not load')):
            with self.assertRaises(ValueError): c.preview_archive(self.refpath, '0'*64)

    def test_no_network_credentials_or_adoption_during_public_counts(self):
        with ExitStack() as stack:
            stack.enter_context(patch.object(socket, 'socket', side_effect=AssertionError('No network')))
            stack.enter_context(patch.object(http.client, 'HTTPSConnection', side_effect=AssertionError('No provider')))
            stack.enter_context(patch('benchmark.local_settings.read_setting', side_effect=AssertionError('No credentials')))
            value = c.preview_snapshot(self.snapshot, 'complete_coverage')
        self.assertFalse(value['count_preview']['numeric_enabled'])
        self.assertEqual(c.p.missing.ADOPTED_POLICIES, {})

    def test_deterministic_public_count_preview(self):
        self.assertEqual(c._preview(self.fixture, 'per_language_90'), c._preview(self.fixture, 'per_language_90'))


if __name__ == '__main__':
    unittest.main()
