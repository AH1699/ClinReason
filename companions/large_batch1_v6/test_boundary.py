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
from companions.large_batch1_v5 import plan as old_plan, collection as old_collection


class BoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = n.read(n.ROOT / 'work/large-batch1-runtime-v5/BOUNDARY_FIXTURE.json')
        cls.seed = Path(cls.fixture['book'])
        assert not cls.seed.resolve().is_relative_to(n.ROOT)
        assert n.old.binding.digest(cls.seed) == cls.fixture['book_sha256']
        cls.prices = n.read(n.design.PRICE)
        cls.old_prices = n.read(n.design.BASE/'PRICE_EVIDENCE.json')

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='clinreason-v6-test-')
        self.case = Path(self.tmp.name)
        self.book = self.case / 'book.sqlite'
        shutil.copyfile(self.seed, self.book)
        self.now, self.mono = self.prices['observed_at']+100, 10.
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
            expected = old_collection.request(original, template, accepted, self.old_prices, self.old_prices['observed_at']+100)
            self.assertEqual(request['body'], expected['body'])
            for field in ('logical','semantic','payload_sha256'):
                self.assertEqual(request[field], expected[field])
            if template['kind']=='candidate' and template['provider']=='openrouter':
                self.assertNotEqual(request['id'], expected['id'])
                self.assertEqual(request['quote']['reserve_micro'], expected['quote']['reserve_micro'])
            else:
                self.assertEqual(request['id'], expected['id'])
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
        code = '''from companions.large_batch1_v6 import plan as new, collection as nc
from companions.large_batch1_v5 import plan as old, collection as oc
from copy import deepcopy
a,b=new.build(),old.build();raw=deepcopy(a)
assert a.pop('price_renewal_sha256')==new.preparation.digest(new.RENEWAL)
for x,y in zip(a['candidate_slots'],b['candidate_slots']):
 assert x['profile']==new.renewed_profile(y['profile'])
 x['profile']=y['profile']
a.pop('plan_sha256');b.pop('plan_sha256');assert a==b
np=new.read(new.PRICE);op=old.read(old.BASE/'PRICE_EVIDENCE.json')
for ns,os in zip(raw['candidate_slots'],old.build()['candidate_slots']):
 nr=new.candidate_request(raw,ns,np['native_observation'],np['observed_at']+100)
 ort=old.candidate_request(old.build(),os,op['native_observation'],op['observed_at']+100)
 assert nr['body']==ort['body']
 assert all(nr[f]==ort[f] for f in ('logical','semantic','payload_sha256'))
 assert (nr['id']==ort['id'])==(ns['provider']!='openrouter')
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
        with self.assertRaises(ValueError): n.verify_price_binding(self.old_prices)
        bad=deepcopy(self.prices);bad['expires_at']+=86400
        with self.assertRaises(ValueError): n.verify_price_binding(bad)
        bad = deepcopy(self.manifest)
        request = n.collection.request(n.FIXED_PLAN, bad['templates'][0], {}, self.prices, self.now)
        authority = json.loads(bad['prior']['tables']['epoch'][0]['authority'])
        authority['blocked']['semantic'].append(request['semantic'])
        bad['prior']['tables']['epoch'][0]['authority'] = json.dumps(authority)
        with self.assertRaises(ValueError): n.no_resend_proof(bad)

    def test_renewed_id_cannot_hide_consumed_stable_identities(self):
        old=old_plan.build()
        t=self.manifest['templates'][8]  # GLM with fresh evidence-bound id.
        original=old_collection.request(old,t,{},self.old_prices,self.old_prices['observed_at']+100)
        fresh=n.collection.request(n.FIXED_PLAN,t,{},self.prices,self.now)
        self.assertNotEqual(original['id'],fresh['id'])
        for field in ('logical','semantic','payload_sha256'):
            bad=deepcopy(self.manifest)
            authority=json.loads(bad['prior']['tables']['epoch'][0]['authority'])
            authority['blocked'][field].append(original[field])
            bad['prior']['tables']['epoch'][0]['authority']=json.dumps(authority)
            with self.subTest(field=field), self.assertRaises(ValueError): n.no_resend_proof(bad)

    def test_renewal_sources_and_profile_tampering_rejected(self):
        n.verify_price_binding(self.prices)
        actual=n.design.preparation.digest
        target=n.design.PREP/'google-pricing.txt'
        def tampered(path): return '0'*64 if Path(path)==target else actual(path)
        with patch.object(n.design.preparation,'digest',side_effect=tampered), self.assertRaises(ValueError):
            n.design.verify_renewal()
        original=n.read(n.design.OLD_PREP/'PROFILES.json')[3]
        fresh=deepcopy(n.design.profile(original['model']));fresh['model']='changed-model'
        with patch.object(n.design,'profile',return_value=fresh), self.assertRaises(ValueError):
            n.design.renewed_profile(original)


if __name__ == '__main__':
    unittest.main()
