"""Prospective exact shape, pause and no-resend tests; all replies are offline."""
import base64,hashlib
from copy import deepcopy
from .test_runtime import Fixture
from .common import *
from . import content_blocks,policy,launcher
from .native import validate_plan
BLOCK={'error':{'code':'safety','message':'Synthetic safety filter'}}

class SafetyBlocks(Fixture):
 def raw_negative(self,status=400,body=BLOCK,provider='google',complete=True,raw=None):
  with self.rt.lease():
   s=self.spec(provider);r=self.request(s);self.rt.claim(s['id'],r)
   cap=self.cap(r,body,status,complete)
   if raw is not None:cap.update(raw_base64=base64.b64encode(raw).decode(),raw_sha256=hashlib.sha256(raw).hexdigest())
   self.assertEqual(self.rt.settle_http(r['id'],cap),'unknown')
   self.assertIn('UNKNOWN_delivery_or_accounting',self.rt.snapshot()['meta']['stop_reasons'])
   self.assertNotIn(s['id'],self.rt.snapshot()['meta']['recovery_queue'])
   with self.assertRaises(ValueError):self.rt.claim(s['id'],r)
 def test_exact_saved_shape_candidate_terminal_full_reserve(self):
  saved=read(DONOR/'attempts'/SAFETY_ATTEMPT/'HTTP_CAPTURE.json')
  with self.rt.lease():
   s=self.spec('google');held=self.rt.snapshot()['meta']['held_micro'];r=self.request(s);self.rt.claim(s['id'],r)
   cap={**saved,'request_id':r['id'],'payload_sha256':r['payload_sha256']}
   self.assertEqual(self.rt.settle_http(r['id'],cap),'provider_content_block')
   st=self.rt.snapshot();self.assertEqual(st['meta']['held_micro'],held);self.assertFalse(st['meta']['stop_reasons'])
   self.assertEqual(st['slots'][s['id']]['state'],'lost');self.assertIsNone(st['attempts'][r['id']]['cost_micro'])
   self.assertEqual(st['attempts'][r['id']]['outcome'],'provider_content_block')
   for p in ('google','minimax'):self.assertEqual(st['slots'][s['id']+'-'+p]['state'],'lost')
   self.assertNotIn(s['id'],st['meta']['recovery_queue'])
   with self.assertRaises(ValueError):self.rt.claim(s['id'],r)
   row=next(x for x in self.rt.report()['answer_inventory'] if x['answer_slot']==s['id'])
   self.assertEqual(row['missing_answer_attribution'],SAFETY_LABEL);self.assertTrue(self.rt.verify()['hold_conservation'])
 def test_google_judge_block_no_E8_and_capture_bound(self):
  with self.rt.lease():
   j=self.spec('google',kind='judge');held=self.rt.snapshot()['meta']['held_micro'];r,out=self.finish(j,BLOCK,400)
   self.assertEqual(out,'provider_content_block');st=self.rt.snapshot();self.assertEqual(st['meta']['held_micro'],held)
   self.assertEqual(st['slots'][j['id']]['state'],'lost');self.assertNotIn(j['id'],st['meta']['recovery_queue'])
   with self.assertRaises(ValueError):self.rt.claim(j['id'],r)
   row=next(x for x in self.rt.report()['answer_inventory'] if x['answer_slot']==j['parent_slot'])
   self.assertEqual(row['judges']['google']['missing_attribution'],SAFETY_LABEL)
   self.assertEqual(st['attempts'][r['id']]['http_capture_sha256'],digest(st['attempts'][r['id']]['http_capture_blob']))
   self.assertTrue(launcher.verify_saved(self.rt,self.run)['hold_conservation'])
 def test_wrong_code_stops(self):self.raw_negative(body={'error':{'code':'safety_other'}})
 def test_status200_stops(self):self.raw_negative(status=200)
 def test_usage_present_stops(self):self.raw_negative(body={**BLOCK,'usage':None})
 def test_other_provider_stops(self):self.raw_negative(provider='minimax')
 def test_incomplete_without_witness_stops(self):self.raw_negative(complete=False)
 def test_content_present_stops(self):self.raw_negative(body={'error':{'code':'safety','details':{'content':None}}})
 def test_duplicate_json_stops(self):self.raw_negative(raw=b'{"error":{"code":"safety"},"error":{"code":"safety"}}')
 def test_shape_tokens_answer_candidates_and_other_negatives(self):
  request=self.request(self.spec('google'))
  for data in ([BLOCK],{'error':'safety'},{'error':{'code':'Safety'}},{**BLOCK,'answer':None},{**BLOCK,'candidates':[]},{'error':{'code':'safety','details':{'output_tokens':0}}},{**BLOCK,'model':'conflict'}):
   with self.subTest(data=data):self.assertIsNone(content_blocks.google_safety_evidence(request,400,canonical(data),True))
 def test_three_distinct_family_pause_latches_no_claim_then_owner_watermark(self):
  candidates=[s for s in self.plan['slots'] if s['id'] in self.plan['ordinary_sendable_slot_ids'] and s['provider']=='google' and s['kind']=='candidate' and s['unit']==2]
  distinct={s['family_id']:s for s in candidates if s['family_id']!=self.specs[SAFETY_SLOT]['family_id']}
  chosen=list(distinct.values())[:2];self.assertEqual(len(chosen),2)
  with self.rt.lease():
   self.finish(chosen[0],BLOCK,400)
   guard=self.rt.report()['content_block_family_pauses']['google'];self.assertEqual(guard['distinct_family_count'],2);self.assertFalse(guard['pause_required'])
   self.finish(chosen[1],BLOCK,400);st=self.rt.snapshot();self.assertFalse(st['meta']['stop_reasons']);self.assertFalse(st['meta']['closed'])
   self.assertEqual(self.rt._dispatch_block(st),'owner_content_block_family_decision_required')
   nextspec=self.spec('minimax');count=len(st['attempts'])
   with self.assertRaises(ValueError):self.rt.claim(nextspec['id'],self.request(nextspec))
   self.assertEqual(len(self.rt.snapshot()['attempts']),count)
   pause=self.rt.pause_record();self.assertEqual(pause['content_block_family_pauses']['google']['distinct_family_count'],3)
   decision={'owner_resume':True,'owner_evidence':'Synthetic explicit owner only','message_at':self.now,'action':'resume','pause_sha256':digest(pause),'plan_sha256':digest(self.plan),'go_sha256':'a'*64}
   self.rt.accept_decision(decision);self.assertIsNone(self.rt._dispatch_block(self.rt.snapshot()))
   guard=self.rt.report()['content_block_family_pauses']['google'];self.assertEqual(guard['distinct_family_count'],3);self.assertEqual(guard['owner_acknowledged_order'],303)
 def test_repeated_family_not_three_distinct_and_routes_independent(self):
  s=self.spec('google');records=[]
  for i in range(5):records.append({'id':str(i),'slot_id':s['id'],'outcome':'provider_content_block','completed_order':302+i})
  g=policy.content_block_pauses(records,self.plan['slots'])['google'];self.assertEqual(g['distinct_family_count'],1);self.assertFalse(g['pause_required'])
  other=self.spec('minimax');records.append({'id':'m','slot_id':other['id'],'outcome':'provider_content_block','completed_order':310})
  guards=policy.content_block_pauses(records,self.plan['slots']);self.assertFalse(any(g['pause_required'] for g in guards.values()))
 def test_historical_unknown_immutable_never_sendable_with_saved_evidence(self):
  before=file_hash(DONOR/'book.sqlite');record=next(r for r in self.seed['history'] if r['id']==SAFETY_ATTEMPT)
  self.assertEqual(record['outcome'],'unknown');self.assertEqual(record['collection_part'],2);self.assertIsNone(record['cost_micro'])
  self.assertFalse(self.rt.snapshot()['meta']['stop_reasons'])
  row=next(x for x in self.rt.report()['answer_inventory'] if x['answer_slot']==SAFETY_SLOT)
  self.assertEqual(row['missing_answer_attribution'],SAFETY_LABEL);e=row['safety_filter_evidence']
  self.assertEqual(file_hash(local(ROOT,e['capture_path'])),e['capture_sha256']);self.assertEqual(e['full_reserve_retained_micro'],153770)
  with self.rt.lease():
   for sid in (SAFETY_SLOT,SAFETY_SLOT+'-google',SAFETY_SLOT+'-minimax'):
    self.assertNotIn(sid,self.plan['sendable_slot_ids'])
    with self.rt._transaction() as (_,st):st['slots'][sid]['state']='pending'
    with self.assertRaisesRegex(ValueError,'Permanent or historical slot'):self.rt.claim(sid,read(DONOR/'attempts'/SAFETY_ATTEMPT/'REQUEST.json'))
   self.assertFalse(self.rt.snapshot()['attempts'])
  bad=deepcopy(self.plan);bad['sendable_slot_ids'].append(SAFETY_SLOT)
  with self.assertRaises(ValueError):validate_plan(bad)
  self.assertEqual(file_hash(DONOR/'book.sqlite'),before)
 def test_all_history_scores_and_route_streams_carried(self):
  from companions.bank_v2_batch3_r2 import policy as old
  oldreport=read(DONOR/'READOUT.json');records=self.rt._records(self.rt.snapshot())
  self.assertEqual([r['completed_order'] for r in records],list(range(1,302)))
  self.assertEqual(policy.judge_pauses(records),oldreport['judge_pauses'])
  self.assertEqual(policy.route_counters(records),oldreport['rate_limit_recovery']['route_counters'])
  result=self.rt.report();self.assertEqual(result['known_cost_all_parts_micro'],9646774)
  current={r['answer_slot']:r for r in result['answer_inventory']}
  state=self.rt.snapshot();restored=set(read(WORK/'SCOPE.json')['saved_answer_reviews'])
  expected_pending={r['judge_slots']['minimax'] for r in oldreport['answer_inventory'] if r['mode']=='google_only'}
  self.assertEqual(len(expected_pending),11)
  actual_pending=set();complete_pairs=0;accepted_reviews=0
  for row in oldreport['answer_inventory']:
   now=current[row['answer_slot']]
   if row['mode']=='google_only':
    sid=row['judge_slots']['minimax'];self.assertIn(sid,restored)
    self.assertEqual(state['slots'][sid]['state'],'pending');self.assertEqual(now['mode'],'pending');self.assertIsNone(now['score2'])
    self.assertEqual(now['judges']['google']['state'],'accepted');actual_pending.add(sid)
   if row['mode']=='both':
    self.assertEqual(now['score2'],row['score2']);self.assertEqual(now['mode'],'both');self.assertEqual(now['levels'],row['levels']);complete_pairs+=1
   for provider,sid in row['judge_slots'].items():
    if row['judges'][provider]['state']=='accepted':
     accepted_reviews+=1;carried=state['slots'][sid]
     self.assertEqual(carried['state'],'accepted');self.assertEqual(carried['level'],row['levels'][provider])
     self.assertEqual(carried['review_sha256'],row['judges'][provider]['accepted_review_sha256'])
     self.assertEqual(now['levels'][provider],row['levels'][provider])
     self.assertEqual(now['judges'][provider]['accepted_review_sha256'],row['judges'][provider]['accepted_review_sha256'])
  self.assertEqual(actual_pending,expected_pending);self.assertEqual(complete_pairs,84);self.assertEqual(accepted_reviews,179)
