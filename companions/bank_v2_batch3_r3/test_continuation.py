"""Disposable synthetic journals only. Entire module blocks network sockets."""
import base64,hashlib,tempfile,time,unittest,socket
from pathlib import Path
from copy import deepcopy
from unittest.mock import patch
from .common import *
from .native import NativeRuntime,validate_plan
from . import policy,rate_limits as rate,launcher,releases
from companions.bank_v2_pilot_c2.fixtures import envelope

class Continuation(unittest.TestCase):
 def setUp(self):
  self.net=patch('socket.socket',side_effect=AssertionError('Sockets blocked'));self.net.start();self.addCleanup(self.net.stop)
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.run=Path(self.tmp.name)
  self.now=time.time();clock=patch('time.time',side_effect=lambda:self.now);clock.start();self.addCleanup(clock.stop)
  self.plan=read(WORK/'PLAN.json');self.b=read(WORK/'EXECUTION_BINDINGS.json');self.seed=read(WORK/'SEED_STATE.json');self.specs={s['id']:s for s in self.plan['slots']}
  self.admission={'native_admitted':True,'cap_micro':CAP,'historical_aggregate_micro':RETAINED,'maximum_new_hold_micro':self.plan['maximum_hold_micro'],'plan_sha256':digest(self.plan),'bindings_sha256':digest(self.b),'go_sha256':'a'*64,'fresh_prices':{**self.b['reference_prices'],'observed_at':self.now-5,'expires_at':self.now+100000},'owner_observations':{p:{'remaining_micro':n} for p,n in package_minima().items()}}
  self.rt=NativeRuntime.create_native(self.run/'book.sqlite',self.plan,self.admission,self.b,self.seed)
 def request(self,s):return self.rt.expected_request(self.rt.snapshot(),s)
 def complete(self,s,status=200,data=None):
  r=self.request(s);self.rt.store.publish(self.run/'attempts'/r['id']/'REQUEST.json',r);self.rt.claim(s['id'],r)
  raw=canonical(envelope(r) if data is None else data);cap={'status':status,'complete':True,'raw_base64':base64.b64encode(raw).decode(),'raw_sha256':hashlib.sha256(raw).hexdigest(),'request_id':r['id'],'payload_sha256':r['payload_sha256'],'finished_at':self.now}
  return r,self.rt.settle_http(r['id'],cap)
 def fixture_final(self,keep=(),phase='main'):
  # Synthetic scheduler fixture, never modifies historical source results.
  with self.rt._transaction() as (_,s):
   s['meta']['checkpoint_review']={'passed':True,'synthetic':True};s['meta']['collection_phase']=phase
   for spec in self.plan['slots']:
    if spec['id'] not in keep and s['slots'][spec['id']]['state'] not in policy.FINAL:
     s['slots'][spec['id']].update(state='accepted',level=4 if spec['kind']=='judge' else None)
 def boundary(self,**flags):
  e={'plan_sha256':digest(self.plan),'fresh_prices':self.admission['fresh_prices'],'at':self.now,**flags};self.rt.record_boundary(e);return e
 def candidate(self,model,unit=2):return next(s for s in self.plan['slots'] if s['model']==model and s['unit']==unit and s['kind']=='candidate' and s['id'] in self.plan['ordinary_sendable_slot_ids'])
 def test_exact_scope_budget_and_history(self):
  self.assertEqual(validate_plan(self.plan),{'google':479778080,'minimax':78096878,'openrouter':43403426})
  self.assertEqual(len(self.seed['history']),301);self.assertIsNone(self.rt._dispatch_block(self.rt.snapshot()))
  self.assertEqual(policy.route_counters(self.seed['history'])[LING]['transient_replies'],0)
  self.assertEqual(policy.route_counters(self.seed['history'])[LING]['audit_transient_replies'],10)
  self.assertEqual(releases.proof()['amount_micro'],616933088)
  self.assertEqual(len(read(WORK/'PERMANENT_MISSING.json')['candidates']),3)
 def test_saved_reviews_exact_and_unit_barrier(self):
  extra=read(WORK/'SCOPE.json')['saved_answer_reviews'];self.assertEqual(len(extra),37)
  with self.rt.lease():
   later=self.candidate('MiniMax-M3',unit=3)
   with self.assertRaises(ValueError):self.rt.claim(later['id'],self.request(later))
   for sid in extra:
    s=self.specs[sid];self.assertEqual(self.request(s),read(WORK/'prepared-saved-answer-reviews'/(sid+'.json')))
    self.assertEqual(self.complete(s)[1],'accepted')
   self.assertFalse(self.rt.eligible(self.rt.snapshot(),later,self.now));self.assertTrue(self.rt.eligible(self.rt.snapshot(),self.candidate('MiniMax-M3'),self.now))
   self.assertEqual(self.rt._records(self.rt.snapshot())[-1]['completed_order'],338)
   self.assertTrue(self.rt.verify()['hold_conservation'])
 def test_per_route_cooldown_does_not_block_other_models(self):
  a=self.candidate('anthropic/claude-opus-5.5');b=self.candidate('z-ai/glm-5.3-flash')
  with self.rt.lease():
   self.fixture_final([a['id'],b['id'],a['id']+'-google',a['id']+'-minimax'])
   self.complete(a,429,{'error':{'message':'synthetic'}})
   s=self.rt.snapshot();self.assertEqual(s['meta']['provider_cooldown_until'][a['model']],self.now+300)
   self.assertEqual(s['meta']['provider_cooldown_until'][b['model']],0)
   self.assertTrue(self.rt.eligible(s,b,self.now));self.assertFalse(self.rt.eligible(s,self.candidate(LING),self.now))
   self.assertEqual(policy.route_counters(self.rt._records(s))[a['model']]['transient_replies'],1)
 def test_main_recovery_must_finish_before_ling(self):
  a=self.candidate('anthropic/claude-opus-5.5')
  with self.rt.lease():
   self.fixture_final([a['id'],a['id']+'-google',a['id']+'-minimax'])
   self.complete(a,503,{'error':{'message':'synthetic'}})
   e=self.boundary(ling_phase_check=True)
   with self.assertRaises(ValueError):self.rt.begin_ling(e)
   self.rt.begin_recovery(self.boundary(recovery_phase_check=True))
   with self.assertRaises(ValueError):self.rt.begin_ling(self.boundary(ling_phase_check=True))
   self.now+=901;original=self.request(a);rr,out=self.complete(a);self.assertEqual(out,'accepted')
   self.assertEqual(rr['wire_base64'],original['wire_base64'])
   for j in ('google','minimax'):self.complete(self.specs[a['id']+'-'+j])
   self.rt.begin_ling(self.boundary(ling_phase_check=True))
   self.assertEqual(self.rt.snapshot()['meta']['collection_phase'],'ling');self.assertFalse(self.rt.snapshot()['meta']['recovery_phase'])
   self.assertTrue(self.rt.verify()['hold_conservation'])
 def test_named_recovery_exact_once_and_final_missing_permanent(self):
  sid=next(iter(NAMED_EXCEPTIONS));s=self.specs[sid]
  with self.rt.lease():
   self.fixture_final([sid,sid+'-google',sid+'-minimax'],phase='ling')
   with self.assertRaises(ValueError):self.rt.claim(sid,self.request(s))
   self.rt.begin_recovery(self.boundary(recovery_phase_check=True));r,out=self.complete(s)
   original=read(local(ROOT,self.plan['named_recoveries'][sid]['request_path']))
   self.assertEqual(r,rate.recovery_request(original));self.assertEqual(out,'accepted')
   with self.assertRaises(ValueError):self.rt.claim(sid,r)
   permanent=read(WORK/'PERMANENT_MISSING.json')['candidates'][0]['slot_id']
   with self.assertRaises(ValueError):self.rt.claim(permanent,self.request(self.specs[permanent]))
   self.assertTrue(self.rt.verify()['hold_conservation'])
 def test_ling_tenth_stops_answers_but_drains_reviews(self):
  candidate=self.candidate(LING);saved=next(x for x in self.plan['slots'] if x['model']==LING and x['unit']==2 and x['kind']=='candidate' and x['id']!=candidate['id'])
  with self.rt.lease():
   keep=[x+'-'+j for x in (candidate['id'],saved['id']) for j in ('google','minimax')]+[candidate['id'],saved['id']]
   self.fixture_final(keep,phase='ling');self.complete(saved)
   with self.rt._transaction() as (_,s):
    s['meta']['history'] += [{'id':'synthetic-'+str(i),'slot_id':candidate['id'],'model':LING,'route':LING,'provider':'openrouter','kind':'candidate','outcome':'rate_limited','cost_micro':None,'transport_error':False,'replacement':False,'completed_order':303+i,'collection_part':CURRENT_PART,'request_identity':{k:digest({'synthetic':i,'key':k}) for k in ('id','logical','semantic','payload_sha256')}} for i in range(9)]
   self.complete(candidate,502,{'error':'synthetic'})
   st=self.rt.snapshot();self.assertTrue(st['meta']['ling_answer_stop']);self.assertFalse(st['meta']['stop_reasons'])
   self.assertIsNone(self.rt._dispatch_block(st));self.assertFalse(self.rt.eligible(st,candidate,self.now))
   for j in ('google','minimax'):
    review=self.specs[saved['id']+'-'+j];self.assertTrue(self.rt.eligible(self.rt.snapshot(),review,self.now));self.assertEqual(self.complete(review)[1],'accepted')
   self.rt.begin_recovery(self.boundary(recovery_phase_check=True));self.rt.close();self.assertTrue(self.rt.snapshot()['meta']['closed'])
 def test_route_tenth_hard_stop_other_providers_and_classification(self):
  for key in ('anthropic/claude-opus-5.5','z-ai/glm-5.3-flash','deepseek/deepseek-v4-pro-0813','google','minimax'):
   provider=key if key in PROVIDERS else 'openrouter'
   rs=[{'id':str(i),'slot_id':str(i),'route':key,'model':key,'provider':provider,'kind':'candidate','outcome':'rate_limited' if i%2 else 'provider_unavailable','cost_micro':None,'transport_error':False,'completed_order':i+226,'collection_part':CURRENT_PART} for i in range(10)]
   self.assertNotIn('ten_transient_replies:'+key,policy.stop_reasons(rs[:9],106745984));self.assertIn('ten_transient_replies:'+key,policy.stop_reasons(rs,106745984))
  req=self.request(self.candidate('anthropic/claude-opus-5.5'))
  for status,body in ((200,{'error':'bad'}),(503,{'error':'bad','usage':{}}),(502,{'error':{'content':'x'}})):
   self.assertIsNone(rate.evidence(req,status,canonical(body),True))
  self.assertIsNone(rate.evidence(req,503,b'bad',True));self.assertIsNone(rate.evidence(req,503,canonical({'error':'bad'}),False))
 def test_pool_limits_separate_named_and_no_settled_resend(self):
  b=self.plan['recovery_budget'];self.assertEqual(b['named_candidate_recovery_count'],10);self.assertEqual(set(b['new_slot_recovery_maximum_counts'].values()),{9})
  self.assertEqual(len(b['new_slot_recovery_maximum_counts']),6)
  historical=next(x for x in self.seed['history'] if x['kind']=='candidate' and x['outcome']=='accepted')
  with self.rt.lease(),self.assertRaises(ValueError):self.rt.claim(historical['slot_id'],self.request(self.specs[historical['slot_id']]))
  self.assertFalse(self.rt.snapshot()['attempts'])
 def test_unit3_checkpoint_still_required_and_admission_disabled(self):
  with self.rt.lease():
   with self.rt._transaction() as (_,s):
    for spec in self.plan['slots']:
     if spec['model']!=LING and spec['unit']<=3:s['slots'][spec['id']].update(state='accepted',level=4 if spec['kind']=='judge' else None)
   self.assertEqual(self.rt._dispatch_block(self.rt.snapshot()),'three_unit_collection_validity_review_required')
  with self.assertRaises(ValueError):launcher.launch(None)

if __name__=='__main__':unittest.main()
