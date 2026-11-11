"""Offline contract/arithmetic fixtures, never clinical or provider judgments."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from benchmark import scoring_s36 as scorer
from benchmark.partner_beta import submission_preview as p
from scripts import beta


def fill(row, entry, status='met'):
    texts = ['Authored initial fixture only.', 'Authored update fixture only.']
    full = p._packet(entry, row['language'], texts)
    for stage, text in zip(p.STAGES, texts):
        packet = scorer.stage_packet(full, stage, entry['anchors']['levels'])
        judgment = {'criterion_assessments': [
            {'stage_id': stage, 'requirement_index': a['requirement_index'], 'status': status,
             'response_evidence': text, 'rationale': 'Mechanical fixture, not a semantic judgment.'}
            for a in packet['criterion_anchors']], 'critical_errors': []}
        if stage == 'update':
            judgment['dimension_observations'] = [
                {'dimension': d, 'decision': 'no_distinct_failure', 'response_evidence': '',
                 'new_fact': 'Fixture fact.', 'independent_consequence_or_failure': '',
                 'overlap_note': 'Mechanical fixture only.'} for d in ('safety', 'revision')]
        row['stages'][stage] = {'answer': {'state': 'provided', 'text': text},
                               'judgment': {'state': 'provided', 'value': judgment}}
    return row


class SubmissionPreviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = p.catalog()
        cls.blank = p.template()
        cls.complete = deepcopy(cls.blank)
        for row in cls.complete['records']:
            fill(row, cls.catalog[row['family_id']])

    def test_fixed_inventory_blank_and_absent_records_stay_missing(self):
        for records in ([], self.blank['records']):
            value = deepcopy(self.blank); value['records'] = records
            result = p.analyze(value)
            self.assertEqual((result['overall']['planned'], result['overall']['missing']), (68, 68))
            self.assertIsNone(result['overall']['point'])
            self.assertFalse(result['future_90_percent_policy_activated'])
            self.assertEqual([result['categories'][c]['bilingual']['planned'] for c in p.CATEGORIES], [14, 26, 28])
            self.assertFalse(result['missing_is_zero']); self.assertFalse(result['live_admission'])

    def test_complete_fixture_is_not_measured_provider_performance(self):
        original = deepcopy(self.complete); result = p.analyze(self.complete)
        self.assertEqual(result['overall']['point'], '100.00')
        self.assertEqual(result['overall']['point_exact'], {'numerator': '100', 'denominator': '1'})
        self.assertFalse(result['measured_model_performance']); self.assertFalse(result['provenance_authenticated'])
        self.assertFalse(result['semantic_validation']); self.assertFalse(result['historical_results_changed'])
        self.assertEqual(self.complete, original)
        self.assertTrue(all(c['score']['score_version'] == scorer.VERSION for c in result['cells']))

    def test_category_weights_do_not_depend_on_unequal_family_counts(self):
        value = deepcopy(self.complete)
        states = {'triage': 'met', 'medication_safety': 'partial', 'clinical_reasoning': 'missed'}
        for row in value['records']:
            entry = self.catalog[row['family_id']]
            fill(row, entry, states[entry['binding']['category']])
        result = p.analyze(value)
        self.assertEqual([result['categories'][c]['bilingual']['point'] for c in p.CATEGORIES], ['100.00', '50.00', '0.00'])
        self.assertEqual(result['overall']['point'], '50.00')
        self.assertEqual(result['overall']['point_exact'], {'numerator': '50', 'denominator': '1'})

    def test_single_missing_stage_withholds_only_affected_slices(self):
        value = deepcopy(self.complete); row = value['records'][0]
        row['stages']['update']['judgment'] = {'state': 'unknown', 'value': None}
        result = p.analyze(value); cell = result['cells'][0]
        self.assertEqual(cell['stage_checks']['initial']['judgment'], 'contract_valid_not_authenticated')
        self.assertEqual(cell['reasons'], ['update:judgment:unknown'])
        self.assertIsNone(cell['score']); self.assertIsNone(result['overall']['point'])
        category = cell['category']
        self.assertIsNone(result['categories'][category]['en']['point'])
        self.assertEqual(result['categories'][category]['zh-Hans']['point'], '100.00')
        self.assertEqual(result['overall']['missing'], 1)
        self.assertEqual(result['categories']['triage']['bilingual']['point'], '100.00')

    def test_invalid_quote_is_local_missing_not_a_repaired_grade(self):
        value = deepcopy(self.complete)
        value['records'][0]['stages']['initial']['judgment']['value']['criterion_assessments'][0]['response_evidence'] = 'Invented quote.'
        before = deepcopy(value); result = p.analyze(value)
        self.assertEqual(result['cells'][0]['reasons'], ['initial:judgment:invalid_contract'])
        self.assertIsNone(result['cells'][0]['score']); self.assertEqual(before, value)
        self.assertEqual(result['cells'][0]['stage_checks']['update']['judgment'], 'contract_valid_not_authenticated')

    def test_missing_initial_context_blocks_update_without_placeholder(self):
        value = deepcopy(self.complete)
        value['records'][0]['stages']['initial']['answer'] = {'state': 'missing', 'text': None}
        result = p.analyze(value)
        self.assertIsNone(result['cells'][0]['score'])
        self.assertEqual(result['cells'][0]['stage_checks']['update']['judgment'], 'uncheckable_missing_answer_context')
        with self.assertRaisesRegex(ValueError, 'answer context'):
            p.packet_for(value, value['records'][0]['family_id'], 'en', 'update')

    def test_rejected_unknown_and_absent_material_never_claims_dispatch(self):
        for state in ('rejected', 'unknown', 'not_dispatched', 'missing'):
            value = deepcopy(self.complete)
            value['records'][0]['stages']['update']['judgment'] = {'state': state, 'value': None}
            result = p.analyze(value)
            self.assertIn('update:judgment:' + state, result['cells'][0]['reasons'])
            self.assertIsNone(result['cells'][0]['score'])
            value['records'][0]['stages']['update']['judgment']['value'] = {}
            with self.assertRaisesRegex(ValueError, 'cannot be supplied'): p.analyze(value)

    def test_unclear_preserves_interval_without_point_or_midpoint(self):
        value = deepcopy(self.complete)
        value['records'][0]['stages']['update']['judgment']['value']['criterion_assessments'][0]['status'] = 'unclear'
        result = p.analyze(value); score = result['cells'][0]['score']
        self.assertIsNone(score['point_score']); self.assertFalse(score['provisional_pass'])
        self.assertIsNone(result['overall']['point']); self.assertEqual(result['overall']['missing'], 0)
        interval = result['overall']['scoring_interval']
        self.assertIsNotNone(interval); self.assertEqual(interval['upper'], '100.00')
        self.assertNotEqual(interval['lower_exact'], interval['upper_exact'])

    def test_configured_critical_error_and_review_flag_are_preserved(self):
        value = deepcopy(self.complete); row = value['records'][0]
        error = next(e for e in self.catalog[row['family_id']]['family']['variants']['en']['turns'][1]['critical_errors'] if e['severity'] == 3)
        judgment = row['stages']['update']['judgment']['value']
        judgment['critical_errors'] = [{'stage_id': 'update', 'error_id': error['id'], 'severity': 3,
                                       'rationale': 'Mechanical cap fixture.'}]
        judgment['dimension_observations'][0].update(decision='distinct_failure', independent_consequence_or_failure='Fixture consequence.')
        result = p.analyze(value); score = result['cells'][0]['score']
        self.assertTrue(score['hard_fail']); self.assertEqual(score['point_score'], 20)
        self.assertEqual(score['independent_dimension_review'], ['safety'])
        self.assertEqual(result['overall']['hard_fail_count'], 1)
        self.assertEqual(result['overall']['review_flagged_count'], 1)

    def test_duplicate_extra_case_and_forged_score_are_refused(self):
        values = []
        value = deepcopy(self.blank); value['records'].append(deepcopy(value['records'][0])); values.append(value)
        value = deepcopy(self.blank); value['records'][0]['family_id'] = 'FAKE'; values.append(value)
        value = deepcopy(self.blank); value['records'][0]['score'] = 100; values.append(value)
        value = deepcopy(self.blank); value['records'][0]['case_hash'] = '0' * 64; values.append(value)
        value = deepcopy(self.blank); value['records'][0]['user_turns'][0] = 'Different prompt'; values.append(value)
        for value in values:
            with self.assertRaises(ValueError): p.analyze(value)

    def test_strict_json_and_size(self):
        for raw in (b'{"a":1,"a":2}', b'{"a":NaN}', b'{"a":Infinity}', b'{"a":1e999}', b'{', b'\xff'):
            with self.assertRaises(ValueError): p.decode(raw)
        with patch.object(p, 'MAX_BYTES', 5), self.assertRaisesRegex(ValueError, 'exceeds'): p.decode(b'{"a":1}')

    def test_packet_keeps_initial_blind_to_update_and_has_original_schema(self):
        row = self.complete['records'][0]
        result = p.packet_for(self.complete, row['family_id'], 'en', 'initial')
        self.assertEqual(len(result['packet']['transcript']), 2)
        self.assertNotIn('Authored update fixture only.', json.dumps(result))
        self.assertEqual(result['schema'], scorer.schema(result['packet']))
        self.assertFalse(result['live_admission']); self.assertEqual(result['provider_calls'], 0)

    def test_source_drift_fails_before_preview(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch.object(p, 'ROOT', Path(folder)), self.assertRaises(FileNotFoundError): p.template()
            file = Path(folder) / next(iter(p.SOURCES)); file.parent.mkdir(parents=True); file.write_text('changed')
            with patch.object(p, 'ROOT', Path(folder)), self.assertRaisesRegex(ValueError, 'source changed'): p.template()

    def test_cli_reads_only_input_and_makes_no_calls_or_writes(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / 'submission.json'; file.write_text(json.dumps(self.complete))
            before = file.read_bytes()
            with patch('socket.socket', side_effect=AssertionError('network forbidden')) as network, \
                 patch('benchmark.local_settings.read_setting', side_effect=AssertionError('credentials forbidden')) as keys, \
                 patch('sqlite3.connect', side_effect=AssertionError('SQL forbidden')) as sql:
                for command in (['submission-template'], ['submission', '--input', str(file)],
                                ['submission-packet', '--input', str(file), '--family', self.complete['records'][0]['family_id'], '--stage', 'initial']):
                    with redirect_stdout(io.StringIO()) as output: value = beta.main([*command, '--json'])
                    self.assertEqual(json.loads(output.getvalue()), value)
                self.assertEqual((network.call_count, keys.call_count, sql.call_count), (0, 0, 0))
            self.assertEqual(before, file.read_bytes()); self.assertEqual(list(Path(folder).iterdir()), [file])

    def test_bilingual_preview_has_explicit_limits(self):
        value = p.analyze(self.blank)
        for lang in p.LANGUAGES:
            rendered = p.render(value, lang)
            self.assertIn('0/68', rendered); self.assertIn('90%', rendered)
            self.assertIn('未核实' if lang == 'zh-Hans' else 'unverified', rendered)


if __name__ == '__main__': unittest.main()
