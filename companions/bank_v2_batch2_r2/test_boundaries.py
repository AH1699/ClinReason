"""No network: exercise real scheduler/transactions with synthetic free checks."""
import time,unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from copy import deepcopy
from . import test_native as fixture
from . import launcher,preflight
from .common import *

class BoundaryTests(unittest.TestCase):
 setUp=fixture.NativeTests.setUp
 spec=fixture.NativeTests.spec
 cap=fixture.NativeTests.cap
 finish=fixture.NativeTests.finish
 def unit2_only(self):
  chosen=next(s for s in self.plan['slots'] if s['unit']==2 and s['kind']=='candidate' and s['provider']=='minimax')
  keep={chosen['id'],chosen['id']+'-google',chosen['id']+'-minimax'}
  with self.rt._transaction() as (_,s):
   for spec in self.plan['slots']:
    if spec['id'] not in keep:s['slots'][spec['id']].update(state='accepted',level=4 if spec['kind']=='judge' else None)
   s['meta']['checkpoint_review']={'passed':True,'synthetic_fixture':True}
  return chosen
 def decision(self,pause,action='resume'):
  return {'owner_resume':True,'owner_evidence':'Synthetic explicit decision','pause_sha256':digest(pause),'plan_sha256':digest(self.plan),'go_sha256':'a'*64,'message_at':time.time(),'action':action}
 def checked(self,rt,path,**kw):
  fresh=deepcopy(rt.snapshot()['meta']['admission']['fresh_prices']);fresh.update(observed_at=time.time()-1,expires_at=time.time()+600)
  e={'plan_sha256':digest(self.plan),'fresh_prices':fresh,'at':time.time(),'resume_pause_sha256':kw.get('resume_pause_sha256')}
  save(path/'BOUNDARY.json',e);rt.record_boundary(e)
 def test_boundary_failure_pauses_no_claim_no_close(self):
  self.unit2_only()
  with ThreadPoolExecutor(3) as pool,patch.object(launcher,'native_send') as send:
   r=launcher.execute(self.rt,self.run,pool,send=send,boundary=lambda *a,**k:(_ for _ in ()).throw(ValueError('Synthetic public GET failure')),pause_waiter=lambda *a:None)
  send.assert_not_called();self.assertTrue(r['paused']);self.assertFalse(r['closed']);self.assertFalse(self.rt.snapshot()['attempts']);self.assertFalse(self.rt.snapshot()['meta']['stop_reasons']);self.assertFalse((self.run/'READOUT.json').exists())
  self.assertEqual(r['pause']['reason'],'free_check_failed:unit_boundary');self.assertEqual(len(list(self.run.rglob('CHECK_FAILED.json'))),1)
 def test_passing_resume_continues_same_book(self):
  self.unit2_only();checks=[];calls=[];decisions=[]
  def boundary(rt,path,**kw):
   checks.append(kw)
   if len(checks)==1:raise ValueError('Synthetic transient GET')
   self.checked(rt,path,**kw)
  def decide(rt,run,pause):
   self.assertFalse(rt.snapshot()['meta']['closed']);self.assertFalse(rt.snapshot()['attempts']);d=self.decision(pause);decisions.append(d);return d
  def send(r):calls.append(r['id']);return self.cap(r)
  with ThreadPoolExecutor(3) as pool:r=launcher.execute(self.rt,self.run,pool,send=send,boundary=boundary,pause_waiter=decide)
  self.assertTrue(r['closed']);self.assertFalse(r['stop_reasons']);self.assertEqual(len(calls),3);self.assertEqual(len(set(calls)),3);self.assertEqual(len(decisions),1)
  self.assertEqual(checks[1]['resume_pause_sha256'],decisions[0]['pause_sha256']);self.assertIsNone(self.rt.snapshot()['meta']['free_check_failure'])
 def test_failing_resume_repauses_with_new_evidence_and_watermarks(self):
  self.unit2_only();pauses=[];checks=[]
  def bad(rt,path,**kw):checks.append(True);raise ValueError('Synthetic actual price change')
  def decide(rt,run,pause):
   pauses.append(pause);return self.decision(pause) if len(pauses)==1 else None
  with ThreadPoolExecutor(3) as pool:r=launcher.execute(self.rt,self.run,pool,send=lambda r:self.fail('No send'),boundary=bad,pause_waiter=decide)
  state=self.rt.snapshot();self.assertTrue(r['paused']);self.assertFalse(state['meta']['closed']);self.assertFalse(state['attempts']);self.assertFalse(state['meta']['stop_reasons']);self.assertEqual(len(checks),2)
  self.assertNotEqual(digest(pauses[0]),digest(pauses[1]));self.assertEqual(pauses[1]['reason'],'free_check_failed:resume');self.assertEqual(len(state['meta']['decisions']),1);self.assertEqual(state['meta']['coverage_accepted'],{});self.assertEqual(state['meta']['judge_pause_acknowledged'],{});self.assertEqual(len(list(self.run.rglob('CHECK_FAILED.json'))),2)
 def test_owner_stop_after_price_change_needs_no_free_check(self):
  self.unit2_only();checks=[]
  def bad(*a,**kw):checks.append(True);raise ValueError('Synthetic route change')
  with ThreadPoolExecutor(3) as pool:r=launcher.execute(self.rt,self.run,pool,send=lambda r:self.fail('No send'),boundary=bad,pause_waiter=lambda rt,run,pause:self.decision(pause,'stop'))
  self.assertTrue(r['closed']);self.assertIn('owner_stopped_at_pause',r['stop_reasons']);self.assertEqual(len(checks),1);self.assertFalse(self.rt.snapshot()['attempts'])
 def test_claim_price_expiry_pauses_and_can_resume_identical_request(self):
  with self.rt._transaction() as (_,s):s['meta']['admission']['fresh_prices']['expires_at']=time.time()-1
  calls=[];decisions=[]
  def decide(rt,run,pause):
   self.assertEqual(pause['reason'],'free_check_failed:claim_price');self.assertFalse(rt.snapshot()['attempts']);decisions.append(pause);return self.decision(pause)
  def send(r):
   calls.append(r['id'])
   # A terminal synthetic unknown stops promptly, after proving the resume sends.
   return {'status':0,'complete':False,'raw_base64':''}
  with ThreadPoolExecutor(3) as pool:r=launcher.execute(self.rt,self.run,pool,send=send,boundary=self.checked,pause_waiter=decide)
  self.assertEqual(len(decisions),1);self.assertTrue(calls);self.assertEqual(len(set(calls)),len(calls));self.assertTrue(r['closed']);self.assertTrue(r['stop_reasons'])
 def test_expiry_inside_commit_rolls_back_then_pauses(self):
  s=self.spec();r=launcher.build_request(self.rt,s);expiry=self.rt.snapshot()['meta']['admission']['fresh_prices']['expires_at']
  from .journal import PriceCheckFailure
  with patch('companions.bank_v2_batch2_r2.journal.time.time',side_effect=[expiry-1,expiry+1]),self.assertRaises(PriceCheckFailure):self.rt.claim(s['id'],r)
  self.assertFalse(self.rt.snapshot()['attempts']);self.assertFalse(self.rt.snapshot()['meta']['closed'])
 def test_boundary_router_only_remaining_new_reserve(self):
  s=self.spec(provider='openrouter');self.finish(s)
  fresh=deepcopy(self.bindings['reference_prices']);fresh.update(observed_at=time.time()-1,expires_at=time.time()+600)
  remaining=MINIMA['openrouter']-s['quote_micro'];seen=[]
  def guard(prices,balance,required,now):seen.append(required);self.assertEqual(required,remaining)
  with patch.object(preflight,'verify_preparation',return_value=({},self.plan,self.bindings)),patch.object(preflight,'credit_guard',side_effect=guard):
   preflight.boundary(self.rt,self.run/'test-boundary',observe=lambda p:(fresh,self.bindings['profiles']),credit=lambda:{'remaining_micro':remaining})
  self.assertEqual(seen,[remaining]);self.assertLess(remaining,MINIMA['openrouter'])
if __name__=='__main__':unittest.main()
