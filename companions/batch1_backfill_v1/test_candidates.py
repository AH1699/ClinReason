"""Focused saved-source, exact transport and carried-budget checks."""
from copy import deepcopy
from pathlib import Path
import base64, json, sqlite3, tempfile, time, unittest
from . import candidates as b


class CandidateTests(unittest.TestCase):
    def test_all_requests_remain_pinned_and_fail_closed_on_route_or_fee_drift(self):
        requests=b.read(b.WORK/'REQUESTS.json')
        self.assertEqual(len(requests),44)
        for r in requests:
            b.bridge.validate_request(r)
            self.assertEqual(r['body']['provider']['only'],[r['profile']['provider_slug']])
            self.assertFalse(r['body']['provider']['allow_fallbacks'])
            altered=deepcopy(r);altered['body']['provider']['allow_fallbacks']=True
            with self.assertRaises(ValueError):b.bridge.validate_request(altered)

    def test_exact_single_http_request_and_provider_error_is_unknown(self):
        r=b.read(b.WORK/'REQUESTS.json')[0]
        raw=b.bridge.encoded({'error':{'code':502,'message':'Disposable upstream balance error fixture'}})
        calls=[]
        class Response:
            status=502
            def read(self,limit):return raw[:limit]
            def getheader(self,name):return str(len(raw))
        class Connection:
            def __init__(self,host,timeout):self.host=host
            def request(self,method,path,body,headers):calls.append((self.host,method,path,body,headers))
            def getresponse(self):return Response()
            def close(self):pass
        transport=b.Transport(Connection,lambda:'disposable-fixture-key')
        transport.authorize(r,{k:r[k] for k in b.FIELDS})
        status,data,complete=transport(r)
        c=b.bridge.capture(r,status,data,complete)
        self.assertEqual(c['state'],'unknown');self.assertIsNone(c['answer']);self.assertIsNone(c['accounting'])
        self.assertEqual(calls[0][:3],('openrouter.ai','POST','/api/v1/chat/completions'))
        self.assertEqual(calls[0][3],base64.b64decode(r['request_bytes_base64']))
        self.assertEqual(calls[0][4]['X-OpenRouter-Metadata'],'enabled')
        with self.assertRaises(ValueError):transport(r)
        self.assertEqual(len(calls),1)

    def test_atomic_append_retains_previous_hold_and_stops_on_first_unknown(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            for name in ('one.lock','two.lock'):(root/name).touch()
            a=dict(simulation_only=True,fresh_cap_micro=300000000,prior_retained_micro=994320000,
                older_separate_liabilities_usd='81.253258',protected_files={},blocked={k:[] for k in b.FIELDS},
                shared_lock_paths=[str(root/n) for n in ('one.lock','two.lock')])
            rs=b.read(b.WORK/'REQUESTS.json');now=time.time()
            base=dict(plan_sha256=b.sha('fixture'),deadline=now+60,window_seconds=60,
                evidence_expires_at=now+100,charge_carry_policy_sha256=b.POLICY_SHA)
            prior={**{k:b.sha({'prior':k}) for k in b.FIELDS},'quote_micro':100}
            with b.Store(root/'test.sqlite',a,simulation=True).lease() as store:
                store.create()
                store.admit({**base,'unit':'prior','maximum_calls':1,'hold_micro':4440000,'requests_sha256':b.sha([prior])},[prior])
                row=store.claim('prior');store.settle(row['id'],'accepted',10,b.sha('capture'))
                self.assertIsNone(store.claim('prior'));before=store.snapshot()
                spec={**base,'unit':b.UNIT,'maximum_calls':44,'hold_micro':5390000,'requests_sha256':b.sha(rs)}
                def fail():raise RuntimeError('atomic fault')
                with self.assertRaises(RuntimeError):store.admit(spec,rs,before_commit=fail)
                self.assertEqual(store.snapshot(),before)
                with self.assertRaises(ValueError):store.admit({**spec,'hold_micro':300000000},rs)
                self.assertEqual(store.snapshot(),before)
                store.admit(spec,rs);row=store.claim(b.UNIT)
                store.settle(row['id'],'unknown',None,b.sha('failure'),usage_consistent=False)
                after=store.snapshot()
                self.assertEqual(after['new_held_micro'],9830000)
                self.assertEqual(after['fresh_available_micro'],290170000)
                states=[x['state'] for x in after['state']['requests'] if x['unit']==b.UNIT]
                self.assertEqual(states.count('unknown'),1);self.assertEqual(states.count('not_dispatched'),43)
                self.assertEqual(after['state']['units'][1 if after['state']['units'][0]['id']==b.UNIT else 0],before['state']['units'][0])


def main():
    attempt=1
    while (b.WORK/f'TESTS-attempt-{attempt:02d}.log').exists():attempt+=1
    log=b.WORK/f'TESTS-attempt-{attempt:02d}.log'
    with log.open('x') as f:result=unittest.TextTestRunner(stream=f,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(CandidateTests))
    print(log.read_text(),flush=True)
    if not result.wasSuccessful():raise SystemExit(1)
    b.save(b.WORK/'TEST_PROOF.json',dict(passed=True,tests_run=result.testsRun,test_log=log.name,
        test_log_sha256=b.digest(log),source_pins=b.source_pins(),paid_calls=0))


if __name__=='__main__':main()
