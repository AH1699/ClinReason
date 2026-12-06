"""Synthetic transport and temporary books only; no paid or draft model pre-tests."""
import base64,hashlib,tempfile,time,unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from unittest.mock import patch
from .common import *
from .native import NativeRuntime
from . import launcher,preflight,policy
from companions.bank_v2_pilot_c2.fixtures import envelope

class NativeTests(unittest.TestCase):
 def setUp(self):
  t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.path=Path(t.name);self.run=self.path/'run';self.run.mkdir()
  self.plan=read(WORK/'PLAN.json');self.bindings=read(WORK/'EXECUTION_BINDINGS.json');self.recon=read(WORK/'PROVIDER_RECONCILIATION.json')
  fresh=deepcopy(self.bindings['reference_prices']);fresh.update(observed_at=time.time()-10,expires_at=time.time()+1000)
  self.admission={'native_admitted':True,'cap_micro':CAP,'protected_before_release_micro':PROTECTED,'historical_aggregate_micro':RETAINED,'maximum_new_hold_micro':734664672,'bindings_sha256':digest(self.bindings),'plan_sha256':digest(self.plan),'go_sha256':'a'*64,'historical_attributed_micro':self.recon['attributable_retained_after_micro'],'shared_buffer_micro':16786,'owner_observations':{p:{'remaining_micro':n,'observed_at':time.time(),'source':'Disposable synthetic owner fixture'} for p,n in self.recon['confirmed_minimum_micro'].items()},'fresh_prices':fresh}
  self.rt=NativeRuntime.create_native(self.run/'book.sqlite',self.plan,self.admission,self.bindings);self.enterContext(self.rt.lease())
 def spec(self,provider=None,model=None,index=0):return [s for s in self.plan['slots'] if s['unit']==1 and s['kind']=='candidate' and s['language']=='en' and (provider is None or s['provider']==provider) and (model is None or s['model']==model)][index]
 def cap(self,r,data=None):
  raw=canonical(envelope(r) if data is None else data);return {'status':200,'complete':True,'raw_base64':base64.b64encode(raw).decode(),'raw_sha256':hashlib.sha256(raw).hexdigest(),'request_id':r['id'],'payload_sha256':r['payload_sha256']}
 def finish(self,s,data=None):
  r=launcher.build_request(self.rt,s);save(self.run/'attempts'/r['id']/'REQUEST.json',r);self.rt.claim(s['id'],r);cap=self.cap(r,data(r) if data else None);save(self.run/'attempts'/r['id']/'HTTP_CAPTURE.json',cap);out=self.rt.settle_http(r['id'],cap);return r,out
 def test_all_seven_candidate_routes_and_both_flat_judges(self):
  for model in self.plan['candidate_models']:
   s=self.spec(model=model);r,out=self.finish(s);self.assertEqual(out,'accepted',model)
  s=self.spec(model=self.plan['candidate_models'][0])
  for p in ('google','minimax'):
   js=next(x for x in self.plan['slots'] if x['parent_slot']==s['id'] and x['provider']==p);_,out=self.finish(js);self.assertEqual(out,'accepted')
  self.assertTrue(launcher.verify_saved(self.rt,self.run)['hold_conservation'])
 def test_known_candidate_empty_and_wrong_model_unknown(self):
  s=self.spec('minimax')
  def empty(r):d=envelope(r);d['choices'][0]['message']['content']=' ';return d
  r,out=self.finish(s,empty);self.assertEqual(out,'final_missing')
  st=self.rt.snapshot();self.assertEqual([st['slots'][s['id']+'-'+p]['state'] for p in ('google','minimax')],['lost','lost'])
  s2=self.spec('google');held=self.rt.report()['held_micro']
  def wrong(r):d=envelope(r);d['model']='wrong';return d
  _,out=self.finish(s2,wrong);self.assertEqual(out,'unknown');self.assertEqual(self.rt.report()['held_micro'],held)
 def test_judge_empty_no_E8_and_decoder_reject_one_E8(self):
  s=self.spec('minimax');self.finish(s);js=next(x for x in self.plan['slots'] if x['parent_slot']==s['id'] and x['provider']=='minimax')
  def bad(r):d=envelope(r);d['choices'][0]['message']['content']='{}';return d
  first,out=self.finish(js,bad);self.assertEqual(out,'format_reject');second,out=self.finish(js);self.assertEqual(out,'accepted');self.assertEqual(first['wire_base64'],second['wire_base64']);self.assertNotEqual(first['id'],second['id'])
  g=next(x for x in self.plan['slots'] if x['parent_slot']==s['id'] and x['provider']=='google')
  def empty(r):d=envelope(r);d['steps'][0]['content'][0]['text']='';return d
  _,out=self.finish(g,empty);self.assertEqual(out,'final_missing')
  self.assertEqual(next(r for r in self.rt.report()['answer_inventory'] if r['answer_slot']==s['id'])['mode'],'minimax_only')
 def test_price_expiry_and_unit_order_refuse_before_intent(self):
  s=self.spec();r=launcher.build_request(self.rt,s)
  with patch('companions.bank_v2_batch2_r1.journal.time.time',return_value=time.time()+2000),self.assertRaises(ValueError):self.rt.claim(s['id'],r)
  later=next(x for x in self.plan['slots'] if x['kind']=='candidate' and x['unit']==2);r=launcher.build_request(self.rt,later)
  with self.assertRaises(ValueError):self.rt.claim(later['id'],r)
  self.assertFalse(self.rt.snapshot()['attempts'])
 def test_atomic_candidate_capture_and_uncertain_identity_no_resend(self):
  s=self.spec();r=launcher.build_request(self.rt,s);self.rt.claim(s['id'],r);cap=self.cap(r)
  def crash():raise OSError('fixture')
  with self.assertRaises(OSError):self.rt.settle_http(r['id'],cap,before_commit=crash)
  self.assertIsNone(self.rt.snapshot()['attempts'][r['id']]['outcome']);self.assertNotIn('http_capture_sha256',self.rt.snapshot()['attempts'][r['id']])
  with self.assertRaises(OSError):self.rt.settle_http(r['id'],cap,after_commit=crash)
  self.assertEqual(self.rt.snapshot()['attempts'][r['id']]['http_capture_sha256'],digest(cap))
  with self.assertRaises(ValueError):self.rt.claim(s['id'],r)
  s2=self.spec(index=1);r2=launcher.build_request(self.rt,s2);self.rt.claim(s2['id'],r2);held=self.rt.report()['held_micro'];self.rt.recover_uncertain_intents();self.assertEqual(self.rt.report()['held_micro'],held)
  with self.assertRaises(ValueError):self.rt.claim(s2['id'],r2)
 def test_owner_pause_record_watermark_and_close_final_missing(self):
  model='MiniMax-M3'
  def empty(r):d=envelope(r);d['choices'][0]['message']['content']='';return d
  for i in range(4):self.finish(self.spec(model=model,index=i),empty)
  pause=self.rt.pause_record();self.assertEqual(pause['reason'],'owner_answer_coverage_decision_required')
  decision={'owner_resume':True,'owner_evidence':'Synthetic owner decision','pause_sha256':digest(pause),'plan_sha256':digest(self.plan),'go_sha256':'a'*64,'message_at':time.time(),'action':'resume'}
  with self.assertRaises(ValueError):self.rt.accept_decision({**decision,'pause_sha256':'b'*64})
  self.rt.accept_decision(decision);self.assertIsNone(self.rt._dispatch_block(self.rt.snapshot()))
  with self.assertRaises(ValueError):self.rt.accept_decision(decision)
  self.rt.close();r=self.rt.report();self.assertEqual(sum(x['counts_by_mode']['pending'] for x in r['model_language_lanes'].values()),0)
 def test_real_orchestrator_drains_checkpoint_and_completes_synthetic_subset(self):
  chosen=[self.spec(provider=p) for p in ('google','minimax','openrouter')];keep={s['id'] for s in chosen}|{s['id']+'-'+p for s in chosen for p in ('google','minimax')}
  # All other slots are already terminal only in this private scheduler fixture.
  with self.rt._transaction() as (_,st):
   for s in self.plan['slots']:
    if s['id'] not in keep:st['slots'][s['id']].update(state='accepted',level=4 if s['kind']=='judge' else None)
  calls=[];boundaries=[];pauses=[]
  def send(r):calls.append(r['id']);return self.cap(r)
  def boundary(*a,**kw):boundaries.append(True)
  def decide(rt,run,pause):
   pauses.append(pause);return {'owner_resume':True,'owner_evidence':'Synthetic fixture only','pause_sha256':digest(pause),'plan_sha256':digest(self.plan),'go_sha256':'a'*64,'message_at':time.time(),'action':'resume','claude_evidence':{'path':REVIEW,'sha256':REVIEW_SHA},'source_identity_accounting_ok':True,'verified_prompt_rubric_defect':False,'unresolved_flags':[]}
  with ThreadPoolExecutor(max_workers=3) as pool:r=launcher.execute(self.rt,self.run,pool,send=send,boundary=boundary,pause_waiter=decide)
  self.assertTrue(r['closed']);self.assertFalse(r['stop_reasons']);self.assertEqual(len(calls),9);self.assertEqual(len(set(calls)),9);self.assertEqual(len(pauses),1);self.assertEqual(pauses[0]['reason'],'three_unit_collection_validity_review_required');self.assertEqual(len(boundaries),1)
 def test_launcher_without_future_go_does_no_network_or_execution(self):
  with patch.object(preflight,'run_preflight') as network,self.assertRaises(ValueError):launcher.launch(self.path/'absent-go.json',root=self.path,directory=self.path)
  network.assert_not_called();self.assertFalse((self.path/'execution').exists())
if __name__=='__main__':unittest.main()
