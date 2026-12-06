"""Required prospective 429/recovery tests: all transports are synthetic."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from .test_runtime import Fixture
from .common import *
from . import policy,launcher,rate_limits as rate

ERROR={'error':{'message':'synthetic rate limit','code':429}}

class RateLimits(Fixture):
 def test_429_only_cools_its_provider_and_keeps_full_reserve(self):
  with self.rt.lease():
   s=self.spec('openrouter');held=self.rt.snapshot()['meta']['held_micro'];r,out=self.finish(s,ERROR,429)
   self.assertEqual(out,'rate_limited');st=self.rt.snapshot();self.assertEqual(st['meta']['held_micro'],held)
   self.assertIsNone(self.rt._dispatch_block(st));self.assertEqual(st['slots'][s['id']]['state'],rate.WAITING)
   self.assertEqual(st['meta']['provider_cooldown_until'][s['model']],self.now+300)
   other=self.spec('openrouter',index=1)
   with self.assertRaises(ValueError):self.rt.claim(other['id'],self.request(other))
   self.assertEqual(self.finish(self.spec('minimax'))[1],'accepted')
   self.now+=299
   with self.assertRaises(ValueError):self.rt.claim(other['id'],self.request(other))
   self.now+=1;self.assertEqual(self.finish(other)[1],'accepted')
   self.assertEqual(sum(v['lost'] for v in self.rt.report()['coverage'].values()),3) # two old final_missing losses plus the r2 safety UNKNOWN
 def test_one_recovery_after_unit6_delay_and_identical_bytes_unlocks_reviews(self):
  with self.rt.lease():
   s=self.spec();first,_=self.finish(s,ERROR,429);keep={s['id'],s['id']+'-google',s['id']+'-minimax'}
   with self.assertRaises(ValueError):self.rt.claim(s['id'],self.request(s))
   self.trim(keep);self.recovery_boundary();self.now+=899
   with self.assertRaises(ValueError):self.rt.claim(s['id'],self.request(s))
   self.now+=1;second,out=self.finish(s);self.assertEqual(out,'accepted')
   self.assertNotEqual(second['id'],first['id'])
   for k in ('wire_base64','body','logical','semantic','payload_sha256'):self.assertEqual(second[k],first[k])
   for p in ('google','minimax'):
    j=self.specs[s['id']+'-'+p];bad,res=self.finish(j,edit=self.bad_review(p));self.assertEqual(res,'format_reject')
    self.assertEqual(self.finish(j)[1],'accepted')
   with self.assertRaises(ValueError):self.rt.claim(s['id'],second)
   self.finish_empty_ling_phase();self.rt.close();self.assertTrue(launcher.verify_saved(self.rt,self.run)['hold_conservation'])
 def test_failed_recovery_and_second_429_are_permanent(self):
  with self.rt.lease():
   s=self.spec();self.finish(s,ERROR,429);self.trim({s['id'],s['id']+'-google',s['id']+'-minimax'});self.recovery_boundary();self.now+=900
   recovered,out=self.finish(s,ERROR,429);self.assertEqual(out,'rate_limited')
   st=self.rt.snapshot();self.assertEqual(st['slots'][s['id']]['state'],'lost')
   self.assertEqual(policy.counters(self.rt._records(st))['minimax']['rate_limited_replies'],2)
   self.assertEqual(st['slots'][s['id']+'-google']['state'],'lost')
   self.now+=1800
   with self.assertRaises(ValueError):self.rt.claim(s['id'],recovered)
 def test_judge_recovery_reject_no_E8_and_window_completion_once(self):
  with self.rt.lease():
   j=self.spec('minimax',kind='judge');before=policy.judge_pauses(self.rt._records(self.rt.snapshot()))['minimax']['completed_slots']
   self.finish(j,ERROR,429)
   self.assertEqual(policy.judge_pauses(self.rt._records(self.rt.snapshot()))['minimax']['completed_slots'],before)
   self.trim({j['id']});self.recovery_boundary();self.now+=900
   rr,out=self.finish(j,edit=self.bad_review('minimax'));self.assertEqual(out,'format_reject')
   self.assertEqual(self.rt.snapshot()['slots'][j['id']]['state'],'lost')
   window=policy.judge_pauses(self.rt._records(self.rt.snapshot()))['minimax'];self.assertEqual(window['completed_slots'],before+1);self.assertEqual(window['residual_failures'],1)
   with self.assertRaises(ValueError):self.rt.claim(j['id'],rr)
 def test_E8_rate_limit_can_recover_once_without_extra_E8(self):
  with self.rt.lease():
   j=self.spec('minimax',kind='judge');self.finish(j,edit=self.bad_review('minimax'));e8,out=self.finish(j,ERROR,429)
   self.trim({j['id']});self.recovery_boundary();self.now+=900
   rr,out=self.finish(j);self.assertEqual(out,'accepted');self.assertEqual(rr['wire_base64'],e8['wire_base64']);self.assertEqual(rr['recovery_of'],e8['id'])
   self.assertTrue(self.rt.verify()['hold_conservation'])
 def test_nonqualifying_envelopes_unchanged(self):
  # Each failure needs its own disposable run because UNKNOWN is a hard stop.
  cases=[(429,{'error':'rate','usage':{}},True),(429,{'error':'rate','usage':None},True),(429,{'message':'rate'},True),(501,ERROR,True),(429,ERROR,False)]
  for status,body,complete in cases:
   with self.subTest(status=status,body=body,complete=complete):
    r=self.request(self.spec());self.assertIsNone(rate.evidence(r,status,canonical(body),complete))
  with self.rt.lease():
   r,out=self.finish(self.spec(),{'error':'rate','usage':{}},429);self.assertEqual(out,'unknown')
   self.assertIn('UNKNOWN_delivery_or_accounting',self.rt.snapshot()['meta']['stop_reasons'])
   self.assertNotIn(self.spec()['id'],self.rt.snapshot()['meta']['recovery_queue'])
 def test_witnessed_incomplete_transport_is_never_recovered(self):
  with self.rt.lease():
   s=self.spec();r=self.request(s);self.rt.claim(s['id'],r);c=self.cap(r,ERROR,429,False)
   c['transport_evidence']={'version':'sent-http-witness-v1','request_send_completed':True,'complete_http_response_seen':False,'reason':'transport_exception','error_class':'TimeoutError',**{k:r[k] for k in ('id','logical','semantic','payload_sha256')}}
   self.assertEqual(self.rt.settle_http(r['id'],c),'transport_unknown');self.assertNotIn(s['id'],self.rt.snapshot()['meta']['recovery_queue'])
   self.assertEqual(policy.counters(self.rt._records(self.rt.snapshot()))['minimax']['batch_transport_unknowns'],1)
   with self.assertRaises(ValueError):self.rt.claim(s['id'],r)

 def test_rate_limit_atomic_rollback_and_uncertain_commit_no_second_claim(self):
  with self.rt.lease():
   s=self.spec();r=self.request(s);self.rt.claim(s['id'],r);cap=self.cap(r,ERROR,429);held=self.rt.snapshot()['meta']['held_micro']
   def fault():raise OSError('Synthetic interrupted settlement')
   with self.assertRaises(OSError):self.rt.settle_http(r['id'],cap,before_commit=fault)
   st=self.rt.snapshot();self.assertIsNone(st['attempts'][r['id']]['outcome']);self.assertNotIn(s['id'],st['meta']['recovery_queue']);self.assertEqual(st['meta']['provider_cooldown_until']['minimax'],0)
   with self.assertRaises(OSError):self.rt.settle_http(r['id'],cap,after_commit=fault)
   st=self.rt.snapshot();a=st['attempts'][r['id']];self.assertEqual(a['outcome'],'rate_limited');self.assertEqual(digest(a['http_capture_blob']),digest(cap));self.assertIn(s['id'],st['meta']['recovery_queue']);self.assertEqual(st['meta']['held_micro'],held)
   with self.assertRaises(ValueError):self.rt.claim(s['id'],r)
   self.assertTrue(self.rt.verify()['hold_conservation'])
 def test_final_missing_recovery_permanent(self):
  with self.rt.lease():
   s=self.spec();self.finish(s,ERROR,429);self.trim({s['id'],s['id']+'-google',s['id']+'-minimax'});self.recovery_boundary();self.now+=900
   def missing(d):d['choices'][0]['message']['content']=''
   rr,out=self.finish(s,edit=missing);self.assertEqual(out,'final_missing');self.assertEqual(self.rt.snapshot()['slots'][s['id']]['state'],'lost')
   with self.assertRaises(ValueError):self.rt.claim(s['id'],rr)

if __name__=='__main__':
 import unittest;unittest.main()
