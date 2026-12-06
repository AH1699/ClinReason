"""New inventory/reproducibility tests only; no historical probes or transport."""
from copy import deepcopy
import socket
import unittest
from unittest.mock import patch

from benchmark.partner_beta import finer_v3_schema_audit_v1 as a


def resolve(schema, pointer):
    value = schema
    for token in pointer.split('/')[1:]:
        token = token.replace('~1', '/').replace('~0', '~')
        value = value[int(token)] if isinstance(value, list) else value[token]
    return value


class SchemaInventoryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = a.checked(a.PLAN, a.PLAN_SHA)['plan']
        cls.view = a.inventory(cls.plan)

    def test_exact_panel_and_repeat_bytes(self):
        self.assertEqual((self.view['request_count'], self.view['primary_payload_count'], self.view['repeat_count']), (16, 12, 4))
        self.assertEqual([x['schema_inventory_position'] for x in self.view['requests'][12:]], [0, 3, 5, 10])
        self.assertTrue(self.view['repeat_payloads_byte_identical'])

    def test_exhaustive_keyword_counts(self):
        self.assertEqual(self.view['keyword_counts_all_16'], {'additionalProperties': 444, 'anyOf': 70,
            'enum': 770, 'items': 138, 'maxItems': 122, 'minItems': 122, 'pattern': 123,
            'properties': 444, 'required': 444, 'type': 2348})
        self.assertEqual(self.view['keyword_counts_primary_12']['pattern'], 90)

    def test_every_pointer_round_trips(self):
        for inventory in self.view['unique_schema_inventories']:
            schema = self.plan['requests'][inventory['position']]['payload']['response_format']['schema']
            pointers = [row['pointer'] for row in inventory['constraints']]
            self.assertEqual(len(pointers), len(set(pointers)))
            for row in inventory['constraints']:
                self.assertEqual(row['value'], a.describe_value(row['keyword'], resolve(schema, row['pointer'])))

    def test_keyword_looking_property_names_and_pointer_escape(self):
        rows = a.walk({'type': 'object', 'properties': {'type': {'type': 'string'}, 'a/b~c': {'type': 'null'}}})
        self.assertEqual(len(rows), 4)
        self.assertIn('/properties/a~1b~0c/type', [x['pointer'] for x in rows])

    def test_new_keyword_fails_unclassified(self):
        with self.assertRaisesRegex(ValueError, 'Unclassified'):
            a.walk({'type': 'string', 'minLength': 2})

    def test_payload_tamper_fails(self):
        bad = deepcopy(self.plan);bad['requests'][0]['payload']['model'] = 'other'
        with self.assertRaisesRegex(ValueError, 'binding'):
            a.inventory(bad)

    def test_repeat_replacement_fails_even_rehashed(self):
        bad = deepcopy(self.plan);r = bad['requests'][12];r['payload']['input'] += ' '
        r['payload_sha256'] = r['serialized_utf8_sha256'] = a.sha(r['payload'])
        with self.assertRaisesRegex(ValueError, 'Repeat bytes'):
            a.inventory(bad)

    def test_wrong_repeat_identity_fails(self):
        bad = deepcopy(self.plan);bad['requests'][12]['repeat_of_identity'] = 'wrong'
        with self.assertRaisesRegex(ValueError, 'identity link'):
            a.inventory(bad)

    def test_stage_flag_lengths(self):
        self.assertEqual({x['stage_flag_count'] for x in self.view['requests'] if x['stage'] == 'initial'}, {0})
        self.assertEqual({x['stage_flag_count'] for x in self.view['requests'] if x['stage'] == 'update'}, {2})
        self.assertEqual({x['max_schema_depth'] for x in self.view['requests']}, {5})

    def test_criterion_state_interval_combinations(self):
        for schema in self.view['unique_schema_inventories']:
            p = next(x for x in self.plan['packets'] if x['packet_id'] == self.plan['requests'][schema['position']]['packet_id'])
            supplements = {x['criterion_id']: x for x in p['supplements']}
            for b in schema['assessment_combinations']:
                if supplements[b['criterion_id']]['anchorability'] == 'unresolved':
                    self.assertIn(b['state'], ('unresolved_anchor', 'applicability_unknown'))
                if b['state'] == 'graded':
                    self.assertEqual(b['interval_schema']['items']['enum'], b['level_schema']['enum'])
                    self.assertEqual(b['interval_schema']['minItems'], b['interval_schema']['maxItems'])
                    self.assertEqual(b['boundary_concern_schema'], {'type': 'string', 'enum': ['', 'none']})
                else:
                    self.assertEqual(b['level_schema'], {'type': 'null'})

    def test_required_closed_nullable_objects_are_indexed(self):
        for inventory in self.view['unique_schema_inventories']:
            rows = inventory['constraints']
            self.assertTrue(any(x['pointer'].endswith('/evidence_ref/type') and x['value'] == ['object', 'null'] for x in rows))
            self.assertTrue(all(x['value'] is False for x in rows if x['keyword'] == 'additionalProperties'))
            self.assertTrue(any(x['value'] == ['first', 'last'] for x in rows if x['keyword'] == 'required'))

    def test_regex_exact_and_no_dialect_claim(self):
        patterns = {r['value'] for s in self.view['unique_schema_inventories'] for r in s['constraints'] if r['keyword'] == 'pattern'}
        self.assertEqual(patterns, {r'^(?!\s)(?![nN][oO][nN][eE]$)[\s\S]*\S$(?![\s\S])'})
        status = a.read(a.ROOT/a.OBSERVATIONS)['keyword_status']
        self.assertEqual(status['pattern']['status'], 'not_established')
        self.assertFalse(any(x['status'] == 'explicitly_unsupported' for x in status.values()))

    def test_probe_summary_is_saved_not_rerun(self):
        result = a.probe_reconciliation()
        self.assertEqual(result['recorded_results']['passed'], 1044)
        self.assertEqual(result['recorded_results']['schema_accept_local_reject'], 106)
        self.assertEqual(result['probes_rerun_this_audit'], 0)
        self.assertFalse(result['provider_acceptance_evidence'])

    def test_deterministic_no_network_or_adoption(self):
        with patch.object(socket, 'socket', side_effect=AssertionError('No network')):
            left = a.build();right = a.build()
        self.assertEqual(left, right)
        self.assertEqual(left['new_provider_calls'], 0)
        self.assertFalse(left['conclusions']['provider_enforcement_verified'])
        self.assertFalse(left['conclusions']['finer_score_adopted'])
        self.assertFalse(left['conclusions']['run_admission_created'])
        self.assertEqual(left['budget']['estimated_reserved_usd'], '28.823258')


if __name__ == '__main__':
    unittest.main()
