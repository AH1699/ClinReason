"""Owner-required extension tests. Synthetic replies only; no network or saved regrade."""
import base64,hashlib
from concurrent.futures import ThreadPoolExecutor
from .test_runtime import Fixture
from .common import *
from . import rate_limits as rate,policy,launcher
ERROR={'error':{'code':503,'message':'Synthetic unavailable','status':'UNAVAILABLE'}}
RATE={'error':{'code':429,'message':'Synthetic rate limit'}}

class Unavailable(Fixture):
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
 def test_mixed_429_and_503_recovery_after_unit6(self):
  chosen=[self.spec('minimax'),self.spec('google')];keep={s['id'] for s in chosen}|{s['id']+'-'+p for s in chosen for p in ('google','minimax')} # Named Ling slots are final in this isolated two-main-recovery fixture
  ids={self.request(s)['id']:s['provider'] for s in chosen};calls=[];checks=[]
  def boundary(rt,path,**kw):
   ev={'plan_sha256':digest(self.plan),'fresh_prices':self.admission['fresh_prices'],'at':self.now,'recovery_phase_check':kw.get('recovery_phase_check',False),'ling_phase_check':kw.get('ling_phase_check',False)};save(path/'BOUNDARY.json',ev);rt.record_boundary(ev);checks.append(ev);return ev
  def send(req):
   calls.append((req['id'],req.get('recovery_of'),self.now,req['provider']))
   if req['id'] in ids:return self.cap(req,RATE if ids[req['id']]=='minimax' else [ERROR],429 if ids[req['id']]=='minimax' else 503)
   return self.cap(req)
  with self.rt.lease():
   self.trim(keep)
   with ThreadPoolExecutor(3) as pool:report=launcher.execute(self.rt,self.run,pool,send=send,boundary=boundary,sleep=lambda dt:setattr(self,'now',self.now+dt))
  self.assertTrue(report['closed']);self.assertFalse(report['stop_reasons']);self.assertEqual(sum(bool(c[1]) for c in calls),2)
  first=next(i for i,c in enumerate(calls) if c[1]);self.assertTrue(set(ids)<={c[0] for c in calls[:first]})
  self.assertEqual(sum(e['recovery_phase_check'] for e in checks),2)
  for old in ids:
   a=next(c for c in calls if c[0]==old);b=next(c for c in calls if c[1]==old);self.assertGreaterEqual(b[2]-a[2],900)
  self.assertEqual(len(calls),len({c[0] for c in calls}));self.assertTrue(self.rt.verify()['hold_conservation'])

if __name__=='__main__':
 import unittest;unittest.main()
