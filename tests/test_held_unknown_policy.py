"""Offline policy, original archive replay and actual isolated transactions.

Fixture projection does NOT claim its accounts/request IDs are native evidence.
No HTTP exchange, even inert, or supplier callback is needed for these guards.
"""
from contextlib import ExitStack
from copy import deepcopy
import json
import sqlite3
from types import MappingProxyType, SimpleNamespace
import unittest
from unittest.mock import patch

from benchmark.partner_beta import held_unknown_policy as h
from tests.test_allowance_enforcement_v1 import bind_epoch, install, retask_fixture
from tests.test_semantic_unit_integration_v1 import Environment, close_unit

c, p, s, op = h.c, h.p, h.s, h.op


def native_replay():
    # Original generation, consumed producer identity, denied handles only.
    from benchmark.partner_beta import exposure_review as original
    registration = json.loads((h.ROOT / h.ARCHIVE / 'registration.json').read_bytes())
    with original.active(), original.installed_reader(registration['plan'], guarded=False) as record:
        entry = op._Entry(h.UID, record, consumed=True)
        transport = op._TransportAuthority(record.project_id, h.UID,
            p.encoded(registration['plan']['accounts']), record.handles, record.source_json)
        key = (record.project_id, h.UID)
        with patch.object(op, '_PRODUCTION_OPERATORS', MappingProxyType({key: entry})), \
             patch.object(op, '_PRODUCTION_TRANSPORTS', MappingProxyType({key: transport})):
            report = original.report(h.UID)
            ref = original.archive.reference(h.UID)
            view = original.archive._ArchivedCoordinator(ref, registration)
            with sqlite3.connect((h.ROOT / h.ARCHIVE / 'execution.sqlite').as_uri() + '?mode=ro&immutable=1', uri=True) as db:
                db.row_factory = sqlite3.Row
                snap = view._read(db)
    return snap, report


class HeldPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with ExitStack() as stack:
            for name in ('socket.socket', 'socket.create_connection', 'benchmark.local_settings.read_setting',
                         'benchmark.partner_beta.shared_operator_v1.run',
                         'benchmark.partner_beta.owned_coordinator_v1.OwnedCoordinator._write',
                         'benchmark.partner_beta.exposure_review.supplier_source'):
                stack.enter_context(patch(name, side_effect=AssertionError('Original replay is read-only')))
            cls.fixed = h.evidence()
            cls.native, cls.report = native_replay()
        cls.before = {path: op.p.digest(h.ROOT / path) for path in (
            c.OWNED, 'work/offline-beta-deliveries/2026-11-11/clinreason-offline-beta.zip')}

    def setUp(self):
        self.stack = ExitStack(); self.envs = []
        self.denied = [self.stack.enter_context(patch(name, side_effect=AssertionError('Offline only')))
            for name in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection',
                         'benchmark.local_settings.read_setting', 'benchmark.partner_beta.shared_operator_v1.run')]

    def tearDown(self):
        try:
            self.assertTrue(all(op.p.digest(h.ROOT / path) == digest for path, digest in self.before.items()))
            self.assertTrue(all(not e.calls and not e.suppliers for e in self.envs))
            self.assertTrue(all(m.call_count == 0 for m in self.denied))
        finally: self.stack.close()
        self.assertIs(h.epoch.guard, h._guard)
        self.assertFalse(h._projections or op._RUNNING or op._PRODUCTION_OPERATORS or c._APPLICATION_INSTALLATIONS)

    def env(self):
        self.stack.enter_context(h.offline_scope())
        env = Environment('held-' + self._testMethodName)
        self.envs.append(env); self.stack.callback(env.close)
        env.build(uid=h.UID)
        m = env.plan['manifest']; settings = m['semantic_settings']['candidate']
        settings.update(input_token_ceiling=200000, billed_output_ceiling=32768)
        settings['generation'] = {'max_output_tokens': 32768}
        m['prices']['roles']['candidate'] = ['0.30', '1.20']
        m['operator_config'].update(unit_cap_usd='0.230000', intent_cap_usd='0.230000')
        cutover = bind_epoch(env)
        store, unit = env.start(); args = env.args(store)
        claim = store.claim(unit, *args); send = store.dispatch(claim, args[2])
        row = store.consume_send(send, args[2]); store.retain_unknown(unit, row['id'])
        close_unit(store, unit)
        parent = s.frozen_parent(store.snapshot()); self.projected_rid = row['id']
        self.assertNotEqual(row['id'], h.RID)  # Explicit fixture projection, not native provenance.
        env.build(uid='distinct-held-policy-' + self._testMethodName, parent=parent)
        retask_fixture(env, 'HC-MT-REASON-029/update/3', 'en')
        bind_epoch(env, cutover=cutover)
        plan = deepcopy(env.plan); plan[h.FIELD] = h.binding(); install(env, plan)
        self.stack.enter_context(h.isolated_projection(env.record, parent))
        self.projected_parent = parent
        return env

    def native_plan(self):
        return {h.FIELD: self.fixed['binding'], 'run_id': 'uninstalled-distinct-assessment-only',
                'new_grant': {'parent': self.fixed['parent']}}

    def test_original_generation_replay_is_unchanged_and_native_assessment_is_not_activation(self):
        saved = json.loads((h.ROOT / h.ARCHIVE / 'analysis.json').read_bytes())
        self.assertEqual(self.report, saved)
        result = h.assess_native(self.native, self.native['accounting']['allowance_epoch'], self.native_plan())
        self.assertTrue(result['new_financial_uncertainty'])
        self.assertFalse(result['held_unknown_policy']['blocking_financial_uncertainty'])
        self.assertFalse(result['held_unknown_policy']['actual_native_admission'])
        self.assertEqual(result['new_estimated_reserved_usd'], '4.460000')
        self.assertEqual(result['new_remaining_usd'], '45.540000')
        self.assertEqual(self.native['tables']['requests'][h.RID]['state'], 'unknown')
        with self.assertRaisesRegex(ValueError, 'no native activation'):
            h.guard(SimpleNamespace(domain='real-project'), self.native, self.native_plan(), p.timestamp('2026-11-11T17:00:00Z'))

    def test_native_target_payload_closure_source_hold_and_prefix_drift_refuse(self):
        for field in self.fixed['binding']:
            plan = self.native_plan(); plan[h.FIELD] = deepcopy(plan[h.FIELD]); plan[h.FIELD][field] = 'changed'
            with self.subTest(binding=field), self.assertRaises(ValueError):
                h.assess_native(self.native, self.native['accounting']['allowance_epoch'], plan)
        for table, key, field, value in (
            ('units', h.UID, 'state', 'closed'), ('units', h.UID, 'reserve', 229999),
            ('units', h.UID, 'closure', 'changed'), ('requests', h.RID, 'state', 'accepted'),
            ('requests', h.RID, 'exposure', 229118), ('requests', h.RID, 'payload_sha256', 'changed')):
            snap = deepcopy(self.native); snap['tables'][table][key][field] = value
            with self.subTest(table=table, field=field), self.assertRaises(ValueError):
                h.assess_native(snap, snap['accounting']['allowance_epoch'], self.native_plan())
        snap = deepcopy(self.native); snap['events'][0]['body'] = '{}'
        with self.assertRaises((ValueError, KeyError)):
            h.assess_native(snap, snap['accounting']['allowance_epoch'], self.native_plan())
        with patch.object(h, 'SUMMARY_SHA', '0'*64), self.assertRaisesRegex(ValueError, 'evidence changed'):
            h.evidence()

    def test_actual_isolated_admission_claim_and_both_send_phases_keep_parent_and_hold(self):
        env = self.env(); store = env.store(); before = store.snapshot()
        with self.assertRaisesRegex(ValueError, 'uncertainty limit'):
            h._guard(env.record, before, env.plan, env.record.clock())
        with self.assertRaisesRegex(ValueError, 'Consumed|consumed'):
            s.no_resend(env.record, before, env.plan, env.plan['manifest']['rows'][0],
                        before['tables']['requests'][self.projected_rid]['context'])
        unit = store.admit(env.uid, env.plan); store.start(unit)
        args = env.args(store); claim = store.claim(unit, *args)
        send = store.dispatch(claim, args[2]); row = store.consume_send(send, args[2])
        self.assertEqual(row['state'], 'sent')
        store.record_outcome(unit, row['id'], env.raw(0), 200); close_unit(store, unit)
        after = store.snapshot()
        for name, rows in self.projected_parent['tables'].items():
            self.assertEqual({k: after['tables'][name][k] for k in rows}, rows)
        n = self.projected_parent['event_count']
        self.assertEqual(after['events'][:n], before['events'][:n])
        self.assertEqual(after['tables']['requests'][self.projected_rid]['state'], 'unknown')
        self.assertEqual(after['tables']['units'][h.UID]['reserve'], 230000)
        self.assertEqual(after['accounting']['allowance_epoch']['new_estimated_reserved_usd'], '2.230000')
        self.assertTrue(after['accounting']['allowance_epoch']['new_financial_uncertainty'])
        with self.assertRaises(ValueError): store.admit(env.uid, env.plan)
        with self.assertRaises(ValueError): store.consume_send(send, args[2])

    def test_additional_unknown_stops_without_releasing_either_unit(self):
        env = self.env(); store, unit = env.start(); args = env.args(store)
        q = store.claim(unit, *args); send = store.dispatch(q, args[2]); row = store.consume_send(send, args[2])
        store.retain_unknown(unit, row['id'])
        # An unknown candidate cannot construct a dependent judge context. The
        # next-slot transaction must refuse at its uncertainty guard BEFORE
        # checking such a context; do not reuse the consumed slot-0 operation.
        with self.assertRaisesRegex(ValueError, 'uncertainty stop'): store.claim(unit, 1, None, None)
        snap = store.snapshot()
        self.assertEqual(snap['tables']['requests'][row['id']]['state'], 'unknown')
        self.assertEqual(snap['tables']['units'][env.uid]['reserve'], 2000000)
        self.assertEqual(snap['tables']['units'][h.UID]['reserve'], 230000)

    def test_fee_anomaly_and_incurred_over_cap_usage_remain_durable(self):
        env = self.env(); store, unit = env.start(); args = env.args(store)
        q = store.claim(unit, *args); send = store.dispatch(q, args[2]); row = store.consume_send(send, args[2])
        raw = json.loads(env.raw(0, fees=True))
        raw['usage'] = {'prompt_tokens': 100, 'completion_tokens': 300000000, 'total_tokens': 300000100}
        store.record_outcome(unit, row['id'], p.encoded(raw).encode(), 200)
        snap = store.snapshot(); state = snap['accounting']['allowance_epoch']
        self.assertTrue(state['cap_exceeded'])
        self.assertGreater(snap['tables']['requests'][row['id']]['exposure'], 50000000)
        self.assertIn(row['id'], snap['accounting']['financial_uncertainty'])
        with self.assertRaises(ValueError): store.claim(unit, *env.args(store, 1))

    def test_pending_commit_acknowledgement_blocks_without_recreated_permit(self):
        env = self.env(); store, unit = env.start()
        with self.assertRaises(c.proven.CommitUncertain): store.claim(unit, *env.args(store), fault='after_commit')
        snap = store.snapshot()
        self.assertTrue(snap['accounting']['pending_acknowledgements'])
        with self.assertRaises(ValueError): store.claim(unit, *env.args(store))
        self.assertEqual(snap['tables']['units'][env.uid]['reserve'], 2000000)

    def test_budget_foreign_unit_and_policy_drift_refuse(self):
        env = self.env(); snap = env.store().snapshot()
        with self.assertRaisesRegex(ValueError, 'budget or uncertainty stop'):
            h.guard(env.record, snap, env.plan, env.record.clock(), reserve=49770001)
        # Exercise the pure foreign-unit predicate with a complete row; a
        # malformed row would fail decoding before reaching this policy.
        bad = deepcopy(snap); foreign = deepcopy(bad['tables']['units'][h.UID])
        foreign.update(id='foreign', state='running'); bad['tables']['units']['foreign'] = foreign
        result = h._decision(bad, snap['accounting']['allowance_epoch'], env.plan,
                             self.projected_parent, self.projected_rid)
        self.assertTrue(result['held_unknown_policy']['blocking_financial_uncertainty'])
        bad_plan = deepcopy(env.plan); bad_plan[h.FIELD]['request_id'] = 'different'
        with self.assertRaises(ValueError): h.guard(env.record, snap, bad_plan, env.record.clock())
        with patch.object(h, 'sources', return_value={}):
            with self.assertRaises(ValueError): env.store().admit(env.uid, env.plan)

    def test_no_opt_in_keeps_original_guard_and_unregistered_projection_refuses(self):
        env = self.env(); snap = env.store().snapshot()
        key = (env.record.project_id, id(env.record)); registration = h._projections.pop(key)
        try:
            with self.assertRaisesRegex(ValueError, 'No registered'): h.guard(env.record, snap, env.plan, env.record.clock())
        finally: h._projections[key] = registration
        with patch.object(h, '_guard', return_value='legacy') as prior:
            self.assertEqual(h.guard(None, None, {}, None), 'legacy'); self.assertEqual(prior.call_count, 1)

    def test_fee_uncertainty_below_cap_still_blocks(self):
        env = self.env(); store, unit = env.start()
        row = env.complete(store, unit, fees=True)
        snap = store.snapshot()
        self.assertFalse(snap['accounting']['allowance_epoch']['cap_exceeded'])
        self.assertIn(row['id'], snap['accounting']['financial_uncertainty'])
        with self.assertRaisesRegex(ValueError, 'uncertainty stop'):
            store.claim(unit, *env.args(store, 1))
        self.assertEqual(store.snapshot()['tables']['requests'][row['id']], snap['tables']['requests'][row['id']])

    def drift_at(self, phase):
        env = self.env(); store, unit = env.start(); args = env.args(store)
        if phase != 'claim': token = store.claim(unit, *args)
        if phase == 'send': token = store.dispatch(token, args[2])
        before = store.snapshot()
        with patch.object(h, 'binding', return_value={}), self.assertRaisesRegex(ValueError, 'Policy/source'):
            if phase == 'claim': store.claim(unit, *args)
            elif phase == 'dispatch': store.dispatch(token, args[2])
            else: store.consume_send(token, args[2])
        self.assertEqual(store.snapshot(), before)

    def test_policy_rechecked_at_claim(self): self.drift_at('claim')
    def test_policy_rechecked_at_dispatch(self): self.drift_at('dispatch')
    def test_policy_rechecked_at_send(self): self.drift_at('send')


if __name__ == '__main__': unittest.main()
