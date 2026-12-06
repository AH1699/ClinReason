"""Explicit disposable native lane. Never part of portable/consumed acceptance."""
from copy import deepcopy
from pathlib import Path
import hashlib
import json
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from benchmark.partner_beta import unified_native_panel_v1 as n


class NativePanelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Preparation checks real non-secret saved sources read-only, no DB write.
        cls.original = n.prepare(n.read(n.MATERIAL / 'PRICE_EVIDENCE.json')['observed_at'] + 60)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.root = Path(self.tmp.name)
        self.old = self.root / 'inherited'; self.old.write_bytes(b'protected prior exposure')
        for name in ('canonical.lock', 'legacy.lock'): (self.root / name).touch()
        self.now = self.original['spec']['started_at']; self.mono = 100.
        self.m = deepcopy(self.original); self.m['test_only'] = True
        self.m['disposable_root'] = str(self.root)
        self.m['source_pins'] = {}
        self.m['inherited']['protected_files'] = {'inherited': n.binding.digest(self.old)}
        self.m['inherited']['shared_lock_paths'] = ['canonical.lock', 'legacy.lock']
        self.rehash()
        self.book = self.root / 'new.sqlite'; self.run = self.root / 'run'
        self.store = n.Store(self.book, self.m, root=self.root, clock=lambda: self.now)
        self.sent = []

    def tearDown(self): self.tmp.cleanup()

    def rehash(self):
        self.m.pop('manifest_sha256', None); self.m['manifest_sha256'] = n.sha(self.m)

    def fake(self, request):
        self.sent.append(request['id']); self.now += .01; self.mono += .01
        return 200, n.bridge.encoded(n.bridge.software_envelope(request)), True

    def execute(self, sender=None, hook=lambda v: None):
        with self.store.lease():
            self.store.create()
            return n.execute(self.store, sender or self.fake, self.run, hook=hook, monotonic=lambda: self.mono)

    def test_full24_fixed_bytes_replay_missingness_holds_and_no_reuse(self):
        with patch('socket.socket', side_effect=AssertionError('No network in proof')):
            snap = self.execute(); result = n.replay(self.run, self.book)
        self.assertEqual(result['outcomes'], {'accepted': 24})
        self.assertEqual(len(set(self.sent)), 24)
        self.assertEqual(result['new_retained_micro'], 2500000)
        self.assertEqual(result['fresh_available_micro'], 97500000)
        self.assertTrue(result['test_only'])
        self.assertEqual(sum(g['collector']['numeric_criterion_observations'] for g in result['groups']), 36)
        self.assertEqual(sum(g['collector']['planned_criterion_observations'] for g in result['groups']), 84)
        for g in result['groups']:
            self.assertIsNone(g['collector']['result']['raw_overall']['score'])
            for row in g['collector']['result']['six_groups'].values(): self.assertIsNone(row['score'])
        with self.store.lease(), self.assertRaises(ValueError): self.store.claim(n.UNIT)
        self.assertEqual(snap['prior_retained_micro'], 67420000)

    def test_timeout_single_intent_full_hold_rest_unsent_no_resume(self):
        def timeout(r): self.sent.append(r['id']); raise TimeoutError('private text must not persist')
        self.execute(timeout); result = n.replay(self.run, self.book)
        self.assertEqual(result['outcomes'], {'unknown': 1, 'not_dispatched': 23})
        self.assertEqual(result['new_retained_micro'], 2500000)
        self.assertEqual(result['known_conservative_estimate_micro'], 0)
        self.assertNotIn('private text', ''.join(p.read_text() for p in self.run.iterdir()))
        other = n.Store(self.book, self.m, root=self.root, clock=lambda: self.now)
        with other.lease(), self.assertRaises(ValueError): other.claim(n.UNIT)

    def test_accepted_review_bad_usage_remains_observation_but_stops(self):
        def bad(r):
            self.sent.append(r['id']); data = n.bridge.software_envelope(r); data['usage']['total_tokens'] += 1
            return 200, n.bridge.encoded(data), True
        self.execute(bad); result = n.replay(self.run, self.book)
        self.assertEqual(result['outcomes'], {'unknown': 1, 'not_dispatched': 23})
        self.assertEqual(result['review_outcomes'], {'accepted': 1})
        self.assertEqual(result['known_conservative_estimate_micro'], 0)

    def test_rejected_vector_preserved_cost_and_immediate_stop(self):
        def bad(r):
            self.sent.append(r['id']); data = n.bridge.software_envelope(r)
            data['steps'][0]['content'][0]['text'] = '{}'
            return 200, n.bridge.encoded(data), True
        self.execute(bad); result = n.replay(self.run, self.book)
        self.assertEqual(result['outcomes'], {'rejected': 1, 'not_dispatched': 23})
        self.assertGreater(result['known_conservative_estimate_micro'], 0)

    def test_outside_scenario_records_estimate_and_stops_even_with_hold_headroom(self):
        def big(r):
            data = n.bridge.software_envelope(r)
            data['usage'].update(total_input_tokens=70000, total_tokens=70040, input_tokens_by_modality=[{'modality': 'text', 'tokens': 70000}])
            return 200, n.bridge.encoded(data), True
        self.execute(big); result = n.replay(self.run, self.book)
        self.assertEqual(result['outcomes'], {'accepted': 1, 'not_dispatched': 23})
        self.assertEqual(result['stop_reason'], 'provider_or_review_guard')
        self.assertGreater(result['known_conservative_estimate_micro'], 0)

    def test_crash_after_admission_or_intent_never_resumes(self):
        with self.store.lease():
            self.store.create(); self.store.admit(self.m['spec'], self.m['requests']); self.store.claim(n.UNIT)
        with self.store.lease(), self.assertRaises(ValueError): self.store.claim(n.UNIT)
        with self.store.lease(), self.assertRaises(ValueError): self.store.admit(self.m['spec'], self.m['requests'])

    def test_deadline_and_clock_regression_stop_between_requests(self):
        for mode in ('deadline', 'regression'):
            with self.subTest(mode=mode):
                if mode == 'regression':
                    self.tearDown(); self.setUp()
                def hook(v):
                    if v['phase'] == 'settled':
                        if mode == 'deadline': self.now += n.WINDOW; self.mono += n.WINDOW
                        else: self.now -= 10
                self.execute(hook=hook); result = n.replay(self.run, self.book)
                self.assertEqual(result['outcomes'], {'accepted': 1, 'not_dispatched': 23})

    def test_atomic_admission_rollback_inherited_identity_and_competing_lease(self):
        with self.store.lease():
            self.store.create()
            def crash(): raise RuntimeError('injected')
            with self.assertRaises(RuntimeError): self.store.admit(self.m['spec'], self.m['requests'], before_commit=crash)
            self.assertEqual(self.store.snapshot()['new_held_micro'], 0)
            other = n.Store(self.book, self.m, root=self.root, clock=lambda: self.now)
            with self.assertRaises(BlockingIOError):
                with other.lease(): pass
            self.store.a['blocked']['id'].append(self.m['requests'][0]['id'])
            with self.assertRaises(ValueError): self.store.admit(self.m['spec'], self.m['requests'])

    def test_partial_response_unknown_and_receipt_or_clock_tamper_refused(self):
        def partial(r): return 200, b'{"partial":', False
        self.execute(partial); result = n.replay(self.run, self.book)
        self.assertEqual(result['outcomes']['unknown'], 1)
        path = self.run / 'capture-00.json'; value = n.read(path)
        value['timing']['end']['wall'] += 1; path.write_bytes(n.bridge.encoded(value))
        with self.assertRaises(ValueError): n.replay(self.run, self.book)

    def test_source_drift_native_path_and_stale_price_rejected(self):
        self.old.write_text('changed')
        with self.assertRaises(ValueError):
            with self.store.lease(): pass
        native = deepcopy(self.m); native['test_only'] = False
        native.pop('manifest_sha256'); native['manifest_sha256'] = n.sha(native)
        with self.assertRaises(ValueError): n.Store(self.book, native, root=self.root).verify()
        with self.assertRaises(ValueError): n.prepare(self.original['spec']['evidence_expires_at'])

    def test_transport_exact_body_headers_bounded_read_no_second_request(self):
        seen = []; request = self.m['bundles'][0]['requests'][0]
        class Reply:
            status = 200
            def read(self, limit):
                self.assert_limit = limit; return b'{}'
            def getheader(self, key): return '2'
        class Connection:
            def __init__(self, host, timeout): seen.append(('connect', host, timeout))
            def request(self, method, path, body, headers): seen.append(('post', method, path, body, headers))
            def getresponse(self): return Reply()
            def close(self): seen.append(('closed',))
        t = n.Transport(self.m, Connection, lambda provider: 'fake-test-credential')
        self.assertEqual(t(request), (200, b'{}', True))
        self.assertEqual(seen[1][3], n.bridge.encoded(request['body']))
        self.assertEqual(seen[1][4]['Api-Revision'], '2026-05-20')
        with self.assertRaises(ValueError): t(request)
        self.assertEqual(len([r for r in seen if r[0] == 'post']), 1)

    def test_full24_rehearsal_through_both_http_adapters(self):
        requests = [r for b in self.m['bundles'] for r in b['requests']]
        seen = []; active = {}
        class Reply:
            status = 200
            def read(self, limit):
                self.body = n.bridge.encoded(n.bridge.software_envelope(active['request']))
                if limit != n.bridge.LIMIT + 1: raise AssertionError('Unbounded read')
                return self.body
            def getheader(self, key): return str(len(self.body))
        class Connection:
            def __init__(self, host, timeout): active['host'] = host
            def request(self, method, path, body, headers):
                r = requests[len(seen)]
                if body != n.bridge.encoded(r['body']): raise AssertionError('Changed payload')
                if r['provider'] == 'minimax' and headers['Authorization'] != 'Bearer fixture-key': raise AssertionError('Auth style')
                if r['provider'] == 'google' and headers['x-goog-api-key'] != 'fixture-key': raise AssertionError('Auth style')
                active['request'] = r; seen.append(r['id'])
            def getresponse(self): return Reply()
            def close(self): pass
        with patch('socket.socket', side_effect=AssertionError('Real networking forbidden')):
            self.execute(n.Transport(self.m, Connection, lambda p: 'fixture-key'))
            result = n.replay(self.run, self.book)
        self.assertEqual(result['outcomes'], {'accepted': 24})
        self.assertEqual(seen, [r['id'] for r in requests])

    def test_failed_receipt_write_preserves_intent_and_forbids_restart(self):
        original = n.write_new
        def failure(path, value):
            if Path(path).name.startswith('capture-'): raise OSError('injected disk failure')
            return original(path, value)
        with patch.object(n, 'write_new', side_effect=failure), self.assertRaises(OSError): self.execute()
        self.assertEqual(len(self.sent), 1)
        with self.store.lease():
            snap = self.store.snapshot()
            self.assertEqual(snap['new_held_micro'], 2500000)
            self.assertEqual(sum(r['state'] == 'intent' for r in snap['state']['requests']), 1)
            with self.assertRaises(ValueError): self.store.claim(n.UNIT)
        with self.assertRaises(ValueError): n.replay(self.run, self.book)

    def test_pre_send_time_guard_consumes_no_call_and_preserves_hold(self):
        claim = self.store.claim
        def late(unit):
            row = claim(unit); self.now += n.WINDOW; self.mono += n.WINDOW
            return row
        with patch.object(self.store, 'claim', side_effect=late): self.execute()
        result = n.replay(self.run, self.book)
        self.assertEqual(self.sent, [])
        self.assertEqual(result['outcomes'], {'not_dispatched': 24})
        self.assertEqual(result['new_retained_micro'], 2500000)

    def test_audit_authority_compaction_still_detects_authority_mutation(self):
        self.execute()
        with sqlite3.connect(self.book) as db:
            event = json.loads(db.execute('SELECT body FROM events LIMIT 1').fetchone()[0])
            self.assertEqual(len(event['state']['epoch'][0]['authority']), 64)
            auth = json.loads(db.execute('SELECT authority FROM epoch').fetchone()[0]); auth['fresh_cap_micro'] += 1
            db.execute('UPDATE epoch SET authority=?', (json.dumps(auth),))
        with self.assertRaises(ValueError): n.replay(self.run, self.book)

    def test_different_unit_hold_and_mutable_cap_cannot_bypass_fixed_admission(self):
        with self.store.lease():
            self.store.create()
            for field, value in (('unit', 'successor'), ('hold_micro', 1000000), ('maximum_calls', 23)):
                spec = dict(self.m['spec']); spec[field] = value
                with self.assertRaises(ValueError): self.store.admit(spec, self.m['requests'])
            self.store.a['fresh_cap_micro'] += 1
            with self.assertRaises(ValueError): self.store.verify()


if __name__ == '__main__': unittest.main()
