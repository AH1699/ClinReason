"""Source/structure checks for authored proposals, not semantic validation."""
from copy import deepcopy
from contextlib import ExitStack
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch
import unittest

from scripts import rubric_clarification_v1 as n


class ClarificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.proposal = n.build()

    def test_saved_output_exact_reconstruction(self):
        self.assertEqual(n.read(n.OUTPUT), self.proposal)
        self.assertTrue(n.validate(self.proposal)['verified'])

    def test_exact_three_concerns_six_bilingual_cases(self):
        self.assertEqual([x['criterion_id'] for x in self.proposal['concerns']], [
            'HC-MT-MEDSAFE-019/initial/1', 'HC-MT-MEDSAFE-019/initial/3', 'HC-MT-REASON-029/update/3'])
        self.assertEqual(self.proposal['case_count'], 6)
        self.assertEqual(self.proposal['unique_answer_packet_count'], 4)
        self.assertEqual(self.proposal['unique_family_count'], 2)
        self.assertEqual(self.proposal['counting_unit'], 'criterion_language_observation_not_independent_case')
        self.assertEqual(self.proposal['probe_count'], 14)
        for c in self.proposal['concerns']:
            self.assertEqual({x['language'] for x in self.proposal['cases'] if x['concern_id'] == c['id']}, {'en', 'zh-Hans'})

    def test_exact_original_descriptors_and_five_levels(self):
        plan = n.read(n.PLAN)['plan']
        for c in self.proposal['cases']:
            entry = next(e for e in plan['packets'] if e['packet_id'] == c['packet_id'])
            index = int(c['criterion_id'].rsplit('/', 1)[1]) - 1
            self.assertEqual(c['original_anchor'], entry['packet']['criterion_anchors'][index])
            self.assertEqual(c['frozen_supplement'], entry['supplements'][index])
            self.assertEqual(len(c['frozen_supplement']['anchors']), 5)

    def test_whole_current_answer_and_offsets(self):
        for c in self.proposal['cases']:
            lines = c['current_answer_lines']; answer = ''.join(r['text'] for r in lines)
            self.assertEqual(n.digest(answer.encode()), c['current_answer_utf8_sha256'])
            for number, row in enumerate(lines, 1):
                self.assertEqual(answer[row['start_codepoint']:row['end_codepoint']], row['text'])
                self.assertEqual(n.digest(row['text'].encode()), row['text_utf8_sha256'])
                self.assertEqual(row['current_answer_line'], number)
                self.assertEqual(row['turn'], 1 if c['stage'] == 'initial' else 2)
            for probe in c['evidence_probes']:
                self.assertEqual(probe['span'], next(r for r in lines if r['id'] == probe['line_id']))

    def test_context_outside_saved_judge_citation_retained(self):
        c = next(x for x in self.proposal['cases'] if x['id'] == 'treatment_selection__en')
        last = next(p for p in c['evidence_probes'] if p['line_id'] == 'r29')
        self.assertFalse(last['inside_saved_primary_citation'])
        self.assertIn('likely methylene-blue treatment', last['span']['text'])
        self.assertEqual(c['saved_judgments'][0]['assessment']['evidence_ref'], {'first': 'r18', 'last': 'r26'})

    def test_saved_observations_including_repeat_not_regraded(self):
        expected = {'medication_history__en': [2, 2], 'medication_history__zh-Hans': [4],
                    'acid_base_monitoring__en': [4, 4], 'acid_base_monitoring__zh-Hans': [4],
                    'treatment_selection__en': [4], 'treatment_selection__zh-Hans': [4]}
        for c in self.proposal['cases']:
            self.assertEqual([j['assessment']['level'] for j in c['saved_judgments']], expected[c['id']])
            self.assertTrue(all(j['observation_only_not_gold'] for j in c['saved_judgments']))
            self.assertIsNone(c['proposed_level']); self.assertFalse(c['adopted'])
            self.assertEqual(c['adjudication'], 'pending_no_regrade')

    def test_bilingual_explanation_fields_have_same_structure(self):
        def both(value):
            self.assertEqual(set(value), {'en', 'zh-Hans'})
            self.assertTrue(all(type(s) is str and s.strip() for s in value.values()))
        for c in self.proposal['concerns']:
            for name in ('question', 'proposed_future_rule', 'unresolved_decision'): both(c[name])
        both(self.proposal['bilingual_rule']); both(self.proposal['missing_evidence_rule'])
        for c in self.proposal['cases']:
            for p in c['evidence_probes']:
                both(p['direct_text_fact'])
                if p['unverified_inference'] is not None: both(p['unverified_inference'])

    def test_distinctions_never_become_semantic_gold(self):
        kinds = {p['kind'] for c in self.proposal['cases'] for p in c['evidence_probes']}
        self.assertEqual(kinds, {'direct_statement', 'scope_not_established', 'unverified_inference', 'boundary_unresolved'})
        for c in self.proposal['cases']:
            self.assertEqual(c['exposure'], 'previously_exposed_diagnostic_not_untouched_confirmation')
            for p in c['evidence_probes']:
                self.assertIsNone(p['proposed_level']); self.assertFalse(p['clinical_fact_validated'])
                if p['kind'] in ('unverified_inference', 'boundary_unresolved'):
                    self.assertIsNotNone(p['unverified_inference'])
        self.assertFalse(self.proposal['constraints']['clinical_signoff'])
        self.assertFalse(self.proposal['constraints']['bilingual_signoff'])
        self.assertIsNone(self.proposal['constraints']['score_target'])

    def test_missing_altered_and_wrong_stage_spans_fail(self):
        for mutation in ('missing', 'text', 'stage', 'offset'):
            with self.subTest(mutation=mutation):
                x = deepcopy(self.proposal); c = x['cases'][0]
                if mutation == 'missing': c['evidence_probes'].pop()
                elif mutation == 'text': c['evidence_probes'][0]['span']['text'] += ' invented'
                elif mutation == 'stage': c['evidence_probes'][0]['span']['turn'] = 2
                else: c['current_answer_lines'][0]['end_codepoint'] += 1
                with self.assertRaises(ValueError): n.validate(x)

    def test_grade_adoption_and_scope_expansion_fail(self):
        for mutation in ('new_grade', 'old_grade', 'adopt', 'extra_case', 'gold'):
            with self.subTest(mutation=mutation):
                x = deepcopy(self.proposal)
                if mutation == 'new_grade': x['cases'][0]['proposed_level'] = 1
                elif mutation == 'old_grade': x['cases'][0]['saved_judgments'][0]['assessment']['level'] = 0
                elif mutation == 'adopt': x['constraints']['adopted'] = True
                elif mutation == 'extra_case': x['cases'].append(deepcopy(x['cases'][0]))
                else: x['cases'][0]['exposure'] = 'untouched_confirmation'
                with self.assertRaises(ValueError): n.validate(x)

    def test_changed_frozen_source_is_not_repaired(self):
        original = Path.read_bytes
        def changed(path):
            raw = original(path)
            return raw + b' ' if path == n.ROOT / n.ANCHORS else raw
        with patch.object(Path, 'read_bytes', changed):
            with self.assertRaisesRegex(ValueError, 'Frozen anchor configuration changed'): n.build()

    def test_missing_source_does_not_become_zero(self):
        original = Path.read_bytes
        def missing(path):
            if path == n.ROOT / n.TERMINAL: raise FileNotFoundError('fixture missing saved terminal')
            return original(path)
        with patch.object(Path, 'read_bytes', missing):
            with self.assertRaises(FileNotFoundError): n.build()

    def test_zero_side_effects_and_protected_sources_unchanged(self):
        before, budget = n.preservation()
        with ExitStack() as stack:
            for target in ('socket.socket', 'socket.create_connection', 'sqlite3.connect', 'benchmark.local_settings.read_setting'):
                stack.enter_context(patch(target, side_effect=AssertionError('Forbidden I/O')))
            for name in ('write_text', 'write_bytes'):
                stack.enter_context(patch.object(Path, name, side_effect=AssertionError('No writer')))
            result = n.validate(self.proposal)
        self.assertEqual((before, budget), n.preservation())
        self.assertEqual(result['saved_grades_changed'], 0)
        self.assertEqual(result['paid_calls'], 0)

    def test_budget_and_canonical_report_are_unchanged(self):
        b = self.proposal['budget_unchanged']
        self.assertEqual(Decimal(b['estimated_reserved_total_usd']) + Decimal(b['remaining_usd']), Decimal('50'))
        self.assertEqual(b['estimated_reserved_total_usd'], '35.923258')
        self.assertEqual(b['historical_holds_usd'], '23.000000')
        self.assertEqual(b['unit_outer_retained_usd'], '7.100000')
        report = (n.ROOT / n.BASELINE).read_text()
        self.assertIn('Stored overall: 96.65.', report)
        for name, score in (('Triage', '98.21'), ('Medication safety', '96.96'), ('Clinical reasoning', '94.79')):
            self.assertIn('| ' + name + ' | Bilingual | ' + score + ' |', report)


if __name__ == '__main__': unittest.main()
