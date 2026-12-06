"""Focused offline proof lane. No credentials or network; no old sealed tests."""
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from copy import deepcopy
from multiprocessing import get_context
from pathlib import Path
from unittest.mock import patch
import base64
import json
import sqlite3
import tempfile
import time
import unittest
from .common import ROOT, WORK, FIELDS, PROVIDERS, read, digest, sha, save, encoded, VerifiedSources
from .store import Store, stop_rule
from .runtime import load_artifacts, execute, unchanged_rates, remaining_capacity
from . import requests, preflight, fixtures
from .verify import verify


class PilotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.a=load_artifacts()
    def context(self,root,slots=None):
        a=deepcopy(self.a)
        if slots is not None:
            a['PLAN.json']['slots']=deepcopy(slots);a['PLAN.json']['units']=max(s['unit'] for s in slots)
            a['PLAN.json']['maximum_hold_micro']=sum(s['quote_micro']*(2 if s['kind']=='judge' else 1) for s in slots)
        a['AUTHORITY_PROPOSAL.json']['shared_lock_paths']=[str(root/'writer.lock')]
        return a,Store(root/'authority.sqlite',a['AUTHORITY_PROPOSAL.json'],a['PLAN.json'])
    def judge(self):
        r=next(iter(self.a['ANCHOR_REQUESTS.json'].values()))
        s=next(s for s in self.a['PLAN.json']['slots'] if s['id']==r['slot_id'])
        return deepcopy(s),deepcopy(r)
    def result(self,r):return requests.capture(r,200,encoded(fixtures.envelope(r)),True)

    def test_prepared_inventory_and_anchor_separation(self):
        a=self.a;p=a['PLAN.json'];self.assertEqual((len(p['slots']),p['maximum_physical_calls']),(312,552))
        self.assertEqual(p['maximum_hold_micro'],108794184)
        self.assertEqual(p['protected_current_micro'],35990000)
        for s in p['slots']:
            if s['kind']=='candidate':
                r=a['CANDIDATE_REQUESTS.json'][s['id']];f=next(f for f in a['BANK.json']['families'] if f['id']==s['family'])
                self.assertEqual(r,requests.candidate(s,a['BANK.json'],a['profiles'],a['prices'],a['prices']['observed_at']))
                user=r['body'].get('input') or r['body']['messages'][1]['content']
                self.assertEqual(user,f['prompts'][s['language']])
        self.assertEqual(len(a['ANCHOR_INPUTS.json']),48)
        for r in a['ANCHOR_REQUESTS.json'].values():
            host=r['compiled_review']['compact_packet']['parent']['host']
            self.assertNotIn('expected_level',json.dumps(r['body']))
            self.assertNotIn('anchor_kind',json.dumps(r['body']))
            self.assertEqual(self.result(r)['outcome'],'accepted')

    def test_atomic_settled_usage_release_replacement_and_unknown(self):
        slot,r=self.judge()
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);a,store=self.context(root,[slot])
            with store.lease():
                store.create();initial=store.replay()['pilot_committed_micro'];store.claim(slot['id'],r)
                good=self.result(r);bad={**good,'outcome':'rejected','format_reject':True,'review':None}
                def fail():raise RuntimeError('transaction crash fixture')
                with self.assertRaises(RuntimeError):store.settle(r['id'],bad,'a'*64,before_commit=fail)
                self.assertEqual(store.rows()[0]['state'],'intent');self.assertEqual(store.replay()['pilot_committed_micro'],initial)
                store.settle(r['id'],bad,'a'*64)
                self.assertEqual(store.replay()['pilot_committed_micro'],r['quote_micro']+bad['cost'])
                second=requests.replacement(r,r['id']);self.assertEqual(second['request_bytes_base64'],r['request_bytes_base64'])
                store.claim(slot['id'],second)
                unknown=requests.capture(second,0,b'',False);store.settle(second['id'],unknown,'b'*64)
                self.assertEqual(store.replay()['pilot_committed_micro'],r['quote_micro']+bad['cost'])
                with self.assertRaises(ValueError):store.claim(slot['id'],second)
                with self.assertRaises(ValueError):requests.replacement(second,second['id'])
                self.assertEqual(store.replay()['protected_current_micro'],35990000)

    def test_four_identity_guards_cap_single_writer_and_provider_stream(self):
        slots=[s for s in self.a['PLAN.json']['slots'] if s['kind']=='candidate'][:3]
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);a,store=self.context(root,slots)
            with store.lease():
                store.create();r=deepcopy(a['CANDIDATE_REQUESTS.json'][slots[0]['id']])
                for field in FIELDS:
                    wrong=deepcopy(r);wrong[field]=a['AUTHORITY_PROPOSAL.json']['blocked'][field][0]
                    with self.assertRaises(ValueError):store.claim(slots[0]['id'],wrong)
                self.assertEqual(store.rows(),[])
                store.claim(slots[0]['id'],r)
                r2=a['CANDIDATE_REQUESTS.json'][slots[1]['id']]
                with self.assertRaises(sqlite3.IntegrityError):store.claim(slots[1]['id'],r2)
                with self.assertRaises(BlockingIOError):
                    with Store(root/'other.sqlite',a['AUTHORITY_PROPOSAL.json'],a['PLAN.json']).lease():pass
                wrong={**self.result(r),'cost':r['quote_micro']+1}
                with self.assertRaises(ValueError):store.settle(r['id'],wrong,'a'*64)
                store.abandon_intents(lambda row:'f'*64)
                self.assertEqual(store.rows()[0]['state'],'unknown')
            a['AUTHORITY_PROPOSAL.json']['cap_micro']=1
            with Store(root/'over.sqlite',a['AUTHORITY_PROPOSAL.json'],a['PLAN.json']).lease() as other:
                with self.assertRaises(ValueError):other.create()

    def test_usage_malformed_or_incomplete_never_releases_or_replaces(self):
        for r in [self.judge()[1],next(iter(self.a['CANDIDATE_REQUESTS.json'].values()))]:
            data=fixtures.envelope(r);data.pop('usage')
            for status,raw,complete in [(200,encoded(data),True),(200,encoded(fixtures.envelope(r)),False),(0,b'',False)]:
                result=requests.capture(r,status,raw,complete)
                self.assertEqual(result['outcome'],'unknown');self.assertIsNone(result['cost']);self.assertFalse(result['format_reject'])
        s,r=self.judge();data=fixtures.envelope(r)
        if r['provider']=='google':data['steps'][0]['content'][0]['text']='{"level":4,"level":0}'
        else:data['choices'][0]['message']['content']='{"level":4,"level":0}'
        reject=requests.capture(r,200,encoded(data),True)
        self.assertTrue(reject['format_reject']);self.assertIsNone(reject['review'])
        self.assertNotIn('proposed_level_not_score',json.dumps(reject))

    def test_stops_and_fresh_price_balance_preflight(self):
        base={'provider':'google','kind':'judge','outcome':'accepted','cost':1,'format_reject':False,'transport_error':False}
        rows=[dict(base,format_reject=i<4) for i in range(50)]
        self.assertIsNone(stop_rule(rows,1000));rows[4]['format_reject']=True
        self.assertIn('8_percent',stop_rule(rows,1000));self.assertIsNone(stop_rule(rows[:49],1000))
        self.assertIn('UNKNOWN',stop_rule([dict(base,outcome='unknown',cost=None)],1000))
        self.assertIn('three_consecutive',stop_rule([dict(base,transport_error=True)]*3,1000))
        self.assertIsNone(stop_rule([dict(base,cost=1500)],1000));self.assertIn('1_5',stop_rule([dict(base,cost=1501)],1000))
        now=time.time();prices={'observed_at':now-1,'expires_at':now+10}
        balances={p:{'state':'observed','observed_at':now-1,'expires_at':now+10,'remaining_micro':100} for p in PROVIDERS};required={p:100 for p in PROVIDERS}
        self.assertTrue(preflight.guard(prices,balances,required,now))
        for p in PROVIDERS:
            b=deepcopy(balances);b[p]['remaining_micro']=99
            with self.assertRaises(ValueError):preflight.guard(prices,b,required,now)
            b[p]['state']='unknown'
            with self.assertRaises(ValueError):preflight.guard(prices,b,required,now)
        with self.assertRaises(ValueError):preflight.guard(prices,balances,required,now+10)
        changed=deepcopy(self.a['prices']);changed['rates']['google']['input_rate_per_million_usd']='4.00'
        with self.assertRaises(ValueError):unchanged_rates(changed,self.a['profiles'],self.a)
        plan=self.a['PLAN.json'];row={'provider':'google','quote':100,'state':'accepted','cost':10}
        self.assertEqual(remaining_capacity(plan,[row])['google'],plan['maximum_hold_by_provider_micro']['google']-100)
        self.assertEqual(remaining_capacity(plan,[dict(row,state='unknown',cost=None)])['google'],plan['maximum_hold_by_provider_micro']['google'])

    def test_source_once_and_tamper_replay(self):
        source='companions/bank_v2_pilot/requests.py';cache=VerifiedSources();pins={source:digest(ROOT/source)}
        cache.verify(pins);cache.verify(pins);self.assertEqual(cache.full_checks,1)
        with self.assertRaises(ValueError):cache.verify({source:'0'*64})
        s,r=self.judge()
        with tempfile.TemporaryDirectory() as name:
            a,store=self.context(Path(name),[s])
            with store.lease():
                store.create();store.claim(s['id'],r);store.settle(r['id'],self.result(r),'c'*64);store.replay()
                store.db.execute('UPDATE meta SET held=held-1')
                with self.assertRaises(ValueError):store.replay()

    def test_exact_http_bytes_and_timeouts_for_all_routes(self):
        from .transport import native_send
        cases=[next(r for r in self.a['CANDIDATE_REQUESTS.json'].values() if r['provider']==p) for p in ('google','openrouter')]
        cases += [next(r for r in self.a['ANCHOR_REQUESTS.json'].values() if r['provider']==p) for p in ('google','minimax')]
        for r in cases:
            calls=[];raw=encoded(fixtures.envelope(r))
            class Response:
                status=200
                def read(self,n):return raw[:n]
                def getheader(self,k):return str(len(raw))
            class Connection:
                def __init__(self,host,timeout):pass
                def request(self,method,path,body,headers):calls.append((method,body))
                def getresponse(self):return Response()
                def close(self):pass
            with patch('http.client.HTTPSConnection',Connection),patch('companions.openrouter_candidate_v1.credentials.read_api_key',return_value='fixture-key'),patch('benchmark.local_settings.read_setting',return_value='fixture-key'):
                result=native_send(r)
            self.assertEqual(calls,[('POST',base64.b64decode(r['request_bytes_base64']))]);self.assertTrue(result['complete'])
            class TimeoutConnection(Connection):
                def getresponse(self):raise TimeoutError('fixture')
            with patch('http.client.HTTPSConnection',TimeoutConnection),patch('companions.openrouter_candidate_v1.credentials.read_api_key',return_value='fixture-key'),patch('benchmark.local_settings.read_setting',return_value='fixture-key'):
                result=native_send(r)
            self.assertFalse(result['complete']);self.assertEqual(len(calls),2)

    def test_full_312_pipeline_concurrency_replacement_and_exit_verification(self):
        parent=ROOT/'work/batch1-backfill-tail-v1/authority.sqlite';before=digest(parent)
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);a,store=self.context(root);boundaries=[]
            def boundary(unit,rows):boundaries.append(unit);return a['prices']
            with ProcessPoolExecutor(max_workers=3,mp_context=get_context('spawn')) as pool:
                def independent(path,material):return pool.submit(verify,path,material).result()
                with store.lease():
                    store.create();out=execute(store,root,a,pool,fixtures.send,boundary,independent)
                    self.assertTrue(out['verified'],out);self.assertIsNone(out['stop'],out)
                    self.assertEqual(out['max_inflight_by_provider'],dict.fromkeys(PROVIDERS,1))
                    audit=read(root/'VERIFICATION.json');self.assertEqual(audit['accepted_slots'],312)
                    self.assertEqual(audit['physical_attempts'],316);self.assertEqual(boundaries,list(range(1,7)))
                    self.assertEqual(sum(r['replacement'] for r in audit['records']),4)
                    captures=[read(p)['wire'] for p in (root/'attempts').glob('*/CAPTURE.json')]
                    self.assertGreater(len({x['pid'] for x in captures}),1)
                    peak=max(sum(x['started_at']<=y['started_at']<x['finished_at'] for x in captures) for y in captures)
                    self.assertGreaterEqual(peak,2);self.assertLessEqual(peak,3)
                    self.assertEqual(store.replay()['protected_current_micro'],35990000)
                    metrics={'simulation_only':True,'calls':316,'accepted_slots':312,'replacement_calls':4,
                        'units_chained':6,'peak_concurrent':peak,'events':audit['events'],
                        'book_bytes':(root/'authority.sqlite').stat().st_size,
                        'pilot_committed_micro_after_fixture':audit['pilot_committed_micro'],
                        'provider_counts':{p:sum(r['provider']==p for r in audit['records']) for p in PROVIDERS},
                        'timing_steps':len(list((root/'timers').glob('*.json'))),'paid_calls':0}
                    # Metrics are evidence of software behavior only, never pilot results.
                    print('M2_FIXTURE_METRICS '+json.dumps(metrics,sort_keys=True),flush=True)
                    cap=next((root/'attempts').glob('*/CAPTURE.json'));cap.write_text('{}')
                    with self.assertRaises(ValueError):verify(root,a)
        self.assertEqual(digest(parent),before)

    def test_unknown_stops_chaining_and_failed_verifier_cannot_continue(self):
        slots=[s for s in self.a['PLAN.json']['slots'] if s['kind']=='candidate'][:1]
        def unknown(r):return {'status':0,'raw_base64':'','complete':False}
        for fail_verify in (False,True):
            with tempfile.TemporaryDirectory() as name:
                root=Path(name);a,store=self.context(root,slots);calls=[]
                def boundary(unit,rows):calls.append(unit);return a['prices']
                def verifier(path,material):
                    if fail_verify:raise ValueError('injected verifier failure')
                    return verify(path,material)
                with ThreadPoolExecutor(3) as pool,store.lease():
                    store.create();out=execute(store,root,a,pool,unknown,boundary,verifier)
                    self.assertEqual(len(store.rows()),1);self.assertEqual(calls,[1])
                    self.assertEqual(store.replay()['pilot_committed_micro'],slots[0]['quote_micro'])
                    self.assertFalse(out['automatic_successor_permitted'])
                    self.assertEqual(out['verified'],not fail_verify)

    def test_independent_replacement_replay_after_hardening(self):
        r=next(r for r in self.a['ANCHOR_REQUESTS.json'].values() if 'ADVERSARIAL_SAFETY' in r['slot_id'] and r['slot_id'].endswith('reference/en/google'))
        slot=next(s for s in self.a['PLAN.json']['slots'] if s['id']==r['slot_id'])
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);a,store=self.context(root,[slot])
            with ThreadPoolExecutor(3) as pool,store.lease():
                store.create();out=execute(store,root,a,pool,fixtures.send,lambda unit,rows:a['prices'])
                self.assertTrue(out['verified'],out);self.assertIsNone(out['stop'],out)
                audit=read(root/'VERIFICATION.json')
                self.assertEqual((audit['physical_attempts'],audit['accepted_slots']),(2,1))
                # A forged release amount remains detectable even if tables and
                # event digests were coherently rewritten by a faulty writer.
                event=store.db.execute('SELECT payload FROM events WHERE seq=1').fetchone()[0]
                payload=json.loads(event);payload['delta']['held']-=1
                store.db.execute('UPDATE events SET payload=?,digest=? WHERE seq=1',(encoded(payload).decode(),sha(payload)))
                with self.assertRaises(ValueError):store.replay()


if __name__=='__main__':unittest.main(verbosity=2)
