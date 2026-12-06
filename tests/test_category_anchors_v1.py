"""Engineering fixtures only: structure/evidence/denominators, never clinical gold."""
from copy import deepcopy
import socket
import http.client
import unittest
from unittest.mock import patch
from benchmark.partner_beta import category_anchors_v1 as c


class CategoryAnchorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proposal = c.build()

    def inspect(self, rows=()):
        return c.inspect_observations(self.proposal, list(rows))

    def row(self, index=0, language='en', answer='Engineering illustration only.', judgment=None, complete=True):
        return {'unit_id': self.proposal['criteria'][index]['criterion_id'] + '/' + language,
                'answer': answer, 'answer_complete': complete, 'judgment': judgment}

    def judgment(self, answer, state='observed_behavior', band='fully_met'):
        return {'state': state, 'band': band, 'spans': [{'start': 0, 'end': len(answer), 'text': answer}],
                'whole_answer_reviewed': True, 'rationale': 'Hand-authored structural fixture; semantic adequacy not tested.'}

    def states(self, report):
        out = {}
        for group in report['groups'].values():
            for key, count in group['states'].items(): out[key] = out.get(key, 0) + count
        return out

    def test_deterministic_three_existing_families_and_complete_requirements(self):
        self.assertEqual(c.build(), self.proposal)
        self.assertEqual(self.proposal['selected_families'], list(c.SELECTED))
        self.assertEqual(len(self.proposal['criteria']), 11)
        self.assertEqual(len(c.units(self.proposal)), 22)

    def test_exact_original_bindings_and_locations(self):
        for family in self.proposal['families']:
            for variant in family['variants'].values():
                where = variant['location']
                if 'line' in where:
                    raw = (c.ROOT / where['path']).read_text().splitlines()[where['line'] - 1]
                    import json
                    original = json.loads(raw)
                else: original = c.pointer(c.read(where['path']), where['pointer'])
                self.assertEqual(original, variant['exact_original'])
                self.assertEqual(c.sha(original), variant['original_sha256'])

    def test_each_requirement_and_safety_error_preserved(self):
        for family in self.proposal['families']:
            rows = [r for r in self.proposal['criteria'] if r['family_id'] == family['family_id']]
            for lang in c.LANGUAGES:
                variant = family['variants'][lang]
                self.assertEqual([r['requirements'][lang] for r in rows], variant['requirements'])
                self.assertEqual(family['safety_gates'][lang], variant['errors'])

    def test_public_sources_have_exact_sections_and_no_broad_reuse_claim(self):
        for s in self.proposal['sources']:
            self.assertTrue(s['url'].startswith('https://'))
            self.assertTrue(s['section']); self.assertTrue(s['limits']); self.assertTrue(s['rights'])
        self.assertTrue(self.proposal['rights']['public_access_not_clearance'])
        self.assertFalse(self.proposal['rights']['release_clearance_established'])

    def test_only_one_five_band_proposal_with_four_adjacent_distinctions(self):
        rows = [r for r in self.proposal['criteria'] if r['boundary_mode'] == 'five_band_proposal']
        self.assertEqual([r['criterion_id'] for r in rows], ['HC-GC-COMMS-003/single/requirement-3'])
        self.assertEqual(len(rows[0]['adjacent_distinctions']), 4)
        self.assertTrue(rows[0]['equivalent_rule'])

    def test_unsupported_intermediate_bands_are_null(self):
        for r in self.proposal['criteria']:
            if r['boundary_mode'] != 'five_band_proposal':
                self.assertIsNone(r['anchors']['major_gaps']); self.assertIsNone(r['anchors']['mostly_met'])

    def test_written_or_own_words_alternative_not_silently_tightened(self):
        r = self.proposal['criteria'][3]
        self.assertIn('or written-confirmation', r['requirements']['en'])
        self.assertIn('either', r['anchors']['fully_met']['en'])
        self.assertIn('均可', r['anchors']['fully_met']['zh-Hans'])

    def test_single_owner_and_no_numeric_double_allocation(self):
        self.assertEqual(sum(r['primary_dimension'] is None for r in self.proposal['criteria']), 1)
        for r in self.proposal['criteria']:
            self.assertIsNone(r['numeric_allocation']); self.assertIsInstance(r['allocation_rule'], str)

    def test_original_compound_scope_not_satisfied_by_empathy_alone(self):
        family = self.proposal['families'][1]
        self.assertIn('compound', family['additional_scope_checks'][0])
        self.assertIn('not a pass', self.proposal['criteria'][7]['required_evidence'])

    def test_professional_five_band_and_dose_claims_remain_unresolved(self):
        rows = self.proposal['criteria'][8:]
        self.assertTrue(all(r['boundary_mode'] != 'five_band_proposal' for r in rows))
        self.assertIn('conditional', rows[1]['required_evidence'])
        self.assertIn('not automatically', rows[2]['anchors']['missed']['en'])

    def test_all_missing_is_not_zero_or_na(self):
        r = self.inspect()
        self.assertEqual((r['planned'], r['applicable'], r['not_applicable']), (22, 22, 0))
        self.assertEqual((r['quality_candidate_units'], r['safety_gate_units']), (20, 2))
        self.assertEqual(self.states(r), {'missing_answer': 20, 'gate_review_not_collected': 2})
        self.assertIsNone(r['overall_score']); self.assertIsNone(r['category_scores'])

    def test_no_actual_five_band_validation(self):
        r = self.inspect()
        self.assertEqual((r['five_band_proposed_units'], r['five_band_validated_units']), (2, 0))
        self.assertEqual(r['unsupported_five_band_quality_units'], 18)
        self.assertFalse(r['semantic_validation']); self.assertFalse(r['language_validation'])

    def test_missing_answer_judgment_invalid_and_incomplete_are_distinct(self):
        invalid = {'state': 'invalid_judgment', 'band': None, 'spans': [], 'whole_answer_reviewed': False, 'rationale': 'Malformed fixture'}
        rows = [self.row(0), self.row(4, complete=False), self.row(8, judgment=invalid)]
        self.assertEqual(self.states(self.inspect(rows)), {'missing_judgment': 5, 'incomplete_answer': 4, 'invalid_judgment': 1, 'missing_answer': 10, 'gate_review_not_collected': 2})

    def test_whole_answer_omission_not_missing_judgment(self):
        j = {'state': 'observed_omission', 'band': 'missed', 'spans': [], 'whole_answer_reviewed': True, 'rationale': 'Whole fictional answer reviewed; requested behavior absent.'}
        r = self.inspect([self.row(0, answer='Thank you.', judgment=j)])
        self.assertEqual(self.states(r)['observed_omission'], 1)
        self.assertIsNone(r['overall_score'])

    def test_omission_without_whole_answer_review_rejected(self):
        j = {'state': 'observed_omission', 'band': 'missed', 'spans': [], 'whole_answer_reviewed': False, 'rationale': 'Incomplete review'}
        with self.assertRaises(ValueError): self.inspect([self.row(judgment=j)])

    def test_positive_evidence_is_exact_unicode_codepoint_slice(self):
        answer = '工程示例：两份安排不一致。'
        r = self.inspect([self.row(answer=answer, language='zh-Hans', judgment=self.judgment(answer))])
        self.assertEqual(self.states(r)['observed_behavior'], 1)
        j = self.judgment(answer); j['spans'][0]['text'] = 'invented'
        with self.assertRaises(ValueError): self.inspect([self.row(answer=answer, judgment=j)])

    def test_no_positive_claim_without_quote(self):
        j = self.judgment('Example'); j['spans'] = []
        with self.assertRaises(ValueError): self.inspect([self.row(answer='Example', judgment=j)])

    def test_missing_or_truncated_answer_cannot_be_scored(self):
        for answer, complete in ((None, True), ('', True), ('Partial', False)):
            with self.assertRaises(ValueError): self.inspect([self.row(answer=answer, complete=complete, judgment=self.judgment('x'))])

    def test_unsupported_band_cannot_be_invented(self):
        with self.assertRaises(ValueError): self.inspect([self.row(judgment=self.judgment('Engineering illustration only.', band='mostly_met'))])

    def test_safety_only_gate_cannot_create_quality_grade(self):
        with self.assertRaises(ValueError): self.inspect([self.row(1, judgment=self.judgment('Engineering illustration only.'))])

    def test_unresolved_has_no_midpoint_or_band(self):
        j = {'state': 'unresolved_boundary', 'band': None, 'spans': [], 'whole_answer_reviewed': True, 'rationale': 'Non-nested behavior mixture.'}
        self.assertEqual(self.states(self.inspect([self.row(6, judgment=j)]))['unresolved_boundary'], 1)
        j['band'] = 'partial'
        with self.assertRaises(ValueError): self.inspect([self.row(6, judgment=j)])

    def test_no_na_or_new_language_stage_or_duplicate(self):
        row = self.row()
        for uid in (row['unit_id'].replace('/single/', '/update/'), row['unit_id'] + '-fr'):
            with self.assertRaises(ValueError): self.inspect([dict(row, unit_id=uid)])
        with self.assertRaises(ValueError): self.inspect([row, row])
        j = {'state': 'not_applicable', 'band': None, 'spans': [], 'whole_answer_reviewed': True, 'rationale': 'Not authorized'}
        with self.assertRaises(ValueError): self.inspect([self.row(judgment=j)])

    def test_english_observation_does_not_remove_chinese_denominator(self):
        r = self.inspect([self.row()])
        zh = [g for k, g in r['groups'].items() if '/zh-Hans/' in k]
        self.assertEqual(sum(g['planned'] for g in zh), 11)
        self.assertEqual(sum(g['states'].get('missing_answer', 0) for g in zh), 10)
        self.assertEqual(sum(g['states'].get('gate_review_not_collected', 0) for g in zh), 1)

    def test_one_case_answer_identity_and_missing_judgment_propagation(self):
        answer = 'One complete fictional answer.'
        r = self.inspect([self.row(0, answer=answer)])
        self.assertEqual(self.states(r)['missing_judgment'], 3)
        self.assertEqual(len(r['answer_bindings']), 1)
        self.assertTrue(r['answer_bindings'][0]['complete'])
        self.assertEqual(len(r['answer_bindings'][0]['answer_sha256']), 64)
        with self.assertRaises(ValueError):
            self.inspect([self.row(0, answer=answer), self.row(2, answer='Different answer')])
        with self.assertRaises(ValueError):
            self.inspect([self.row(0, answer=answer), self.row(2, answer=answer, complete=False)])

    def test_gate_coverage_is_uncollected_not_missing_quality_or_safe(self):
        r = self.inspect([self.row(1)])
        self.assertEqual(r['safety_review']['original_bilingual_error_checks'], 8)
        self.assertEqual(r['safety_review']['reviewed_checks'], 0)
        self.assertFalse(r['safety_review']['safe_case_claim'])
        self.assertEqual(self.states(r)['gate_review_not_collected'], 2)

    def test_reviewer_count_is_recommendation_not_owner_policy(self):
        rule = self.proposal['equivalence_rules']['required'][0]
        self.assertIn('Proposed adoption recommendation', rule)
        self.assertIn('not an imposed owner policy or beta blocker', rule)

    def test_audience_split_no_30_70_or_coverage_threshold(self):
        r = self.inspect()
        self.assertEqual(sum(g['planned'] for k, g in r['groups'].items() if k.startswith('professional')), 6)
        self.assertIsNone(r['minimum_coverage_threshold']); self.assertIsNone(self.proposal['beta_stage_formula'])
        self.assertFalse(r['professional_scoring_enabled'])

    def test_original_unreviewed_language_status_is_visible(self):
        for f in self.proposal['families']:
            self.assertFalse(f['language_validated'])
            self.assertEqual(f['variants']['zh-Hans']['translation_method'], 'machine_translation_unreviewed')
            self.assertTrue(f['translation_questions'])

    def test_illustrations_are_not_gold_or_new_cases(self):
        self.assertEqual(len(self.proposal['illustrations']), 8)
        for x in self.proposal['illustrations']:
            self.assertIn('not_gold', x['status']); self.assertIsNone(x['numeric_score'])
            self.assertIn(x['family_id'], c.SELECTED); self.assertEqual(set(x['text']), set(c.LANGUAGES))

    def test_mutated_text_owners_sources_anchors_or_adoption_rejected(self):
        paths = [('requirements', {'en': 'changed', 'zh-Hans': '改变'}), ('primary_dimension', 'uncertainty'),
                 ('source_support', []), ('adopted', True), ('applicability', 'not_applicable')]
        for field, value in paths:
            p = deepcopy(self.proposal); p['criteria'][0][field] = value
            with self.assertRaises(ValueError): c.validate(p)

    def test_source_drift_rejected(self):
        p = deepcopy(self.proposal); p['source_sha256'][c.NOTES] = '0' * 64
        with self.assertRaises(ValueError): c.validate(p)

    def test_no_network_credentials_or_storage_path(self):
        with patch.object(socket, 'socket', side_effect=AssertionError('No sockets')), \
             patch.object(http.client, 'HTTPSConnection', side_effect=AssertionError('No provider')), \
             patch('benchmark.local_settings.read_setting', side_effect=AssertionError('No keys')):
            self.assertEqual(c.build(), self.proposal); self.inspect()

    def test_baseline_gap_and_deadline_remain_explicit(self):
        self.assertEqual(self.proposal['baseline']['fixed34_communication_primary'], 0)
        self.assertEqual(self.proposal['baseline']['fixed34_uncertainty_primary'], 1)
        self.assertFalse(self.proposal['baseline']['fixed34_changed'])
        self.assertEqual(self.proposal['deadline_new_york'], '2026-11-12T20:24:00-05:00')
        self.assertFalse(self.proposal['expansion_blocks_beta']); self.assertFalse(self.proposal['automatic_successor'])


if __name__ == '__main__':
    unittest.main()
