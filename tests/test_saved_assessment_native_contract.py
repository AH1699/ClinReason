"""Read-only finite native contract checks, not the expensive acceptance lane."""
from copy import deepcopy
from decimal import Decimal
import unittest
from unittest.mock import patch

from benchmark.partner_beta import saved_assessment_live as b


class NativePanelContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = b.build(b.c._utc())

    def setUp(self):
        for name in ('socket.socket', 'socket.create_connection', 'benchmark.local_settings.read_setting'):
            guard = patch(name, side_effect=AssertionError('Read-only contract'))
            guard.start(); self.addCleanup(guard.stop)

    def test_fixed_all_slot_payloads_and_bounds_match_proposal(self):
        rows = self.plan['manifest']['rows']; design = b.design()
        self.assertEqual(len(rows), 14); quotes = []
        for row, saved in zip(rows, design['rows']):
            ctx = b.context(self.plan, row)
            self.assertEqual(ctx['payload'], saved['request']['body'])
            self.assertEqual(ctx['item'], saved['item'])
            self.assertEqual(row['id'], 'semantic__'+saved['proposed_content_key'])
            quotes.append(Decimal(b.s.quote(self.plan['manifest'], row, ctx)['maximum_usd']))
        self.assertEqual(sum(quotes), Decimal('2.574124'))
        self.assertEqual(self.plan['manifest']['operator_config']['unit_seconds'], 28800)
        self.assertLessEqual(sum(quotes), Decimal('2.66'))

    def test_full_twelve_unit_parent_and_original_nine_unit_cutover_remain_separate(self):
        self.assertEqual(len(b.facts()['parent']['tables']['units']), 12)
        self.assertEqual(len(b.carry.previous.previous.facts()['parent']['tables']['units']), 9)
        self.assertEqual(b.resolved_parent(self.plan), b.facts()['parent'])
        self.assertEqual(self.plan['allowance_cutover']['sha256'], b.carry.allowance.AUTHORITY_SHA)
        self.assertNotIn(b.c.OWNED, self.plan['sources_sha256'])

    def test_foreign_answer_price_limits_or_parent_reference_cannot_validate(self):
        for mutation in ('row', 'price', 'cap', 'parent'):
            p = deepcopy(self.plan)
            if mutation == 'row': p['manifest']['rows'][0]['cell_id'] = '0446'
            if mutation == 'price': p['manifest']['prices']['roles']['review_minimax'] = ['0', '0']
            if mutation == 'cap': p['manifest']['operator_config']['unit_max_calls'] = 15
            if mutation == 'parent': p['new_grant']['parent_reference']['sha256'] = 'wrong'
            with self.subTest(mutation=mutation), self.assertRaises(ValueError): b.ensure(p)

    def test_empty_readout_preserves_all_fourteen_null_positions(self):
        v = b.observation_summary([])
        self.assertEqual((v['planned_requests'], v['not_dispatched']), (14, 14))
        self.assertEqual(v['observations']['record_states'], {'not_dispatched': 14})
        self.assertIsNone(v['overall_score']); self.assertIsNone(v['category_scores'])

    def test_real_clock_cannot_be_replaced_for_entry(self):
        from types import SimpleNamespace
        with self.assertRaisesRegex(ValueError, 'real clock'):
            with b.production_entry({'record': SimpleNamespace(clock=lambda: b.c._utc())}): pass


if __name__ == '__main__': unittest.main()
