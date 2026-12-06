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
   self.assertEqual(st['meta']['provider_cooldown_until']['openrouter'],self.now+300)
   other=self.spec('openrouter',index=1)
   with self.assertRaises(ValueError):self.rt.claim(other['id'],self.request(other))
   self.assertEqual(self.finish(self.spec('minimax'))[1],'accepted')
   self.now+=299
   with self.assertRaises(ValueError):self.rt.claim(other['id'],self.request(other))
   self.now+=1;self.assertEqual(self.finish(other)[1],'accepted')
   self.assertEqual(sum(v['lost'] for v in self.rt.report()['coverage'].values()),4)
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
   self.rt.close();self.assertTrue(launcher.verify_saved(self.rt,self.run)['hold_conservation'])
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
 def test_tenth_reply_stops_even_when_recovery(self):
  with self.rt.lease():
   specs=[s for s in self.plan['slots'] if s['id'] in self.plan['ordinary_sendable_slot_ids'] and s['kind']=='judge' and s['provider']=='minimax' and s['unit']==6 and self.seed['slots'][s['parent_slot']]['state']=='accepted'][:9]
   for s in specs:self.finish(s,ERROR,429);self.now+=300
   self.assertFalse(self.rt.snapshot()['meta']['stop_reasons'])
   keep={s['id'] for s in specs};self.trim(keep);self.recovery_boundary();self.now+=900
   self.finish(specs[0],ERROR,429)
   self.assertIn('ten_transient_replies:minimax',self.rt.snapshot()['meta']['stop_reasons'])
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
   self.assertEqual(policy.counters(self.rt._records(self.rt.snapshot()))['minimax']['batch_transport_unknowns'],2)
   with self.assertRaises(ValueError):self.rt.claim(s['id'],r)
 def test_named_historical_exception_exactly_once(self):
  with self.rt.lease():
   s=self.specs[NAMED_SLOT];request=self.request(s)
   self.assertEqual(request['recovery_of'],NAMED_ATTEMPT)
   with self.assertRaises(ValueError):self.rt.claim(NAMED_SLOT,request)
   self.trim({NAMED_SLOT,NAMED_SLOT+'-google',NAMED_SLOT+'-minimax'});self.recovery_boundary()
   bad=deepcopy(request);bad['id']='f'*64
   with self.assertRaises(ValueError):self.rt.claim(NAMED_SLOT,bad)
   self.assertEqual(self.finish(s)[1],'accepted')
   with self.assertRaises(ValueError):self.rt.claim(NAMED_SLOT,request)
   for p in ('google','minimax'):self.assertEqual(self.finish(self.specs[NAMED_SLOT+'-'+p])[1],'accepted')
   # Undo only scheduler-fixture shortcuts before checking real reporting.
   keep={NAMED_SLOT,NAMED_SLOT+'-google',NAMED_SLOT+'-minimax'}
   with self.rt._transaction() as (_,state):
    for sid,row in self.seed['slots'].items():
     if sid not in keep:state['slots'][sid]=deepcopy(row)
   self.rt.stop('synthetic stop after named recovery')
   self.rt.close()
   from .combine import combine
   combined=combine(read(PRIOR/'stop-handoff-1/COMBINED_READOUT.json'),self.rt.report(),self.plan,read(WORK/'SCOPE.json'))
   self.assertEqual(len(combined['answer_inventory']),504);self.assertTrue(all(v['planned']==36 for v in combined['model_language_lanes'].values()))
   old=next(a for a in self.rt.report()['answer_inventory'] if a['answer_slot']==NAMED_SLOT)['candidate_attempts'][0]
   self.assertEqual(old['outcome'],'unknown');self.assertEqual(old['collection_part'],4)
 def test_scheduler_units_then_recovery_single_provider_cooldown(self):
  chosen=[self.spec('minimax',unit=6),self.spec('google',unit=6),self.spec('openrouter',unit=6)];keep={s['id'] for s in chosen}|{s['id']+'-'+p for s in chosen for p in ('google','minimax')}
  keep|={NAMED_SLOT,NAMED_SLOT+'-google',NAMED_SLOT+'-minimax'}
  calls=[];checks=[]
  def boundary(rt,path,**kw):
   e={'plan_sha256':digest(self.plan),'fresh_prices':self.admission['fresh_prices'],'at':self.now,'recovery_phase_check':kw.get('recovery_phase_check',False),'resume_pause_sha256':kw.get('resume_pause_sha256')};save(path/'BOUNDARY.json',e);rt.record_boundary(e);checks.append(e);return e
  def send(r):
   calls.append((r['id'],r.get('recovery_of'),self.now,r['provider']))
   return self.cap(r,ERROR,429) if r['id']==self.request_ids[0] else self.cap(r)
  self.request_ids=[self.request(s)['id'] for s in chosen]
  with self.rt.lease():
   self.trim(keep)
   with ThreadPoolExecutor(3) as pool:report=launcher.execute(self.rt,self.run,pool,send=send,boundary=boundary,sleep=lambda seconds:setattr(self,'now',self.now+seconds))
  self.assertTrue(report['closed']);self.assertFalse(report['stop_reasons'])
  self.assertEqual(len(calls),len({x[0] for x in calls}));self.assertEqual(sum(bool(x[1]) for x in calls),2)
  first_recovery=next(i for i,x in enumerate(calls) if x[1]);self.assertTrue(all(any(x[0]==ident for x in calls[:first_recovery]) for ident in self.request_ids))
  own_recovery=next(x for x in calls if x[1]==self.request_ids[0]);self.assertGreaterEqual(own_recovery[2]-calls[0][2],900)
  self.assertEqual(sum(e['recovery_phase_check'] for e in checks),1)

 def test_recovery_boundary_failure_pauses_before_any_send(self):
  keep={NAMED_SLOT,NAMED_SLOT+'-google',NAMED_SLOT+'-minimax'}
  def boundary(*a,**kw):raise ValueError('Synthetic changed price')
  with self.rt.lease():
   self.trim(keep)
   with ThreadPoolExecutor(3) as pool:
    report=launcher.execute(self.rt,self.run,pool,send=lambda r:self.fail('No send'),boundary=boundary,pause_waiter=lambda *a:None)
  self.assertTrue(report['paused']);self.assertFalse(report['closed']);self.assertFalse(self.rt.snapshot()['attempts'])
  self.assertEqual(report['pause']['reason'],'free_check_failed:recovery_boundary')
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
