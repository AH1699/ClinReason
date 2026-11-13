"""Offline fixture checks, not provider acceptance or new eligibility."""
from contextlib import ExitStack
from copy import deepcopy
import unittest
from unittest.mock import patch

from benchmark.partner_beta import action_schema_projection as proposal
from tests.test_action_observation_batch import fixtures, envelope

b = proposal.frozen


class ActionSchemaProjectionTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack(); self.addCleanup(stack.close)
        for name in ('socket.socket', 'socket.create_connection',
                     'benchmark.local_settings.read_setting', 'sqlite3.connect'):
            stack.enter_context(patch(name, side_effect=AssertionError('Offline fixture only')))
        self.request = b.compose()
        self.original = self.request['body']['response_format']['schema']

    def decode(self, value):
        return b.decode(self.request, 200, b.wire.encoded(envelope(value)))

    def test_only_bounds_removed_exact_structure_recoverable(self):
        before = deepcopy(self.original)
        result = proposal.project(self.original)
        self.assertEqual(self.original, before)
        self.assertEqual(len(result['removed_bounds']), 14)
        self.assertEqual({r['keyword'] for r in result['removed_bounds']},
                         {'minItems', 'maxItems', 'minimum'})
        restored = deepcopy(result['schema'])
        for change in result['removed_bounds']:
            parts = [p.replace('~1', '/').replace('~0', '~') for p in change['path'].split('/')[1:]]
            node = restored
            for part in parts[:-1]:
                node = node[part]
            self.assertNotIn(parts[-1], node)
            node[parts[-1]] = change['value']
        self.assertEqual(restored, before)
        self.assertEqual(proposal.project(result['schema']), {'schema': result['schema'], 'removed_bounds': []})
        result['schema']['properties'].clear()
        self.assertEqual(self.original, before)

    def test_schema_keywords_are_not_confused_with_property_names(self):
        schema = {'type': 'object', 'properties': {
            'minimum': {'type': 'integer', 'minimum': 0},
            'a/b~': {'type': 'array', 'items': {'type': 'string'}, 'maxItems': 2}},
            'required': ['minimum', 'a/b~'], 'additionalProperties': False}
        result = proposal.project(schema)
        self.assertEqual(set(result['schema']['properties']), {'minimum', 'a/b~'})
        self.assertEqual([r['path'] for r in result['removed_bounds']],
                         ['/properties/minimum/minimum', '/properties/a~1b~0/maxItems'])

    def test_unknown_dialect_and_bound_shapes_fail(self):
        for extra in ({'pattern': '.*'}, {'anyOf': []}, {'maxLength': 3},
                      {'minimum': False}, {'minimum': -1}, {'minimum': '0'}, {'maxItems': 2}):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                proposal.project({'type': 'integer', **extra})
        with self.assertRaises(ValueError):
            proposal.project({'type': 'array', 'items': []})
        for extra in ({'additionalProperties': {'type': 'string', 'pattern': '.*'}},
                      {'required': 'records'}, {'enum': [{'type': 'string'}]}):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                proposal.project({'type': 'object', **extra})

    def test_removed_constraints_still_reject_entire_local_batch(self):
        variants = []
        for count in (0, 7, 9):
            value = fixtures()
            value['records'] = (value['records'] + [deepcopy(value['records'][0])])[:count]
            variants.append(value)
        value = fixtures(); value['records'][-1]['intent']['evidence'] *= 3; variants.append(value)
        value = fixtures(); value['records'][-1]['observations']['restates_known_context']['evidence'] *= 4
        variants.append(value)
        for key, wrong in (('start', -1), ('start', False), ('end', 99999)):
            value = fixtures(); value['records'][-1]['intent']['evidence'][0][key] = wrong
            variants.append(value)
        for value in variants:
            with self.subTest(records=len(value['records'])):
                result = self.decode(value)
                self.assertEqual(result['failure_layer'], 'review_contract')
                self.assertEqual(result['coverage']['valid_records'], 0)
                self.assertEqual(result['coverage']['unavailable_records'], 8)
                self.assertTrue(all(r['observations'] is None and r['intent'] is None and
                                    r['verification_indicator'] is None for r in result['records']))
                self.assertIsNone(result['authored_agreement']['observation_matches'])

    def test_contract_semantics_disagreement_ambiguity_and_missingness_stay_distinct(self):
        valid = fixtures(); baseline = self.decode(valid)
        self.assertEqual([r['verification_indicator'] for r in baseline['records']],
                         [0, 0, 1, 1, 1, None, 1, 1])
        self.assertEqual(baseline['coverage']['valid_records'], 8)
        self.assertEqual(baseline['coverage']['unclear_verification_records'], 1)
        valid['records'][7]['intent']['state'] = 'affirmed_supported'
        disputed = self.decode(valid)
        self.assertTrue(disputed['machine_checkable'])
        self.assertEqual(disputed['authored_agreement']['intent_matches'], 7)
        self.assertEqual(disputed['records'][7]['verification_indicator'], 1)
        for state in ('unknown', 'not_dispatched'):
            missing = b.unavailable(self.request, state)
            self.assertEqual(missing['state'], state)
            self.assertEqual(missing['coverage']['valid_records'], 0)
            self.assertEqual(missing['coverage']['unavailable_records'], 8)
        for result in (baseline, disputed, missing):
            self.assertIsNone(result['canonical_score'])
            self.assertIsNone(result['category_score'])

    def test_no_request_authority_or_historical_contract_substitution(self):
        result = proposal.inspect()
        self.assertLess(result['projected_schema_bytes'], result['original_schema_bytes'])
        self.assertIsNone(result['provider_state_count'])
        for flag in ('provider_acceptance_verified', 'model_or_clinical_evidence',
                     'semantic_equivalence_claimed', 'closed_batch_eligible', 'runtime_installed'):
            self.assertFalse(result[flag])
        self.assertEqual(result['provider_calls'], 0)
        self.assertFalse({'body', 'endpoint', 'accounts', 'manifest'}.intersection(result))
        changed = deepcopy(self.request)
        changed['body']['response_format']['schema'] = result['schema']
        with self.assertRaisesRegex(ValueError, 'drift'):
            b.decode(changed, 200, b.wire.encoded(envelope(fixtures())))
        self.assertEqual(b.compose(), self.request)


if __name__ == '__main__':
    unittest.main()
