"""Behavior tests for the unsealed live binding; no network, key or ledger writes.

The inherited native lifecycle has its separate saved acceptance evidence.
These tests verify the delta: authority, actual-root guard and original supplier.
"""
from contextlib import ExitStack
from datetime import timedelta
import json
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from benchmark.partner_beta import action_observation_live as live
from benchmark.partner_beta import semantic_suppliers_v1 as credentials

p, op = live.p, live.op


class ActionLiveTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        for target in ('socket.socket', 'socket.create_connection',
                       'benchmark.local_settings.read_setting'):
            self.stack.enter_context(patch(target, side_effect=AssertionError('Offline test only')))

    def test_exact_authority_payload_and_unchanged_production_functions(self):
        authority = live.authority()
        self.assertEqual(authority['maximum_requests'], 1)
        self.assertEqual(authority['fixed_records'], 8)
        self.assertEqual(authority['maximum_seconds'], 3600)
        self.assertEqual(live.ENVELOPE, 180000)
        self.assertEqual(live.rows(), live.prototype.rows())
        request = live.batch.compose()
        self.assertEqual(request['body_sha256'],
            '2042602ccbf9961a5f4f1d350c36f91c1cfb4141c5226dc6ed8d1561b4a712f1')
        def keys(value):
            if isinstance(value, dict):
                return set(value).union(*(keys(v) for v in value.values()))
            if isinstance(value, list):
                return set().union(*(keys(v) for v in value))
            return set()
        self.assertFalse(any(k.startswith('expected') for k in keys(json.loads(request['body']['input']))))
        self.assertIs(live.Supplier.guard.__code__, live.prototype.previous.Supplier.guard.__code__)
        self.assertIs(live.Supplier.__call__.__code__, live.prototype.previous.previous.Supplier.__call__.__code__)
        self.assertIs(live.activate.__code__, live.prototype.previous.previous.activate.__code__)
        self.assertIs(live.capture.__code__, live.prototype.capture.__code__)

    def test_drifted_owner_and_expired_prices_fail_before_plan_build(self):
        original = p.digest
        with patch.object(p, 'digest', side_effect=lambda path:
                          'changed' if path == p.ROOT / live.OWNER else original(path)):
            with self.assertRaisesRegex(ValueError, 'owner approval'):
                live.authority()
        rate = p.read(p.ROOT / live.OWNER)['public_price_recheck']
        expires = op.policy.timestamp(rate['planning_evidence_expires_at'])
        with patch.object(live.prototype, 'build') as build:
            with self.assertRaisesRegex(ValueError, 'fresh public prices'):
                live.build(expires - timedelta(minutes=59))
            build.assert_not_called()

    def test_no_claim_or_wrong_role_cannot_read_credential(self):
        with self.assertRaises(ValueError):
            live.Supplier('review_minimax')
        supplier = live.Supplier('review_google')
        with patch.object(live, '_scope', None), patch.object(credentials.exact, 'verify') as verify:
            with self.assertRaisesRegex(ValueError, 'production runtime'):
                supplier(supplier.source['profile'])
            verify.assert_not_called()
        with patch.object(credentials, '_read_claimed') as read:
            with self.assertRaises(ValueError):
                supplier.guard()
            read.assert_not_called()

    def test_original_supplier_checks_reserved_claim_both_sides_of_fake_read(self):
        supplier = live.Supplier('review_google'); source = supplier.source
        handle = source['supplier_handle']; rid = 'offline-only'
        account = {k: source[k] for k in ('provider', 'model', 'account_ref', 'supplier_handle')}
        row = live.rows()[0]
        plan = {'accounts': {'review_google': account}}
        claim = {'id': rid, 'unit': live.UID, 'state': 'reserved', 'account': account,
                 'slot': 0, 'context': {'fixture': True}}
        snapshot = {'tables': {'requests': {rid: claim}}}
        record = SimpleNamespace(handles={handle: supplier}, clock=live.c._utc)
        runtime = object.__new__(op.Runtime)
        runtime.mode = 'production'; runtime.entry = SimpleNamespace(record=record)
        runtime.admit = Mock(); runtime.store = SimpleNamespace(snapshot=lambda: snapshot)
        runtime.registry = SimpleNamespace(pending_request=rid, plan=plan, manifest={'rows': [row]})
        runtime.transport = SimpleNamespace(supplier_handles={handle: supplier})
        with ExitStack() as stack:
            stack.enter_context(patch.object(op, '_RUNNING', {live.UID: runtime}))
            stack.enter_context(patch.object(live, '_scope', {'live': True, 'record': record}))
            production = stack.enter_context(patch.object(live, 'production_record'))
            budget = stack.enter_context(patch.object(live, 'decision'))
            carry = stack.enter_context(patch.object(live.s, 'carry_guard'))
            resend = stack.enter_context(patch.object(live, 'no_resend'))
            verify = stack.enter_context(patch.object(credentials.exact, 'verify'))
            reader = stack.enter_context(patch('benchmark.local_settings.read_setting', return_value='INERT-TEST-KEY'))
            self.assertEqual(supplier(source['profile']), 'INERT-TEST-KEY')
            for boundary in (production, runtime.admit, budget, carry, resend):
                self.assertEqual(boundary.call_count, 2)
            # Source-lineage reconstruction also verifies file metadata.
            self.assertGreaterEqual(verify.call_count, 2)
            self.assertEqual(reader.call_count, 1)
            carry.assert_called_with(snapshot, plan, sending=rid)
            resend.assert_called_with(record, snapshot, plan, row, claim['context'], sending=rid)
            reader.reset_mock()
            claim['state'] = 'accepted'
            with self.assertRaisesRegex(ValueError, 'reserved role'):
                supplier(source['profile'])
            reader.assert_not_called()
            claim['state'] = 'reserved'
            runtime.transport.supplier_handles[handle] = object()
            with self.assertRaisesRegex(ValueError, 'reserved role'):
                supplier(source['profile'])
            reader.assert_not_called()

    def test_real_root_guard_rejects_copy_or_unregistered_record(self):
        record = SimpleNamespace(root=p.ROOT, domain='real-project', project_id='offline-test')
        with patch.object(live, 'record_boundary'), \
             patch.object(live, '_scope', {'copy_test': False}), \
             patch.object(live.c, '_APPLICATION_INSTALLATIONS', {'offline-test': record}):
            live.production_record(record)
            live._scope['copy_test'] = True
            with self.assertRaisesRegex(ValueError, 'actual installation'):
                live.production_record(record)
            live._scope['copy_test'] = False
            with patch.object(live.c, '_APPLICATION_INSTALLATIONS', {}):
                with self.assertRaises(ValueError):
                    live.production_record(record)


if __name__ == '__main__':
    unittest.main()
