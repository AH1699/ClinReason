"""Owner-required extension tests. Synthetic replies only; no network or saved regrade."""
import base64,hashlib
from concurrent.futures import ThreadPoolExecutor
from .test_runtime import Fixture
from .common import *
from . import rate_limits as rate,policy,launcher
ERROR={'error':{'code':503,'message':'Synthetic unavailable','status':'UNAVAILABLE'}}
RATE={'error':{'code':429,'message':'Synthetic rate limit'}}

class Unavailable(Fixture):
 def real_router_error(self):
  desc=self.plan['named_recoveries']['B2-B2V2-COMMUNICATION-2-06-m6-en']
  self.assertEqual(desc['attempt_id'],'cda84cdac1244db788760fa7ee2d19ad0b3af3b083c2abd4b89a3a40f7cc9b0e')
  self.assertEqual(file_hash(local(ROOT,desc['capture_path'])),desc['capture_sha256'])
  self.assertEqual(file_hash(local(ROOT,desc['request_path'])),desc['request_sha256'])
  cap=read(local(ROOT,desc['capture_path']));request=read(local(ROOT,desc['request_path']))
  raw=base64.b64decode(cap['raw_base64'],validate=True)
  self.assertEqual(hashlib.sha256(raw).hexdigest(),cap['raw_sha256'])
  self.assertEqual(cap['status'],429);self.assertIs(cap['complete'],True)
  return request,raw,cap['complete']
 def test_real_router_429_status_only_502_and_503_qualify(self):
  request,raw,complete=self.real_router_error()
  self.assertEqual(rate.evidence(request,429,raw,complete)['classification'],'rate_limited')
  for status in (502,503):
   with self.subTest(status=status):
    self.assertEqual(rate.evidence(request,status,raw,complete)['classification'],'provider_unavailable')
 def test_real_router_5xx_conflicting_top_level_model_rejected(self):
  request,raw,complete=self.real_router_error();body=rate.wire.strict_json(raw,rate.wire.LIMIT)
  body['model']='different-request-model'
  for status in (502,503):
   with self.subTest(status=status):self.assertIsNone(rate.evidence(request,status,canonical(body),complete))
 def test_real_router_5xx_nested_content_key_rejected(self):
  request,raw,complete=self.real_router_error();body=rate.wire.strict_json(raw,rate.wire.LIMIT)
  body['nested_fixture']={'details':[{'content':''}]}
  for status in (502,503):
   with self.subTest(status=status):self.assertIsNone(rate.evidence(request,status,canonical(body),complete))
 def test_array_503_qualifies_and_only_provider_cools(self):
  with self.rt.lease():
   s=self.spec('google');held=self.rt.snapshot()['meta']['held_micro'];_,out=self.finish(s,[ERROR],503)
   self.assertEqual(out,'provider_unavailable');st=self.rt.snapshot();self.assertEqual(st['meta']['held_micro'],held)
   self.assertFalse(st['meta']['stop_reasons']);self.assertEqual(st['meta']['provider_cooldown_until']['google'],self.now+300)
   self.assertEqual(st['slots'][s['id']]['state'],rate.WAITING)
   self.assertFalse(next(iter(st['attempts'].values()))['transport_error'])
   with self.assertRaises(ValueError):self.finish(self.spec('google',index=1))
   self.assertEqual(self.finish(self.spec('minimax'))[1],'accepted')
   self.assertTrue(self.rt.verify()['hold_conservation'])
 def reject(self,status,raw):
  with self.rt.lease():
   s=self.spec('google');r=self.request(s);self.rt.claim(s['id'],r)
   cap={'status':status,'complete':True,'raw_base64':base64.b64encode(raw).decode(),'raw_sha256':hashlib.sha256(raw).hexdigest(),'request_id':r['id'],'payload_sha256':r['payload_sha256']}
   self.assertEqual(self.rt.settle_http(r['id'],cap),'unknown')
   self.assertIn('UNKNOWN_delivery_or_accounting',self.rt.snapshot()['meta']['stop_reasons'])
   self.assertNotIn(s['id'],self.rt.snapshot()['meta']['recovery_queue'])
   with self.assertRaises(ValueError):self.rt.claim(s['id'],r)
 def test_503_with_usage_stops(self):self.reject(503,canonical([{**ERROR,'usage':None}]))
 def test_non_json_503_stops(self):self.reject(503,b'<html>Service unavailable</html>')
 def test_error_inside_200_stops(self):self.reject(200,canonical(ERROR))
 def test_shape_content_model_and_token_negatives(self):
  r=self.request(self.spec('google'))
  for body in ([ERROR,ERROR],[],{'error':{}},{**ERROR,'model':'different'},{'error':{'message':'bad','details':{'output_tokens':0}}},{'error':{'message':'bad','content':'candidate answer'}},{**ERROR,'choices':[]}):
   with self.subTest(body=body):self.assertIsNone(rate.evidence(r,503,canonical(body),True))
  for status in (500,502,503,504):
   for body in (ERROR,[ERROR]):self.assertEqual(rate.evidence(r,status,canonical(body),True)['classification'],'provider_unavailable')
  self.assertIsNone(rate.evidence(r,503,b'{"error":"a","error":"b"}',True))
  self.assertIsNone(rate.evidence(r,503,canonical(ERROR),False))
  self.assertIsNone(rate.evidence(r,503,canonical({'error':{'code':'content_blocked'}}),True))
 def test_named_503_judge_recovery_once_identical(self):
  with self.rt.lease():
   s=self.specs[NAMED_JUDGE_SLOT];r=self.request(s);old=read(local(ROOT,self.plan['named_recoveries'][s['id']]['request_path']))
   self.assertEqual(r['recovery_of'],NAMED_EXCEPTIONS[s['id']]);self.assertEqual(rate.original_request_view(r),old)
   self.assertEqual(r['wire_base64'],old['wire_base64'])
   with self.assertRaises(ValueError):self.rt.claim(s['id'],r)
   self.trim({s['id']});self.recovery_boundary();rr,out=self.finish(s)
   self.assertEqual(out,'accepted');self.assertEqual(rr['id'],r['id'])
   with self.assertRaises(ValueError):self.rt.claim(s['id'],r)
   history=next(a for a in self.rt.snapshot()['meta']['history'] if a['id']==r['recovery_of']);self.assertEqual(history['outcome'],'unknown');self.assertEqual(history['collection_part'],5)
   self.assertTrue(self.rt.verify()['hold_conservation'])
 def test_named_judge_failed_recovery_no_E8(self):
  with self.rt.lease():
   s=self.specs[NAMED_JUDGE_SLOT];self.trim({s['id']});self.recovery_boundary();r,out=self.finish(s,edit=self.bad_review('google'))
   self.assertEqual(out,'format_reject');self.assertEqual(self.rt.snapshot()['slots'][s['id']]['state'],'lost')
   with self.assertRaises(ValueError):self.rt.claim(s['id'],self.request(s))
 def test_counter_seed_and_tenth_mixed_stop(self):
  rows=self.seed['history'];initial=policy.counters(rows)
  self.assertEqual({p:r['transient_replies'] for p,r in initial.items()},{'google':1,'minimax':0,'openrouter':3})
  for p in PROVIDERS:
   count=9-initial[p]['transient_replies']
   additions=[{'id':f'synthetic-{p}-{i}','slot_id':f'synthetic-{i}','kind':'candidate','provider':p,'outcome':'provider_unavailable' if i%2 else 'rate_limited','cost_micro':None,'transport_error':False,'completed_order':1327+i,'collection_part':6} for i in range(count+1)]
   self.assertNotIn('ten_transient_replies:'+p,policy.stop_reasons(rows+additions[:-1],self.plan['forecast_micro']))
   self.assertIn('ten_transient_replies:'+p,policy.stop_reasons(rows+additions,self.plan['forecast_micro']))
 def test_mixed_429_and_503_recovery_after_unit6(self):
  chosen=[self.spec('minimax'),self.spec('google')];keep={s['id'] for s in chosen}|{s['id']+'-'+p for s in chosen for p in ('google','minimax')}|set(NAMED_EXCEPTIONS)|NAMED_CHILDREN
  ids={self.request(s)['id']:s['provider'] for s in chosen};calls=[];checks=[]
  def boundary(rt,path,**kw):
   ev={'plan_sha256':digest(self.plan),'fresh_prices':self.admission['fresh_prices'],'at':self.now,'recovery_phase_check':kw.get('recovery_phase_check',False)};save(path/'BOUNDARY.json',ev);rt.record_boundary(ev);checks.append(ev);return ev
  def send(req):
   calls.append((req['id'],req.get('recovery_of'),self.now,req['provider']))
   if req['id'] in ids:return self.cap(req,RATE if ids[req['id']]=='minimax' else [ERROR],429 if ids[req['id']]=='minimax' else 503)
   return self.cap(req)
  with self.rt.lease():
   self.trim(keep)
   with ThreadPoolExecutor(3) as pool:report=launcher.execute(self.rt,self.run,pool,send=send,boundary=boundary,sleep=lambda dt:setattr(self,'now',self.now+dt))
  self.assertTrue(report['closed']);self.assertFalse(report['stop_reasons']);self.assertEqual(sum(bool(c[1]) for c in calls),6)
  first=next(i for i,c in enumerate(calls) if c[1]);self.assertTrue(set(ids)<={c[0] for c in calls[:first]})
  self.assertEqual(sum(e['recovery_phase_check'] for e in checks),1)
  for old in ids:
   a=next(c for c in calls if c[0]==old);b=next(c for c in calls if c[1]==old);self.assertGreaterEqual(b[2]-a[2],900)
  self.assertEqual(len(calls),len({c[0] for c in calls}));self.assertTrue(self.rt.verify()['hold_conservation'])

if __name__=='__main__':
 import unittest;unittest.main()
