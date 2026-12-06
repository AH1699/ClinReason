"""Focused Unit6 boundary and unchanged-plan checks, not a full sequence rerun."""
from copy import deepcopy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from . import native as n, report
from companions.large_batch1_v3 import plan as old_plan, collection as old_collection


class BoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = n.read(n.ROOT / 'work/large-batch1-runtime-v5/BOUNDARY_FIXTURE.json')
        cls.seed = Path(cls.fixture['book'])
        assert not cls.seed.resolve().is_relative_to(n.ROOT)
        assert n.old.binding.digest(cls.seed) == cls.fixture['book_sha256']
        cls.prices = n.read(n.design.BASE / 'PRICE_EVIDENCE.json')

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='clinreason-v4-test-')
        self.case = Path(self.tmp.name)
        self.book = self.case / 'book.sqlite'
        shutil.copyfile(self.seed, self.book)
        self.now, self.mono = self.fixture['now'], 10.
        self.sent = []
        self.manifest = n.assemble(n.FIXED_PLAN, self.prices, n.book_snapshot(self.book), self.now, {}, test_only=True)
        self.store = n.Store(self.book, self.manifest, clock=lambda: self.now)

    def tearDown(self):
        self.tmp.cleanup()

    def send(self, request):
        self.sent.append(request)
        self.now += .01
        self.mono += .01
        return 200, n.bridge.encoded(n.collection.software_envelope(request, level=3)), True

    def execute(self, send=None):
        with patch('socket.socket', side_effect=AssertionError('No network in fixture')), self.store.lease():
            n.execute(self.store, send or self.send, self.case/'run', monotonic=lambda: self.mono)
        return n.replay(self.case/'run', self.book)

    def test_boundary_full_scope_deferral_and_all_prior_preservation(self):
        closed = self.execute()
        self.assertEqual(closed['request_outcomes'], {'accepted': 72, 'not_dispatched': 12})
        self.assertEqual(closed['accepted_new_candidates'], 24)
        self.assertEqual(closed['accepted_review_packets'], 48)
        self.assertEqual(closed['fresh_retained_micro'], 129390000)
        self.assertEqual(closed['fresh_available_micro'], 170610000)
        self.assertTrue(closed['prior_rows_and_audit_prefix_equal'])
        self.assertEqual(len(self.sent), 72)
        self.assertFalse(any(r['model'] in n.design.DEFERRED_MODELS for r in self.sent))
        result = report.build(closed)
        self.assertEqual(result['counts'], {'numeric': 48, 'missing': 8})
        self.assertEqual(len(result['pair_inventory']), 28)
        deferred = [r for r in result['pair_inventory'] if r['model'] in n.design.DEFERRED_MODELS]
        self.assertEqual(len(deferred), 4)
        self.assertTrue(all(not r['candidate_answer_present'] and r['available_judge_mean'] is None for r in deferred))
        with self.store.lease(), self.assertRaises(ValueError):
            self.store.admit(self.manifest['spec'], self.manifest['requests'])

    def test_all84_original_requests_and_single_use_wire_unchanged(self):
        accepted = {}
        original = old_plan.build()
        for template in self.manifest['templates']:
            request = n.collection.request(n.FIXED_PLAN, template, accepted, self.prices, self.now)
            expected = old_collection.request(original, template, accepted, self.prices, self.now)
            self.assertEqual(request, expected)
            raw = n.bridge.encoded(n.collection.software_envelope(request, level=3))
            bodies = []
            class Response:
                status = 200
                def read(self, limit): return raw
                def getheader(self, name): return str(len(raw))
            class Connection:
                def __init__(self, host, timeout): pass
                def request(self, method, path, body, headers): bodies.append(body)
                def getresponse(self): return Response()
                def close(self): pass
            transport = n.Transport(Connection, lambda provider: 'disposable-fixture')
            transport.authorize(request, {f: request[f] for f in n.FIELDS})
            self.assertEqual(transport(request), (200, raw, True))
            self.assertEqual(bodies, [n.bridge.encoded(expected['body'])])
            with self.assertRaises(ValueError): transport(request)
            if template['kind'] == 'candidate':
                accepted[template['slot_id']] = n.collection.capture(request, 200, raw, True)['evaluation']['answer']
        self.assertEqual(len(accepted), 28)  # Includes offline-only deferred fixtures.

    def test_all10_unadmitted_task_plans_preserved(self):
        code = '''from companions.large_batch1_v5 import plan as new
from companions.large_batch1_v3 import plan as old
a,b=new.build(),old.build()
assert a.pop('deferred_candidate_models')==['deepseek/deepseek-v4-pro-0813']
assert a.pop('provider_deferral_sha256')==new.preparation.digest(new.AVAILABILITY)
a.pop('plan_sha256');b.pop('plan_sha256');assert a==b
'''
        for index in range(6, 16):
            with self.subTest(index=index):
                result = subprocess.run([sys.executable, '-c', code], cwd=n.ROOT,
                    env={**os.environ, 'CLINREASON_BATCH1_UNIT': str(index)}, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_unknown_stops_without_retry_and_retains_full_hold(self):
        def fail(request):
            self.sent.append(request)
            raise TimeoutError()
        closed = self.execute(fail)
        self.assertEqual(len(self.sent), 1)
        self.assertEqual(closed['request_outcomes'], {'unknown': 1, 'not_dispatched': 83})
        self.assertEqual(closed['unit_retained_micro'], 14850000)
        self.assertTrue(closed['prior_rows_and_audit_prefix_equal'])

    def test_atomic_budget_rollback_lock_and_whole_hold(self):
        before = n.old.binding.digest(self.book)
        def fail(): raise RuntimeError('rollback')
        with self.store.lease(), self.assertRaises(RuntimeError):
            self.store.admit(self.manifest['spec'], self.manifest['requests'], before_commit=fail)
        self.assertEqual(n.old.binding.digest(self.book), before)
        with self.store.lease(), self.assertRaises(BlockingIOError):
            with n.Store(self.book, self.manifest, clock=lambda: self.now).lease(): pass
        bad = deepcopy(self.manifest)
        bad['prior']['tables']['units'][0]['held'] += 1
        bad['spec']['runtime_contract_sha256'] = n.contract(bad)
        bad.pop('manifest_sha256'); bad['manifest_sha256'] = n.sha(bad)
        store = n.Store(self.book, bad, clock=lambda: self.now)
        with store.lease(), self.assertRaises(ValueError): store.admit(bad['spec'], bad['requests'])

    def test_expiry_rate_and_consumed_identity_guards(self):
        with self.assertRaises(ValueError):
            n.assemble(n.FIXED_PLAN, self.prices, n.book_snapshot(self.book), self.prices['expires_at']-n.WINDOW+1, {}, test_only=True)
        bad = deepcopy(self.prices); bad['rates']['google']['output_rate_per_million_usd'] = '0'
        with self.assertRaises(ValueError): n.verify_price_binding(bad)
        bad = deepcopy(self.manifest)
        request = n.collection.request(n.FIXED_PLAN, bad['templates'][0], {}, self.prices, self.now)
        authority = json.loads(bad['prior']['tables']['epoch'][0]['authority'])
        authority['blocked']['semantic'].append(request['semantic'])
        bad['prior']['tables']['epoch'][0]['authority'] = json.dumps(authority)
        with self.assertRaises(ValueError): n.no_resend_proof(bad)


if __name__ == '__main__':
    unittest.main()
