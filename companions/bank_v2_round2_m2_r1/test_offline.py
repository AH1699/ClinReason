"""Focused behavior tests: synthetic responses only; no keys or network."""
import base64
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
from companions.bank_v2_pilot_c2.store import Store, stop_rule
from companions.bank_v2_pilot_c2.policy import format_summary, decision
from companions.output_reliability_v1 import protocol as flat, review as old_review
from .common import ROOT, WORK, PRICE_DIR, FIELDS, PROVIDERS, read, digest, sha, save, encoded, VerifiedSources
from .phase import load_artifacts
from .runtime import execute, unchanged_rates, deadline_guard, NativeBoundary
from .verify import verify
from . import requests, tuple_contract, fixtures, preflight, phase


class Round2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a=load_artifacts();cls.b=load_artifacts('remeasure')

    def context(self,root,artifacts=None,slots=None):
        a=deepcopy(artifacts or self.a);a['simulation_only']=True
        if slots is not None:
            a['PLAN.json']['slots']=deepcopy(slots)
            a['PLAN.json']['execution_units']=sorted({s['unit'] for s in slots})
            a['PLAN.json']['maximum_hold_micro']=sum(s['quote_micro']*(2 if s['kind']=='judge' else 1) for s in slots)
            a['PLAN.json']['maximum_hold_by_provider_micro']={p:sum(s['quote_micro']*(2 if s['kind']=='judge' else 1) for s in slots if s['provider']==p) for p in PROVIDERS}
        a['AUTHORITY_PROPOSAL.json']['shared_lock_paths']=[str(root/'writer.lock')]
        return a,Store(root/'authority.sqlite',a['AUTHORITY_PROPOSAL.json'],a['PLAN.json'])

    def judge(self,provider='minimax'):
        return deepcopy(next(r for r in self.a['ANCHOR_REQUESTS.json'].values() if r['provider']==provider))

    def record(self,sid,provider='minimax',outcome='accepted',replacement=False):
        return {'slot':str(sid),'provider':provider,'kind':'judge','language':'en',
            'outcome':outcome,'replacement':replacement,'cost':1 if outcome in ('accepted','rejected') else None,
            'format_reject':outcome=='rejected','transport_error':outcome in ('unknown','transport_unknown')}

    def test_inventory_and_authoring_isolation(self):
        a=self.a;p=a['PLAN.json']
        self.assertEqual(Counter((s['kind'],s['lane']) for s in p['slots']),{('candidate','candidate'):36,('judge','candidate'):72,('judge','anchor'):48})
        self.assertEqual((len(a['CANDIDATE_REQUESTS.json']),len(a['ANCHOR_REQUESTS.json']),len(a['ANCHOR_INPUTS.json'])),(36,48,24))
        self.assertEqual(len(read(WORK/'variants/positional/REVIEW_TEMPLATES.json')),72)
        self.assertEqual(ROOT/p['future_run_directory'],phase.phase_directory('pilot'))
        for r in a['CANDIDATE_REQUESTS.json'].values():
            text=base64.b64decode(r['request_bytes_base64']).decode()
            self.assertNotIn('author_expected',text);self.assertNotIn('numeric_references',text)
        for r in a['ANCHOR_REQUESTS.json'].values():
            self.assertNotIn('expected_level',base64.b64decode(r['request_bytes_base64']).decode())
        for f in a['BANK.json']['families']:
            self.assertEqual(f,read(ROOT/'work/bank-v2-pilot-round2-m1/families'/(f['id']+'.json')))

    def test_exact_requests_google_unchanged_minimax_parent_unchanged(self):
        for s in self.a['PLAN.json']['slots']:
            if s['kind']=='candidate':
                expected=requests.candidate(s,self.a['BANK.json'],self.a['profiles'],self.a['prices'],self.a['prices']['observed_at'])
                self.assertEqual(expected,self.a['CANDIDATE_REQUESTS.json'][s['id']])
            elif s['lane']=='anchor':
                f=next(f for f in self.a['BANK.json']['families'] if f['id']==s['family'])
                r=self.a['ANCHOR_REQUESTS.json'][s['id']]
                self.assertEqual(r,requests.review(s,f,self.a['ANCHOR_INPUTS.json'][s['answer_slot']],self.a['prices'],self.a['prices']['observed_at']))
                packet=r['compiled_review']['compact_packet'];original=flat.upgrade(packet['parent'])
                self.assertEqual(packet['payload'],original['payload'])
                if r['provider']=='google':self.assertEqual(packet,original)
                else:
                    self.assertEqual(packet,tuple_contract.upgrade(packet['parent']))
                    self.assertIn(original['instruction'].split('FINAL DECISION ORDER:')[1].split('中文输出规则：')[0],packet['instruction'])
        allr=[*self.a['CANDIDATE_REQUESTS.json'].values(),*self.a['ANCHOR_REQUESTS.json'].values(),*self.b['ANCHOR_REQUESTS.json'].values()]
        for field in FIELDS:
            values=[r[field] for r in allr]
            self.assertEqual(len(values),len(set(values)))
            self.assertFalse(set(values)&set(self.a['AUTHORITY_PROPOSAL.json']['blocked'][field]))

    def test_remeasure_is_fixed_balanced_and_score_blind(self):
        p=read(WORK/'REMEASURE_PLAN.json');a=read(WORK/'MINIMAX_REJECT_ANALYSIS.json')
        self.assertEqual(a['first_rejects_by_error'],{'Duplicate response field':7,'Exact flat observation fields':3,'Exact flat critical fields':3})
        self.assertEqual((a['first_rejects'],a['physical_rejects'],a['first_attempt_denominator']),(13,15,119))
        self.assertEqual(Counter(s['language'] for s in p['slots']),{'en':12,'zh-Hans':12})
        self.assertEqual(Counter(s['stratum'] for s in p['source_bindings']),{'first_reject':13,'hash_selected_accepted_control':11})
        for s in p['source_bindings']:
            old=read(ROOT/s['binding']['request_path']);new=self.b['ANCHOR_REQUESTS.json'][s['new_slot']]
            self.assertEqual(old['compiled_review']['compact_packet']['parent'],new['compiled_review']['compact_packet']['parent'])
            self.assertNotEqual(old['payload_sha256'],new['payload_sha256'])
        self.assertFalse(a['grades_extracted_or_repaired'])

    def test_positional_valid_and_lossless(self):
        r=self.judge();v=old_review.fixture(r['compiled_review'],4);arr=tuple_contract.encode(v)
        self.assertEqual(tuple_contract.expand(arr),v)
        self.assertEqual(tuple_contract.validate(r['compiled_review'],encoded(arr))['level'],4)
        conflict=deepcopy(v);row=conflict['observations'][0]
        row.update(state='conflicted',opposition=row['support'],conflict_scope='same current decision',conflict_incompatibility='opposite current actions')
        self.assertEqual(tuple_contract.expand(tuple_contract.encode(conflict)),conflict)
        for rr in self.a['ANCHOR_REQUESTS.json'].values():
            result=requests.capture(rr,200,encoded(fixtures.envelope(rr)),True)
            self.assertEqual(result['outcome'],'accepted',result['saved']['evaluation']['validation_error'])

    def test_positional_rejects_omissions_extras_duplicates_and_bad_evidence(self):
        r=self.judge();v=tuple_contract.encode(old_review.fixture(r['compiled_review'],4));bad=[]
        x=deepcopy(v);x[1][0].pop(2);bad.append(x)
        x=deepcopy(v);x[1][0].append('note');bad.append(x)
        x=deepcopy(v);x[2][0].append('evidence_note');bad.append(x)
        x=deepcopy(v);x[1].append(deepcopy(x[1][0]));bad.append(x)
        x=deepcopy(v);x[1][0][2]=['nonexistent.s999'];bad.append(x)
        x=deepcopy(v);x[1][0][1]='absent';x[1][0][2]=[];bad.append(x)  # grade 4 prerequisites violated
        x=deepcopy(v);x[4]=True;bad.append(x)
        x=deepcopy(v);x[0]=False;bad.append(x)
        for value in bad:
            with self.assertRaises(ValueError):tuple_contract.validate(r['compiled_review'],encoded(value))
        for raw in [b'{"level":4,"level":4}',b'```json\n[]\n```',encoded(v)+b' explanation',b'[NaN,[],[],"",4]']:
            with self.assertRaises(ValueError):tuple_contract.validate(r['compiled_review'],raw)
        # The old object contract is rejected; historical outputs cannot be salvaged.
        with self.assertRaises(ValueError):tuple_contract.validate(r['compiled_review'],encoded(old_review.fixture(r['compiled_review'],4)))

    def test_criteria_scaled_only_by_family_count(self):
        c=read(WORK/'PASS_CRITERIA.json');old=read(ROOT/'work/bank-v2-pilot-m2-r1/PASS_CRITERIA.json')
        for k in ('P1','P3','P4','P6'):self.assertEqual(c['criteria'][k],old['criteria'][k])
        self.assertIn('4 of 6',c['criteria']['P2']['threshold'])
        self.assertIn('1 of 6',c['criteria']['P5']['threshold']);self.assertIn('5 of 6',c['criteria']['P5']['threshold'])
        self.assertEqual(c['planned_denominators']['first_reviews_per_judge'],60)
        outcomes={f'P{i}':'pass' for i in range(1,7)};outcomes['P6']='fail'
        self.assertEqual(decision(outcomes),'adopt_authoring_rules_fix_and_remeasure_output_contract_before_M5')
        outcomes['P1']='inconclusive';self.assertIn('no_automatic',decision(outcomes))

    def test_budget_post_december_and_phase_accounting(self):
        b=read(WORK/'BUDGET.json')
        self.assertEqual((b['pilot']['maximum_hold_micro'],b['remeasure']['maximum_hold_micro']),(87623892,4160544))
        self.assertEqual(b['existing_protected_micro']+b['combined_maximum_new_hold_micro']+b['margin_micro'],300000000)
        self.assertEqual(b['margin_micro'],13786017)
        self.assertEqual(self.a['AUTHORITY_PROPOSAL.json']['protected_current_micro'],198590091)
        self.assertEqual(self.b['AUTHORITY_PROPOSAL.json']['protected_current_micro'],194429547)
        self.assertEqual(self.a['prices']['rates']['google']['output_rate_per_million_usd'],'20.00')
        self.assertFalse(self.a['prices']['admission_eligible'])

    def test_atomic_hold_release_unknown_and_no_resend(self):
        with tempfile.TemporaryDirectory() as name:
            a,store=self.context(Path(name));r=self.judge();q=r['quote_micro']
            with store.lease():
                store.create();before=store.replay()['pilot_committed_micro'];store.claim(r['slot_id'],r)
                res=requests.capture(r,200,encoded(fixtures.envelope(r)),True)
                with self.assertRaises(RuntimeError):store.settle(r['id'],res,'a'*64,lambda:(_ for _ in ()).throw(RuntimeError('rollback')))
                self.assertEqual(store.rows()[0]['state'],'intent');self.assertEqual(store.replay()['pilot_committed_micro'],before)
                store.settle(r['id'],res,'a'*64)
                self.assertEqual(store.replay()['pilot_committed_micro'],before-q+res['cost'])
                with self.assertRaises(ValueError):store.claim(r['slot_id'],r)
                with self.assertRaises(ValueError):store.claim(r['slot_id'],requests.replacement(r,r['id']))
                other=self.judge('google');store.claim(other['slot_id'],other)
                held=store.replay()['pilot_committed_micro']
                store.settle(other['id'],{'outcome':'unknown','cost':None,'format_reject':False,'transport_error':True},'b'*64)
                self.assertEqual(store.replay()['pilot_committed_micro'],held);self.assertIn('UNKNOWN',store.replay()['stop'])

    def test_four_identity_cap_and_single_provider_intent(self):
        for field in FIELDS:
            with tempfile.TemporaryDirectory() as name:
                a,store=self.context(Path(name));r=self.judge();store.authority['blocked'][field].append(r[field])
                with store.lease():
                    store.create()
                    with self.assertRaises(ValueError):store.claim(r['slot_id'],r)
                    self.assertEqual(store.rows(),[])
        with tempfile.TemporaryDirectory() as name:
            a,store=self.context(Path(name));store.authority['cap_micro']=1
            with store.lease(),self.assertRaises(ValueError):store.create()
        with tempfile.TemporaryDirectory() as name:
            a,store=self.context(Path(name));rr=[r for r in a['ANCHOR_REQUESTS.json'].values() if r['provider']=='minimax']
            with store.lease():
                store.create();store.claim(rr[0]['slot_id'],rr[0])
                import sqlite3
                with self.assertRaises(sqlite3.IntegrityError):store.claim(rr[1]['slot_id'],rr[1])
                self.assertEqual(len(store.rows()),1)

    def test_narrow_terminal_rules_for_both_roles(self):
        representatives=[self.judge('google'),self.judge('minimax')]
        representatives += [next(r for r in self.a['CANDIDATE_REQUESTS.json'].values() if r['provider']==p) for p in ('google','openrouter')]
        for r in representatives:
            block=requests.capture(r,400,encoded({'error':{'code':'content_blocked'}}),True)
            self.assertEqual(block['outcome'],'provider_content_block');self.assertIsNone(block['cost']);self.assertFalse(block['format_reject'])
            witness={'version':'sent-http-witness-v1','request_send_completed':True,'complete_http_response_seen':False,
                'reason':'transport_exception','error_class':'AbsoluteTransportDeadline',**{k:r[k] for k in FIELDS}}
            timeout=requests.capture(r,0,b'',False,witness)
            self.assertEqual(timeout['outcome'],'transport_unknown');self.assertIsNone(timeout['cost'])
            for proof in [None,{**witness,'request_send_completed':False},{**witness,'id':'x'*64},{**witness,'error_class':'UnknownWorkerError'}]:
                self.assertEqual(requests.capture(r,0,b'',False,proof)['outcome'],'unknown')
            self.assertEqual(requests.capture(r,400,encoded({'error':{'code':'content_blocked'},'usage':None}),True)['outcome'],'unknown')
        r=self.judge();data=fixtures.envelope(r);data.pop('usage')
        self.assertEqual(requests.capture(r,200,encoded(data),True)['outcome'],'unknown')

    def test_terminal_reserves_no_replacement_and_separate_seeded_counters(self):
        for outcome in ('provider_content_block','transport_unknown'):
            with tempfile.TemporaryDirectory() as name:
                a,store=self.context(Path(name));r=self.judge()
                with store.lease():
                    store.create();before=store.replay()['pilot_committed_micro'];store.claim(r['slot_id'],r)
                    store.settle(r['id'],{'outcome':outcome,'cost':None,'format_reject':False,'transport_error':outcome=='transport_unknown'},'a'*64)
                    self.assertEqual(store.replay()['pilot_committed_micro'],before)
                    with self.assertRaises(ValueError):store.claim(r['slot_id'],requests.replacement(r,r['id']))
            rows=[self.record('a','google',outcome)]
            args=({'google':1},{'google':1})
            self.assertIsNone(stop_rule(rows,1000,*args))
            rows.append(self.record('b','google',outcome))
            self.assertIn('three_',stop_rule(rows,1000,*args))
        mixed=[self.record('a','google','transport_unknown'),self.record('b','google','provider_content_block')]
        self.assertIsNone(stop_rule(mixed,1000,{'google':1},{'google':1}))
        self.assertIn('UNKNOWN',stop_rule([self.record('u',outcome='unknown')],1000))

    def test_residual_window_first_attempt_rate_and_replacement_limit(self):
        recovered=[]
        for i in range(60):recovered.extend([self.record(i,outcome='rejected'),self.record(i,replacement=True)])
        self.assertIsNone(stop_rule(recovered,1000))
        self.assertEqual(format_summary(recovered)['minimax']['by_language']['en']['first_attempt_format_rejects'],60)
        failed=[]
        for i in range(5):failed.extend([self.record(i,outcome='rejected'),self.record(i,outcome='rejected',replacement=True)])
        self.assertIn('five_residual',stop_rule(failed,1000))
        failed.extend(self.record(i) for i in range(5,51));self.assertIsNone(stop_rule(failed,1000))
        r=self.judge();replacement=requests.replacement(r,r['id']);self.assertEqual(r['body'],replacement['body'])
        with self.assertRaises(ValueError):requests.replacement(replacement,replacement['id'])

    def test_native_full_commitment_arithmetic_and_router_freshness(self):
        b=read(WORK/'BUDGET.json');now=time.time();plan=self.b['PLAN.json']
        observations={p:{'provider':p,'state':'owner_observed','observer':'owner','source':'fixture only','observed_at':now,
            'remaining_micro':b['combined_maximum_by_provider_micro'][p]} for p in ('google','minimax')}
        admitted=preflight.admit_native_balances(observations,plan,now)
        for p in observations:
            low=deepcopy(observations);low[p]['remaining_micro']-=1
            with self.assertRaises(ValueError):preflight.admit_native_balances(low,plan,now)
        q=plan['slots'][0]['quote_micro']
        rows=[{'provider':'minimax','state':'accepted','quote':q,'cost':123}]
        arithmetic=preflight.native_arithmetic(admitted,plan,rows)
        self.assertEqual(arithmetic['minimax']['margin_micro'],q-123)
        unknown=preflight.native_arithmetic(admitted,plan,[{'provider':'minimax','state':'transport_unknown','quote':q,'cost':None}])
        self.assertEqual(unknown['minimax']['margin_micro'],0)
        self.assertEqual(preflight.remaining_capacity(plan,[])['openrouter'],7723692)
        actual=read(PRICE_DIR/'PRICE_EVIDENCE.json')
        router={'provider':'openrouter','state':'observed','remaining_micro':7723692,'observed_at':now,'expires_at':now+900}
        self.assertTrue(preflight.guard(actual,router,7723692,now))
        with self.assertRaises(ValueError):preflight.guard(actual,{**router,'remaining_micro':1},7723692,now)
        with self.assertRaises(ValueError):preflight.guard(actual,router,0,now+901)

    def test_schedule_deadline_source_once_and_go_gate(self):
        for pair in [('2.00','10.00'),('4.00','20.00')]:
            p=deepcopy(self.a['prices']);p['rates']['google'].update(input_rate_per_million_usd=pair[0],output_rate_per_million_usd=pair[1])
            unchanged_rates(p,self.a['profiles'],self.a)
        p['rates']['google']['output_rate_per_million_usd']='21.00'
        with self.assertRaises(ValueError):unchanged_rates(p,self.a['profiles'],self.a)
        deadline_guard(self.a['PLAN.json'],1796083200)
        with self.assertRaises(ValueError):deadline_guard(self.a['PLAN.json'],1798761600-720)
        pins={str((WORK/'PASS_CRITERIA.json').relative_to(ROOT)):digest(WORK/'PASS_CRITERIA.json')}
        v=VerifiedSources();v.verify(pins);v.verify(pins);self.assertEqual(v.full_checks,1)
        with patch.object(phase,'digest',return_value='new-seal'):
            for approval in [{},{'phase':'remeasure','seal_sha256':'old-seal'},
                {'phase':'remeasure','seal_sha256':'new-seal','owner_go':False}]:
                with self.assertRaises(ValueError):phase.authorize('remeasure',approval)
            ok={'phase':'remeasure','seal_sha256':'new-seal','owner_go':True,'claude_check':True,'owner_evidence':'fixture','claude_evidence':'fixture'}
            phase.authorize('remeasure',ok)
            with self.assertRaises(ValueError):phase.authorize('pilot',ok)

    def test_full_pilot_pipeline_replacements_and_independent_exit(self):
        chosen=set(list(self.a['ANCHOR_REQUESTS.json'])[:3]);seen=[]
        def send(r):
            seen.append(r['id']);result=fixtures.send(r)
            if r['kind']=='judge' and r['slot_id'] in chosen and not r.get('replacement_of'):
                d=fixtures.envelope(r)
                if r['provider']=='google':d['steps'][0]['content'][0]['text']='{"invalid":true}'
                else:d['choices'][0]['message']['content']='{"invalid":true}'
                result['raw_base64']=base64.b64encode(encoded(d)).decode()
            return result
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);a,store=self.context(root);boundaries=[]
            def boundary(unit,rows):boundaries.append(unit);return a['prices']
            with ThreadPoolExecutor(3) as pool,store.lease():
                store.create();result=execute(store,root,a,pool,send,boundary)
                self.assertTrue(result['verified'],result);self.assertIsNone(result['stop'])
                self.assertEqual(result['physical_attempts'],159)
                audit=verify(root,a);self.assertEqual(audit['accepted_slots'],156);self.assertEqual(audit['missing_slots'],[])
                self.assertEqual(boundaries,[1,2,3]);self.assertEqual(result['max_inflight_by_provider'],{p:1 for p in PROVIDERS})
                self.assertEqual(len(seen),len(set(seen)))
                self.assertLess(max(len(r[0]) for r in store.db.execute('SELECT payload FROM events')),3500)
                self.assertTrue(list((root/'timers').glob('*.json')))

    def test_full_remeasure_pipeline_does_not_launch_pilot(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);a,store=self.context(root,self.b)
            with ThreadPoolExecutor(3) as pool,store.lease():
                store.create();result=execute(store,root,a,pool,fixtures.send,lambda unit,rows:a['prices'])
                self.assertTrue(result['verified'],result);self.assertIsNone(result['stop']);self.assertEqual(result['physical_attempts'],24)
                audit=verify(root,a);self.assertEqual(audit['accepted_slots'],24)
                self.assertEqual({r['provider'] for r in store.rows()},{'minimax'})

    def test_native_balance_receipts_remeasure_gate_and_closed_book_chain(self):
        with tempfile.TemporaryDirectory(dir=WORK) as name:
            root=Path(name);a,store=self.context(root,self.b);a['simulation_only']=False
            save(root/'ADMISSION_ARTIFACTS.json',a)
            now=time.time();budget=read(WORK/'BUDGET.json');balance_dir=root/'owner'
            for p in ('google','minimax'):
                save(balance_dir/(p+'.json'),{'provider':p,'state':'owner_observed','observer':'owner',
                    'source':'synthetic fixture only','observed_at':now,
                    'remaining_micro':budget['combined_maximum_by_provider_micro'][p]})
            actual=read(PRICE_DIR/'PRICE_EVIDENCE.json')
            router={'provider':'openrouter','state':'observed','remaining_micro':7723692,'observed_at':now,'expires_at':now+900}
            boundary=NativeBoundary(root,a,balance_dir)
            with patch.object(preflight,'refresh_public',return_value=(actual,a['profiles'])),patch.object(preflight,'observe_router_credit',return_value=router):
                with ThreadPoolExecutor(3) as pool,store.lease():
                    store.create();result=execute(store,root,a,pool,fixtures.send,boundary)
                    self.assertTrue(result['verified'],result);self.assertIsNone(result['stop'])
            with patch.object(phase,'load_artifacts',return_value=a):gate=phase.remeasure_gate(root)
            self.assertEqual(len(gate['records']),24)
            with patch.object(phase,'remeasure_gate',return_value=gate),patch.object(phase,'phase_directory',return_value=root):
                chained=phase.load_artifacts('pilot',for_native=True)
            self.assertNotEqual(chained['AUTHORITY_PROPOSAL.json']['predecessor_summary_hash'],self.a['AUTHORITY_PROPOSAL.json']['predecessor_summary_hash'])
            for row in gate['audit']['records']:
                self.assertIn(row['slot'],{s['id'] for s in self.b['PLAN.json']['slots']})
            for r in self.b['ANCHOR_REQUESTS.json'].values():
                for key in FIELDS:self.assertIn(r[key],chained['AUTHORITY_PROPOSAL.json']['blocked'][key])
            approval={'phase':'pilot','seal_sha256':'new-seal','owner_go':True,'claude_check':True,
                'owner_evidence':'fixture','claude_evidence':'fixture','remeasure_analysis_approved':True,
                'remeasure_closed_book_sha256':gate['closed_book_sha256'],
                'selected_variant':gate['selection']['selected_variant'],'remeasure_analysis_sha256':gate['analysis_sha256']}
            with patch.object(phase,'digest',return_value='new-seal'),patch.object(phase,'remeasure_gate',return_value=gate):
                phase.authorize('pilot',approval)
                with self.assertRaises(ValueError):phase.authorize('pilot',{**approval,'remeasure_closed_book_sha256':'wrong'})

    def test_runner_unknown_stops_and_terminal_candidate_has_missing_dependents(self):
        candidates=[s for s in self.a['PLAN.json']['slots'] if s['kind']=='candidate' and s['provider']=='google'][:1]
        slots=candidates+[s for s in self.a['PLAN.json']['slots'] if s.get('answer_slot')==candidates[0]['id']]
        def blocked(r):return {'status':400,'raw_base64':base64.b64encode(encoded({'error':{'code':'content_blocked'}})).decode(),'complete':True}
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);a,store=self.context(root,slots=slots)
            with ThreadPoolExecutor(3) as pool,store.lease():
                store.create();out=execute(store,root,a,pool,blocked,lambda unit,rows:a['prices'])
                self.assertTrue(out['verified'],out);self.assertIsNone(out['stop']);self.assertEqual(out['physical_attempts'],1)
                self.assertEqual(len(verify(root,a)['missing_slots']),3)
        def unknown(r):return {'status':0,'raw_base64':'','complete':False}
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);a,store=self.context(root,slots=slots)
            with ThreadPoolExecutor(3) as pool,store.lease():
                store.create();out=execute(store,root,a,pool,unknown,lambda unit,rows:a['prices'])
                self.assertTrue(out['verified'],out);self.assertIn('UNKNOWN',out['stop']);self.assertEqual(out['physical_attempts'],1)


if __name__=='__main__':unittest.main()
