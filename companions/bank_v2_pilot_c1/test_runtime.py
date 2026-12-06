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
from .policy import completed_review_slots, format_summary, decision


class PilotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.a=load_artifacts()
    def context(self,root,slots=None):
        a=deepcopy(self.a)
        a['simulation_only']=True
        if slots is not None:
            a['INHERITED.json']=None
            a['PLAN.json']['prior_content_blocks']={}
            a['PLAN.json']['prior_known_cost_by_provider_micro']={}
            a['PLAN.json']['prior_unknown_reserve_by_provider_micro']={}
            a['PLAN.json']['slots']=deepcopy(slots);a['PLAN.json']['units']=max(s['unit'] for s in slots)
            a['PLAN.json']['maximum_hold_micro']=sum(s['quote_micro']*(2 if s['kind']=='judge' else 1) for s in slots)
            a['PLAN.json']['maximum_hold_by_provider_micro']={p:sum(s['quote_micro']*(2 if s['kind']=='judge' else 1) for s in slots if s['provider']==p) for p in PROVIDERS}
        a['AUTHORITY_PROPOSAL.json']['shared_lock_paths']=[str(root/'writer.lock')]
        return a,Store(root/'authority.sqlite',a['AUTHORITY_PROPOSAL.json'],a['PLAN.json'])
    def judge(self):
        r=next(iter(self.a['ANCHOR_REQUESTS.json'].values()))
        s=next(s for s in self.a['PLAN.json']['slots'] if s['id']==r['slot_id'])
        return deepcopy(s),deepcopy(r)
    def result(self,r):return requests.capture(r,200,encoded(fixtures.envelope(r)),True)

    def test_R1_compilers_requests_and_criteria_byte_identical(self):
        import ast
        from companions.bank_v2_pilot_r1 import requests as old
        parent=ROOT/'work/bank-v2-pilot-m2-r1'
        for name in ('BANK.json','ANCHOR_INPUTS.json','BASELINE_COMPARISON.json','PASS_CRITERIA.json'):
            self.assertEqual((WORK/name).read_bytes(),(parent/name).read_bytes(),name)
        for filename in ('requests.py','transport.py','collection.py'):
            before=ast.parse((ROOT/'companions/bank_v2_pilot_r1'/filename).read_text())
            after=ast.parse((ROOT/'companions/bank_v2_pilot_c1'/filename).read_text())
            functions={n.name:ast.dump(n) for n in before.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
            for n in after.body:
                if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name!='capture':
                    self.assertEqual(ast.dump(n),functions[n.name],filename+':'+n.name)
        for name in ('CANDIDATE_REQUESTS.json','ANCHOR_REQUESTS.json'):
            prior=read(parent/name)
            for sid,r in self.a[name].items():self.assertEqual(r,prior[sid])
        proof=read(WORK/'IDENTITY_PROOF.json');self.assertEqual(proof['ready_requests'],166)
        from . import inherited
        prior=inherited.load(self.a['INHERITED.json']);answers={**self.a['ANCHOR_INPUTS.json'],**prior['answers']}
        # All deferred requests use the exact R1 compiler, conditional on the same answer.
        for slot in self.a['PLAN.json']['slots']:
            if slot['kind']!='judge':continue
            family=next(f for f in self.a['BANK.json']['families'] if f['id']==slot['family'])
            answer=answers.get(slot['answer_slot'],{'text':'offline identical future answer','answer_sha256':sha('fixture'),'candidate_request_id':sha('candidate'),'family':slot['family'],'language':slot['language']})
            r=requests.review(slot,family,answer,self.a['prices'],self.a['prices']['observed_at'])
            self.assertEqual(r,old.review(slot,family,answer,self.a['prices'],self.a['prices']['observed_at']))
            if slot['id'] in proof['ready_request_full_object_sha256']:
                self.assertEqual(sha(r),proof['ready_request_full_object_sha256'][slot['id']])

    def review_record(self,slot,provider='minimax',outcome='accepted',replacement=False):
        return {'slot':str(slot),'provider':provider,'kind':'judge','language':'en',
            'replacement':replacement,'outcome':outcome,'cost':1 if outcome!='unknown' else None,
            'format_reject':outcome=='rejected','transport_error':outcome=='unknown'}

    def test_R2_recovered_first_failures_do_not_stop_but_remain_in_P6(self):
        rows=[]
        for i in range(60):
            rows.append(self.review_record(i,outcome='rejected'))
            self.assertIsNone(stop_rule(rows,1000))
            rows.append(self.review_record(i,replacement=True))
        self.assertIsNone(stop_rule(rows,1000))
        result=format_summary(rows)['minimax']
        self.assertEqual((result['completed_slots'],result['E7_window_slots'],result['E7_residual_failures']),(60,50,0))
        self.assertEqual(result['by_language']['en']['first_attempt_format_rejects'],60)
        self.assertEqual(result['by_language']['en']['first_attempt_completed'],60)
        self.assertEqual(result['by_language']['en']['replacement_attempts'],60)

    def test_R2_residual_threshold_early_window_eviction_and_judge_isolation(self):
        rows=[]
        for i in range(5):
            rows.append(self.review_record(i,outcome='rejected'))
            self.assertIsNone(stop_rule(rows,1000))
            rows.append(self.review_record(i,outcome='rejected',replacement=True))
            if i<4:self.assertIsNone(stop_rule(rows,1000))
        self.assertIn('five_residual',stop_rule(rows,1000))
        self.assertEqual(len(completed_review_slots(rows,'minimax')),5)
        # Standalone rolling-window evaluation: the oldest failure is evicted.
        rows.extend(self.review_record(i) for i in range(5,51))
        self.assertIsNone(stop_rule(rows,1000))
        self.assertEqual(format_summary(rows)['minimax']['E7_residual_failures'],4)
        mixed=rows[:8]+[self.review_record('g',provider='google',outcome='rejected'),self.review_record('g',provider='google',outcome='rejected',replacement=True)]
        self.assertIsNone(stop_rule(mixed,1000))
        pending=[self.review_record(i,outcome='rejected') for i in range(50)]
        self.assertEqual(completed_review_slots(pending,'minimax'),[])
        self.assertIsNone(stop_rule(pending,1000))
        pending.append(self.review_record(0,outcome='unknown',replacement=True))
        self.assertIn('UNKNOWN',stop_rule(pending,1000))
        ordered=[self.review_record('a',outcome='rejected'),self.review_record('b'),self.review_record('a',outcome='rejected',replacement=True)]
        self.assertEqual([r['slot'] for r in completed_review_slots(ordered,'minimax')],['b','a'])

    def test_R2_runner_stops_after_fifth_exhausted_replacement(self):
        slots=[deepcopy(s) for s in self.a['PLAN.json']['slots'] if s['lane']=='anchor' and s['provider']=='minimax'][:6]
        for s in slots:s['unit']=1
        def reject(r):
            data=fixtures.envelope(r);data['choices'][0]['message']['content']='{"invalid_shape":true}'
            return {'status':200,'raw_base64':base64.b64encode(encoded(data)).decode(),'complete':True}
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);a,store=self.context(root,slots)
            with ThreadPoolExecutor(3) as pool,store.lease():
                store.create();out=execute(store,root,a,pool,reject,lambda unit,rows:a['prices'])
                self.assertTrue(out['verified'],out);self.assertIn('five_residual',out['stop'])
                self.assertEqual(out['physical_attempts'],10)
                audit=read(root/'VERIFICATION.json')
                self.assertEqual(audit['format_summary']['minimax']['E7_residual_failures'],5)
                self.assertEqual(len(audit['missing_slots']),6)

    def test_R3_P6_only_exception_and_inconclusive_are_sealed(self):
        outcomes={f'P{i}':'pass' for i in range(1,7)}
        self.assertEqual(decision(outcomes),'adopt_authoring_rules')
        outcomes['P6']='fail'
        self.assertEqual(decision(outcomes),'adopt_authoring_rules_fix_and_remeasure_output_contract_before_M5')
        for criterion in ('P1','P2','P3','P4','P5'):
            self.assertIn('no_automatic',decision({**outcomes,criterion:'fail'}))
            self.assertIn('no_automatic',decision({**outcomes,criterion:'inconclusive'}))
        self.assertIn('no_automatic',decision({**outcomes,'P6':'inconclusive'}))
        sealed=read(WORK/'PASS_CRITERIA.json')
        self.assertIn('P6 fails while P1–P5 pass',sealed['rules']['decision'])
        self.assertEqual(sealed['criteria'],read(ROOT/'work/bank-v2-pilot-m2/PASS_CRITERIA.json')['criteria'])

    def owner_observations(self,now):
        return {p:{'provider':p,'state':'owner_observed','observer':'owner','source':'disposable console observation fixture',
            'observed_at':now,'remaining_micro':self.a['PLAN.json']['maximum_hold_by_provider_micro'][p]+self.a['PLAN.json']['prior_known_cost_by_provider_micro'][p]+self.a['PLAN.json']['prior_unknown_reserve_by_provider_micro'][p]} for p in ('google','minimax')}

    def test_R4_full_admission_and_exact_arithmetic_no_unknown_release(self):
        plan=self.a['PLAN.json'];now=time.time();observations=self.owner_observations(now)
        admission=preflight.admit_native_balances(observations,plan,now)
        for p in observations:
            bad=deepcopy(observations);bad[p]['remaining_micro']-=1
            with self.assertRaises(ValueError):preflight.admit_native_balances(bad,plan,now)
        bad=deepcopy(observations);bad['google']['observed_at']=now+1
        with self.assertRaises(ValueError):preflight.admit_native_balances(bad,plan,now)
        row={'provider':'google','state':'accepted','quote':100000,'cost':12000}
        arithmetic=preflight.native_arithmetic(admission,plan,[row])['google']
        self.assertEqual(arithmetic['margin_micro'],88000)
        self.assertEqual(arithmetic['outstanding_reserve_micro'],observations['google']['remaining_micro']-plan['prior_known_cost_by_provider_micro']['google']-100000)
        unknown={**row,'state':'unknown','cost':None}
        self.assertEqual(preflight.native_arithmetic(admission,plan,[unknown])['google']['margin_micro'],0)
        self.assertEqual(preflight.native_arithmetic(admission,plan,[dict(row,state='rejected')])['google']['margin_micro'],88000)
        with self.assertRaises(ValueError):preflight.native_arithmetic(admission,plan,[dict(row,cost=100001)])

    def test_R4_boundary_reads_native_once_and_router_every_time(self):
        from .runtime import NativeBoundary
        now=time.time();clock=[now];a=deepcopy(self.a)
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);balances=root/'owner';run=root/'run';run.mkdir()
            for p,b in self.owner_observations(now).items():save(balances/(p+'.json'),b)
            boundary=NativeBoundary(run,a,balances)
            def router_balance():return {'provider':'openrouter','state':'observed','remaining_micro':56000000,'observed_at':clock[0],'expires_at':clock[0]+900}
            with patch('companions.bank_v2_pilot_c1.runtime.time.time',side_effect=lambda:clock[0]),patch.object(preflight,'refresh_public',return_value=(a['prices'],a['profiles'])),patch.object(preflight,'observe_router_credit',side_effect=router_balance) as observe:
                boundary(1,[])
                for path in balances.glob('*.json'):path.unlink()
                clock[0]+=3600
                rows=[{'id':'disposable','provider':'google','state':'accepted','quote':100000,'cost':12000}]
                boundary(2,rows)
                self.assertEqual(observe.call_count,2)
                b=read(run/'unit-02/BALANCES.json')
                self.assertEqual(b['native_arithmetic']['google']['margin_micro'],88000)
                with patch.object(preflight,'observe_router_credit',return_value={**router_balance(),'remaining_micro':0}):
                    with self.assertRaises(ValueError):boundary(3,rows)

    def test_R4_balance_arithmetic_independent_replay_in_two_unit_run(self):
        from .runtime import NativeBoundary
        slots=[deepcopy(next(s for s in self.a['PLAN.json']['slots'] if s['lane']=='anchor' and s['provider']==p)) for p in ('google','minimax')]
        for i,s in enumerate(slots,1):s['unit']=i
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);a,store=self.context(root,slots);a['simulation_only']=False
            for p,b in self.owner_observations(time.time()).items():save(root/'owner'/(p+'.json'),b)
            def router_balance():
                now=time.time();return {'provider':'openrouter','state':'observed','remaining_micro':56000000,'observed_at':now,'expires_at':now+900}
            boundary=NativeBoundary(root,a,root/'owner')
            with patch.object(preflight,'refresh_public',return_value=(a['prices'],a['profiles'])),patch.object(preflight,'observe_router_credit',side_effect=router_balance),ThreadPoolExecutor(3) as pool,store.lease():
                store.create();out=execute(store,root,a,pool,fixtures.send,boundary)
                self.assertTrue(out['verified'],out);self.assertIsNone(out['stop'],out)
                self.assertEqual(read(root/'VERIFICATION.json')['balance_checks'],[{'unit':1,'allowed':True},{'unit':2,'allowed':True}])
                path=root/'unit-02/BALANCES.json';b=read(path);b['native_arithmetic']['google']['margin_micro']+=1
                path.write_bytes(encoded(b))
                with self.assertRaises(ValueError):verify(root,a)

    def test_prepared_inventory_and_anchor_separation(self):
        a=self.a;p=a['PLAN.json'];self.assertEqual((len(p['slots']),p['maximum_physical_calls']),(300,534))
        self.assertEqual(p['maximum_hold_micro'],104957954)
        self.assertEqual(p['protected_current_micro'],142538663)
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
                self.assertEqual(store.replay()['protected_current_micro'],142538663)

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
        base={'provider':'google','kind':'candidate','outcome':'accepted','cost':1,'format_reject':False,'transport_error':False}
        self.assertIn('UNKNOWN',stop_rule([dict(base,outcome='unknown',cost=None)],1000))
        self.assertIn('three_consecutive',stop_rule([dict(base,transport_error=True)]*3,1000))
        self.assertIsNone(stop_rule([dict(base,cost=1500)],1000));self.assertIn('1_5',stop_rule([dict(base,cost=1501)],1000))
        now=time.time();prices={'observed_at':now-1,'expires_at':now+10}
        balance={'provider':'openrouter','state':'observed','observed_at':now-1,'expires_at':now+10,'remaining_micro':100}
        self.assertTrue(preflight.guard(prices,balance,100,now))
        with self.assertRaises(ValueError):preflight.guard(prices,dict(balance,remaining_micro=99),100,now)
        with self.assertRaises(ValueError):preflight.guard(prices,dict(balance,state='unknown'),100,now)
        with self.assertRaises(ValueError):preflight.guard(prices,balance,100,now+10)
        changed=deepcopy(self.a['prices']);changed['rates']['google']['input_rate_per_million_usd']='4.00'
        with self.assertRaises(ValueError):unchanged_rates(changed,self.a['profiles'],self.a)
        plan=self.a['PLAN.json'];row={'provider':'google','quote':100,'state':'accepted','cost':10}
        self.assertEqual(remaining_capacity(plan,[row])['google'],plan['maximum_hold_by_provider_micro']['google']-100)
        self.assertEqual(remaining_capacity(plan,[dict(row,state='unknown',cost=None)])['google'],plan['maximum_hold_by_provider_micro']['google'])

    def test_source_once_and_tamper_replay(self):
        source='companions/bank_v2_pilot_c1/requests.py';cache=VerifiedSources();pins={source:digest(ROOT/source)}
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

    def test_full_300_continuation_pipeline_concurrency_replacement_and_exit_verification(self):
        parent=ROOT/'work/bank-v2-pilot-m2-r1/run/authority.sqlite';before=digest(parent)
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);a,store=self.context(root);boundaries=[]
            def boundary(unit,rows):boundaries.append(unit);return a['prices']
            with ProcessPoolExecutor(max_workers=3,mp_context=get_context('spawn')) as pool:
                def independent(path,material):return pool.submit(verify,path,material).result()
                with store.lease():
                    store.create();out=execute(store,root,a,pool,fixtures.send,boundary,independent)
                    self.assertTrue(out['verified'],out);self.assertIsNone(out['stop'],out)
                    self.assertEqual(out['max_inflight_by_provider'],dict.fromkeys(PROVIDERS,1))
                    audit=read(root/'VERIFICATION.json');self.assertEqual(audit['accepted_slots'],298)
                    self.assertEqual(audit['physical_attempts'],302);self.assertEqual(audit['combined']['accepted_slots'],309);self.assertEqual(len(audit['combined']['missing_slots']),3);self.assertEqual(boundaries,list(range(1,7)))
                    self.assertEqual(sum(r['replacement'] for r in audit['records']),4)
                    captures=[read(p)['wire'] for p in (root/'attempts').glob('*/CAPTURE.json')]
                    self.assertGreater(len({x['pid'] for x in captures}),1)
                    peak=max(sum(x['started_at']<=y['started_at']<x['finished_at'] for x in captures) for y in captures)
                    self.assertGreaterEqual(peak,2);self.assertLessEqual(peak,3)
                    self.assertEqual(store.replay()['protected_current_micro'],142538663)
                    metrics={'simulation_only':True,'calls':302,'accepted_slots':298,'combined_accepted_slots':audit['combined']['accepted_slots'],'replacement_calls':4,
                        'units_chained':6,'peak_concurrent':peak,'events':audit['events'],
                        'book_bytes':(root/'authority.sqlite').stat().st_size,
                        'pilot_committed_micro_after_fixture':audit['pilot_committed_micro'],
                        'provider_counts':{p:sum(r['provider']==p for r in audit['records']) for p in PROVIDERS},
                        'timing_steps':len(list((root/'timers').glob('*.json'))),'paid_calls':0}
                    # Metrics are evidence of software behavior only, never pilot results.
                    print('CONTINUATION_FIXTURE_METRICS '+json.dumps(metrics,sort_keys=True),flush=True)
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

    def test_content_block_candidate_and_judge_precise_classification(self):
        from . import content_blocks
        cases=[next(r for r in self.a['CANDIDATE_REQUESTS.json'].values() if r['provider']==p) for p in ('google','openrouter')]
        cases += [next(r for r in self.a['ANCHOR_REQUESTS.json'].values() if r['provider']==p) for p in ('google','minimax')]
        raw=encoded({'error':{'code':'content_blocked','message':'Provider refused the input'}})
        for r in cases:
            result=requests.capture(r,400,raw,True)
            self.assertEqual(result['outcome'],'provider_content_block')
            self.assertIsNone(result['cost']);self.assertFalse(result['format_reject']);self.assertFalse(result['transport_error'])
            self.assertIsNone(result['answer']);self.assertIsNone(result['review'])
            for status,data,complete in [(400,raw,False),(0,b'',False),(400,b'{',True),
                (400,encoded({'error':{'message':'content_blocked'}}),True),
                (400,encoded({'error':{'code':'other'}}),True),
                (400,b'{"error":{"code":"content_blocked","code":"other"}}',True),
                (400,encoded({'error':{'code':'content_blocked'},'usage':None}),True),
                (400,encoded({'error':{'code':'content_blocked'},'usage':{}}),True),
                (400,encoded({'error':{'code':'content_blocked'},'usage':0}),True),
                (400,encoded({'error':{'code':'content_blocked'},'metadata':{'usage':{}}}),True),
                (400,encoded({'error':{'code':'content_blocked'},'model':'wrong-route'}),True),
                (400,encoded({'error':{'code':'content_blocked'},'choices':[]}),True)]:
                self.assertIsNone(content_blocks.evidence(r,status,data,complete))
                result=requests.capture(r,status,data,complete)
                self.assertEqual(result['outcome'],'unknown',(r['provider'],data,result['outcome']))
                self.assertIsNone(result['cost']);self.assertFalse(result['format_reject'])
                self.assertIn('UNKNOWN',stop_rule([{'provider':r['provider'],'kind':r['kind'],**result}],9000000))
        # The observed old response remains UNKNOWN under its frozen runtime.
        from companions.bank_v2_pilot_r1 import requests as old
        ident=read(WORK/'INHERITED.json')['historical_block_incidents'][0]['request_id']
        path=ROOT/'work/bank-v2-pilot-m2-r1/run/attempts'/ident
        cap=read(path/'CAPTURE.json');r=read(path/'REQUEST.json')
        self.assertEqual(old.capture(r,cap['wire']['status'],base64.b64decode(cap['wire']['raw_base64']),True),cap['result'])
        self.assertEqual(cap['result']['outcome'],'unknown')

    def test_content_block_atomic_hold_no_resend_no_replacement(self):
        slot,r=self.judge();raw=encoded({'error':{'code':'content_blocked'}})
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);a,store=self.context(root,[slot])
            with store.lease():
                store.create();before=store.replay()['pilot_committed_micro'];store.claim(slot['id'],r)
                result=requests.capture(r,400,raw,True)
                def fail():raise RuntimeError('injected rollback')
                with self.assertRaises(RuntimeError):store.settle(r['id'],result,'c'*64,before_commit=fail)
                self.assertEqual(store.rows()[0]['state'],'intent')
                store.settle(r['id'],result,'c'*64)
                self.assertEqual(store.replay()['pilot_committed_micro'],before)
                self.assertIsNone(store.replay()['stop'])
                self.assertEqual(remaining_capacity(a['PLAN.json'],store.rows())[r['provider']],before)
                for forged in (r,requests.replacement(r,r['id'])):
                    with self.assertRaises(ValueError):store.claim(slot['id'],forged)

    def test_three_cumulative_blocks_per_provider_with_inherited_incident(self):
        def block(i,p):return {'slot':str(i),'provider':p,'kind':'judge','language':'en','replacement':False,
            'outcome':'provider_content_block','cost':None,'format_reject':False,'transport_error':False}
        rows=[block(1,'google'),self.review_record('success',provider='google'),block(2,'google')]
        self.assertIsNone(stop_rule(rows,9000000))
        self.assertEqual(stop_rule(rows,9000000,{'google':1}),'three_provider_content_blocks:google')
        rows += [block(3,'minimax'),block(4,'minimax')]
        self.assertIsNone(stop_rule(rows,9000000))
        rows += [block(5,'minimax')]
        self.assertEqual(stop_rule(rows,9000000),'three_provider_content_blocks:minimax')
        f=format_summary(rows)
        self.assertEqual(f['google']['by_language']['en']['first_attempt_completed'],1)
        self.assertEqual(f['google']['completed_slots'],3)
        self.assertEqual(f['google']['E7_residual_failures'],0)
        self.assertEqual(f['google']['provider_content_blocks_excluded_from_P6'],2)
        self.assertEqual(f['minimax']['by_language']['en']['first_attempt_completed'],0)
        self.assertEqual(f['minimax']['E7_residual_failures'],0)

    def test_candidate_and_judge_blocks_continue_without_dependent_dispatch(self):
        candidate=deepcopy(next(s for s in self.a['PLAN.json']['slots'] if s['kind']=='candidate' and s['provider']=='google'))
        deps=[deepcopy(s) for s in self.a['PLAN.json']['slots'] if s.get('answer_slot')==candidate['id']]
        anchors=[deepcopy(next(s for s in self.a['PLAN.json']['slots'] if s['lane']=='anchor' and s['provider']==p)) for p in ('google','minimax')]
        slots=[candidate,*deps,*anchors]
        for s in slots:s['unit']=1
        called=[]
        def send(r):
            called.append(r['id'])
            if r['provider']=='google':return {'status':400,'raw_base64':base64.b64encode(encoded({'error':{'code':'content_blocked'}})).decode(),'complete':True}
            return {'status':200,'raw_base64':base64.b64encode(encoded(fixtures.envelope(r))).decode(),'complete':True}
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);a,store=self.context(root,slots)
            with ThreadPoolExecutor(3) as pool,store.lease():
                store.create();out=execute(store,root,a,pool,send,lambda unit,rows:a['prices'])
                self.assertTrue(out['verified'],out);self.assertIsNone(out['stop'],out)
                audit=read(root/'VERIFICATION.json');self.assertEqual(len(called),3)
                self.assertEqual(audit['accepted_slots'],1);self.assertEqual(len(audit['missing_slots']),4)
                self.assertEqual(audit['cumulative_provider_content_blocks']['google'],2)
                self.assertFalse(any(r['replacement'] for r in audit['records']))
                self.assertEqual(sum(r['cost'] is None for r in audit['records']),2)
                self.assertEqual(audit['format_summary']['google']['by_language']['en']['first_attempt_completed'],0)
                self.assertEqual(audit['pilot_committed_micro'],a['PLAN.json']['maximum_hold_micro']-anchors[1]['quote_micro']+sum(r['cost'] or 0 for r in audit['records']))

    def test_third_provider_block_stops_runner_and_deadline_prevents_send(self):
        slots=[deepcopy(s) for s in self.a['PLAN.json']['slots'] if s['lane']=='anchor' and s['provider']=='google'][:4]
        for s in slots:s['unit']=1
        def block(r):return {'status':400,'raw_base64':base64.b64encode(encoded({'error':{'code':'content_blocked'}})).decode(),'complete':True}
        for baseline,expected in ((0,3),(1,2)):
            with tempfile.TemporaryDirectory() as name:
                root=Path(name);a,store=self.context(root,slots);a['PLAN.json']['prior_content_blocks']={'google':baseline}
                with ThreadPoolExecutor(3) as pool,store.lease():
                    store.create();out=execute(store,root,a,pool,block,lambda unit,rows:a['prices'])
                    self.assertTrue(out['verified'],out);self.assertEqual(out['stop'],'three_provider_content_blocks:google')
                    self.assertEqual(out['physical_attempts'],expected)
                    self.assertEqual(store.replay()['pilot_committed_micro'],a['PLAN.json']['maximum_hold_micro'])
        from .runtime import deadline_guard
        plan=self.a['PLAN.json'];cutoff=plan['finish_before_epoch']-720
        deadline_guard(plan,cutoff-0.001)
        with self.assertRaises(ValueError):deadline_guard(plan,cutoff)
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);a,store=self.context(root,slots);a['PLAN.json']['finish_before_epoch']=time.time()+700
            with ThreadPoolExecutor(3) as pool,store.lease():
                store.create();out=execute(store,root,a,pool,block,lambda unit,rows:a['prices'])
                self.assertIn('finish_deadline_closeout_margin',out['stop']);self.assertEqual(out['physical_attempts'],0)

    def test_parent_preservation_and_proven_unsent_inventory(self):
        inputs=read(WORK/'CONTINUATION_INPUTS.json')
        for name,h in inputs['preserved_parent_files'].items():self.assertEqual(digest(ROOT/name),h,name)
        from . import inherited
        parent=inherited.load(self.a['INHERITED.json']);plan=self.a['PLAN.json']
        consumed={r['slot'] for r in parent['records']};remaining={s['id'] for s in plan['slots']}
        self.assertFalse(consumed&remaining);self.assertEqual(len(consumed|remaining),312)
        self.assertEqual(len(parent['known_records']),11);self.assertEqual(len(parent['answers']),5)
        self.assertEqual(sum(r['cost'] or 0 for r in parent['known_records']),316235)
        self.assertEqual(len(plan['never_dispatch_slots']),2)
        self.assertEqual(plan['prior_content_blocks']['google'],1)
        for r in parent['records']:
            sid=r['slot'];request=read(ROOT/'work/bank-v2-pilot-m2-r1/run/attempts'/parent['accepted'].get(sid,{'request_id':parent['block_incidents'][0]['request_id']})['request_id']/'REQUEST.json')
            for field in FIELDS:self.assertIn(request[field],self.a['AUTHORITY_PROPOSAL.json']['blocked'][field])


if __name__=='__main__':unittest.main(verbosity=2)
