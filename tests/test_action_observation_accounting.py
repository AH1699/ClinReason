"""Pure billing/observation seam tests, not native transaction acceptance."""
from contextlib import ExitStack
from copy import deepcopy
import unittest
from unittest.mock import patch

from benchmark.partner_beta import action_observation_binding as b
from tests.test_action_observation_batch import fixtures, envelope


class ActionAccountingTests(unittest.TestCase):
    def setUp(self):
        self.denied = ExitStack(); self.addCleanup(self.denied.close)
        for target in ('socket.socket', 'socket.create_connection', 'sqlite3.connect',
                       'benchmark.local_settings.read_setting'):
            self.denied.enter_context(patch(target, side_effect=AssertionError('Pure seam only')))
        request = b.batch.compose()
        self.ctx = {'quote_request': request, 'payload': request['body']}
        self.row = {'kind': 'review_google'}
        self.m = {'prices': {'roles': {'review_google': ['0.75', '3.75']},
            'reserve_multiplier': '1.30', 'reserve_fee_usd': '0.10'},
            'semantic_settings': {'review_google': {'input_token_ceiling': 32768, 'billed_output_ceiling': 8192}}}

    def evaluate(self, outer):
        return b.evaluate(self.m, self.row, self.ctx,
                          {'http_status': 200, 'raw': b.batch.wire.encoded(outer)})

    def test_known_usage_is_conservative_without_double_counting_thought(self):
        value, bill, failure, retry = self.evaluate(envelope(fixtures()))
        self.assertEqual(value['observation_decode']['coverage']['valid_records'], 8)
        self.assertEqual(bill['token_estimate_usd'], '0.000102')
        self.assertEqual(bill['estimated_reserved_usd'], '0.010132')
        self.assertFalse(bill['unexpected']); self.assertFalse(bill['invoice_verified'])
        self.assertIsNone(failure); self.assertFalse(retry)

    def test_rejected_review_retains_usage_but_no_observations(self):
        value, bill, failure, retry = self.evaluate(envelope('```json\n{}\n```'))
        self.assertIsNone(value); self.assertIsNotNone(bill)
        self.assertEqual(failure, 'action_batch_contract_rejected'); self.assertFalse(retry)

    def test_new_fee_or_usage_uncertainty_remains_financially_blocking(self):
        good = envelope(fixtures())
        fee = deepcopy(good); fee['fees_uncertain'] = True
        extra = deepcopy(good); extra['usage']['new_fee_counter'] = 1
        excess = deepcopy(good)
        excess['usage'].update(total_output_tokens=8193, total_tokens=8208)
        for outer in (fee, extra, excess):
            with self.subTest(outer=outer.get('fees_uncertain', False), usage=outer['usage']):
                _, bill, _, retry = self.evaluate(outer)
                self.assertTrue(bill['unexpected']); self.assertFalse(retry)
        unknown = deepcopy(good); unknown.pop('usage')
        value, bill, _, retry = self.evaluate(unknown)
        self.assertIsNone(value); self.assertIsNone(bill); self.assertFalse(retry)


if __name__ == '__main__':
    unittest.main()
