"""Fresh-batch admission, checkpoint, guards and historical identity isolation."""
from copy import deepcopy
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor
from .test_runtime import Fixture
from . import policy,launcher,rate_limits as rate,preflight
from .native import validate_plan
from .common import *

class Batch3(Fixture):
 def test_whole_admission_and_fresh_counters_lifetime_audit(self):
  self.assertEqual(validate_plan(self.plan),{'google':479778080,'minimax':78096878,'openrouter':43403426})
  r=self.rt.report();self.assertEqual(r['held_micro'],601278384);self.assertIsNone(r['dispatch_block'])
  for p in PROVIDERS:
   self.assertEqual(r['counters'][p]['batch_transport_unknowns'],0);self.assertEqual(r['counters'][p]['transient_replies'],10 if p=='openrouter' else 0) # retained audit
  self.assertTrue(all(x['transient_replies']==0 for x in policy.route_counters(self.rt._records(self.rt.snapshot())).values()))
  self.assertEqual(r['counters']['google']['lifetime_content_blocks'],4)
  self.assertEqual(r['counters']['minimax']['lifetime_transport_unknowns'],2)
  self.assertEqual(len(r['answer_inventory']),504);self.assertEqual(len(r['excluding_v2_1']['answer_inventory']),406)
  self.assertEqual(sum(row['sensitivity_exclude'] for row in r['answer_inventory']),98)
  self.assertEqual({r['planned'] for r in r['excluding_v2_1']['model_language_lanes'].values()},{29})
  bad=deepcopy(self.plan);bad['slots'].pop()
  with self.assertRaises(ValueError):validate_plan(bad)
 def test_no_historical_exception_even_with_forged_pending_request(self):
  old=read(ROOT/'work/broader-bank-v2/m5-batch2-continuation-r6/named-history/f71523856709552c665f9607cb226bda5a3e41ac923f8d4872328019a893d6a7/REQUEST.json')
  with self.rt.lease():
   with self.assertRaises((ValueError,KeyError)):self.rt.claim('B2-B2V2-COMMUNICATION-2-06-m4-en-google',old)
  self.assertFalse(self.rt.snapshot()['attempts']);self.assertEqual(len(NAMED_EXCEPTIONS),10);self.assertNotIn('B2-B2V2-COMMUNICATION-2-06-m4-en-google',NAMED_EXCEPTIONS)
  self.assertTrue(all(old[k] in self.plan['historical_blocked_identities'][k] for k in ('id','logical','semantic','payload_sha256')))
 def test_strict_unit_barrier_and_unit3_validity_pause(self):
  with self.rt.lease():
   later=self.spec('minimax',unit=3) # synthetic unit 1 is final; unit 2 is current
   with self.assertRaises(ValueError):self.rt.claim(later['id'],self.request(later))
   with self.rt._transaction() as (_,s):
    for spec in self.plan['slots']:
     if spec['unit']<=3:s['slots'][spec['id']].update(state='accepted',level=4 if spec['kind']=='judge' else None)
   self.assertEqual(self.rt._dispatch_block(self.rt.snapshot()),'three_unit_collection_validity_review_required')
   pause=self.rt.pause_record();d={'owner_resume':True,'owner_evidence':'Synthetic owner review','message_at':self.now,'action':'resume','pause_sha256':digest(pause),'plan_sha256':digest(self.plan),'go_sha256':'a'*64}
   with self.assertRaises(ValueError):self.rt.accept_decision(d)
   path=self.root/'review.md';path.write_text('Synthetic checkpoint evidence')
   d.update(claude_evidence={'path':'review.md','sha256':file_hash(path)},source_identity_accounting_ok=True,verified_prompt_rubric_defect=False,unresolved_flags=[])
   self.rt.accept_decision(d,root=self.root);self.assertIsNone(self.rt._dispatch_block(self.rt.snapshot()))
   self.assertTrue(self.rt.eligible(self.rt.snapshot(),self.spec('minimax',unit=4),self.now))
 def test_fourth_loss_and_fallback(self):
  states=deepcopy(self.seed['slots']);cs=[s for s in self.plan['slots'] if s['kind']=='candidate' and s['model']=='MiniMax-M3' and s['language']=='en']
  for i,s in enumerate(cs[:4]):
   states[s['id']].update(state='accepted');states[s['id']+'-google'].update(state='lost');states[s['id']+'-minimax'].update(state='lost')
   self.assertEqual(policy.coverage(self.plan['slots'],states)['MiniMax-M3|en']['pause_required'],i==3)
  states[cs[0]['id']+'-google'].update(state='accepted',level=4)
  self.assertFalse(policy.coverage(self.plan['slots'],states)['MiniMax-M3|en']['pause_required'])
 def test_tenth_mixed_transient_three_transport_and_forecast(self):
  for p in PROVIDERS:
   route='anthropic/claude-opus-5.5' if p=='openrouter' else p
   rows=[{'id':str(i),'slot_id':str(i),'kind':'candidate','provider':p,'outcome':'rate_limited' if i%2 else 'provider_unavailable','cost_micro':None,'transport_error':False,'completed_order':i+1,'collection_part':CURRENT_PART,'route':route} for i in range(10)]
   self.assertNotIn('ten_transient_replies:'+route,policy.stop_reasons(rows[:9],self.plan['forecast_micro']))
   self.assertIn('ten_transient_replies:'+route,policy.stop_reasons(rows,self.plan['forecast_micro']))
   for r in rows[:3]:r.update(outcome='transport_unknown',transport_error=True)
   self.assertIn('three_new_transport_unknowns:'+p,policy.stop_reasons(rows[:3],self.plan['forecast_micro']))
  row={**rows[0],'outcome':'accepted','cost_micro':160118977,'transport_error':False}
  self.assertIn('estimated_spend_above_1_5_forecast',policy.stop_reasons([row],106745984))
 def test_both_seven_in50_judge_guards(self):
  for p in ('google','minimax'):
   rows=[{'id':str(i),'slot_id':str(i),'provider':p,'kind':'judge','replacement':False,'outcome':'final_missing','completed_order':i+1,'accepted_level':None} for i in range(7)]
   self.assertFalse(policy.judge_pauses(rows[:6])[p]['pause_required']);self.assertTrue(policy.judge_pauses(rows)[p]['pause_required'])
   self.assertFalse(policy.judge_pauses(rows,{p:7})[p]['pause_required'])
   rejects=[]
   for i in range(7):
    a={**rows[i],'outcome':'format_reject','completed_order':2*i+1};rejects.extend([a,{**a,'id':'e8'+str(i),'replacement':True,'completed_order':2*i+2}])
   self.assertTrue(policy.judge_pauses(rejects)[p]['pause_required'])
 def test_recovery_namespace_and_5xx_model_rule(self):
  r=self.request(self.spec('openrouter'));rr=rate.recovery_request(r)
  self.assertEqual(rr['id'],digest({'phase':'batch3-m8-transient-recovery-v1','recovery_of':r['id']}))
  for status in (502,503):
   self.assertIsNotNone(rate.evidence(r,status,canonical({'error':{'metadata':{'model':'nested-route'}}}),True))
   self.assertIsNone(rate.evidence(r,status,canonical({'error':'bad','model':'conflict'}),True))
   self.assertIsNone(rate.evidence(r,status,canonical({'error':{'nested':{'content':''}}}),True))
 def test_boundary_fail_pause_no_claim_no_close(self):
  with self.rt.lease(),ThreadPoolExecutor(3) as pool:
   r=launcher.execute(self.rt,self.run,pool,send=lambda r:self.fail('no send'),boundary=lambda *a,**kw:(_ for _ in ()).throw(ValueError('synthetic changed route')),pause_waiter=lambda *a:None)
  self.assertTrue(r['paused']);self.assertFalse(r['closed']);self.assertFalse(self.rt.snapshot()['attempts'])
 def test_claim_price_expiry_leaves_no_intent(self):
  from .journal import PriceCheckFailure
  self.now+=200000
  with self.rt.lease(),self.assertRaises(PriceCheckFailure):self.rt.claim(self.spec()['id'],self.request(self.spec()))
  self.assertFalse(self.rt.snapshot()['attempts'])
