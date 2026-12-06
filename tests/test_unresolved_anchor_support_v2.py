"""Finite source/identity/support checks; never a clinical semantic test."""
from contextlib import ExitStack
from copy import deepcopy
import unittest
from unittest.mock import patch

from benchmark.partner_beta import unresolved_anchor_support_v2 as a

RESULTS = {}


class UnresolvedAnchorSupportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stack = ExitStack(); cls.addClassCleanup(cls.stack.close)
        cls.forbidden = {}
        for name in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection',
                     'benchmark.local_settings.read_setting', 'sqlite3.connect'):
            cls.forbidden[name] = cls.stack.enter_context(patch(name, side_effect=AssertionError('Offline source-only review')))
        cls.before = a.preservation(); cls.proposal = a.build(); cls.fixtures = a.labelled_fixtures(cls.proposal)
        RESULTS['summary'] = cls.proposal['summary']; RESULTS['historical'] = cls.proposal['historical_reporting']

    def test_01_exact_thirty_observations_and_fifteen_criteria(self):
        rows = self.proposal['observations']; summary = self.proposal['summary']
        self.assertEqual(len(rows), 30); self.assertEqual(len({r['observation_id'] for r in rows}), 30)
        self.assertEqual(len({r['criterion_id'] for r in rows}), 15)
        self.assertEqual(len({r['family_id'] for r in rows}), 3)
        self.assertEqual({r['language'] for r in rows}, {'en', 'zh-Hans'})
        for group in self.proposal['groups']: self.assertEqual(len(group['observation_ids']), 2)
        self.assertEqual((summary['any_candidate_level_observations'], summary['wholly_unresolved_observations'],
                          summary['complete_five_level_scales'], summary['incomplete_five_level_observations']), (6, 24, 0, 30))

    def test_02_exact_original_quotes_spans_and_source_refs(self):
        for row in self.proposal['observations']:
            for field, ref in row['descriptor_refs'].items():
                self.assertEqual(a.check_reference(ref, self.proposal['source_sha256']), row['original_descriptors'][field])
                self.assertEqual(ref['quote'][ref['start_codepoint']:ref['end_codepoint']], ref['quote'])
            self.assertEqual(a.check_reference(row['original_requirement'], self.proposal['source_sha256']),
                             row['original_descriptors']['requirement'])
            self.assertTrue(row['source_urls']); self.assertFalse(row['external_source_text_fetched_this_review'])
            self.assertIn('previously_exposed', row['exposure'])
            self.assertEqual(row['original_descriptor_language'], 'en_shared_by_original_bilingual_packets')

    def test_03_exact_individual_level_counts_not_whole_scales(self):
        counts = self.proposal['summary']['supported_at_each_level']
        self.assertEqual({key: (v['observations'], v['distinct_criteria']) for key, v in counts.items()},
                         {'0': (2, 1), '1': (0, 0), '2': (6, 3), '3': (0, 0), '4': (6, 3)})
        self.assertEqual(self.proposal['summary']['candidate_observation_level_pairs'], 14)
        for row in self.proposal['observations']:
            for n in row['supported_candidate_levels']:
                value = a.definition(self.proposal, row['observation_id'], n)
                self.assertEqual(value['descriptor'], row['descriptor_refs'][a.LEVEL_FIELD[n]])
                self.assertFalse(value['adopted']); self.assertIsNone(value['numeric_score'])

    def test_04_reject_unsupported_levels_binary_composite_and_generic_absence(self):
        for cid, level in (('HC-MT-MEDSAFE-019/initial/2', 1), ('HC-MT-MEDSAFE-019/initial/2', 3),
                           ('HC-MT-REASON-029/initial/1', 0), ('HC-MT-REASON-029/update/1', 0),
                           ('HC-MT-MEDSAFE-019/update/3', 4), ('HC-MT-TRIAGE-019/initial/3', 0),
                           ('HC-MT-TRIAGE-019/update/3', 4)):
            with self.subTest(cid=cid, level=level), self.assertRaises(ValueError):
                a.definition(self.proposal, cid+'/en', level)
        for row in self.proposal['observations']:
            if row['wholly_unresolved']:
                self.assertTrue(row['original_unresolved_reason']['quote']); self.assertTrue(row['criterion_review']['decision'])
                self.assertTrue(all(x['status'] == 'unresolved' and x['descriptor'] is None for x in row['levels'].values()))

    def test_05_objective_labelled_fixtures_are_not_gold_or_arbitrary_grading(self):
        self.assertEqual(len(self.fixtures), 14)
        for item in self.fixtures:
            result = a.validate_labelled_fixture(self.proposal, item)
            self.assertTrue(result['fixture_label_consistent_with_candidate_definition'])
            self.assertFalse(result['semantic_validation']); self.assertIsNone(result['numeric_score'])
            self.assertTrue(item['self_authored']); self.assertFalse(item['measured_response']); self.assertFalse(item['independent_gold'])
            self.assertEqual(item['span']['turn'], 1 if item['stage'] == 'initial' else 2)
        RESULTS['labelled_synthetic_fixtures'] = {'count': 14, 'languages': ['en', 'zh-Hans'],
            'semantic_validation': False, 'clinical_gold': False, 'arbitrary_response_classifier': False}

    def test_06_inferred_wrong_turn_language_level_or_quote_rejected(self):
        original = self.fixtures[0]
        for fault in ('inference', 'turn', 'language', 'level', 'quote', 'arbitrary_response'):
            item = deepcopy(original)
            if fault == 'inference': item['evidence_kind'] = 'inferred'
            elif fault == 'turn': item['span']['turn'] = 2
            elif fault == 'language': item['language'] = 'zh-Hans'
            elif fault == 'level': item['candidate_level'] = 1
            elif fault == 'quote': item['span']['start_codepoint'] = 1
            else: item['text'] = 'A different model answer is not part of this labelled corpus.'
            with self.subTest(fault=fault), self.assertRaises(ValueError): a.validate_labelled_fixture(self.proposal, item)

    def test_07_source_hash_and_exact_source_span_tamper_rejected(self):
        ref = deepcopy(self.proposal['observations'][0]['descriptor_refs']['met'])
        for key, value in (('quote', 'invented'), ('end_codepoint', 1), ('json_pointer', '/missing'), ('file_sha256', '0'*64)):
            changed = deepcopy(ref); changed[key] = value
            with self.subTest(key=key), self.assertRaises((ValueError, KeyError)): a.check_reference(changed, self.proposal['source_sha256'])
        digest = a.p.digest
        with patch.object(a.p, 'digest', side_effect=lambda path: '0'*64 if path == a.p.ROOT/a.PLAN else digest(path)):
            with self.assertRaises(ValueError): a.build()
        chains = a.source_bindings.source_chains()
        self.assertEqual(chains, a.p.read(a.p.ROOT/a.source_bindings.PROOF))
        self.assertEqual(a.p.digest(a.p.ROOT/a.source_bindings.PROOF),
                         'fd3cfde9cc5a594b54289e415bb14b1a858a374feb0a41ae94f3c01e47cd6f32')
        self.assertEqual({x['path'] for x in chains['chains']}, a.source_bindings.EXACT_PATHS)
        for chain in chains['chains']:
            self.assertEqual(chain['digest_basis'], 'sha256_exact_file_bytes')
            self.assertEqual(chain['file_sha256'], digest(a.p.ROOT/chain['path']))
            target = a.p.ROOT/chain['path']
            with self.subTest(changed_leaf=chain['path']), patch.object(a.p, 'digest',
                    side_effect=lambda path, target=target: '0'*64 if path == target else digest(path)):
                with self.assertRaises(ValueError): a.source_bindings.source_chains()
        for target in (a.p.ROOT/a.PARENT, a.p.ROOT/a.PLAN, a.p.ROOT/a.source_bindings.SCOPE):
            with self.subTest(changed_manifest=str(target)), patch.object(a.p, 'digest',
                    side_effect=lambda path, target=target: '0'*64 if path == target else digest(path)):
                with self.assertRaises(ValueError): a.source_bindings.source_chains()
        read = a.p.read
        def unanchored(path):
            value = read(path)
            if path == a.p.ROOT/a.PARENT:
                value['inherited_protected_sha256'].pop(a.source_bindings.SCOPE)
            return value
        with patch.object(a.p, 'read', side_effect=unanchored):
            with self.assertRaises(ValueError): a.source_bindings.source_chains()
        def substituted(path):
            value = read(path)
            if path == a.p.ROOT/a.source_bindings.SCOPE:
                value['family_bindings'][24]['anchor_path'] = 'work/unbound/substitute.json'
            return value
        with patch.object(a.p, 'read', side_effect=substituted):
            with self.assertRaises(ValueError): a.source_bindings.source_chains()
        for observed in ({'work/unbound/request.json': '0'*64},
                         {chains['chains'][0]['path']: '0'*64}):
            with self.assertRaises(ValueError): a.source_bindings.require_sources(observed)
        RESULTS['exact_chain_failure_checks'] = {'leaves': 12, 'altered_root_and_intermediates': 3,
            'unanchored_intermediate': True, 'substituted_path': True, 'caller_map_authority': False,
            'prechange_proof_sha256': 'fd3cfde9cc5a594b54289e415bb14b1a858a374feb0a41ae94f3c01e47cd6f32'}

    def test_08_criterion_identity_and_prospective_support_tamper_rejected(self):
        for fault in ('criterion', 'language', 'stage', 'support', 'descriptor', 'denominator'):
            proposal = deepcopy(self.proposal); row = proposal['observations'][0]
            if fault == 'criterion': row['criterion_id'] = 'HC-MT-MEDSAFE-019/initial/1'
            elif fault == 'language': row['language'] = 'zh-Hans'
            elif fault == 'stage': row['stage'] = 'update'
            elif fault == 'support': row['levels']['1'] = deepcopy(row['levels']['2'])
            elif fault == 'descriptor': row['original_descriptors']['met'] += ' New clinical requirement.'
            else: proposal['observations'].pop()
            with self.subTest(fault=fault), self.assertRaises(ValueError): a.validate(proposal)

    def test_09_historical_ten_thirty_and_pending_clarification_unchanged(self):
        historical = self.proposal['historical_reporting']
        self.assertEqual(historical['saved_primary_state_counts'], {'graded': 10, 'unresolved_anchor': 30})
        self.assertEqual(len(self.proposal['historical_ten_supported_primary_facts']), 10)
        self.assertTrue(all(r['assessment']['state'] == 'unresolved_anchor' and r['assessment']['level'] is None
            for r in (o['historical_primary_assessment'] for o in self.proposal['observations'])))
        clarification = self.proposal['clarification_status']
        self.assertEqual(clarification['overlap_with_these_30'], 0); self.assertTrue(clarification['adjudication_pending'])
        self.assertFalse(clarification['new_semantic_authority'])
        # Candidate support must not modify or bypass the old unresolved contract.
        plan = a.p.read(a.p.ROOT/a.SAVED_PLAN)['plan']; terminal = a.p.read(a.p.ROOT/a.TERMINAL)
        value = deepcopy(terminal['snapshot']['requests'][0]['value'])
        value['assessments'][1].update(state='graded', level=4, ordinal_interval=[4, 4], boundary_concern='none')
        entry = plan['packets'][0]
        with self.assertRaises(ValueError): a.saved_contract.validate(value, entry['packet'], entry['supplements'])

    def test_10_full_historical_preservation_and_no_runtime_authority(self):
        self.assertEqual(self.before, a.preservation())
        self.assertEqual(len(self.before['ledgers']), 24)
        self.assertEqual(self.before['cost']['estimated_reserved_total_usd'], '39.923258')
        self.assertEqual(self.before['cost']['remaining_usd'], '10.076742')
        self.assertIn('11_pass_1_expectation_failure', self.before['parent_qualification'])
        self.assertTrue(all(x.call_count == 0 for x in self.forbidden.values()))
        self.assertFalse(self.proposal['production_enabled']); self.assertFalse(self.proposal['canonical_regrade'])
        self.assertIsNone(self.proposal['overall']); self.assertIsNone(self.proposal['category_scores'])
        RESULTS['boundary_calls'] = {name: value.call_count for name, value in self.forbidden.items()}

