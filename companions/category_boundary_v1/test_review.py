"""Focused executable behavior checks; no historical acceptance is rerun."""
from copy import deepcopy
from pathlib import Path
import json,tempfile,unittest
from unittest.mock import patch
from . import native as n
from companions.broader_multistage_v1.test_native import Baseline
from benchmark.partner_beta.unified_epoch_store_v1 import FIELDS

class ReviewTests(unittest.TestCase):
 def setUp(self):
  self.bundle=n.bundles()[0];self.r=self.bundle['requests'][0]
 def test_exact_binding_and_hidden_author_targets(self):
  self.assertEqual(len(self.bundle['requests']),4)
  for r in self.bundle['requests']:
   body=json.dumps(r['body'],ensure_ascii=False)
   self.assertNotIn('author_hypothesis',body);self.assertNotIn('hypothesis_not_gold',body)
   self.assertIn('changes_from_source',body);self.assertIn('bilingual_equivalence',body)
   self.assertIn(len(r['packet']['payload']['examples']),(20,22))
 def test_sorted_serialization_reconstructs_identical_bodies(self):
  saved=json.loads(json.dumps(self.bundle,sort_keys=True))
  n.bridge.verify(saved)
  self.assertEqual([n.bridge.encoded(r['body']) for r in saved['requests']],[n.bridge.encoded(r['body']) for r in self.bundle['requests']])
 def test_fenced_json_is_prospective_and_strict_schema_still_applies(self):
  r=self.bundle['requests'][0];c=n.bridge.capture(self.bundle,r['id'],200,n.bridge.encoded(n.bridge.software_envelope(r)))
  v=c['evaluation']['review_receipt']['review'];raw=b'```json\n'+n.bridge.encoded(v)+b'\n```'
  out=n.bridge.receipt(r,raw);self.assertEqual(out['response_envelope']['mode'],'single_json_fence')
  v['critique']['source_fidelity']['rationale']='x'+' '*1200
  with self.assertRaises(ValueError):n.bridge.receipt(r,n.bridge.encoded(v))
 def test_valid_review_and_duplicate_or_cross_source_evidence_rejected(self):
  raw=n.bridge.encoded(n.bridge.software_envelope(self.r));c=n.bridge.capture(self.bundle,self.r['id'],200,raw)
  self.assertEqual(c['evaluation']['outcome'],'accepted')
  v=c['evaluation']['review_receipt']['review'];v['examples']['e0']['evidence_ids']=v['examples']['e1']['evidence_ids']
  with self.assertRaises(ValueError):n.bridge.receipt(self.r,n.bridge.encoded(v))
 def test_unexpected_note_and_missing_criterion_rejected(self):
  c=n.bridge.capture(self.bundle,self.r['id'],200,n.bridge.encoded(n.bridge.software_envelope(self.r)))
  v=c['evaluation']['review_receipt']['review'];v['examples']['e0']['note']='extra'
  with self.assertRaises(ValueError):n.bridge.receipt(self.r,n.bridge.encoded(v))
  del v['examples']['e0']['note'];del v['examples']['e19']
  with self.assertRaises(ValueError):n.bridge.receipt(self.r,n.bridge.encoded(v))
 def test_negative_critique_and_null_remain_valid_observations(self):
  c=n.bridge.capture(self.bundle,self.r['id'],200,n.bridge.encoded(n.bridge.software_envelope(self.r,None)))
  v=c['evaluation']['review_receipt']['review'];v['case_verdict']='needs_revision';v['ordinal_verdict']='needs_revision'
  for x in v['critique'].values():x['status']='needs_revision'
  out=n.bridge.receipt(self.r,n.bridge.encoded(v));self.assertEqual(out['review']['case_verdict'],'needs_revision')
 def test_new_bound_accepts_longer_rationale_but_stays_finite(self):
  c=n.bridge.capture(self.bundle,self.r['id'],200,n.bridge.encoded(n.bridge.software_envelope(self.r)))
  v=c['evaluation']['review_receipt']['review'];v['examples']['e0']['rationale']='x'*1200
  self.assertEqual(n.bridge.receipt(self.r,n.bridge.encoded(v))['state'],'accepted')
  v['examples']['e0']['rationale']+='x'
  with self.assertRaises(ValueError):n.bridge.receipt(self.r,n.bridge.encoded(v))
 def test_gate_never_promotes_missing_review_or_negative_boundary_critique(self):
  from .analysis import analyze
  captures=[]
  for r in self.bundle['requests']:
   envelope=n.bridge.software_envelope(r);text=n.bridge.old.usage.original_wire._text(r['provider'],envelope);v=json.loads(text)
   for k,ex in self.bundle['host_only_maps'][r['id']].items():v['examples'][k]['level']=ex['author_hypothesis']
   for x in v['critique'].values():x['status']='acceptable'
   v['case_verdict']=v['ordinal_verdict']='usable_as_draft'
   if r['provider']=='google':envelope['steps'][0]['content'][0]['text']=n.bridge.encoded(v).decode()
   else:envelope['choices'][0]['message']['content']=n.bridge.encoded(v).decode()
   captures.append(n.bridge.capture(self.bundle,r['id'],200,n.bridge.encoded(envelope)))
  closed={'planned_requests':4,'historical_scores_changed':False,'groups':[n.bridge.replay(self.bundle,captures)]}
  a=analyze(closed);self.assertTrue(all(x['initial_criterion_mode']=='five_level_development' for x in a['prospective_decisions']))
  self.assertEqual(a['summary'],{'numeric':76,'reviewed_null':8,'missing_review':0})
  closed['groups'][0]['records'][0]['review']['critique']['boundary_2_3']['status']='needs_revision'
  a=analyze(closed);self.assertEqual(a['prospective_decisions'][0]['initial_criterion_mode'],'observation_only')
  closed['groups'][0]['records'].pop(0);a=analyze(closed);self.assertEqual(a['summary']['missing_review'],22)
  self.assertFalse(a['prospective_decisions'][0]['case_eligible_for_separate_exploration'])

class NativeTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.book=self.root/'book.sqlite';self.run=self.root/'run';self.sent=[]
  self.bundle=n.bundles()[0];self.now=self.bundle['prices']['observed_at']+100;self.mono=100.
  src=self.root/'protected';src.write_text('Preserved source');locks=[self.root/'a.lock',self.root/'b.lock']
  for p in locks:p.touch()
  auth={'simulation_only':True,'fresh_cap_micro':100000000,'prior_retained_micro':67420000,'older_separate_liabilities_usd':'81.253258','protected_files':{str(src):n.old.binding.digest(src)},'shared_lock_paths':[str(p) for p in locks],'blocked':{f:[] for f in FIELDS}}
  baseline=Baseline(self.book,auth,clock=lambda:self.now);row={f:n.sha('old-'+f) for f in FIELDS}|{'quote_micro':100000}
  spec={'unit':'prior','hold_micro':56000000,'maximum_calls':1,'deadline':self.now+60,'evidence_expires_at':self.now+100,'window_seconds':60,'plan_sha256':n.sha('old-plan'),'requests_sha256':n.sha([row])}
  with baseline.lease():baseline.create();baseline.admit(spec,[row]);baseline.claim('prior');baseline.settle(row['id'],'unknown',None,n.sha('old-uncertain-receipt'),usage_consistent=False)
  before=n.prior.book_snapshot(self.book);requests=[{k:r[k] for k in FIELDS}|{'quote_micro':r['quote_micro']} for r in self.bundle['requests']]
  m={'version':n.UNIT,'bundles':[self.bundle],'prior':before,'proof':{'never_dispatched_verified':True,'history_matches':[],'old_rejection_excluded':True,'selected':requests},'source_pins':{},'test_only':True,'requests':requests,'spec':{'unit':n.UNIT,'maximum_calls':4,'hold_micro':n.HOLD,'started_at':self.now,'deadline':self.now+n.WINDOW,'evidence_expires_at':self.bundle['prices']['expires_at'],'window_seconds':n.WINDOW,'charge_carry_policy_sha256':n.POLICY_SHA,'plan_sha256':n.sha('test'),'requests_sha256':n.sha(requests)}}
  m['spec']['runtime_contract_sha256']=n.contract(m);m['manifest_sha256']=n.sha(m);self.m=m;self.store=n.Store(self.book,m,clock=lambda:self.now)
 def tearDown(self):self.tmp.cleanup()
 def fake(self,r):
  self.sent.append(r['id']);self.now+=.01;self.mono+=.01
  return 200,n.bridge.encoded(n.bridge.software_envelope(r)),True
 def run_unit(self,send=None):
  with patch('socket.socket',side_effect=AssertionError('Offline proof')),self.store.lease():n.execute(self.store,send or self.fake,self.run,monotonic=lambda:self.mono)
  return n.replay(self.run,self.book)
 def test_full4_preserves_prior_and_closes_no_resume(self):
  out=self.run_unit();self.assertEqual(out['request_outcomes'],{'accepted':4});self.assertEqual(out['fresh_retained_micro'],57000000);self.assertTrue(out['prior_rows_and_audit_prefix_equal']);self.assertEqual(len(set(self.sent)),4)
  with self.store.lease(),self.assertRaises(ValueError):self.store.admit(self.m['spec'],self.m['requests'])
 def test_accounted_invalid_output_does_not_block_next_distinct(self):
  first=self.bundle['requests'][0]['id']
  def send(r):
   if r['id']!=first:return self.fake(r)
   self.sent.append(r['id']);v=n.bridge.software_envelope(r);v['steps'][0]['content'][0]['text']='{}';return 200,n.bridge.encoded(v),True
  out=self.run_unit(send);self.assertEqual(out['request_outcomes'],{'accepted':3,'rejected':1});self.assertEqual(len(self.sent),4)
 def test_two_received_overloads_preserve_quotes_and_skip_only_minimax(self):
  def send(r):
   if r['provider']=='google':return self.fake(r)
   self.sent.append(r['id']);return 529,n.bridge.encoded({'type':'error','error':{'type':'overloaded_error','message':'Overloaded','http_code':'529'},'request_id':'test-'+r['id'][:12]}),True
  out=self.run_unit(send);self.assertEqual(out['request_outcomes'],{'accepted':2,'unknown':2});self.assertEqual(len(self.sent),4)
  u=next(x for x in out['retained_exposure']['units'] if x['unit']==n.UNIT);self.assertGreater(u['unresolved_reserve_inside_hold_micro'],0);self.assertEqual(u['retained_micro'],1000000)
 def test_timeout_protects_hold_and_never_retries(self):
  def send(r):self.sent.append(r['id']);raise TimeoutError('private transport message')
  out=self.run_unit(send);self.assertEqual(out['request_outcomes'],{'unknown':1,'not_dispatched':3});self.assertEqual(out['fresh_retained_micro'],57000000)
 def test_inconsistent_usage_stops_before_next(self):
  def send(r):
   self.sent.append(r['id']);v=n.bridge.software_envelope(r);v['usage']['total_tokens']+=1;return 200,n.bridge.encoded(v),True
  out=self.run_unit(send);self.assertEqual(out['request_outcomes'],{'unknown':1,'not_dispatched':3});self.assertEqual(len(self.sent),1)
 def test_analysis_keeps_nulls_missing_and_negative_drafts_separate(self):
  from .analysis import analyze
  first=self.bundle['requests'][0]['id']
  def send(r):
   self.sent.append(r['id']);return 200,n.bridge.encoded(n.bridge.software_envelope(r,None if r['id']==first else 3)),True
  out=self.run_unit(send);a=analyze(out)
  self.assertEqual(a['planned_example_judgments'],84);self.assertEqual(a['summary']['missing_review'],0);self.assertEqual(a['summary']['reviewed_null'],22)
  self.assertTrue(all(d['initial_criterion_mode']=='observation_only' for d in a['prospective_decisions']))
  out['groups'][0]['records'].pop(0);a=analyze(out);self.assertEqual(a['summary']['missing_review'],22);self.assertIsNone(a['overall_score'])
 def test_atomic_admission_rollback_and_competing_owner(self):
  before=n.old.binding.digest(self.book)
  with self.store.lease():
   def fail():raise RuntimeError('rollback')
   with self.assertRaises(RuntimeError):self.store.admit(self.m['spec'],self.m['requests'],before_commit=fail)
   self.assertEqual(n.old.binding.digest(self.book),before)
   with self.assertRaises(BlockingIOError):
    with n.Store(self.book,self.m,clock=lambda:self.now).lease():pass
 def test_clock_cutoff_is_between_requests(self):
  def send(r):
   result=self.fake(r);self.now+=n.WINDOW;self.mono+=n.WINDOW;return result
  out=self.run_unit(send);self.assertEqual(out['request_outcomes'],{'accepted':1,'not_dispatched':3});self.assertEqual(out['stop_reason'],'time_limit')
 def test_retained_exposure_over_cap_refuses_atomic_admission(self):
  before=n.old.binding.digest(self.book);m=json.loads(json.dumps(self.m))
  with patch.object(n,'HOLD',45000000):
   m['spec']['hold_micro']=n.HOLD;m['spec']['runtime_contract_sha256']=n.contract(m);m.pop('manifest_sha256');m['manifest_sha256']=n.sha(m)
   blocked=n.Store(self.book,m,clock=lambda:self.now)
   with blocked.lease(),self.assertRaises(ValueError):blocked.admit(m['spec'],m['requests'])
  self.assertEqual(n.old.binding.digest(self.book),before)
if __name__=='__main__':unittest.main()
