"""Full maintained HTTPAttempt -> owned journal -> authenticated score replay.

Only the socket is inert. No provider, account preflight or real key is used.
"""
from contextlib import ExitStack
from copy import deepcopy
from dataclasses import replace
import json
from types import MappingProxyType
import unittest
from unittest.mock import patch

from tests.test_bounded_canonical import b, c, p, op, canonical, response, Environment


class CanonicalTransportTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack(); self.envs = []
        self.forbidden = [self.stack.enter_context(patch(t, side_effect=AssertionError('No actual I/O')))
            for t in ('socket.socket', 'socket.create_connection', 'benchmark.local_settings.read_setting')]
        self.before = p.shared.runner.digest(p.ROOT / c.OWNED)
        self.stack.enter_context(b.isolated_binding())

    def tearDown(self):
        try:
            self.assertFalse(any(x.call_count for x in self.forbidden))
            self.assertEqual(p.shared.runner.digest(p.ROOT / c.OWNED), self.before)
            for e in self.envs: e.close()
        finally: self.stack.close()

    def env(self, suffix='', fault=None):
        e = Environment('transport-' + self._testMethodName + suffix); self.envs.append(e)
        canonical(e); e.wires = []; e.fault_slot = 2
        def supplier(profile):
            self.assertIn(profile, [b.profile(e.plan['manifest'], r) for r in e.plan['manifest']['rows']])
            e.suppliers.append(deepcopy(profile)); return 'ISOLATED-EPHEMERAL-KEY-NEVER-PERSIST'
        handles = MappingProxyType({**e.record.handles,
            **{a['supplier_handle']: supplier for a in e.plan['accounts'].values()}})
        e.record = replace(e.record, handles=handles); c._ISOLATED_INSTALLATIONS[e.project] = e.record
        class Connection:
            def __init__(self, host, port=443, timeout=240): self.host = host
            def request(self, method, path, body=None, headers=None):
                self.slot = len(e.wires)
                e.wires.append({'method': method, 'path': path, 'body': json.loads(body), 'headers': deepcopy(headers)})
                if fault == 'unknown' and self.slot == e.fault_slot: raise TimeoutError('Inert delivery uncertainty')
            def getresponse(self):
                saved = next(r for r in e.store().snapshot()['tables']['requests'].values()
                             if r['unit'] == e.uid and r['slot'] == self.slot)
                raw = response(e, self.slot, saved['context'], invalid=fault == 'invalid' and self.slot == e.fault_slot)
                return op.http.MockResponse(raw, 200, None)
            def close(self): pass
        e.entry = op._Entry(e.uid, e.record)
        e.transport = op._TransportAuthority(e.project, e.uid, p.encoded(e.plan['accounts']),
                                            handles, e.record.source_json, Connection)
        op._ISOLATED_BOUND_OPERATORS[e.project, e.uid] = e.entry
        op._ISOLATED_BOUND_TRANSPORTS[e.project, e.uid] = e.transport
        return e

    def test_maintained_sender_archive_and_score_roundtrip(self):
        e = self.env()
        with patch.object(op.http.HTTPAttempt, 'exchange', autospec=True, side_effect=op.http.HTTPAttempt.exchange) as send:
            result = op._execute(e.entry, transport=e.transport)
        self.assertEqual(send.call_count, 4); self.assertEqual(len(e.wires), 4)
        self.assertTrue(result['closed_verified']); self.assertTrue(result['fixture_only'])
        self.assertEqual(result['request_states'], {'accepted': 4})
        self.assertEqual(result['conversation_score']['point_score'], 100)  # authored fixture only
        self.assertEqual(result['missing'], []); self.assertIsNone(result['overall_score']); self.assertIsNone(result['category_scores'])
        self.assertEqual(b.archive.report(e.uid), result)
        for i, wire in enumerate(e.wires):
            row = e.plan['manifest']['rows'][i]
            if row['kind'] == 'judge_first':
                self.assertEqual(wire['headers']['Api-Revision'], '2026-05-20')
                self.assertEqual(wire['body']['response_format']['type'], 'text')
                self.assertEqual(wire['body']['response_format']['mime_type'], 'application/json')
                self.assertFalse(wire['body']['store'])
            else:
                self.assertTrue(wire['body']['reasoning_split'])
                self.assertIn('max_completion_tokens', wire['body'])
                self.assertNotIn('max_tokens', wire['body'])
            self.assertFalse(wire['body']['stream'])
        package, origin = op.paths(e.uid)
        for folder in (package, origin):
            for path in folder.iterdir():
                if path.is_file(): self.assertNotIn(b'ISOLATED-EPHEMERAL-KEY-NEVER-PERSIST', path.read_bytes())
        with self.assertRaisesRegex(ValueError, 'Consumed'):
            op._execute(e.entry, transport=e.transport)
        self.assertEqual(len(e.wires), 4)

    def test_rejected_and_uncertain_judges_remain_missing_and_stop(self):
        for fault, state in (('invalid', 'rejected'), ('unknown', 'unknown')):
            e = self.env(fault, fault=fault); result = op._execute(e.entry, transport=e.transport)
            self.assertEqual(len(e.wires), 3); self.assertEqual(len(e.suppliers), 3)
            self.assertEqual(result['request_states'], {'accepted': 2, state: 1})
            self.assertIsNone(result['conversation_score']); self.assertIsNone(result['overall_score'])
            self.assertEqual([r['state'] for r in result['missing']], [state, 'not_dispatched'])
            self.assertFalse(result['missing_is_zero']); self.assertEqual(b.archive.report(e.uid), result)
            self.assertEqual(result['budget']['allowance_epoch']['new_estimated_reserved_usd'], '2.000000')
            self.assertEqual(result['budget']['allowance_epoch']['new_remaining_usd'], '48.000000')

    def test_archive_tamper_is_not_a_new_score(self):
        e = self.env(); op._execute(e.entry, transport=e.transport)
        package, _ = op.paths(e.uid)
        with (package / 'exchange-events.jsonl').open('a') as stream: stream.write('\n')
        with self.assertRaisesRegex(ValueError, 'identity/bytes changed'):
            b.archive.report(e.uid)
        self.assertEqual(len(e.wires), 4)


if __name__ == '__main__': unittest.main()
