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
    """Straightforward held-exposure policy; native integrity remains separate."""
    def setUp(self):
        old = {'id': b.unsent.UID, 'state': 'running', 'closure': None, 'reserve': 2660000}
        self.parent = {'tables': {'units': {b.unsent.UID: old}, 'requests': {}, 'operations': {}},
                       'combined_usd': '84.453258'}
        self.selection = [{'request_id': 'r'+str(i), 'job_id': 'j'+str(i), 'logical': 'l'+str(i),
                           'semantic': 's'+str(i), 'payload_sha256': 'p'+str(i)} for i in range(13)]
        self.risk = {'prior': {'status': 'unresolved', 'settlement_proven': False}}
        self.snap = {'tables': deepcopy(self.parent['tables']), 'events': [], 'accounting': {
            'combined_usd': '84.453258', 'original_five_dollar_reservation_retained': True,
            'financial_uncertainty': deepcopy(self.risk), 'pending_acknowledgements': [],
            'remaining_usd': '0.000000', 'cap_exceeded': True}}
        stack = ExitStack(); self.addCleanup(stack.close)
        for name in ('socket.socket', 'socket.create_connection', 'sqlite3.connect', 'benchmark.local_settings.read_setting'):
            stack.enter_context(patch(name, side_effect=AssertionError('Offline policy only')))
        stack.enter_context(patch.object(b, 'facts', return_value={'parent': self.parent, 'selection': self.selection}))
        stack.enter_context(patch.object(b, 'journal_prefix', return_value=SimpleNamespace(check=lambda _: None)))
        stack.enter_context(patch.object(b.original_cost, 'facts', return_value={'risk': self.risk}))
        stack.enter_context(patch.object(b.original_cost.allowance, 'authority', return_value={'effective_at': '2026-11-13T03:33:52Z'}))
        for obj, name in ((b.original_cost, 'classify'), (b.original_cost.allowance, 'project'), (b.original_cost.allowance, 'assess')):
            stack.enter_context(patch.object(obj, name, side_effect=AssertionError('No historical accounting replay')))

    def unit(self):
        self.snap['tables']['units'][b.UID] = {'id': b.UID, 'reserve': b.ENVELOPE, 'state': 'running', 'closure': None}
        self.snap['accounting']['combined_usd'] = '87.113258'

    def request(self, slot=0, state='accepted', exposure=100000):
        selected = self.selection[slot]
        row = {**selected, 'id': selected['request_id'], 'unit': b.UID,
               'slot': slot, 'state': state, 'exposure': exposure}
        self.snap['tables']['requests'][row['id']] = row
        return row

    def check(self, reserve=0):
        return b.cost_check(self.snap, b.UID, b.c._utc(), reserve=reserve)

    def test_starting_bank_is_retained_with_unknown_charges_without_invoice(self):
        before = deepcopy(self.snap); result = self.check(b.ENVELOPE)
        self.assertEqual(result['new_estimated_reserved_usd'], '3.200000')
        self.assertEqual(result['new_remaining_usd'], '46.800000')
        self.assertTrue(result['actual_charges_unknown'])
        self.assertTrue(result['new_financial_uncertainty'])
        self.assertFalse(result['estimated_cost_policy']['blocking_financial_uncertainty'])
        self.assertEqual(before, self.snap)

    def test_new_hold_and_children_are_not_counted_twice_or_released(self):
        self.unit(); self.request()
        result = self.check()
        self.assertEqual(result['new_estimated_reserved_usd'], '5.860000')
        self.assertEqual(result['new_remaining_usd'], '44.140000')
        self.assertEqual(result['new_unit_child_usd'], '0.100000')
        self.assertEqual(result['added_exposure_usd'], '2.660000')
        self.assertFalse(result['child_counted_twice'])
        self.assertFalse(result['estimated_cost_policy']['hold_released'])

    def test_changed_hold_or_closed_parent_is_refused(self):
        for field, value in (('state', 'closed'), ('closure', 'invented'), ('reserve', 0)):
            self.snap['tables'] = deepcopy(self.parent['tables'])
            self.snap['tables']['units'][b.unsent.UID][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'Interrupted parent'):
                self.check()

    def test_new_changed_removed_or_settled_risk_stops(self):
        for mode in ('add', 'remove', 'settle'):
            self.snap['accounting']['financial_uncertainty'] = deepcopy(self.risk)
            risks = self.snap['accounting']['financial_uncertainty']
            if mode == 'add': risks['new'] = {'reason': 'inconsistent_usage_or_fee'}
            if mode == 'remove': risks.clear()
            if mode == 'settle': risks['prior']['settlement_proven'] = True
            with self.subTest(mode=mode), self.assertRaises(ValueError): self.check()

    def test_unknown_rejected_and_pending_acknowledgement_stop(self):
        self.unit()
        for state in ('unknown', 'rejected'):
            self.request(state=state)
            with self.subTest(state=state), self.assertRaises(ValueError): self.check()
        self.request(state='accepted')
        self.snap['accounting']['pending_acknowledgements'] = ['pending']
        with self.assertRaises(ValueError): self.check()

    def test_foreign_unit_and_closed_current_unit_stop(self):
        self.snap['tables']['units']['foreign'] = {'reserve': 100000, 'state': 'running'}
        self.snap['accounting']['combined_usd'] = '84.553258'
        with self.assertRaises(ValueError): self.check()
        self.snap['tables'] = deepcopy(self.parent['tables']); self.unit()
        self.snap['tables']['units'][b.UID]['state'] = 'closed'
        with self.assertRaises(ValueError): self.check()

    def test_child_overrun_is_counted_and_stops(self):
        self.unit(); self.request(exposure=b.ENVELOPE+1)
        self.snap['accounting']['combined_usd'] = '87.113259'
        result = b.classify(self.snap, b.UID)
        self.assertEqual(result['new_estimated_reserved_usd'], '5.860001')
        self.assertIn('uncovered_child', result['estimated_cost_policy']['blocking_reasons'])
        with self.assertRaises(ValueError): self.check()

    def test_cap_breach_and_wrong_unit_envelope_stop(self):
        self.unit(); self.request(exposure=48000000)
        self.snap['accounting']['combined_usd'] = '132.453258'
        result = b.classify(self.snap, b.UID)
        self.assertTrue(result['cap_exceeded']); self.assertEqual(result['new_remaining_usd'], '0.000000')
        with self.assertRaises(ValueError): self.check()
        self.snap['tables']['requests'] = {}
        self.snap['tables']['units'][b.UID]['reserve'] = 2600000
        self.snap['accounting']['combined_usd'] = '87.053258'
        with self.assertRaises(ValueError): self.check()

    def test_reminted_or_duplicate_identity_is_refused(self):
        self.unit(); row = self.request()
        row['id'] = 'accepted-old-slot-zero'
        with self.assertRaises(ValueError): self.check()
        self.request(); other = self.request(slot=1); other['payload_sha256'] = 'p0'
        with self.assertRaises(ValueError): self.check()

    def test_reserve_types_and_second_reservation_are_refused(self):
        for value in (True, -1, 2660001, float('inf')):
            with self.subTest(value=value), self.assertRaises(ValueError): self.check(value)
        self.unit()
        with self.assertRaises(ValueError): self.check(b.ENVELOPE)

    def test_native_total_and_original_five_dollars_cannot_disagree(self):
        self.snap['accounting']['combined_usd'] = '3.200000'
        with self.assertRaises(ValueError): self.check()
        self.snap['accounting']['combined_usd'] = '84.453258'
        self.snap['accounting']['original_five_dollar_reservation_retained'] = False
        with self.assertRaises(ValueError): self.check()

    def test_projection_uses_simple_policy_and_preserves_raw_risks(self):
        before = deepcopy(self.snap['accounting']['financial_uncertainty'])
        value = b.project(self.snap, self.parent)
        self.assertEqual(value['accounting']['remaining_usd'], '46.800000')
        self.assertFalse(value['accounting']['cap_exceeded'])
        self.assertTrue(value['accounting']['legacy_cap_exceeded'])
        self.assertEqual(value['accounting']['financial_uncertainty'], before)


if __name__ == '__main__': unittest.main()
