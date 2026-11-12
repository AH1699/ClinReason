"""Small offline proposal checks; no native ledger/admission certification."""
from copy import deepcopy
from decimal import Decimal
import json
import unittest
from unittest.mock import patch

from scripts import prepare_text_review_plan as plan


class TextReviewPlanTests(unittest.TestCase):
    def setUp(self):
        for name in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection',
                     'benchmark.local_settings.read_setting', 'sqlite3.connect'):
            guard = patch(name, side_effect=AssertionError('Offline proposal only'))
            guard.start(); self.addCleanup(guard.stop)
        self.value = plan.build()

    def test_exact_four_bound_blank_reviews(self):
        rows = self.value['rows']
        self.assertEqual(len(rows), 4)
        self.assertEqual(len({r['proposed_content_key'] for r in rows}), 4)
        for r in rows:
            request = r['request']; body = request['body']
            data = json.loads(body['input'])
            self.assertIsNone(data['item']['review'])
            self.assertEqual(body['model'], 'gemini-3.8-flash')
            self.assertEqual(body['generation_config'], {'max_output_tokens': 8192, 'thinking_level': 'low'})
            self.assertFalse(request['dispatch_authorized'])
            self.assertFalse(request['live_runner_installed'])
            self.assertLessEqual(r['request_bytes'], 32768)

    def test_provider_payload_withholds_author_decisions(self):
        source = json.loads((plan.ROOT / plan.SOURCE).read_bytes())
        for row in self.value['rows']:
            raw = json.dumps(row['request']['body'], ensure_ascii=False)
            for name in source['examples']:
                if name in {x[0] for x in plan.SELECTION}:
                    self.assertNotIn(name, raw)
                for example in source['examples'][name].values():
                    self.assertNotIn(example['note'], raw)
            item = json.loads(row['request']['body']['input'])['item']
            self.assertEqual(set(item), {'version', 'definition', 'definition_sha256', 'answer', 'review'})

    def test_budget_counts_outer_hold_once_and_includes_thinking(self):
        b = self.value['budget']
        self.assertEqual(b['four_request_scenarios_usd'], '0.687540')
        self.assertLessEqual(Decimal(b['four_request_scenarios_usd']), Decimal(b['proposed_outer_envelope_usd']))
        self.assertEqual(Decimal(b['existing_estimated_reserved_snapshot_usd']) +
                         Decimal(b['proposed_outer_envelope_usd']), Decimal('5.18'))
        self.assertEqual(Decimal(b['estimated_reserved_if_later_admitted_usd']) +
                         Decimal(b['remaining_if_later_admitted_usd']), Decimal('50'))
        self.assertEqual(b['maximum_output_including_thinking_tokens'], 8192)

    def test_tampered_payload_cap_or_identity_refuses(self):
        for mutate in (
            lambda v: v['rows'][0]['request']['body'].update(model='alias'),
            lambda v: v['budget'].update(proposed_outer_envelope_usd='0.10'),
            lambda v: v['rows'][0].update(proposed_content_key='new-nonce'),
            lambda v: v.update(live_activation=True),
        ):
            changed = deepcopy(self.value); mutate(changed)
            with self.assertRaises(ValueError): plan.verify(changed)

    def test_oversized_input_cannot_fit_offline_scenario(self):
        original = plan.review.compose
        def larger(*args, **kwargs):
            value = original(*args, **kwargs)
            value['body']['input'] += 'x' * 32768
            return value
        with patch.object(plan.review, 'compose', side_effect=larger):
            with self.assertRaises(ValueError): plan.build()

    def test_no_activation_results_or_claimed_novelty(self):
        self.assertFalse(self.value['live_activation'])
        self.assertFalse(self.value['ledger_mutated'])
        self.assertEqual(self.value['results']['missing'], 4)
        self.assertEqual(self.value['budget']['new_reserved_usd'], '0.000000')
        self.assertFalse(plan.verify(self.value)['native_admission'])
        self.assertTrue(all(not r['native_identity_verified'] for r in self.value['rows']))


if __name__ == '__main__': unittest.main()
