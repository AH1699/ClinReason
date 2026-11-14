"""Future accounting behavior using authored metadata; no closed revaluation."""
from copy import deepcopy
from decimal import Decimal
import unittest
from unittest.mock import patch

from benchmark.partner_beta import minimax_text_usage_projection as p


class MiniMaxUsageTests(unittest.TestCase):
    def setUp(self):
        for name in ('socket.socket', 'socket.create_connection', 'sqlite3.connect', 'benchmark.local_settings.read_setting'):
            guard = patch(name, side_effect=AssertionError('Pure offline estimate'))
            guard.start(); self.addCleanup(guard.stop)
        self.body = {'model': p.MODEL, 'messages': [{'role': 'system', 'content': 'Instruction'},
            {'role': 'user', 'content': 'Inert'}], 'stream': False, 'reasoning_split': True, 'max_completion_tokens': 32768}
        self.usage = {'prompt_tokens': 4000, 'completion_tokens': 9000, 'total_tokens': 13000,
            'total_characters': 0, 'prompt_tokens_details': {'cached_tokens': 128},
            'completion_tokens_details': {'reasoning_tokens': 8000}}

    def project(self, usage=None, **kwargs):
        return p.project(self.usage if usage is None else usage, **({'request_body': self.body,
            'response_model': p.MODEL, 'price_date': '2026-11-14', 'response_tier': 'standard'} | kwargs))

    def test_all_output_charged_once_and_cache_discount_not_assumed(self):
        before = deepcopy((self.usage, self.body)); r = self.project()
        self.assertEqual(r['state'], 'classified_offline_estimate_only')
        self.assertEqual(Decimal(r['estimate_usd']), Decimal('.018'))
        self.assertEqual(r['estimate_with_fee_room_usd'], '0.033400')
        self.assertFalse(r['invoice_verified']); self.assertFalse(r['hold_release_authorized'])
        self.assertEqual(before, (self.usage, self.body))
        u = deepcopy(self.usage); u['prompt_tokens_details']['cached_tokens'] = 4000
        self.assertEqual(self.project(u)['estimate_usd'], r['estimate_usd'])
        u['completion_tokens_details']['reasoning_tokens'] = 9000
        self.assertEqual(self.project(u)['estimate_usd'], r['estimate_usd'])

    def test_documented_optional_metadata_can_be_absent(self):
        u = {k: self.usage[k] for k in p.CORE}
        self.assertEqual(self.project(u)['state'], 'classified_offline_estimate_only')

    def test_inconsistent_totals_bounds_types_new_fees_and_nested_fields_stop(self):
        cases = []
        for key in p.CORE:
            for value in (True, -1, '0', 0.0, None):
                u = deepcopy(self.usage); u[key] = value; cases.append(u)
            u = deepcopy(self.usage); u.pop(key); cases.append(u)
        for key, value in [('total_tokens', 13001), ('extra_fee', 0), ('total_characters', 1),
                           ('prompt_tokens_details', {'cached_tokens': 4001}),
                           ('completion_tokens_details', {'reasoning_tokens': 9001}),
                           ('completion_tokens_details', {'reasoning_tokens': 1, 'audio_tokens': 0})]:
            u = deepcopy(self.usage); u[key] = value; cases.append(u)
        cases.append({'prompt_tokens': 32769, 'completion_tokens': 1, 'total_tokens': 32770})
        cases.append({'prompt_tokens': 1, 'completion_tokens': 32769, 'total_tokens': 32770})
        for u in cases:
            with self.subTest(usage=u):
                r = self.project(u); self.assertEqual(r['state'], 'unclassified'); self.assertTrue(r['reasons'])

    def test_unexpected_tier_model_tool_or_price_scope_stops(self):
        for kwargs in ({'response_tier': 'priority'}, {'response_tier': 'unknown'},
                       {'response_model': 'MiniMax-M3.1-Flash'}, {'price_date': '2027-01-01'}):
            with self.subTest(kwargs=kwargs): self.assertEqual(self.project(**kwargs)['state'], 'unclassified')
        for key, value in [('tools', []), ('stream', True), ('max_completion_tokens', 8192),
                           ('messages', [{'role': 'user', 'content': []}])]:
            body = deepcopy(self.body); body[key] = value
            self.assertEqual(self.project(request_body=body)['state'], 'unclassified')


if __name__ == '__main__': unittest.main()
