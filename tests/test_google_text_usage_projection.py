"""Real saved usage and adverse metadata; no calls, keys or ledger mutation."""
from contextlib import ExitStack
from copy import deepcopy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from benchmark.partner_beta import corrected_report_wire as frozen
from benchmark.partner_beta import google_text_usage_projection as p


class GoogleTextUsageProjectionTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack(); self.addCleanup(stack.close)
        for name in ('socket.socket', 'socket.create_connection', 'sqlite3.connect',
                     'benchmark.local_settings.read_setting'):
            stack.enter_context(patch(name, side_effect=AssertionError('Offline only')))
        root = Path(__file__).resolve().parents[1]
        self.saved = json.loads((root / 'data/audit/corrected_report_replay_v1.json').read_text())
        self.usage = self.saved['result']['observations']['usage']
        self.body = frozen.compose()['body']

    def project(self, usage=None, **kwargs):
        return p.project(self.usage if usage is None else usage,
            **({'request_body': self.body, 'response_model': p.MODEL,
                'price_date': '2026-11-14'} | kwargs))

    def assert_unclassified(self, result):
        self.assertEqual(result['state'], 'unclassified')
        self.assertTrue(result['reasons'])
        self.assertIsNone(result['estimate_usd'])
        self.assertFalse(result['hold_release_authorized'])

    def test_saved_metadata_classifies_without_rewriting_original(self):
        before = deepcopy(self.saved)
        result = self.project()
        self.assertEqual(result['state'], 'classified_offline_estimate_only')
        self.assertEqual(result['estimate_usd'], '0.001827')
        self.assertEqual(result['estimate_with_fee_room_usd'], '0.012376')
        self.assertEqual(result['raw_usage'], self.usage)
        self.assertEqual(len(result['classified_metadata']), 4)
        self.assertFalse(result['invoice_verified'])
        self.assertFalse(result['provenance_authenticated'])
        self.assertFalse(result['native_guard_changed'])
        self.assertFalse(result['hold_release_authorized'])
        self.assertEqual(self.saved, before)
        self.assertEqual(len(self.saved['result']['observations']['unclassified_usage_fields']), 4)
        self.assertTrue(self.saved['result']['budget']['allowance_epoch']['new_financial_uncertainty'])

    def test_every_missing_field_and_new_field_remain_unclassified(self):
        for key in self.usage:
            bad = deepcopy(self.usage); del bad[key]
            with self.subTest(key=key): self.assert_unclassified(self.project(bad))
        bad = deepcopy(self.usage); bad['grounding_fee'] = 0
        self.assert_unclassified(self.project(bad))

    def test_counter_types_and_negative_values_are_not_coerced(self):
        for key in p.COUNTERS:
            for value in (True, False, -1, 1.0, '0', None):
                bad = deepcopy(self.usage); bad[key] = value
                with self.subTest(key=key, value=value): self.assert_unclassified(self.project(bad))

    def test_inconsistent_totals_and_additional_turns_stop(self):
        for key in ('initial_input_tokens', 'total_tokens'):
            bad = deepcopy(self.usage); bad[key] += 1
            self.assert_unclassified(self.project(bad))

    def test_positive_cache_and_tool_counters_require_separate_treatment(self):
        for key in ('total_cached_tokens', 'total_tool_use_tokens'):
            bad = deepcopy(self.usage); bad[key] = 1
            self.assert_unclassified(self.project(bad))

    def test_breakdowns_cannot_hide_another_modality_or_duplicate(self):
        values = [[], None, [{'modality': 'image', 'tokens': 656}],
            [{'modality': 'text', 'tokens': 655}], [{'modality': 'text', 'tokens': True}],
            [{'modality': 'text', 'tokens': 656, 'extra': 0}],
            [{'modality': 'text', 'tokens': 656}, {'modality': 'text', 'tokens': 0}]]
        for value in values:
            bad = deepcopy(self.usage); bad['input_tokens_by_modality'] = value
            with self.subTest(value=value): self.assert_unclassified(self.project(bad))

    def test_thought_tokens_count_once_in_output(self):
        usage = deepcopy(self.usage); usage['total_thought_tokens'] = 10; usage['total_tokens'] += 10
        result = self.project(usage)
        self.assertEqual(result['output_tokens_including_thoughts'], 366)
        self.assertEqual(result['estimate_usd'], '0.0018645')

    def test_model_price_route_and_tool_context_cannot_expand(self):
        for kwargs in ({'response_model': 'other'}, {'tier': 'batch'},
                       {'price_date': '2027-01-01'}, {'price_date': None},
                       {'price_date': '2026-11-12'}):
            with self.subTest(kwargs=kwargs): self.assert_unclassified(self.project(**kwargs))
        for key, value in [('tools', []), ('store', True), ('input', []),
                           ('previous_interaction_id', 'x'), ('stream', True)]:
            body = deepcopy(self.body); body[key] = value
            self.assert_unclassified(self.project(request_body=body))

    def test_out_of_bound_usage_remains_unclassified(self):
        bad = deepcopy(self.usage)
        bad['total_output_tokens'] = 8193; bad['total_tokens'] = 8849
        self.assert_unclassified(self.project(bad))


if __name__ == '__main__': unittest.main()
