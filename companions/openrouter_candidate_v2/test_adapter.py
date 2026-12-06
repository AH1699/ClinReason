from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import json,sqlite3,tempfile,time,unittest
from . import bridge as b
from companions.openrouter_candidate_v1.transport import Transport,FIELDS
from companions.authority_cap_v1.store import AuthorityCapStore,POLICY_SHA
from companions.judge_revision_check_v1.authority import Bootstrap
ROOT=Path(__file__).resolve().parents[2]
PROFILES=json.loads((ROOT/'work/broader-panel-v1/OPENROUTER_PROFILES.json').read_text())['profiles']
def request(p=None,lang='en'):
 p=deepcopy(p or PROFILES[0]);return b.compile_request(p,{'id':'offline-'+lang,'family':'smoke-unscored','language':lang},'Answer the supplied task. No tools.','Summarize the supplied facts.' if lang=='en' else '概述给定事实。',p['observed_at']+1)
def envelope(r):return {'openrouter_metadata':{'requested':r['model'],'attempt':1,'is_byok':False,'endpoints':{'available':[{'model':r['profile']['canonical_model'],'provider':r['profile']['provider_name'],'selected':True}]}},'id':'gen-offline-fixture','model':r['model'],'provider':r['profile']['provider_name'],'choices':[{'finish_reason':'stop','message':{'role':'assistant','content':'A complete final answer.','reasoning':'Private fixture reasoning, not the answer.'}}],'usage':{'prompt_tokens':100,'completion_tokens':40,'total_tokens':140,'completion_tokens_details':{'reasoning_tokens':30},'prompt_tokens_details':{'cached_tokens':20,'cache_write_tokens':0},'cost':float((100*b.dec(r['profile']['rates_per_million']['prompt'])+40*b.dec(r['profile']['rates_per_million']['completion']))/1000000),'cost_details':{'upstream_inference_cost':float((100*b.dec(r['profile']['rates_per_million']['prompt'])+40*b.dec(r['profile']['rates_per_million']['completion']))/1000000)}}}
class AdapterTests(unittest.TestCase):
 def test_six_en_zh_requests_pinned_without_fallback(self):
  ids=[]
  for p in PROFILES:
   for lang in ('en','zh-Hans'):
    r=request(p,lang);b.validate_request(r);ids.append(r['id']);self.assertEqual(r['body']['provider']['only'],[p['provider_slug']]);self.assertFalse(r['body']['provider']['allow_fallbacks']);self.assertEqual(r['body']['transforms'],[]);self.assertNotIn('tools',r['body']);self.assertNotIn('temperature',r['body'])
  self.assertEqual(len(set(ids)),6)
 def test_every_model_language_envelope_accepts_its_own_rate(self):
  for p in PROFILES:
   for lang in ('en','zh-Hans'):
    r=request(p,lang);saved=b.capture(r,200,b.encoded(envelope(r)),True);self.assertEqual(saved['state'],'accepted',(p['model'],lang));self.assertEqual(saved,b.capture(r,200,b.encoded(envelope(r)),True))
 def test_byte_roundtrip_and_model_drift(self):
  r=request();self.assertEqual(r,b.strict(b.encoded(r)));bad=deepcopy(r);bad['body']['model']='deepseek/deepseek-pro'
  with self.assertRaises(ValueError):b.validate_request(bad)
  for key in ('model','provider'):
   d=envelope(r);d[key]='wrong';self.assertEqual(b.capture(r,200,b.encoded(d),True)['state'],'unknown')
 def test_reasoning_cache_are_subsets_not_extra_tokens(self):
  r=request();d=envelope(r);a=b.capture(r,200,b.encoded(d),True);self.assertEqual(a['state'],'accepted');self.assertEqual(a['accounting']['completion_tokens_including_reasoning'],40);self.assertEqual(a['accounting']['visible_tokens_estimate'],10);self.assertNotIn('Private',a['answer']['text'])
 def test_malformed_missing_and_inconsistent_usage_unknown(self):
  r=request();self.assertEqual(b.capture(r,200,b'{"x":1,"x":2}',True)['state'],'unknown')
  for mode in ('missing','total','reasoning','cache','charge','fee'):
   d=envelope(r)
   if mode=='missing':d.pop('usage')
   if mode=='total':d['usage']['total_tokens']=141
   if mode=='reasoning':d['usage']['completion_tokens_details']['reasoning_tokens']=41
   if mode=='cache':d['usage']['prompt_tokens_details']['cached_tokens']=101
   if mode=='charge':d['usage']['cost']=2
   if mode=='fee':d['usage']['prompt_tokens_details']['audio_tokens']=4
   self.assertEqual(b.capture(r,200,b.encoded(d),True)['state'],'unknown',mode)
 def test_refusal_truncation_reasoning_only_rejected_without_salvage(self):
  r=request()
  for mode in ('length','refusal','tool','empty'):
   d=envelope(r);m=d['choices'][0]['message']
   if mode=='length':d['choices'][0]['finish_reason']='length'
   if mode=='refusal':m['refusal']='Cannot comply'
   if mode=='tool':m['tool_calls']=[{'id':'not-requested'}]
   if mode=='empty':m['content']=''
   a=b.capture(r,200,b.encoded(d),True);self.assertEqual(a['state'],'rejected');self.assertIsNone(a['answer']);self.assertIsNotNone(a['accounting'])
 def test_timeout_429_5xx_protected_unknown(self):
  r=request()
  for status,raw,complete in [(599,b'',False),(429,b'{"error":"rate"}',True),(503,b'fail',True)]:self.assertEqual(b.capture(r,status,raw,complete)['state'],'unknown')
 def test_quote_expiry_cap_and_no_truncation(self):
  p=PROFILES[0]
  with self.assertRaises(ValueError):b.quote(p,p['expires_at'])
  with self.assertRaises(ValueError):b.compile_request(p,{'id':'x','family':'x','language':'en'},'System','a'*20000,p['observed_at'])
  r=request();d=envelope(r);d['usage']['completion_tokens']=20000;d['usage']['total_tokens']=20100;self.assertEqual(b.capture(r,200,b.encoded(d),True)['state'],'unknown')
 def test_transport_requires_claim_sends_exact_bytes_once(self):
  r=request();raw=b.encoded(envelope(r));seen=[]
  class Response:
   status=200
   def read(self,n):return raw
   def getheader(self,k):return str(len(raw))
  class Connection:
   def __init__(self,host,timeout):self.host=host
   def request(self,method,path,body,headers):
    assert headers['X-OpenRouter-Metadata']=='enabled';seen.append((self.host,method,path,body))
   def getresponse(self):return Response()
   def close(self):pass
  t=Transport(Connection,lambda:'disposable-fixture')
  with self.assertRaises(ValueError):t(r)
  t.authorize(r,{k:r[k] for k in FIELDS});self.assertEqual(t(r),(200,raw,True));self.assertEqual(seen,[('openrouter.ai','POST','/api/v1/chat/completions',b.encoded(r['body']))])
  with self.assertRaises(ValueError):t(r)
 def test_routing_metadata_is_required_and_top_provider_optional(self):
  r=request();d=envelope(r);d.pop('provider');self.assertEqual(b.capture(r,200,b.encoded(d),True)['state'],'accepted')
  d.pop('openrouter_metadata');self.assertEqual(b.capture(r,200,b.encoded(d),True)['state'],'unknown')
 def test_changed_or_multiple_routing_attempt_is_unknown(self):
  r=request()
  for mode in ('attempt','selected','provider','model','server_tool'):
   d=envelope(r);meta=d['openrouter_metadata']
   if mode=='attempt':meta['attempt']=2
   if mode=='selected':meta['endpoints']['available'][0]['selected']=False
   if mode=='provider':meta['endpoints']['available'][0]['provider']='Other'
   if mode=='model':meta['endpoints']['available'][0]['model']='Other'
   if mode=='server_tool':d['usage']['server_tool_use_details']={'tool_calls_executed':1}
   self.assertEqual(b.capture(r,200,b.encoded(d),True)['state'],'unknown',mode)
 def test_transport_timeout_never_resends(self):
  class Connection:
   def __init__(self,*args,**kwargs):pass
   def request(self,*args,**kwargs):raise TimeoutError()
   def close(self):pass
  r=request();t=Transport(Connection,lambda:'disposable-fixture');t.authorize(r,{k:r[k] for k in FIELDS})
  with self.assertRaises(TimeoutError):t(r)
  with self.assertRaises(ValueError):t(r)

 def test_wrong_nested_types_preserve_capture_without_crash(self):
  r=request()
  for field in ('prompt_tokens_details','completion_tokens_details'):
   d=envelope(r);d['usage'][field]=[1];self.assertEqual(b.capture(r,200,b.encoded(d),True)['state'],'unknown')
  d=envelope(r);d['choices'][0]['message']='invalid';self.assertEqual(b.capture(r,200,b.encoded(d),True)['state'],'rejected')

class CanonicalRegression(unittest.TestCase):
 def test_exact_alias_and_canonical_supported_without_payload_change(self):
  from companions.openrouter_candidate_v1 import bridge as old
  for p in PROFILES:
   r=request(p);self.assertEqual(r,old.compile_request(p,r['slot'],'Answer the supplied task. No tools.','Summarize the supplied facts.',p['observed_at']+1))
   for value in (r['model'],r['profile']['canonical_model']):
    d=envelope(r);d['openrouter_metadata']['endpoints']['available'][0]['model']=value
    self.assertEqual(b.capture(r,200,b.encoded(d),True)['state'],'accepted')
 def test_unpinned_revision_provider_and_top_level_model_still_block(self):
  for p in PROFILES:
   r=request(p)
   for field,value in [('model',r['profile']['canonical_model']+'-other'),('provider','unrequested')]:
    d=envelope(r);d['openrouter_metadata']['endpoints']['available'][0][field]=value
    self.assertEqual(b.capture(r,200,b.encoded(d),True)['state'],'unknown')
   d=envelope(r);d['model']=r['profile']['canonical_model'];self.assertEqual(b.capture(r,200,b.encoded(d),True)['state'],'unknown')
 def test_saved_success_recovers_offline_without_history_mutation(self):
  import base64
  from companions.openrouter_candidate_v1 import bridge as old
  w=ROOT/'work/broader-smoke-policy-v1/run';rp=w/'request-00.json';cp=w/'capture-00.json';before=[b.digest(p.read_bytes()) for p in (rp,cp)]
  r=json.loads(rp.read_text())['openrouter_request'];c=json.loads(cp.read_text())['capture'];raw=base64.b64decode(c['raw_base64'])
  self.assertEqual(old.capture(r,c['http_status'],raw,c['complete'])['state'],'unknown')
  out=b.capture(r,c['http_status'],raw,c['complete']);self.assertEqual(out['state'],'accepted');self.assertIn('24',out['answer']['text']);self.assertEqual(out['accounting']['prompt_tokens'],210);self.assertEqual(out['accounting']['completion_tokens_including_reasoning'],251)
  self.assertEqual([b.digest(p.read_bytes()) for p in (rp,cp)],before)

class DisposableStore(AuthorityCapStore):
 def verify(self):
  b.require(self.a['simulation_only'] and not self.path.resolve().is_relative_to(ROOT),'Offline transaction proof only');Bootstrap.verify(self)
class NativeProof(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.book=self.root/'book';self.now=PROFILES[0]['observed_at']+5
  locks=[self.root/'one.lock',self.root/'two.lock'];[p.touch() for p in locks]
  self.a={'simulation_only':True,'fresh_cap_micro':200000000,'prior_retained_micro':598520000,'older_separate_liabilities_usd':'81.253258','protected_files':{},'shared_lock_paths':[str(p) for p in locks],'blocked':{k:[] for k in FIELDS}}
  self.s=DisposableStore(self.book,self.a,clock=lambda:self.now)
  with self.s.lease():self.s.create()
  self.r=request();self.rows=[{**{k:self.r[k] for k in FIELDS},'quote_micro':self.r['quote_micro']}]
  self.spec={'unit':'offline-only','hold_micro':1000000,'maximum_calls':1,'started_at':self.now,'deadline':self.now+300,'window_seconds':300,'evidence_expires_at':self.now+600,'plan_sha256':b.sha(self.r),'requests_sha256':b.sha(self.rows),'charge_carry_policy_sha256':POLICY_SHA}
 def tearDown(self):self.tmp.cleanup()
 def test_atomic_admission_rollback_and_shared_exclusion(self):
  before=b.digest(self.book.read_bytes())
  def fail():raise RuntimeError()
  with self.s.lease(),self.assertRaises(RuntimeError):self.s.admit(self.spec,self.rows,before_commit=fail)
  self.assertEqual(b.digest(self.book.read_bytes()),before)
  with self.s.lease(),self.assertRaises(BlockingIOError):
   with DisposableStore(self.book,self.a,clock=lambda:self.now).lease():pass
 def test_intent_before_dispatch_unknown_is_not_resumable(self):
  with patch('socket.socket',side_effect=AssertionError('No network')),self.s.lease():
   self.s.admit(self.spec,self.rows);claim=self.s.claim(self.spec['unit']);self.assertEqual({k:claim[k] for k in FIELDS},{k:self.r[k] for k in FIELDS});snap=self.s.snapshot();self.assertEqual(snap['state']['requests'][0]['state'],'intent')
   self.s.settle(claim['id'],'unknown',None,b.sha('timeout'),usage_consistent=False)
   with self.assertRaises(ValueError):self.s.claim(self.spec['unit'])
   snap=self.s.snapshot();self.assertEqual(snap['new_held_micro'],1000000);self.assertEqual(snap['state']['requests'][0]['state'],'unknown')
  with self.s.lease(),self.assertRaises(ValueError):self.s.claim(self.spec['unit'])
 def test_cap_before_admission(self):
  spec={**self.spec,'hold_micro':200000001}
  with self.s.lease(),self.assertRaises(ValueError):self.s.admit(spec,self.rows)
 def test_previously_consumed_identity_blocks_new_unit(self):
  with self.s.lease():
   self.s.admit(self.spec,self.rows);claim=self.s.claim(self.spec['unit']);self.s.settle(claim['id'],'unknown',None,b.sha('uncertain'),usage_consistent=False)
   before=self.s.snapshot()
   with self.assertRaises(sqlite3.IntegrityError):self.s.admit({**self.spec,'unit':'second-unit'},self.rows)
   self.assertEqual(self.s.snapshot(),before)
 def test_full_raw_settlement_and_replay_provenance(self):
  r=self.r;raw=b.encoded(envelope(r));saved=b.capture(r,200,raw,True)
  with self.s.lease():
   self.s.admit(self.spec,self.rows);claim=self.s.claim(self.spec['unit']);p=self.root/'capture.json';p.write_bytes(b.encoded(saved));self.s.settle(claim['id'],saved['state'],saved['accounting']['conservative_estimate_micro'],b.digest(p.read_bytes()));self.assertIsNone(self.s.claim(self.spec['unit']));self.assertEqual(self.s.snapshot()['state']['units'][0]['state'],'closed')
  self.assertEqual(saved,b.capture(r,200,raw,True))
if __name__=='__main__':unittest.main()
