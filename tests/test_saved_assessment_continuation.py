"""Repeatable offline contracts for the exact thirteen unsent positions."""
from contextlib import ExitStack
from copy import deepcopy
from decimal import Decimal
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from benchmark.partner_beta import saved_assessment_continuation as b


class ContinuationDesignTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = b.build(b.op.policy.timestamp('2026-11-14T16:10:00Z'))

    def test_exact_payloads_identities_and_order_exclude_accepted_zero(self):
        rows = self.plan['manifest']['rows']
        self.assertEqual([r['original_slot'] for r in rows], list(range(1, 14)))
        total = Decimal(0)
        for row, saved, selected in zip(rows, b.design()['rows'][1:], b.facts()['selection'], strict=True):
            ctx = b.context(self.plan, row)
            self.assertEqual(ctx['payload'], saved['request']['body'])
            self.assertEqual(row['id'], selected['job_id'])
            self.assertEqual(b.op.policy.logical_id(row['id']), selected['logical'])
            self.assertEqual(b.p.sha(ctx['payload']), selected['payload_sha256'])
            total += Decimal(b.s.quote(self.plan['manifest'], row, ctx)['maximum_usd'])
        self.assertEqual(total, Decimal('2.402239'))
        self.assertEqual(self.plan['manifest']['operator_config']['unit_max_calls'], 13)
        with self.assertRaisesRegex(ValueError, 'slot zero'):
            b.context(self.plan, b.previous.rows()[0])

    def test_parent_is_honestly_interrupted_and_scope_is_separate(self):
        ref = self.plan['new_grant']['parent_reference']
        self.assertIsNone(ref['closed_origin'])
        self.assertTrue(ref['missing_original_capture_and_seal'])
        parent = b.facts()['parent']['tables']['units'][b.unsent.UID]
        self.assertEqual(parent['state'], 'running')
        self.assertIsNone(parent['closure'])
        self.assertEqual(parent['reserve'], 2660000)
        self.assertNotEqual(self.plan['run_id'], parent['id'])
        self.assertNotIn(b.c.OWNED, self.plan['sources_sha256'])

    def test_plan_mutations_and_expired_full_window_fail(self):
        for change in ('order', 'cap', 'parent', 'payload_identity'):
            plan = deepcopy(self.plan)
            if change == 'order': plan['manifest']['rows'].reverse()
            if change == 'cap': plan['manifest']['operator_config']['unit_max_calls'] = 14
            if change == 'parent': plan['new_grant']['parent_reference']['closed_origin'] = 'invented'
            if change == 'payload_identity': plan['manifest']['rows'][0]['id'] = 'reminted'
            with self.subTest(change=change), self.assertRaises(ValueError): b.ensure(plan)
        with self.assertRaisesRegex(ValueError, 'fresh public prices'):
            b.build(b.op.policy.timestamp('2026-11-15T09:00:00Z'))

    def test_readout_counts_only_thirteen_new_positions_and_separates_old_zero(self):
        result = b.observation_summary([])
        self.assertEqual((result['planned_requests'], result['not_dispatched']), (13, 13))
        positions = result['observations']['positions']
        self.assertEqual([x['original_slot'] for x in positions], list(range(1, 14)))
        groups = result['observations']['by_reviewer_language']
        self.assertEqual(sum(x['planned'] for x in groups), 13)
        self.assertEqual(sum(x['not_dispatched'] for x in groups), 13)
        self.assertTrue(all(x['component_result'] is None for x in positions))
        self.assertIsNone(result['overall_score'])
        self.assertIsNone(result['category_scores'])
        self.assertFalse(result['observations']['previously_accepted_original_slot_zero']['included_in_new_unit_counts'])


class ProspectiveCostScopeTests(unittest.TestCase):
    """Tiny fixtures test the narrow concurrency exception, not native readiness."""
    def setUp(self):
        old = {'id': b.unsent.UID, 'state': 'running', 'closure': None, 'reserve': 2660000}
        self.parent = {'units': {b.unsent.UID: old}, 'requests': {}, 'operations': {}}
        self.snap = {'tables': deepcopy(self.parent), 'events': []}
        self.result = {'effective_at': '2026-11-13T03:33:52Z', 'new_remaining_usd': '46.800000',
            'estimated_cost_policy': {'blocking_reasons': ['other_active_or_unclosed_unit'],
                                     'blocking_financial_uncertainty': True}}
        stack = ExitStack(); self.addCleanup(stack.close)
        for name in ('socket.socket', 'socket.create_connection', 'sqlite3.connect', 'benchmark.local_settings.read_setting'):
            stack.enter_context(patch(name, side_effect=AssertionError('Offline policy only')))
        stack.enter_context(patch.object(b, 'facts', return_value={'parent': {'tables': self.parent}}))
        self.prefix = stack.enter_context(patch.object(b, 'journal_prefix', return_value=SimpleNamespace(check=lambda _: None)))
        stack.enter_context(patch.object(b.original_cost, 'classify', side_effect=lambda *_: deepcopy(self.result)))

    def test_exact_interruption_can_be_retained_without_closing_or_releasing(self):
        before = deepcopy(self.snap)
        result = b.cost_check(self.snap, b.UID, b.c._utc(), reserve=b.ENVELOPE)
        self.assertEqual(result['estimated_cost_policy']['blocking_reasons'], [])
        self.assertEqual(result['estimated_cost_policy']['original_blocking_reasons'], ['other_active_or_unclosed_unit'])
        self.assertEqual(self.snap, before)

    def test_other_active_unit_and_every_nonconcurrency_blocker_still_stop(self):
        for reason in ('pending_acknowledgements', 'uncertain_delivery', 'new_or_changed_financial_uncertainty',
                       'allowance_exceeded', 'uncovered_child', 'duplicate_logical',
                       'duplicate_semantic', 'duplicate_payload_sha256', 'current_terminal_failure_no_resume'):
            self.result['estimated_cost_policy']['blocking_reasons'] = ['other_active_or_unclosed_unit', reason]
            with self.subTest(reason=reason), self.assertRaises(ValueError):
                b.cost_check(self.snap, b.UID, b.c._utc())
        self.result['estimated_cost_policy']['blocking_reasons'] = ['other_active_or_unclosed_unit']
        self.snap['tables']['units']['foreign'] = {'state': 'running', 'closure': None, 'reserve': 1}
        with self.assertRaises(ValueError): b.cost_check(self.snap, b.UID, b.c._utc())

    def test_parent_mutation_reserve_reuse_and_excess_reserve_fail(self):
        for field, value in (('state', 'closed'), ('closure', 'invented'), ('reserve', 0)):
            self.snap['tables'] = deepcopy(self.parent)
            self.snap['tables']['units'][b.unsent.UID][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'Interrupted parent'):
                b.cost_check(self.snap, b.UID, b.c._utc())
        self.snap['tables'] = deepcopy(self.parent)
        for value in (True, -1, 2660001):
            with self.subTest(reserve=value), self.assertRaises(ValueError):
                b.cost_check(self.snap, b.UID, b.c._utc(), reserve=value)
        self.result['new_remaining_usd'] = '2.650000'
        with self.assertRaises(ValueError): b.cost_check(self.snap, b.UID, b.c._utc(), reserve=b.ENVELOPE)


if __name__ == '__main__': unittest.main()
