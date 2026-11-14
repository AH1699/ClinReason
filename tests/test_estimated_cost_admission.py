"""Small policy fixtures isolate decisions; real native readiness is separate."""
from contextlib import ExitStack
from copy import deepcopy
import unittest
from unittest.mock import patch

from benchmark.partner_beta import estimated_cost_admission as policy


class EstimatedCostPolicyTests(unittest.TestCase):
    def setUp(self):
        self.old = {'units': {'old': {'id': 'old', 'reserve': 360000, 'state': 'closed_uncertain', 'closure': 'sealed'}},
            'requests': {'old-r': {'id': 'old-r', 'unit': 'old', 'state': 'accepted', 'exposure': 171885,
                'logical': 'old-l', 'semantic': 'old-s', 'payload_sha256': 'old-p'}}, 'operations': {}}
        events = []
        for table, rows in self.old.items():
            for key, value in rows.items():
                events.append({'hash': 'last', 'body': policy.p.encoded({'row': {'table': table, 'key': key, 'value': value}})})
        self.risk = {'one': {'status': 'unresolved', 'settlement_proven': False},
                     'two': {'status': 'unresolved', 'settlement_proven': False}}
        self.fixed = {'risk': self.risk, 'parent': {'tables': self.old, 'event_count': len(events), 'journal_tail': 'last'}}
        self.snap = {'tables': deepcopy(self.old), 'events': deepcopy(events),
            'accounting': {'financial_uncertainty': deepcopy(self.risk), 'pending_acknowledgements': []}}
        self.assessment = {'effective_at': '2026-11-13T03:33:52Z', 'new_unknown_requests': [],
            'cap_exceeded': False, 'units': [], 'new_remaining_usd': '49.640000',
            'new_estimated_reserved_usd': '0.360000', 'new_financial_uncertainty': True}
        self.at = policy.t.timestamp('2026-11-14T06:00:00Z')
        stack = ExitStack(); self.addCleanup(stack.close)
        for name in ('socket.socket', 'socket.create_connection', 'sqlite3.connect', 'benchmark.local_settings.read_setting'):
            stack.enter_context(patch(name, side_effect=AssertionError('Policy fixture only')))
        stack.enter_context(patch.object(policy, 'facts', return_value=self.fixed))
        stack.enter_context(patch.object(policy, 'binding', return_value={'authority': 'same-epoch'}))
        stack.enter_context(patch.object(policy.previous.previous, 'facts', return_value={'parent': {'original': 'cutover'}}))
        self.assess = stack.enter_context(patch.object(policy.allowance, 'assess', return_value=self.assessment))

    def check(self, reserve=180000): return policy.check(self.snap, 'new', self.at, reserve=reserve)

    def test_explicit_policy_allows_fully_held_original_risks_without_clearing_flags(self):
        before = deepcopy(self.snap); result = self.check()
        self.assertTrue(result['new_financial_uncertainty'])
        self.assertFalse(result['estimated_cost_policy']['blocking_financial_uncertainty'])
        self.assertEqual(result['new_remaining_usd'], '49.640000')
        self.assertEqual(self.snap, before)
        self.assess.assert_called_once_with(self.snap, {'original': 'cutover'})

    def test_added_changed_removed_or_settled_financial_entry_stops(self):
        for mode in ('add', 'change', 'remove', 'settle'):
            self.snap['accounting']['financial_uncertainty'] = deepcopy(self.risk)
            risks = self.snap['accounting']['financial_uncertainty']
            if mode == 'add': risks['new'] = {'reason': 'inconsistent_usage'}
            if mode == 'change': risks['one']['reason'] = 'unexpected_fee'
            if mode == 'remove': risks.pop('one')
            if mode == 'settle': risks['two']['settlement_proven'] = True
            with self.subTest(mode=mode), self.assertRaises(ValueError): self.check()

    def test_unknown_delivery_cap_uncovered_and_acknowledgement_stop(self):
        for field, value in [('new_unknown_requests', ['uncertain']), ('cap_exceeded', True),
                             ('units', [{'uncovered_child_excess': True}])]:
            old = self.assessment[field]; self.assessment[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError): self.check()
            self.assessment[field] = old
        self.snap['accounting']['pending_acknowledgements'] = ['unknown-ack']
        with self.assertRaises(ValueError): self.check()

    def test_no_epoch_reset_or_reservation_over_headroom(self):
        for amount in (49640001, -1, True, float('inf')):
            with self.subTest(amount=amount), self.assertRaises(ValueError): self.check(amount)

    def test_parent_history_hold_and_event_are_immutable(self):
        self.snap['tables']['units']['old']['reserve'] = 0
        with self.assertRaisesRegex(ValueError, 'Retained'): self.check()
        self.snap['tables'] = deepcopy(self.old); self.snap['events'][-1]['hash'] = 'changed'
        with self.assertRaisesRegex(ValueError, 'prefix'): self.check()

    def test_closed_current_rejected_unknown_and_duplicate_stop(self):
        with self.assertRaisesRegex(ValueError, 'closed reopening'):
            policy.check(self.snap, 'old', self.at)
        for state in ('closed', 'closed_uncertain'):
            self.snap['tables']['units']['new'] = {'reserve': 180000, 'state': state, 'closure': 'done'}
            with self.assertRaises(ValueError): self.check()
        self.snap['tables']['units']['new']['state'] = 'running'
        for state in ('unknown', 'rejected'):
            self.snap['tables']['requests']['new-r'] = {'id': 'new-r', 'unit': 'new', 'state': state,
                'logical': 'new-l', 'semantic': 'new-s', 'payload_sha256': 'new-p'}
            with self.assertRaises(ValueError): self.check()
        r = self.snap['tables']['requests']['new-r']; r['state'] = 'accepted'
        for field in ('logical', 'semantic', 'payload_sha256'):
            old = r[field]; r[field] = self.old['requests']['old-r'][field]
            with self.subTest(field=field), self.assertRaises(ValueError): self.check()
            r[field] = old

    def test_concurrent_work_and_unbounded_reserve_stop(self):
        self.snap['tables']['units']['other'] = {'reserve': 180000, 'state': 'running', 'closure': None}
        with self.assertRaises(ValueError): self.check()
        self.snap['tables']['units']['other']['state'] = 'closed'
        with self.assertRaises(ValueError): self.check()
        self.snap['tables']['units']['other']['closure'] = 'sealed'
        self.check()
        for amount in (0, -1, True, 'unknown'):
            self.snap['tables']['units']['other']['reserve'] = amount
            with self.subTest(amount=amount), self.assertRaises(ValueError): self.check()

    def test_frozen_planned_repeats_are_preserved_but_new_duplicate_is_refused(self):
        old_repeat = {**self.old['requests']['old-r'], 'id': 'old-repeat',
                      'logical': 'old-repeat-l', 'semantic': 'old-repeat-s'}
        self.old['requests']['old-repeat'] = deepcopy(old_repeat)
        self.snap['tables']['requests']['old-repeat'] = deepcopy(old_repeat)
        self.snap['events'].append({'hash': 'last', 'body': policy.p.encoded({
            'row': {'table': 'requests', 'key': 'old-repeat', 'value': old_repeat}})})
        self.fixed['parent']['event_count'] = len(self.snap['events'])
        before = deepcopy(self.snap)
        self.check()
        self.assertEqual(self.snap, before)
        self.snap['tables']['requests']['new-r'] = {**old_repeat, 'id': 'new-r',
            'unit': 'new', 'logical': 'new-l', 'semantic': 'new-s'}
        with self.assertRaisesRegex(ValueError, 'duplicate_payload_sha256'):
            self.check()

    def test_finite_inflight_carry_only_exact_claim(self):
        plan = {'run_id': 'new', policy.FIELD: policy.binding(), 'manifest': {'created_at': self.at.isoformat()}}
        self.snap['tables']['requests']['new-r'] = {'id': 'new-r', 'unit': 'new', 'state': 'reserved',
            'logical': 'new-l', 'semantic': 'new-s', 'payload_sha256': 'new-p'}
        with self.assertRaisesRegex(ValueError, 'cannot be carried'): policy.carry(self.snap, plan)
        policy.carry(self.snap, plan, sending='new-r')
        with self.assertRaises(ValueError): policy.carry(self.snap, plan, sending='old-r')


if __name__ == '__main__': unittest.main()
