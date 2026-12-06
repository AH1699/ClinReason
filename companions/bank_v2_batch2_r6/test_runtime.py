"""Disposable native fixtures only; no model requests or saved-result decoding."""
import base64,hashlib,tempfile,time,unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
from .common import *
from .native import NativeRuntime
from . import launcher,rate_limits as rate,policy
from companions.bank_v2_pilot_c2.fixtures import envelope

class Fixture(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
  self.root=Path(self.tmp.name);self.run=self.root/'run';self.run.mkdir()
  self.plan=read(WORK/'PLAN.json');self.bindings=read(WORK/'EXECUTION_BINDINGS.json');self.seed=read(WORK/'SEED_STATE.json')
  self.now=time.time();self.clock=patch('time.time',side_effect=lambda:self.now);self.clock.start();self.addCleanup(self.clock.stop)
  fresh=deepcopy(self.bindings['reference_prices']);fresh.update(observed_at=self.now-5,expires_at=self.now+100000)
  self.admission={'native_admitted':True,'cap_micro':CAP,'historical_aggregate_micro':RETAINED,'maximum_new_hold_micro':self.plan['maximum_hold_micro'],'bindings_sha256':digest(self.bindings),'plan_sha256':digest(self.plan),'go_sha256':'a'*64,'fresh_prices':fresh,'owner_observations':{p:{'remaining_micro':n} for p,n in package_minima().items()}}
  self.rt=NativeRuntime.create_native(self.run/'book.sqlite',self.plan,self.admission,self.bindings,self.seed)
  self.specs={s['id']:s for s in self.plan['slots']}
 def spec(self,provider='minimax',unit=6,kind='candidate',index=0):
  return [s for s in self.plan['slots'] if s['id'] in self.plan['ordinary_sendable_slot_ids'] and s['kind']==kind and s['unit']==unit and s['provider']==provider and (kind!='judge' or self.seed['slots'][s['parent_slot']]['state']=='accepted')][index]
 def cap(self,r,data=None,status=200,complete=True):
  raw=canonical(envelope(r) if data is None else data)
  return {'status':status,'complete':complete,'raw_base64':base64.b64encode(raw).decode(),'raw_sha256':hashlib.sha256(raw).hexdigest(),'request_id':r['id'],'payload_sha256':r['payload_sha256'],'finished_at':self.now}
 def request(self,s):return launcher.build_request(self.rt,s)
 def finish(self,s,data=None,status=200,edit=None,complete=True):
  r=self.request(s);self.rt.store.publish(self.run/'attempts'/r['id']/'REQUEST.json',r);self.rt.claim(s['id'],r)
  d=envelope(r) if data is None else data
  if edit:edit(d)
  out=self.rt.settle_http(r['id'],self.cap(r,d,status,complete));return r,out
 def trim(self,keep):
  # Private scheduling fixture; does not modify any saved/pinned result.
  with self.rt._transaction() as (_,st):
   for s in self.plan['slots']:
    if s['id'] not in keep and st['slots'][s['id']]['state'] not in policy.FINAL:
     st['slots'][s['id']].update(state='accepted',reason=None,level=4 if s['kind']=='judge' else None)
 def recovery_boundary(self):
  e={'plan_sha256':digest(self.plan),'fresh_prices':self.admission['fresh_prices'],'at':self.now,'recovery_phase_check':True}
  self.rt.record_boundary(e);self.rt.begin_recovery(e)
 def bad_review(self,provider):
  def edit(d):
   if provider=='google':d['steps'][0]['content'][0]['text']='{}'
   else:d['choices'][0]['message']['content']='{}'
  return edit

class RuntimeTests(Fixture):
 def test_candidate_file_drift_refused_before_intent(self):
  from companions.openrouter_candidate_v2 import bridge as router
  from . import native
  s=next(s for s in self.plan['slots'] if s['id'] in self.plan['ordinary_sendable_slot_ids'] and s['kind']=='candidate' and s['model']=='anthropic/claude-opus-5.5');original=self.request(s)
  pinned_path=self.bindings['candidate_request_paths'][s['id']]
  copy=self.root/'candidate.json';copy.write_bytes(canonical(original))
  resolve=native.local
  def fixture_path(root,path):return copy if path==pinned_path else resolve(root,path)
  with self.rt.lease(),patch.object(native,'local',side_effect=fixture_path):
   self.assertEqual(self.request(s),original)
   messages=original['body']['messages']
   changed=router.compile_request(original['profile'],original['slot'],messages[0]['content'],messages[1]['content']+'\nSynthetic altered request.',original['profile']['observed_at'])
   changed['wire_base64']=changed['request_bytes_base64'];copy.write_bytes(canonical(changed))
   self.assertEqual(self.request(s),changed)
   before=file_hash(self.run/'book.sqlite')
   with self.assertRaisesRegex(ValueError,'Candidate pinned digest changed'):self.rt.claim(s['id'],changed)
   self.assertFalse(self.rt.snapshot()['attempts'])
   self.assertEqual(self.rt.snapshot()['slots'][s['id']]['state'],'pending')
   self.assertEqual(file_hash(self.run/'book.sqlite'),before)
 def test_carry_scope_orders_and_permanent_no_resend(self):
  s=self.rt.snapshot();self.assertIsNone(self.rt._dispatch_block(s));self.assertEqual(len(self.rt._records(s)),1326)
  r=self.rt.report();self.assertEqual(r['counters']['openrouter']['rate_limited_replies'],3);self.assertEqual(r['counters']['minimax']['batch_transport_unknowns'],1)
  self.assertEqual(sum(v['lost'] for v in r['coverage'].values()),4)
  with self.rt.lease():
   for ident in [a['slot_id'] for a in self.seed['history'] if a['outcome'] in ('unknown','transport_unknown','provider_content_block','final_missing') and a['id'] not in NAMED_EXCEPTIONS.values()]:
    with self.assertRaises(ValueError):self.rt.claim(ident,{})
   _,out=self.finish(self.spec());self.assertEqual(out,'accepted')
  self.assertEqual(next(iter(self.rt.snapshot()['attempts'].values()))['completed_order'],1327)
 def test_saved_reviews_exact_unchanged_compiler(self):
  rows=[r for r in read(WORK/'SCOPE.json')['slots'] if 'prepared_review_path' in r];self.assertEqual(len(rows),24)
  for row in rows:self.assertEqual(rate.original_request_view(self.request(self.specs[row['slot_id']])),read(local(ROOT,row['prepared_review_path'])))
 def test_original_flat_E8_and_capture_atomicity(self):
  with self.rt.lease():
   parent=self.spec();self.finish(parent)
   for provider in ('google','minimax'):
    j=self.specs[parent['id']+'-'+provider];first,out=self.finish(j,edit=self.bad_review(provider));self.assertEqual(out,'format_reject')
    second,out=self.finish(j);self.assertEqual(out,'accepted');self.assertEqual(first['wire_base64'],second['wire_base64'])
    with self.assertRaises(ValueError):self.rt.claim(j['id'],second)
   self.assertTrue(launcher.verify_saved(self.rt,self.run)['hold_conservation'])
 def test_rollback_uncertain_commit_and_CAS_tamper(self):
  with self.rt.lease():
   s=self.spec();r=self.request(s);self.rt.claim(s['id'],r);cap=self.cap(r)
   def crash():raise OSError('synthetic')
   with self.assertRaises(OSError):self.rt.settle_http(r['id'],cap,before_commit=crash)
   self.assertIsNone(self.rt.snapshot()['attempts'][r['id']]['outcome'])
   with self.assertRaises(OSError):self.rt.settle_http(r['id'],cap,after_commit=crash)
   a=self.rt.snapshot()['attempts'][r['id']];self.assertEqual(a['outcome'],'accepted');self.assertEqual(digest(a['http_capture_blob']),digest(cap))
   self.assertTrue(self.rt.verify()['hold_conservation'])
   ref=dict.__getitem__(a,'request');self.rt.store.path(ref['$cas_v1']).write_bytes(b'tampered')
   with self.assertRaises(ValueError):self.rt.verify()
 def test_closeout_no_recovery_of_unresolved_intents(self):
  from .closeout import closeout
  with self.rt.lease():
   s=self.spec();r=self.request(s);self.rt.claim(s['id'],r);self.rt.capture(r['id'],self.cap(r));held=self.rt.snapshot()['meta']['held_micro']
  instruction={'owner_closeout':True,'action':'closeout_only','owner_evidence':'Synthetic fixture only','message_at':self.now,'run_path':'run','book_sha256':file_hash(self.run/'book.sqlite'),'plan_sha256':digest(self.plan),'go_sha256':'a'*64};path=self.root/'instruction.json';save(path,instruction)
  with self.rt.lease(),self.assertRaises(BlockingIOError):closeout(self.run,path,root=self.root,package=WORK)
  result=closeout(self.run,path,root=self.root,package=WORK)
  self.assertTrue(result['closed']);self.assertEqual(result['held_micro'],held)
  self.assertEqual(self.rt.snapshot()['attempts'][r['id']]['outcome'],'unknown')
  self.assertNotIn(s['id'],self.rt.snapshot()['meta']['recovery_queue'])
  self.assertEqual(read(self.run/'VERIFICATION.json')['claims'],0)
  self.assertEqual(result,closeout(self.run,path,root=self.root,package=WORK))
 def test_missing_go_refuses_before_network(self):
  with patch.object(launcher.preflight,'run_preflight') as check,self.assertRaises(ValueError):launcher.launch(None)
  check.assert_not_called()

if __name__=='__main__':unittest.main()
