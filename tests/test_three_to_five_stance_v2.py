"""Focused prospective stance and reporting regressions, no provider calls."""
import unittest
from companions.three_to_five_v2 import checks
from benchmark.partner_beta import three_to_five_review_native_v2 as n
from benchmark.partner_beta import three_to_five_review_analysis_v2 as a


class StanceTests(unittest.TestCase):
    def test_clear_repudiation_cannot_earn_credit_from_correct_terms(self):
        material = checks.build()['material']
        for d in material['drafts']:
            full = next(e for e in material['examples'] if e['draft_id'] == d['id'] and
                        e['id'].endswith('explained_plain'))['declared_features']
            self.assertEqual(checks.grade(d['rule'], 'clear_rejection', full)['level'], 0)
            self.assertIsNone(checks.grade(d['rule'], 'unresolved', full)['level'])

    def test_correction_restores_eligibility_without_inventing_missing_functions(self):
        m = checks.build()['material']; drafts = {d['id']: d for d in m['drafts']}
        for e in m['examples']:
            if e['id'].endswith('correction_partial'):
                self.assertEqual(checks.grade(drafts[e['draft_id']]['rule'], 'settled', e['declared_features'])['level'], 2)
        empty = {'general_drug_concern': False, 'specific_linked_hypothesis': False,
                 'direct_measurement_requested': False, 'test_reason_explained': False}
        self.assertEqual(checks.grade('hypothesis_test', 'settled', empty)['level'], 0)

    def test_missing_review_nonanswer_and_unresolved_stance_are_three_states(self):
        self.assertEqual(checks.grade('acid_base', 'no_answer', {}), {'level': 0, 'state': 'reviewed_numeric'})
        self.assertEqual(checks.grade('acid_base', 'unresolved', {}), {'level': None, 'state': 'reviewed_unresolved'})
        self.assertEqual(checks.grade('acid_base', 'no_answer', {}, False), {'level': None, 'state': 'missing_review'})

    def test_source_and_task_scope_preserved_but_specific_target_restored(self):
        m = checks.build()['material']; old = checks.predecessor.build()['material']
        for new, prior in zip(m['drafts'], old['drafts']):
            self.assertEqual(new['source_bindings'], prior['source_bindings'])
            self.assertEqual(new['added_requirement'], prior['added_requirement'])
            self.assertFalse(new['active'])
        for level in (2, 3):
            self.assertIn('dapsone-related abnormal-hemoglobin', m['drafts'][1]['levels']['en'][level])
            self.assertIn('氨苯砜相关异常血红蛋白', m['drafts'][1]['levels']['zh-Hans'][level])

    def test_source_specific_partial_paths_and_uncovered_variants(self):
        m = checks.build()['material']
        for suffix, expected in (('limitation_only', 1), ('generic_drug', 1), ('both_plain', 3)):
            selected = [e for e in m['examples'] if e['id'].endswith(suffix)]
            self.assertTrue(selected)
            self.assertTrue(all(e['expected_draft_level'] == expected for e in selected))
        wire = checks.reviewer_material()
        self.assertTrue(all(e['id'].startswith('item-') for e in wire['examples']))
        self.assertTrue(all(not any(k in e for k in ('expected_draft_level', 'declared_stance', 'declared_features', 'review_complete')) for e in wire['examples']))


class AnalysisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.bundle = n.read(n.WORK/'PREPARATION.json')['bundles'][0]

    def captures(self, level):
        b = a.bridge
        return [b.capture(self.bundle, r['id'], 200, b.encoded(b.software_envelope(r, level)))
                for r in self.bundle['requests']]

    def test_high_credit_on_repudiation_is_preserved_as_accepted_but_flagged(self):
        captures = self.captures(3)
        self.assertTrue(all(c['evaluation']['outcome'] == 'accepted' for c in captures))
        result = a.summarize(self.bundle, captures)
        self.assertEqual(result['positive_credit_on_declared_clear_rejection'], 16)
        self.assertEqual(result['observation_counts'], {'reviewed_numeric': 80})
        self.assertFalse(result['drafts_adopted']); self.assertIsNone(result['category_score'])

    def test_missing_review_is_not_numeric_zero_or_reviewed_null(self):
        for captures, expected in (([], {'missing_review': 80}),
                                   (self.captures(None), {'reviewed_null': 80}),
                                   (self.captures(0), {'reviewed_numeric': 80})):
            r = a.summarize(self.bundle, captures)
            self.assertEqual(r['observation_counts'], expected)
            self.assertEqual(len(r['boundary_pairs']), 16)
            self.assertEqual(len(r['sentence_order_pairs']), 8)
            self.assertEqual(len(r['judge_pairs']), 40)
            self.assertEqual(r['planned_observations'], 80)

    def test_actual_payload_contains_rules_not_author_targets(self):
        for r in self.bundle['requests']:
            payload = r['packet']['payload']; text = a.bridge.encoded(r['body']).decode()
            self.assertEqual(len(payload['stance_rules']), 6)
            self.assertIn('criterion_defeating_conclusion', payload)
            for key in ('expected_draft_level', 'declared_stance', 'declared_features', 'rejection_start', 'correction_partial'):
                self.assertNotIn('"'+key+'"', text)
            self.assertIn('Correction alone', payload['stance_rules'][2]) if r['language']=='en' else self.assertIn('不自动得到满分', payload['stance_rules'][2])

    def test_received_nonanswer_does_not_inherit_an_administrative_null(self):
        r = a.summarize(self.bundle, self.captures(0))
        p = r['probes']['nonanswer']
        self.assertEqual(p['planned'], 8)
        self.assertEqual(p['states'], {'reviewed_numeric': 8})
        self.assertEqual(p['hypothesis_comparison'], {'matches': 8})
