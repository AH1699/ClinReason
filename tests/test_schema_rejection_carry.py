"""Pure named-policy checks on a saved snapshot, not native admission."""
from contextlib import ExitStack
from copy import deepcopy
import json
import sqlite3
import unittest
from unittest.mock import patch

from benchmark.partner_beta import schema_rejection_carry as c


def snapshot():
    f = c.facts()
    with sqlite3.connect((c.p.ROOT / c.ARCHIVE / 'execution.sqlite').as_uri() + '?mode=ro&immutable=1', uri=True) as db:
        events = [{'seq': seq, 'body': body, 'hash': digest}
                  for seq, body, digest in db.execute('SELECT seq,body,hash FROM events ORDER BY seq')]
    risk = c.p.read(c.p.ROOT / 'data/audit/action_live_replay_v1.json')['result']['budget']
    return {'metadata': f['metadata'], 'tables': f['parent']['tables'], 'events': events, 'accounting': risk}


class NamedSchemaCarryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = snapshot()
        c.closed.facts()

    def setUp(self):
        self.snap = deepcopy(self.original)
        self.at = c.t.timestamp('2026-11-13T23:30:00Z')
        stack = ExitStack(); self.addCleanup(stack.close)
        for target in ('socket.socket', 'socket.create_connection', 'sqlite3.connect',
                       'benchmark.local_settings.read_setting'):
            stack.enter_context(patch(target, side_effect=AssertionError('Pure policy only')))

    def check(self, reserve=180000):
        return c.check(self.snap, c.NEXT_UID, self.at, reserve=reserve)

    def add_unit(self, uid=None, reserve=180000):
        uid = uid or c.NEXT_UID
        unit = deepcopy(self.snap['tables']['units'][c.UID])
        unit.update(id=uid, reserve=reserve, state='active', closure=None)
        unit['plan']['run_id'] = uid
        self.snap['tables']['units'][uid] = unit
        self.snap['accounting']['combined_usd'] = c.t.dollars(c.t.ticks('81.433258') + reserve)

    def test_exact_risk_allowed_but_original_flags_and_guard_unchanged(self):
        before = deepcopy(self.snap)
        result = self.check()
        self.assertTrue(result['new_financial_uncertainty'])
        self.assertFalse(result['schema_rejection_carry']['blocking_financial_uncertainty'])
        self.assertEqual(result['new_estimated_reserved_usd'], '0.180000')
        self.assertEqual(result['new_remaining_usd'], '49.820000')
        self.assertEqual(self.snap, before)
        with self.assertRaisesRegex(ValueError, 'uncertainty limit'):
            c.allowance.check(self.snap, c.closed.facts()['parent'], self.at, reserve=0)

    def test_named_risk_cannot_disappear_or_change(self):
        for change in ('remove', 'fee', 'settled', 'add'):
            self.snap = deepcopy(self.original)
            risk = self.snap['accounting']['financial_uncertainty']
            if change == 'remove': risk.clear()
            if change == 'fee': risk[c.RID]['reason'] = 'unexpected_fee'
            if change == 'settled': risk[c.RID]['settlement_proven'] = True
            if change == 'add': risk['another'] = deepcopy(risk[c.RID])
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, 'new uncertainty'):
                self.check()

    def test_parent_hold_rows_and_event_prefix_are_immutable(self):
        for kind in ('outer', 'child', 'state', 'outcome', 'event'):
            self.snap = deepcopy(self.original)
            if kind == 'outer': self.snap['tables']['units'][c.UID]['reserve'] = 179999
            if kind == 'child': self.snap['tables']['requests'][c.RID]['exposure'] = 0
            if kind == 'state': self.snap['tables']['units'][c.UID]['state'] = 'active'
            if kind == 'outcome': self.snap['tables']['requests'][c.RID]['outcome']['http_status'] = 200
            if kind == 'event': self.snap['events'][401]['hash'] = 'changed'
            with self.subTest(kind=kind), self.assertRaises(ValueError): self.check()

    def test_foreign_unit_and_pending_acknowledgement_block(self):
        self.add_unit('foreign')
        with self.assertRaisesRegex(ValueError, 'new uncertainty'): self.check()
        self.snap = deepcopy(self.original)
        self.snap['accounting']['pending_acknowledgements'] = ['pending']
        with self.assertRaisesRegex(ValueError, 'new uncertainty'): self.check()

    def test_new_unknown_rejection_and_uncovered_child_block(self):
        for state, exposure in [('unknown', 171885), ('rejected', 171885), ('accepted', 180001)]:
            self.snap = deepcopy(self.original); self.add_unit()
            self.snap['tables']['requests']['new'] = {'id': 'new', 'unit': c.NEXT_UID,
                                                      'state': state, 'exposure': exposure}
            if exposure > 180000:
                self.snap['accounting']['combined_usd'] = '81.613259'
            with self.subTest(state=state, exposure=exposure), self.assertRaises(ValueError): self.check(0)

    def test_same_epoch_headroom_and_contained_child_not_double_counted(self):
        self.add_unit()
        self.snap['tables']['requests']['new'] = {'id': 'new', 'unit': c.NEXT_UID,
                                                  'state': 'accepted', 'exposure': 10000}
        result = self.check(0)
        self.assertEqual(result['new_estimated_reserved_usd'], '0.360000')
        self.assertEqual(result['new_remaining_usd'], '49.640000')
        self.assertEqual(result['old_estimated_reserved_usd'], '81.253258')
        self.assertFalse(result['child_counted_twice'])
        with self.assertRaises(ValueError): self.check(49640001)
        with self.assertRaises(ValueError): self.check(-1)
        with self.assertRaises(ValueError): self.check(True)

    def test_no_resend_carry_only_exact_current_claim_and_binding(self):
        plan = {'run_id': c.NEXT_UID, c.FIELD: c.binding(),
                'manifest': {'created_at': self.at.isoformat()}}
        c.carry(self.snap, plan)
        self.add_unit()
        self.snap['tables']['requests']['new'] = {'id': 'new', 'unit': c.NEXT_UID,
                                                  'state': 'reserved', 'exposure': 171885}
        with self.assertRaisesRegex(ValueError, 'cannot be carried'): c.carry(self.snap, plan)
        c.carry(self.snap, plan, sending='new')
        with self.assertRaises(ValueError): c.carry(self.snap, plan, sending=c.RID)
        plan[c.FIELD]['version'] = 'changed'
        with self.assertRaises(ValueError): c.carry(self.snap, plan, sending='new')

    def test_no_generic_exception_and_approval_source_drift_fails(self):
        with self.assertRaises(ValueError): c.classify(self.snap, 'arbitrary-new-run')
        original = c.p.digest
        with patch.object(c.p, 'digest', side_effect=lambda p: 'changed' if p == c.p.ROOT / c.APPROVAL else original(p)):
            with self.assertRaisesRegex(ValueError, 'Carry evidence changed'): self.check()


if __name__ == '__main__': unittest.main()
