"""Focused production-seam checks; no real admission, credentials or HTTP."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from benchmark.partner_beta import source_fidelity_live as live
from tests.test_source_fidelity import claim, envelope, review


class ProductionSeamTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = live.build(live.c._utc())

    def test_same_scientific_slots_and_payloads_distinct_installation(self):
        p = self.plan; old = live.offline.build(live.op.policy.timestamp(p['manifest']['created_at']))
        self.assertEqual(p['manifest']['rows'], old['manifest']['rows'])
        self.assertNotEqual(p['experiment']['grant_sha256'], old['experiment']['grant_sha256'])
        self.assertEqual(p['experiment']['source'], old['experiment']['source'])
        for row in p['manifest']['rows']:
            self.assertEqual(live.codec.context(p, row), live.codec.context(old, row))
        self.assertTrue(live.p.read(live.p.ROOT / live.offline.AUTHORITY)['offline_implementation_only'])
        with self.assertRaisesRegex(ValueError, 'Offline native-copy'):
            live.offline.copy_only(SimpleNamespace(root=live.p.ROOT))
        changed = deepcopy(p); changed['manifest']['operator_config']['unit_cap_usd'] = '2.57'
        with self.assertRaises(ValueError): live.ensure(changed)

    def test_no_production_writer_or_secret_from_preparation(self):
        with patch.object(live, '_scope', None), patch('benchmark.local_settings.read_setting') as reader:
            supplier = live.Supplier('review_google')
            with self.assertRaisesRegex(ValueError, 'production runtime'):
                supplier(supplier.source['profile'])
            reader.assert_not_called()
        with self.assertRaisesRegex(ValueError, 'actual writer transaction'):
            live.guard(None, {}, self.plan, live.c._utc())
        self.assertFalse(live.op._RUNNING)
        self.assertFalse(live.op._PRODUCTION_OPERATORS)

    def test_existing_observer_keeps_exact_public_headers_body_route(self):
        p = self.plan; row = p['manifest']['rows'][0]; ctx = live.codec.context(p, row)
        rid = 'unit-fixture'; account = p['accounts'][row['kind']]
        request = {'state': 'sent', 'account': account, 'context': ctx,
                   'slot': 0, 'id': rid, 'payload_sha256': live.p.sha(ctx['payload'])}
        messages = []
        runtime = SimpleNamespace(mode='production', entry=object(),
            transport=SimpleNamespace(connection_type=live.op._ORIGINAL_HTTPS),
            _credential=(rid, 'offline-fixture-key'))
        reg = SimpleNamespace(plan=p, manifest=p['manifest'], runtime=runtime,
            store=SimpleNamespace(snapshot=lambda: {'tables': {'requests': {rid: request}}}),
            pending_request=rid, observations={rid: {'wire': None}},
            event=lambda *args: messages.append(args))
        connection = live.op._ORIGINAL_HTTPS('generativelanguage.googleapis.com', 443, timeout=240)
        connection.observed_route = [{'host': 'generativelanguage.googleapis.com', 'port': 443, 'timeout': 240}]
        headers = {'Content-Type': 'application/json', 'x-goog-api-key': 'offline-fixture-key'}
        body = live.p.encoded(ctx['payload']).encode()
        with patch.object(live.op, 'bound_authority'), patch.object(live.op._ORIGINAL_HTTPS, 'request') as sender:
            with self.assertRaisesRegex(ValueError, 'Exact consumed claim'):
                live.capture(reg, connection, 'POST', '/v1beta/interactions', body + b' ', headers)
            sender.assert_not_called()
            live.capture(reg, connection, 'POST', '/v1beta/interactions', body, headers)
            self.assertEqual(sender.call_args.kwargs['headers']['Api-Revision'], '2026-05-20')
            self.assertEqual(sender.call_args.kwargs['body'], body)
            self.assertEqual(sender.call_count, 1)
        self.assertIsNone(runtime._credential)
        self.assertEqual(messages[0][0], 'wire_entered')
        self.assertNotIn('offline-fixture-key', live.p.encoded(messages))
        connection.close()

    def test_closed_projection_retains_missing_and_actual_usage_separately(self):
        p = self.plan; row = p['manifest']['rows'][0]; ctx = live.codec.context(p, row)
        text = live.codec.wire.encoded(review(ctx, 'supported')).decode()
        value, bill, _, _ = live.codec.evaluate(p['manifest'], row, ctx,
            {'raw': envelope(row, text), 'http_status': 200})
        accepted = {'job_id': row['id'], 'state': 'accepted', 'value': value, 'billing': bill}
        missing_charge = {'job_id': p['manifest']['rows'][1]['id'], 'state': 'unknown', 'value': None, 'billing': None}
        snap = {'requests': [accepted, missing_charge], 'dispatches': 2, 'owned_accounting': {'held_fixture': True}}
        root = Path('/tmp/source-fidelity-report-unit-fixture'); original = live.p.read
        def read(path):
            if path == root / 'registration.json': return {'plan': p}
            if path == root / 'closure.json': return {'terminal_reason': 'halted_uncertainty_or_rejection'}
            return original(path)
        with patch.object(live.archive, 'reference'), patch.object(live.archive, '_load',
            return_value=(root, p['manifest'], None, snap, None, None, None, None)), patch.object(live.p, 'read', read):
            result = live.report(live.UID)
        self.assertEqual((result['accepted'], result['unknown'], result['unclaimed']), (1, 1, 14))
        self.assertEqual(result['known_token_cost_estimate_usd'], bill['token_estimate_usd'])
        self.assertEqual(result['unknown_charge_requests'], 1)
        self.assertEqual(result['observations']['missing_or_unresolved'], 15)
        self.assertIsNone(result['observations']['delivery_count'])
        self.assertIsNone(result['category_score'])
        self.assertEqual(len(result['observations']['strata']), 4)


if __name__ == '__main__': unittest.main()
