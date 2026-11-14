"""Pure future evaluation/usage contract with authored envelopes, never calls."""
from copy import deepcopy
import unittest
from unittest.mock import patch

from benchmark.partner_beta import saved_assessment_accounting as accounting
from tests.test_semantic_quote_contract_v2 import authored
from tests.test_semantic_quote_provider_v3 import envelope, REVIEWER


class PanelAccountingTests(unittest.TestCase):
    def setUp(self):
        for name in ('socket.socket', 'socket.create_connection', 'sqlite3.connect', 'benchmark.local_settings.read_setting'):
            guard = patch(name, side_effect=AssertionError('Pure evaluation only'))
            guard.start(); self.addCleanup(guard.stop)
        self.item, self.proposal = authored()

    def fixture(self, provider='google'):
        google = provider == 'google'; model = 'gemini-3.8-flash' if google else 'MiniMax-M3'
        limit = 8192 if google else 32768
        request = accounting.review.compose(self.item, REVIEWER, provider, model,
            mode='schema' if google else 'prompt_only', max_output_tokens=limit)
        role = 'review_'+provider; row = {'kind': role, 'model': model}
        ctx = {'provider': provider, 'model': model, 'item': deepcopy(self.item), 'reviewer_id': REVIEWER,
            'quote_request': request, 'payload': deepcopy(request['body']), 'endpoint_descriptor': request['endpoint']}
        m = {accounting.FIELD: accounting.VERSION, 'rows': [row], 'created_at': '2026-11-14T10:00:00Z',
            'deadline': '2026-11-14T18:00:00Z', 'semantic_settings': {role: {
                'generation': {'max_output_tokens': limit}, 'input_token_ceiling': 32768, 'billed_output_ceiling': limit}},
            'prices': {'roles': {role: ['0.75', '3.75'] if google else ['0.45', '1.80']},
                'observed_at': '2026-11-14T09:55:00Z', 'expires_at': '2026-11-15T09:55:00Z',
                'reserve_multiplier': '1.30', 'reserve_fee_usd': '0.10', 'usage_fee_usd': '0.01'}}
        raw = envelope(provider, model, self.proposal)
        if google:
            raw['usage'].update(initial_input_tokens=10, total_cached_tokens=0, total_tool_use_tokens=0,
                                 input_tokens_by_modality=[{'modality': 'text', 'tokens': 10}])
        else:
            raw['usage'].update(total_characters=0, prompt_tokens_details={'cached_tokens': 2},
                                 completion_tokens_details={'reasoning_tokens': 5})
            raw['service_tier'] = 'standard'
        return m, row, ctx, raw

    def evaluate(self, provider='google', edit=None):
        m, row, ctx, raw = self.fixture(provider)
        if edit: edit(raw)
        before = deepcopy((m, row, ctx, raw))
        out = accounting.evaluate(m, row, ctx, {'http_status': 200, 'raw': accounting.review.wire.encoded(raw)})
        self.assertEqual(before, (m, row, ctx, raw)); self.assertFalse(out[3])
        return out

    def test_both_valid_providers_preserve_exact_review_and_estimate_without_invoice(self):
        for provider in ('google', 'minimax'):
            value, bill, failure, retry = self.evaluate(provider)
            self.assertIsNotNone(value); self.assertIsNone(failure); self.assertFalse(retry)
            self.assertFalse(bill['unexpected']); self.assertFalse(bill['invoice_verified'])
            self.assertFalse(value['adopted'])
            self.assertEqual(value['component_result']['level'], 1)

    def test_unknown_usage_never_becomes_zero_or_erases_a_valid_review(self):
        for provider in ('google', 'minimax'):
            value, bill, _, _ = self.evaluate(provider, lambda raw: raw['usage'].update(unrecognized_counter=0))
            self.assertIsNotNone(value); self.assertIsNone(bill)
            value, bill, failure, _ = self.evaluate(provider, lambda raw: raw['usage'].update(total_tokens=99999))
            self.assertIsNone(value); self.assertIsNone(bill); self.assertIsNotNone(failure)

    def test_unexpected_fee_stops_even_with_consistent_usage(self):
        for provider in ('google', 'minimax'):
            for edit in (lambda r: r.update(fees_uncertain=True), lambda r: r.update(service_fee=0)):
                value, bill, failure, _ = self.evaluate(provider, edit)
                self.assertIsNotNone(value); self.assertTrue(bill['unexpected']); self.assertIsNone(failure)

    def test_semantic_rejection_does_not_discard_attributable_usage(self):
        for provider in ('google', 'minimax'):
            def edit(raw):
                if provider == 'google': raw['steps'][-1]['content'][0]['text'] = 'Not JSON'
                else: raw['choices'][0]['message']['content'] = 'Not JSON'
            value, bill, failure, _ = self.evaluate(provider, edit)
            self.assertIsNone(value); self.assertIsNotNone(bill); self.assertIsNotNone(failure)

    def test_old_manifest_or_changed_route_settings_and_price_cannot_opt_in(self):
        for field in ('version', 'price', 'limit', 'route'):
            m, row, ctx, raw = self.fixture()
            if field == 'version': m.pop(accounting.FIELD)
            if field == 'price': m['prices']['roles'][row['kind']] = ['0', '0']
            if field == 'limit': m['semantic_settings'][row['kind']]['billed_output_ceiling'] += 1
            if field == 'route': ctx['endpoint_descriptor'] += '/other'
            with self.subTest(field=field), self.assertRaises(ValueError):
                accounting.evaluate(m, row, ctx, {'http_status': 200, 'raw': accounting.review.wire.encoded(raw)})


if __name__ == '__main__': unittest.main()
