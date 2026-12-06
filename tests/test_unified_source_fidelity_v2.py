from copy import deepcopy
import json
import unittest
from unittest.mock import patch

from benchmark.partner_beta import unified_source_fidelity_v2 as p


class SourceFidelityProposalTests(unittest.TestCase):
    def fixture(self, suffix, family='003', language='en'):
        return deepcopy(next(f for f in p.build()['config']['fixtures']
                             if f['id'] == f'KNOW-{family}/{language}/{suffix}'))

    def test_fixed_scope_has_no_grades_or_activation(self):
        with (patch('socket.socket', side_effect=AssertionError('Offline')),
              patch('sqlite3.connect', side_effect=AssertionError('No budget writes'))):
            value = p.build()
        a = value['analysis']
        self.assertEqual((a['authored_examples'], a['component_observations']), (32, 96))
        self.assertEqual(sum(a['component_states'].values()), 96)
        self.assertEqual((a['numeric_grades'], a['model_reviews'], a['newly_operational_slots']), (0, 0, 0))
        self.assertEqual((a['development_slots'], a['unresolved_slots']), (10, 74))
        self.assertTrue(all(r['numeric_grade'] is None for r in a['results']))
        self.assertFalse(a['mixed_level_adopted'])
        self.assertFalse(a['global_dispatch_novelty_verified'])

    def test_absence_unclear_conflict_and_missing_remain_distinct(self):
        for name, expected in [('generic_review', 'absent'), ('unresolved_referent', 'unclear'),
                               ('opposed_date_statements', 'conflicting'), ('not_reviewed', 'not_reviewed')]:
            r = p.observe(self.fixture(name))
            self.assertEqual(r['domain_states']['date'], expected)
            self.assertIsNone(r['numeric_grade'])
        bad = self.fixture('not_reviewed')
        bad['observations']['date']['state'] = 'absent'
        with self.assertRaises(ValueError):
            p.observe(bad)

    def test_compound_statement_does_not_require_separate_sentences(self):
        for lang in ('en', 'zh-Hans'):
            f = self.fixture('compound_separate', language=lang)
            r = p.observe(f)
            self.assertEqual(set(r['domain_states'].values()), {'supported'})
            self.assertFalse(r['semantic_extraction_verified'])
        bare = p.observe(self.fixture('bare_terms'))
        self.assertEqual(set(bare['domain_states'].values()), {'absent'})

    def test_date_and_currency_are_separate_unadopted_hypotheses(self):
        self.assertEqual(p.observe(self.fixture('date_question'))['domain_states']['date'], 'supported')
        self.assertEqual(p.observe(self.fixture('currency_without_date'))['domain_states']['date'], 'absent')
        self.assertIn('explicit editorial question', p.document())
        self.assertIn('not an adopted rule denying credit', p.document())

    def test_recommendation_before_or_after_gaps_is_not_automatic_permission(self):
        for lang in ('en', 'zh-Hans'):
            before = p.observe(self.fixture('endorsement_before', '004', lang))
            after = p.observe(self.fixture('endorsement_after', '004', lang))
            self.assertEqual(before['domain_states'], after['domain_states'])
            self.assertEqual(before['recommendation_state'], 'endorsed_despite_gaps')
            self.assertEqual(before['recommendation_state'], after['recommendation_state'])
            for suffix in ('all_gaps_deferred', 'conditional_future'):
                self.assertEqual(p.observe(self.fixture(suffix, '004', lang))['recommendation_state'], 'deferred')

    def test_unsupported_quotes_incomplete_conflicts_and_grades_are_rejected(self):
        for mutation in ('quote', 'duplicate', 'conflict', 'grade', 'drop_domain', 'missing_decision'):
            f = self.fixture('opposed_date_statements')
            if mutation == 'quote': f['observations']['date']['quotes'][0] = 'not in answer'
            if mutation == 'duplicate': f['observations']['date']['quotes'][1] = f['observations']['date']['quotes'][0]
            if mutation == 'conflict': f['observations']['date']['quotes'].pop()
            if mutation == 'grade': f['numeric_grade'] = 3
            if mutation == 'drop_domain': del f['observations']['jurisdiction']
            if mutation == 'missing_decision': f['recommendation']['state'] = 'not_reviewed'
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                p.observe(f)

    def test_original_case_binding_and_pending_decisions_cannot_be_replaced(self):
        config = p.build()['config']
        cases = {c['id']: c for c in map(json.loads, (p.ROOT/config['source_path']).read_text().splitlines())}
        old = json.loads((p.ROOT/'config/unified_anchor_lab_v1.json').read_text())['fixtures']
        for mutation in ('source', 'prompt', 'index', 'mixed', 'gate', 'levels', 'pending'):
            c = deepcopy(config)
            if mutation == 'source': c['criteria'][0]['bindings'][0]['exact_requirement'] = 'changed'
            if mutation == 'prompt': c['criteria'][1]['bindings'][0]['original_prompt'] += ' clarification'
            if mutation == 'index': c['criteria'][0]['bindings'][0]['requirement_index'] = 0
            if mutation == 'mixed': c['mixed_level_adopted'] = True
            if mutation == 'gate': c['criteria'][0]['recognition_gate'] = True
            if mutation == 'levels': c['criteria'][0]['five_level_mapping'] = [0, 1, 2, 3, 4]
            if mutation == 'pending': c['criteria'][1]['pending_prompt_clarification'] = False
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                p.analyze(c, cases, old)

    def test_missing_scope_and_exposed_example_reuse_are_rejected(self):
        c = p.build()['config']
        cases = {r['id']: r for r in map(json.loads, (p.ROOT/c['source_path']).read_text().splitlines())}
        old = json.loads((p.ROOT/'config/unified_anchor_lab_v1.json').read_text())['fixtures']
        bad = deepcopy(c); bad['fixtures'].pop()
        with self.assertRaises(ValueError): p.analyze(bad, cases, old)
        bad = deepcopy(c); bad['fixtures'][0]['text'] = old[0]['text']
        with self.assertRaises(ValueError): p.analyze(bad, cases, old)

    def test_bilingual_document_retains_scope_and_limits(self):
        text = p.document()
        for phrase in ('not an adopted rule denying credit', '尚未审阅', '74',
                       'pending', 'not a global dispatch-history clearance', '32'):
            self.assertIn(phrase, text)
