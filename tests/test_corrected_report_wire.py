"""Bounded provider-envelope checks; no real provider access."""
from contextlib import ExitStack
from copy import deepcopy
import unittest
from unittest.mock import patch

from benchmark.partner_beta import corrected_report_wire as w
from tests.test_corrected_report_discrimination import fixture
from tests.test_action_observation_batch import envelope


class CorrectedWireTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack(); self.addCleanup(stack.close)
        for name in ('socket.socket', 'socket.create_connection', 'sqlite3.connect',
                     'benchmark.local_settings.read_setting'):
            stack.enter_context(patch(name, side_effect=AssertionError('Offline only')))
        self.request = w.compose()

    def decode(self, value, status=200):
        return w.decode(self.request, status, w.wire.encoded(value))

    def test_exact_contract_and_usage_separated_from_provider_authentication(self):
        result = self.decode(envelope(fixture()))
        self.assertTrue(result['machine_checkable'])
        self.assertTrue(result['usage_model_attributable'])
        self.assertEqual(result['coverage']['valid_records'], 4)
        self.assertFalse(result['provenance_authenticated'])
        self.assertIsNone(result['canonical_score'])
        self.assertNotIn('author_key', str(self.request['body']))

    def test_rejected_observation_keeps_valid_usage_and_no_partial_credit(self):
        bad = fixture(); bad['records'][-1]['cause_quote'] = 'paraphrased'
        result = self.decode(envelope(bad))
        self.assertFalse(result['machine_checkable'])
        self.assertTrue(result['usage_model_attributable'])
        self.assertEqual(result['coverage']['unavailable_records'], 4)
        for x in result['component_report']['component_coverage'].values():
            self.assertEqual(x['unavailable'], 4)

    def test_http400_unknown_usage_wrong_model_and_excess_fail(self):
        self.assertFalse(self.decode({'error': {'message': 'schema rejection'}}, 400)['usage_model_attributable'])
        for change in ('usage', 'model', 'excess'):
            value = envelope(fixture())
            if change == 'usage': value.pop('usage')
            if change == 'model': value['model'] = 'other'
            if change == 'excess':
                value['usage'].update(total_output_tokens=8193, total_tokens=8208)
            with self.subTest(change=change): self.assertFalse(self.decode(value)['machine_checkable'])

    def test_unknown_usage_counters_retained_for_financial_stop(self):
        value = envelope(fixture()); value['usage']['unexpected_fee_counter'] = 1
        result = self.decode(value)
        self.assertEqual(result['unclassified_usage_fields'], ['unexpected_fee_counter'])

    def test_protocol_drift_and_unknown_outcomes_never_repair(self):
        changed = deepcopy(self.request); changed['body']['generation_config']['max_output_tokens'] = 16384
        with self.assertRaisesRegex(ValueError, 'drift'):
            w.decode(changed, 200, w.wire.encoded(envelope(fixture())))
        for state in ('unknown', 'not_dispatched'):
            result = w.unavailable(self.request, state)
            self.assertEqual(result['state'], state)
            self.assertEqual(result['coverage']['unavailable_records'], 4)


if __name__ == '__main__': unittest.main()
