"""Focused synthetic continuation behavior; no network or model pre-tests."""
import base64
import hashlib
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
from .common import *
from .native import NativeRuntime
from .storage import REF
from . import launcher, policy, preflight
from .closeout import closeout
from companions.bank_v2_pilot_c2.fixtures import envelope


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.run=self.root/'run';self.run.mkdir()
        self.plan=read(WORK/'PLAN.json');self.bindings=read(WORK/'EXECUTION_BINDINGS.json');self.seed=read(WORK/'SEED_STATE.json')
        fresh=deepcopy(self.bindings['reference_prices']);fresh.update(observed_at=time.time()-5,expires_at=time.time()+5000)
        self.admission={'native_admitted':True,'cap_micro':CAP,'historical_aggregate_micro':RETAINED,
            'maximum_new_hold_micro':self.plan['maximum_hold_micro'],'bindings_sha256':digest(self.bindings),
            'plan_sha256':digest(self.plan),'go_sha256':'a'*64,'fresh_prices':fresh,
            'owner_observations':{p:{'remaining_micro':n} for p,n in package_minima().items()}}
        self.rt=NativeRuntime.create_native(self.run/'book.sqlite',self.plan,self.admission,self.bindings,self.seed)

    def spec(self,provider=None,model=None,unit=4,index=0):
        return [s for s in self.plan['slots'] if s['id'] in self.plan['sendable_slot_ids'] and s['kind']=='candidate' and s['language']=='en' and s['unit']==unit and (provider is None or s['provider']==provider) and (model is None or s['model']==model)][index]

    def cap(self,r,data=None):
        raw=canonical(envelope(r) if data is None else data)
        return {'status':200,'complete':True,'raw_base64':base64.b64encode(raw).decode(),'raw_sha256':hashlib.sha256(raw).hexdigest(),'request_id':r['id'],'payload_sha256':r['payload_sha256']}

    def finish(self,s,edit=None):
        r=launcher.build_request(self.rt,s);self.rt.store.publish(self.run/'attempts'/r['id']/'REQUEST.json',r)
        self.rt.claim(s['id'],r);data=envelope(r)
        if edit:edit(data)
        out=self.rt.settle_http(r['id'],self.cap(r,data));return r,out

    def test_initial_carry_scope_and_no_checkpoint_repeat(self):
        st=self.rt.snapshot();self.assertIsNone(self.rt._dispatch_block(st))
        self.assertTrue(st['meta']['checkpoint_review']['passed']);self.assertEqual(len(self.rt._records(st)),799)
        r=self.rt.report();self.assertEqual(r['counters']['minimax']['batch_transport_unknowns'],1)
        self.assertEqual(r['coverage']['inclusionai/ling-3.1-flash|zh-Hans']['lost'],2)
        self.assertEqual(r['coverage']['MiniMax-M3|zh-Hans']['lost'],1)
        self.assertEqual(sum(v['lost'] for v in r['coverage'].values()),3)
        with self.rt.lease():
            for spec in [s for s in self.plan['slots'] if s['id'] not in self.plan['sendable_slot_ids']][:2]:
                with self.assertRaises(ValueError):self.rt.claim(spec['id'],{})
            later=self.spec(unit=5)
            with self.assertRaises(ValueError):self.rt.claim(later['id'],launcher.build_request(self.rt,later))
        self.assertFalse(self.rt.snapshot()['attempts'])

    def test_all_candidates_and_flat_E8_and_slim_bytes(self):
        with self.rt.lease():
            for model in self.plan['candidate_models']:
                _,out=self.finish(self.spec(model=model));self.assertEqual(out,'accepted')
            parent=self.spec('minimax')
            for provider in ('google','minimax'):
                judge=next(s for s in self.plan['slots'] if s['parent_slot']==parent['id'] and s['provider']==provider)
                def bad(d):
                    if provider=='google':d['steps'][0]['content'][0]['text']='{}'
                    else:d['choices'][0]['message']['content']='{}'
                first,out=self.finish(judge,bad);self.assertEqual(out,'format_reject')
                second,out=self.finish(judge);self.assertEqual(out,'accepted');self.assertEqual(first['wire_base64'],second['wire_base64'])
                with self.assertRaises(ValueError):self.rt.claim(judge['id'],second)
            self.assertTrue(launcher.verify_saved(self.rt,self.run)['hold_conservation'])
        with self.rt._db(readonly=True) as db:
            for v, in db.execute('SELECT v FROM attempts'):
                self.assertNotIn('wire_base64',v);self.assertNotIn('compiled_review',v)
                self.assertIn(REF,v)

    def test_saved_answer_reviews_exact_prior_compiler(self):
        specs={s['id']:s for s in self.plan['slots']}
        for row in read(WORK/'SCOPE.json')['slots']:
            if 'prepared_review_path' not in row:continue
            actual=launcher.build_request(self.rt,specs[row['slot_id']])
            self.assertEqual(actual,read(local(ROOT,row['prepared_review_path'])))
            self.assertEqual(actual['candidate_answer_sha256'],row['saved_accepted_answer_sha256'])

    def test_settlement_rollback_uncertain_commit_and_tamper(self):
        with self.rt.lease():
            s=self.spec();r=launcher.build_request(self.rt,s);self.rt.claim(s['id'],r);cap=self.cap(r)
            def crash():raise OSError('synthetic crash')
            with self.assertRaises(OSError):self.rt.settle_http(r['id'],cap,before_commit=crash)
            self.assertIsNone(self.rt.snapshot()['attempts'][r['id']]['outcome'])
            self.assertNotIn('http_capture_blob',self.rt.snapshot()['attempts'][r['id']])
            with self.assertRaises(OSError):self.rt.settle_http(r['id'],cap,after_commit=crash)
            a=self.rt.snapshot()['attempts'][r['id']];self.assertEqual(a['outcome'],'accepted')
            self.assertEqual(digest(a['http_capture_blob']),digest(cap))
            with self.assertRaises(ValueError):self.rt.claim(s['id'],r)
            self.assertTrue(self.rt.verify()['hold_conservation'])
            ref=dict.__getitem__(a,'request');self.rt.store.path(ref[REF]).write_bytes(b'tamper')
            with self.assertRaises(ValueError):self.rt.verify()

    def test_expiry_before_commit_no_claim(self):
        s=self.spec();r=launcher.build_request(self.rt,s);expiry=self.admission['fresh_prices']['expires_at']
        with self.rt.lease(),patch('companions.bank_v2_batch2_r4.native.time.time',side_effect=[expiry-1,expiry+1]),self.assertRaises(ValueError):self.rt.claim(s['id'],r)
        self.assertFalse(self.rt.snapshot()['attempts'])

    def test_closeout_unresolved_capture_no_regrade_repeat_identical_only(self):
        with self.rt.lease():
            r=launcher.build_request(self.rt,self.spec());self.rt.store.publish(self.run/'attempts'/r['id']/'REQUEST.json',r)
            self.rt.claim(self.spec()['id'],r);self.rt.capture(r['id'],self.cap(r))
            held=self.rt.snapshot()['meta']['held_micro']
        instruction={'owner_closeout':True,'action':'closeout_only','owner_evidence':'Synthetic fixture only','message_at':time.time(),
                     'run_path':'run','book_sha256':file_hash(self.run/'book.sqlite'),'plan_sha256':digest(self.plan),'go_sha256':'a'*64}
        path=self.root/'instruction.json';save(path,instruction)
        with self.rt.lease(),self.assertRaises(BlockingIOError):closeout(self.run,path,root=self.root,package=WORK)
        result=closeout(self.run,path,root=self.root,package=WORK)
        self.assertTrue(result['closed']);self.assertEqual(result['held_micro'],held)
        self.assertEqual(self.rt.snapshot()['attempts'][r['id']]['outcome'],'unknown')
        v=read(self.run/'VERIFICATION.json');self.assertEqual((v['network_calls'],v['claims']),(0,0))
        bookhash=file_hash(self.run/'book.sqlite');self.assertEqual(result,closeout(self.run,path,root=self.root,package=WORK));self.assertEqual(bookhash,file_hash(self.run/'book.sqlite'))
        other=self.root/'other.json';save(other,{**instruction,'owner_evidence':'Changed fixture'})
        with self.assertRaises(ValueError):closeout(self.run,other,root=self.root,package=WORK)

    def test_boundary_and_failing_resume_pause_no_send(self):
        pauses=[]
        def bad(*a,**k):raise ValueError('Synthetic price change')
        def decide(rt,run,pause):
            pauses.append(pause)
            if len(pauses)>1:return None
            return {'owner_resume':True,'owner_evidence':'Synthetic only','message_at':time.time(),'action':'resume',
                    'pause_sha256':digest(pause),'plan_sha256':digest(self.plan),'go_sha256':'a'*64}
        with self.rt.lease(),ThreadPoolExecutor(3) as pool:
            report=launcher.execute(self.rt,self.run,pool,send=lambda r:self.fail('No send'),boundary=bad,pause_waiter=decide)
        self.assertTrue(report['paused']);self.assertFalse(report['closed']);self.assertEqual(len(pauses),2)
        self.assertNotEqual(digest(pauses[0]),digest(pauses[1]));self.assertFalse(self.rt.snapshot()['attempts'])

    def test_combiner_preserves_old_results_and_full_denominators(self):
        from .combine import combine
        with self.rt.lease():self.rt.close()
        continuation=self.rt.report();old=read(DONOR/'READOUT.json')
        combined=combine(old,continuation,self.plan,read(WORK/'SCOPE.json'))
        self.assertEqual(combined['model_language_lanes'],old['model_language_lanes'])
        self.assertEqual(len(combined['answer_inventory']),504)
        bad=deepcopy(continuation);bad['answer_inventory'][0]['levels']['google']=0
        with self.assertRaises(ValueError):combine(old,bad,self.plan,read(WORK/'SCOPE.json'))

    def test_successful_resume_unit4_then5_then6_no_second_checkpoint(self):
        chosen=[self.spec('minimax',unit=u) for u in (4,5,6)]
        keep={s['id'] for s in chosen}|{s['id']+'-'+p for s in chosen for p in ('google','minimax')}
        checks=[];calls=[];pauses=[]
        def boundary(rt,path,**kw):
            checks.append(kw)
            if len(checks)==1:raise ValueError('Synthetic transient free check')
            fresh=deepcopy(self.admission['fresh_prices']);fresh.update(observed_at=time.time()-1,expires_at=time.time()+600)
            e={'plan_sha256':digest(self.plan),'fresh_prices':fresh,'at':time.time(),'resume_pause_sha256':kw.get('resume_pause_sha256')}
            save(path/'BOUNDARY.json',e);rt.record_boundary(e)
        def decide(rt,run,pause):
            pauses.append(pause)
            return {'owner_resume':True,'owner_evidence':'Synthetic only','message_at':time.time(),'action':'resume','pause_sha256':digest(pause),'plan_sha256':digest(self.plan),'go_sha256':'a'*64}
        def send(request):
            calls.append(request['id']);return self.cap(request)
        with self.rt.lease():
            with self.rt._transaction() as (_,s):
                # Private scheduler fixture only; no saved real result changes.
                for spec in self.plan['slots']:
                    if spec['id'] not in keep and s['slots'][spec['id']]['state']=='pending':s['slots'][spec['id']].update(state='accepted',level=4 if spec['kind']=='judge' else None)
            with ThreadPoolExecutor(3) as pool:r=launcher.execute(self.rt,self.run,pool,send=send,boundary=boundary,pause_waiter=decide)
        self.assertTrue(r['closed']);self.assertFalse(r['stop_reasons']);self.assertEqual(len(calls),9);self.assertEqual(len(set(calls)),9)
        self.assertEqual(len(pauses),1);self.assertEqual(pauses[0]['reason'],'free_check_failed:unit_boundary')
        state=self.rt.snapshot();specs={s['id']:s for s in self.plan['slots']}
        units=[specs[state['attempts'][ident]['slot_id']]['unit'] for ident in calls]
        self.assertEqual(units,[4]*3+[5]*3+[6]*3)
        self.assertEqual(checks[1]['resume_pause_sha256'],digest(pauses[0]))

    def test_unknown_recovery_keeps_saved_capture_and_reserve(self):
        with self.rt.lease():
            spec=self.spec();request=launcher.build_request(self.rt,spec)
            self.rt.store.publish(self.run/'attempts'/request['id']/'REQUEST.json',request)
            self.rt.claim(spec['id'],request);self.rt.capture(request['id'],self.cap(request))
            held=self.rt.snapshot()['meta']['held_micro'];self.rt.recover_uncertain_intents()
            self.assertEqual(self.rt.snapshot()['meta']['held_micro'],held)
            self.assertEqual(self.rt.snapshot()['attempts'][request['id']]['outcome'],'unknown')
            self.assertTrue(launcher.verify_saved(self.rt,self.run)['hold_conservation'])
            with self.assertRaises(ValueError):self.rt.claim(spec['id'],request)

if __name__=='__main__':unittest.main()
