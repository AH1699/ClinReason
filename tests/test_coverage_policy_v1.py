"""Future policy fixtures; existing measured results are only preservation evidence."""
from copy import deepcopy
from fractions import Fraction
import json
import unittest
from unittest.mock import patch

from benchmark.partner_beta import coverage_policy_v1 as c
from tests.test_missing_reporting_v1 import fixture

RESULTS = {}


def snapshot(run_id='future-fixture-a', planned=None, records=None, protocol=None):
    p, r, proto, _ = fixture()
    p = p if planned is None else planned
    r = r if records is None else records
    proto = proto if protocol is None else protocol
    binding = c.binding_template(run_id, p, proto, '1'*64, '2'*64)
    value = {'run_id': run_id, 'binding_sha256': c.m.policy_hash(binding), 'planned': deepcopy(p),
             'protocol': deepcopy(proto), 'measurement_sources_sha256': '1'*64, 'mapping_sha256': '2'*64,
             'records': [{**deepcopy(row), 'protocol': deepcopy(proto), 'origin_run_id': run_id,
                          'origin_binding_sha256': c.m.policy_hash(binding)} for row in r]}
    return value, binding


def exclude(value, cat, lang, count=1, *, stage='update', role='judge', reason='rejected'):
    selected = sorted((r for r in value['records'] if (r['category'], r['language']) == (cat, lang)),
                      key=lambda r: r['family_id'])[:count]
    for row in selected:
        row['stages'][stage][role] = reason; row['score'] = None


class CoveragePolicyTests(unittest.TestCase):
    def setUp(self):
        self.s, self.binding = snapshot()
        self.registry = {self.s['run_id']: self.binding}

    def report(self, value=None):
        with patch.object(c, 'resolve_future_binding', side_effect=lambda run: deepcopy(self.registry[run])):
            return c.report(self.s if value is None else value)

    def compare(self, left, right):
        with patch.object(c, 'resolve_future_binding', side_effect=lambda run: deepcopy(self.registry[run])):
            return c.compare(left, right)

    def test_no_historical_or_caller_flag_activation(self):
        with patch.object(c, 'sources', side_effect=AssertionError('No source I/O before bound run')):
            with self.assertRaises(PermissionError): c.report(self.s)
        forged = deepcopy(self.s); forged['fixture_only'] = True
        with self.assertRaises(ValueError): self.report(forged)
        self.assertEqual(c.m.ADOPTED_POLICIES, {})

    def test_explicit_adoption_binding_and_json_roundtrip(self):
        report = self.report(json.loads(json.dumps(self.s)))
        self.assertTrue(report['policy_adopted']); self.assertEqual(report['mode'], 'adopted_future_run')
        self.assertEqual(report['policy']['authority'], c.AUTHORITY)
        self.assertEqual(report['policy_sha256'], c.m.policy_hash(c.POLICY))
        self.assertEqual(report['original_plan_sha256'], c.m.policy_hash(self.s['planned']))
        self.assertFalse(report['policy']['historical_activation'])
        RESULTS['policy'] = c.POLICY; RESULTS['policy_sha256'] = c.POLICY_SHA256

    def test_exact_full_floors_and_large_integer_ceiling(self):
        floors = self.report()['floors']
        self.assertEqual(floors, {cat: {lang: n for lang in c.m.LANGUAGES}
            for cat, n in [('triage', 7), ('medication_safety', 12), ('clinical_reasoning', 13)]})
        n = 2**60+3
        self.assertEqual(c.ceiling_count(n, 9, 10), (9*n+9)//10)
        RESULTS['full_panel_floors'] = floors

    def test_each_of_six_boundaries_independently(self):
        for cat, n in [('triage', 7), ('medication_safety', 13), ('clinical_reasoning', 14)]:
            for lang in c.m.LANGUAGES:
                with self.subTest(cat=cat, lang=lang):
                    value = deepcopy(self.s); allowance = n-c.ceiling_count(n, 9, 10)
                    exclude(value, cat, lang, allowance)
                    self.assertIsNotNone(self.report(value)['overall'])
                    exclude(value, cat, lang, allowance+1)
                    report = self.report(value)
                    self.assertIsNone(report['overall']); self.assertIsNone(report['categories'][cat]['value'])
                    self.assertEqual(report['categories'][cat]['languages'][lang]['planned'], n)

    def test_no_pooled_language_or_global_gate(self):
        for cat in ('medication_safety', 'clinical_reasoning'):
            for lang in c.m.LANGUAGES: exclude(self.s, cat, lang)
        value = self.report(); self.assertEqual(value['complete'], 64)
        self.assertIsNotNone(value['overall']); self.assertIsNone(value['global_percentage_gate'])
        exclude(self.s, 'medication_safety', 'en', 2)
        self.assertIsNone(self.report()['categories']['medication_safety']['value'])

    def test_zero_observed_is_missing_not_zero_score(self):
        self.s['records'] = []; value = self.report()
        self.assertEqual((value['planned'], value['complete'], value['missing']), (68, 0, 68))
        self.assertIsNone(value['overall'])
        self.assertTrue(all(u['score'] is None and u['reasons'] == ['absent_record_delivery_not_inferred'] for u in value['units']))
        with self.assertRaises(ValueError): c.binding_template('empty', [], self.s['protocol'], '1'*64, '2'*64)

    def test_both_candidate_and_judge_stages_plus_stored_score_required(self):
        for stage in c.m.STAGES:
            for role in ('candidate', 'judge'):
                for reason in ('unknown', 'rejected', 'not_dispatched', 'dependency_blocked', 'absent_record'):
                    value = deepcopy(self.s); exclude(value, 'triage', 'en', stage=stage, role=role, reason=reason)
                    report = self.report(value)
                    self.assertIsNone(report['overall'])
                    self.assertIn(stage+':'+role+':'+reason, report['categories']['triage']['languages']['en']['missing_reasons'])
        self.s['records'][0]['score'] = None
        self.assertIn('absent_stored_score', self.report()['categories']['triage']['languages']['en']['missing_reasons'])

    def test_incomplete_with_fabricated_score_rejected(self):
        self.s['records'][0]['stages']['update']['judge'] = 'unknown'
        with self.assertRaises(ValueError): self.report()

    def test_small_three_requires_three_and_seventeen_of_eighteen_fails(self):
        p, r, proto, _ = fixture()
        keep = {x['family_id'] for x in p if int(x['family_id'].rsplit('-', 1)[1]) < 3}
        small, binding = snapshot('small-future', [x for x in p if x['family_id'] in keep],
                                  [x for x in r if x['family_id'] in keep], proto)
        self.registry['small-future'] = binding
        exclude(small, 'triage', 'zh-Hans')
        value = self.report(small); group = value['categories']['triage']['languages']['zh-Hans']
        self.assertEqual((value['planned'], value['complete']), (18, 17))
        self.assertEqual((group['planned'], group['minimum'], group['complete']), (3, 3, 2))
        self.assertIsNone(value['overall']); RESULTS['small_17_of_18_withheld'] = True

    def test_original_denominator_shrink_and_policy_source_tamper_denied(self):
        for field in ('planned', 'protocol', 'measurement_sources_sha256', 'mapping_sha256', 'binding_sha256'):
            value = deepcopy(self.s)
            if field == 'planned': value[field] = value[field][2:]
            elif field == 'protocol': value[field]['version'] = 'changed'
            else: value[field] = '0'*64
            with self.subTest(field=field), self.assertRaises(ValueError): self.report(value)
        with patch.object(c, 'sources', return_value={'changed': '0'*64}):
            with self.assertRaises(ValueError): self.report()

    def test_foreign_origin_extra_duplicate_case_or_mixed_protocol_denied(self):
        for fault in ('origin', 'binding', 'duplicate', 'case', 'protocol'):
            value = deepcopy(self.s)
            if fault == 'origin': value['records'][0]['origin_run_id'] = 'closed-historical'
            elif fault == 'binding': value['records'][0]['origin_binding_sha256'] = '0'*64
            elif fault == 'duplicate': value['records'].append(deepcopy(value['records'][0]))
            elif fault == 'case': value['records'][0]['case_hash'] = 'different'
            else: value['records'][0]['protocol']['version'] = 'different'
            with self.subTest(fault=fault), self.assertRaises(ValueError): self.report(value)

    def test_all_complete_unchanged_vs_original_arithmetic(self):
        for index, row in enumerate(self.s['records']):
            score = index % 101; row['score'].update(point_score=score, criterion_score_interval=[score, score])
        value = self.report()
        old = c.m.preview(self.s['planned'], self.s['records'], self.s['protocol'], self.binding['config'], fixture_only=True)
        self.assertEqual(value['overall'], old['overall'])
        for cat in c.m.CATEGORIES: self.assertEqual(value['categories'][cat]['value'], old['categories'][cat]['value'])

    def test_equal_languages_and_categories_not_pooled(self):
        exclude(self.s, 'medication_safety', 'en')
        for row in self.s['records']:
            if row['score']:
                score = (100 if row['language'] == 'en' else 0) if row['category'] == 'medication_safety' else 20
                row['score'].update(point_score=score, criterion_score_interval=[score, score])
        value = self.report()
        self.assertEqual(value['categories']['medication_safety']['value']['point_exact'], c.m.exact(Fraction(50)))
        self.assertEqual(value['overall']['point_exact'], c.m.exact(Fraction(30)))

    def test_intervals_preserved_without_midpoint_or_dropping(self):
        self.s['records'][0]['score'].update(point_score=None, criterion_score_interval=[20, 100])
        value = self.report(); group = value['categories']['triage']['languages']['en']
        self.assertEqual((group['complete'], group['interval_only']), (7, 1))
        self.assertEqual(group['value']['lower_exact'], c.m.exact(Fraction(500, 7)))
        self.assertEqual(group['value']['upper_exact'], c.m.exact(Fraction(580, 7)))
        self.assertIsNone(value['overall']['point_exact']); self.assertEqual(value['overall']['kind'], 'scoring_interval')
        for row in self.s['records']: row['score'].update(point_score=None, criterion_score_interval=[20, 100])
        self.assertEqual(self.report()['overall']['lower_exact'], c.m.exact(Fraction(20)))

    def test_critical_flags_and_actual_zero_preserved(self):
        self.s['records'][0]['score'].update(point_score=0, criterion_score_interval=[0, 0], hard_fail=True,
                                           independent_dimension_review=['safety'])
        value = self.report()['categories']['triage']['languages']['en']
        self.assertEqual((value['complete'], value['hard_fail_count'], value['review_flagged_count']), (7, 1, 1))
        self.assertEqual(value['value']['point_exact'], c.m.exact(Fraction(480, 7)))

    def test_saved_lexical_overlap_sixty_six_fails_original_thirteen(self):
        saved = json.loads((c.ROOT/'data/audit/coverage_sensitivity_v1_readout.json').read_text())
        case = saved['mechanical_examples']['asymmetric_overlap']
        planned = [{key: row[key] for key in ('family_id', 'language', 'category', 'case_hash')}
                   for row in case['original_left']['missing_inventory']]
        # Reproduce the saved identity-only mechanical scenario, not measured grades.
        template = fixture()[1][0]
        records = [{**deepcopy(template), **row} for row in planned]
        left, lb = snapshot('lexical-left', planned, records)
        right, rb = snapshot('lexical-right', planned, records)
        self.registry.update({'lexical-left': lb, 'lexical-right': rb})
        for value, key in ((left, 'left_scenario_excluded_ids'), (right, 'right_scenario_excluded_ids')):
            ids = {tuple(x) for x in case[key]}
            value['records'] = [r for r in value['records'] if (r['family_id'], r['language']) not in ids]
        result = self.compare(left, right)
        self.assertEqual((result['left_complete'], result['right_complete'], result['common_complete']), (67, 67, 66))
        group = result['left_common']['categories']['medication_safety']['languages']['en']
        self.assertEqual((group['planned'], group['minimum'], group['complete']), (13, 12, 11))
        self.assertFalse(result['comparison_eligible']); self.assertIsNone(result['overall_difference'])
        self.assertEqual((result['left_unmatched_complete'], result['right_unmatched_complete']), (1, 1))
        self.assertEqual(result['left_original']['missing'], 1)
        self.assertIsNone(result['ranking'])
        RESULTS['lexical_overlap'] = {'left': 67, 'right': 67, 'common': 66, 'medication_english': group,
                                      'eligible': False, 'fixture_only': True}

    def test_comparison_protocol_source_or_plan_mismatch_denied(self):
        for fault in ('protocol', 'source', 'mapping', 'plan'):
            other = deepcopy(self.s); other['run_id'] = 'other-'+fault
            if fault == 'protocol': other['protocol']['judge_settings_sha256'] = 'changed'
            if fault == 'source': other['measurement_sources_sha256'] = '3'*64
            if fault == 'mapping': other['mapping_sha256'] = '4'*64
            if fault == 'plan':
                other['planned'] = [r for r in other['planned'] if r['family_id'] != 'triage-0']
                other['records'] = [r for r in other['records'] if r['family_id'] != 'triage-0']
            binding = c.binding_template(other['run_id'], other['planned'], other['protocol'],
                                         other['measurement_sources_sha256'], other['mapping_sha256'])
            other['binding_sha256'] = c.m.policy_hash(binding)
            for row in other['records']:
                row.update(protocol=deepcopy(other['protocol']), origin_run_id=other['run_id'], origin_binding_sha256=other['binding_sha256'])
            self.registry[other['run_id']] = binding
            with self.subTest(fault=fault), self.assertRaises(ValueError): self.compare(self.s, other)

    def test_comparison_same_protocol_different_models_bounds_not_midpoints(self):
        proto = {**self.s['protocol'], 'candidate_model': 'second-model'}
        other, binding = snapshot('second-model-future', protocol=proto); self.registry[other['run_id']] = binding
        for row in self.s['records']: row['score'].update(point_score=None, criterion_score_interval=[20, 100])
        result = self.compare(self.s, other)
        self.assertTrue(result['comparison_eligible']); self.assertEqual(result['common_complete'], 68)
        diff = result['overall_difference']
        self.assertEqual((diff['lower_exact'], diff['upper_exact']), (c.m.exact(Fraction(-60)), c.m.exact(Fraction(20))))
        self.assertIsNone(diff['point_exact']); self.assertIsNone(result['ranking'])

    def test_historical_current_withheld_and_inputs_unchanged(self):
        before = deepcopy((self.s, self.binding)); self.report(); self.assertEqual(before, (self.s, self.binding))
        old = json.loads((c.ROOT/'data/audit/saved_extension_report_v2_readout.json').read_text())
        self.assertEqual((old['cumulative']['planned_conversations'], old['cumulative']['complete_conversations']), (18, 17))
        self.assertIsNone(old['cumulative']['overall']['gemini']['point'])
        self.assertIsNone(old['cumulative']['categories']['triage']['gemini']['point'])
        self.assertFalse(old['coverage_policy_adopted']); self.assertEqual(c.m.ADOPTED_POLICIES, {})


if __name__ == '__main__': unittest.main()
