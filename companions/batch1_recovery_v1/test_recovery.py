"""Focused behavior and single atomic-boundary proof. All transport is fake."""
from copy import deepcopy
from pathlib import Path
import base64, contextlib, io, json, tempfile, time, unittest
from companions.output_reliability_v1.collection import software_envelope
from companions.output_reliability_v1.review import fixture
from . import collection, protocol, prepare, runtime
from .common import *


class RecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.requests=read(WORK/'REQUESTS.json')
        cls.targets=read(WORK/'TARGETS.json')

    def test_all_35_bindings_and_unchanged_semantics(self):
        authority=read(WORK/'FRESH_AUTHORITY.json')
        for request,target in zip(self.requests,self.targets):
            original=read(ROOT/target['source_request'])
            for key in ('settings','host_map','slot'):
                self.assertEqual(request['compiled_review'][key],original['compiled_review'][key])
            self.assertEqual(request['compiled_review']['compact_packet']['parent'],original['compiled_review']['compact_packet']['parent'])
            self.assertEqual(request,collection.compile_review(original,read(WORK/'prices/PRICE_EVIDENCE.json'),time.time()))
            for field in FIELDS:self.assertNotIn(request[field],authority['blocked'][field])
            reply=collection.wire.encoded(fixture(request['compiled_review']))
            self.assertEqual(protocol.validate(request['compiled_review'],reply)['level'],json.loads(reply)['level'])
        for field in FIELDS:self.assertEqual(len({r[field] for r in self.requests}),35)

    def test_old_failures_are_never_silently_repaired(self):
        count=0
        for request,target in zip(self.requests,self.targets):
            if target['outcome']!='rejected_known_charge':continue
            c=read(ROOT/target['source_capture'])['capture']
            data=json.loads(base64.b64decode(c['raw_base64']))
            text=collection.wire.usage.original_wire._text(request['provider'],data)
            with self.assertRaises(ValueError):protocol.validate(request['compiled_review'],text.encode())
            count+=1
        self.assertEqual(count,30)

    def test_new_schema_covers_reference_limit_and_exact_inventories(self):
        for r in self.requests:
            p=r['compiled_review']['compact_packet'];props=p['output_schema']['properties']
            for k in ('support','opposition'):self.assertEqual(props['observations']['items']['properties'][k]['maxItems'],8)
            self.assertEqual(props['critical']['items']['properties']['evidence']['maxItems'],8)
            for key,mapping in [('observations','obligation_map'),('critical','critical_map')]:
                self.assertEqual(props[key]['minItems'],len(p['parent']['host'][mapping]))
                self.assertEqual(props[key]['maxItems'],len(p['parent']['host'][mapping]))
            self.assertIn('opposed',p['instruction'])

    def test_exact_http_once_for_each_judge(self):
        for provider in ('google','minimax'):
            r=next(r for r in self.requests if r['provider']==provider)
            raw=collection.wire.encoded(software_envelope(r))
            calls=[]
            class Response:
                status=200
                def read(self,limit):return raw[:limit]
                def getheader(self,name):return str(len(raw))
            class Connection:
                def __init__(self,host,timeout):pass
                def request(self,method,path,body,headers):calls.append((method,path,body,headers))
                def getresponse(self):return Response()
                def close(self):pass
            transport=runtime.Transport(Connection,lambda provider:'disposable-fixture-key')
            transport.authorize(r,{k:r[k] for k in FIELDS})
            status,data,complete=transport(r)
            self.assertEqual(calls[0][0],'POST')
            self.assertEqual(calls[0][2],base64.b64decode(r['request_bytes_base64']))
            self.assertEqual(collection.capture(r,status,data,complete)['evaluation']['outcome'],'accepted')
            with self.assertRaises(ValueError):transport(r)
            self.assertEqual(len(calls),1)

    def test_atomic_budget_no_resend_unknown_and_no_adoption(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            for name in ('one.lock','two.lock'):(root/name).touch()
            authority=dict(simulation_only=True,fresh_cap_micro=300000000,prior_retained_micro=994320000,
                older_separate_liabilities_usd='81.253258',protected_files={},
                blocked={k:[sha({'old':k})] for k in FIELDS},shared_lock_paths=[str(root/n) for n in ('one.lock','two.lock')])
            requests=[{k:r[k] for k in (*FIELDS,'quote_micro')} for r in self.requests[:2]]
            now=time.time();spec=dict(unit='fixture',maximum_calls=2,hold_micro=sum(r['quote_micro'] for r in requests),
                plan_sha256=sha('fixture'),requests_sha256=sha(requests),deadline=now+60,
                window_seconds=60,evidence_expires_at=now+100,charge_carry_policy_sha256=runtime.POLICY_SHA)
            book=root/'fixture.sqlite'
            with runtime.Store(book,authority,simulation=True).lease() as store:
                store.create();before=store.snapshot()
                over={**spec,'hold_micro':300000001}
                with self.assertRaises(ValueError):store.admit(over,requests)
                self.assertEqual(store.snapshot(),before)
                for field in FIELDS:
                    bad=deepcopy(requests);bad[0][field]=authority['blocked'][field][0]
                    with self.assertRaises(ValueError):store.admit({**spec,'requests_sha256':sha(bad)},bad)
                    self.assertEqual(store.snapshot(),before)
                def fail():raise RuntimeError('injected before commit')
                with self.assertRaises(RuntimeError):store.admit(spec,requests,before_commit=fail)
                self.assertEqual(store.snapshot(),before)
                store.admit(spec,requests)
                first=store.claim('fixture')
                with self.assertRaises(ValueError):store.claim('fixture')
                store.settle(first['id'],'unknown',None,sha('uncertain'),usage_consistent=False)
                closed=store.snapshot()
                self.assertEqual([r['state'] for r in sorted(closed['state']['requests'],key=lambda x:x['position'])],['unknown','not_dispatched'])
                self.assertEqual(closed['new_held_micro'],spec['hold_micro'])
            with runtime.Store(book,authority,simulation=True).lease() as other:
                with self.assertRaises(ValueError):other.claim('fixture')
                self.assertEqual(other.snapshot(),closed)


def main():
    attempt=1
    while (WORK/f'TESTS-attempt-{attempt:02d}.log').exists():attempt+=1
    path=WORK/f'TESTS-attempt-{attempt:02d}.log'
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(RecoveryTests)
    with path.open('x') as log:
        result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
    print(path.read_text(),flush=True)
    if not result.wasSuccessful():raise SystemExit(1)
    save(WORK/'TEST_PROOF.json',dict(passed=True,tests_run=result.testsRun,
        test_log=path.name,test_log_sha256=digest(path),source_pins=prepare.source_pins(),paid_calls=0))


if __name__=='__main__':main()
