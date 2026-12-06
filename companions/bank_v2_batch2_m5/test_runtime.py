import base64,hashlib,json,tempfile,time,unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
from .runtime import Runtime,free_preflight
from .common import canonical,digest
from companions.bank_v2_m5.test_policy import plan,request
from companions.bank_v2_m5.test_contract import fixture
from companions.output_reliability_v1 import protocol as flat

class RuntimeTests(unittest.TestCase):
 def flow(self,provider='minimax'):
  packet,value=fixture();host=packet['parent']['host'];answer=host['answer'];p=plan()
  model='MiniMax-M3' if provider=='minimax' else 'judge-google'
  for s in p['slots']:
   if s['kind']=='judge' and s['provider']==provider:s['request_model']=model;s['quote_micro']=100000
  p['maximum_hold_micro']=sum(s['quote_micro']*(2 if s['kind']=='judge' else 1) for s in p['slots'])
  temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);rt=Runtime.create(Path(temp.name)/'book.sqlite',p,dict.fromkeys(('google','minimax','openrouter'),0),dict.fromkeys(('google','minimax','openrouter'),200000000));self.enterContext(rt.lease())
  with rt._transaction() as (_,state):state['meta']['admission']['fresh_prices']={'observed_at':time.time()-10,'expires_at':time.time()+1000}
  candidate=request(p,'f0-m0-en');rt.claim('f0-m0-en',candidate);rt.settle_known(candidate['id'],outcome='accepted',cost_micro=10,capture_sha256='a'*64,answer_text=answer)
  parent=flat.base.prepare(host['definition'],host['context'],answer,host['language'],host['anchor'],host['critical_definitions'],{**host['scope'],'judge':provider,'model':model});packet=flat.upgrade(parent)
  body={'model':model,'messages':[{'role':'system','content':packet['instruction']},{'role':'user','content':json.dumps(packet['payload'],ensure_ascii=False)}]};compiled={'compact_packet':packet,'body':body};sid='f0-m0-en-'+provider;r=request(p,sid,answer);raw=canonical(body)
  r.update(kind='judge',compiled_review=compiled,quote={'input_scenario_tokens':65536,'billed_output_scenario_tokens':32768,'input_rate_per_million_usd':'0.30','output_rate_per_million_usd':'1.20','conservative_reservation_scenario_usd':'0.100000'},wire_base64=base64.b64encode(raw).decode(),payload_sha256=hashlib.sha256(raw).hexdigest(),compiled_review_sha256=digest(compiled),contract_version=flat.VERSION)
  rt.claim(sid,r);return rt,p,sid,r,compiled,value
 def settle(self,rt,r,c,raw,**kw):return rt.settle_review(r['id'],c,raw,cost_micro=10,capture_sha256=hashlib.sha256(raw).hexdigest(),**kw)
 def test_both_original_flat_paths_accept_and_no_judge_bypass(self):
  for provider in ('google','minimax'):
   rt,p,sid,r,c,value=self.flow(provider)
   for outcome in ('format_reject','accepted','final_missing'):
    with self.assertRaises(ValueError):rt.settle_known(r['id'],outcome=outcome,cost_micro=10,capture_sha256='a'*64)
   receipt=self.settle(rt,r,c,canonical(value));self.assertEqual(receipt['level'],4);self.assertTrue(rt.verify()['replay_equal'])
   row=next(x for x in rt.report()['answer_inventory'] if x['answer_slot']=='f0-m0-en')
   self.assertEqual(row['judges'][provider]['accepted_review_sha256'],digest(receipt))
   self.assertEqual(row['judges'][provider]['attempts'][0]['request_sha256'],digest(r))
 def test_E8_only_decoder_reject_identical_wire_one_replacement(self):
  rt,p,sid,r,c,value=self.flow();self.assertIsNone(self.settle(rt,r,c,b'{}'));self.assertEqual(rt.snapshot()['slots'][sid]['state'],'replacement_pending')
  bad={**r,'id':digest('bad'),'replacement_of':r['id'],'wire_base64':base64.b64encode(b'changed').decode()}
  with self.assertRaises(ValueError):rt.claim(sid,bad)
  second={**r,'id':digest('E8'),'replacement_of':r['id']};rt.claim(sid,second);self.settle(rt,second,c,b'{}')
  self.assertEqual(rt.snapshot()['slots'][sid]['reason'],'residual_format_failure')
  with self.assertRaises(ValueError):rt.claim(sid,second)
  self.assertTrue(rt.verify()['hold_conservation'])
 def test_raw_binding_host_fault_and_empty_text_do_not_enable_E8(self):
  for issue in ('hash','binding','unclassified','empty'):
   rt,p,sid,r,c,value=self.flow();held=rt.report()['held_micro']
   with self.assertRaises((ValueError,RuntimeError)):
    if issue=='hash':rt.settle_review(r['id'],c,b'{}',cost_micro=10,capture_sha256='b'*64)
    elif issue=='binding':self.settle(rt,r,{**c,'body':{}},b'{}')
    elif issue=='empty':self.settle(rt,r,c,b' ')
    else:
     with patch.object(flat,'inspect',side_effect=RuntimeError('host fault')):self.settle(rt,r,c,b'{}')
   self.assertIsNone(rt.snapshot()['attempts'][r['id']]['outcome']);rt.recover_uncertain_intents();self.assertEqual(rt.report()['held_micro'],held);self.assertIn('UNKNOWN_delivery_or_accounting',rt.report()['stop_reasons'])
   with self.assertRaises(ValueError):rt.claim(sid,r)
 def capture(self,r,*,usage=True,finish='stop',text=''):
  data={'model':r['model'],'object':'chat.completion','service_tier':'standard','choices':[{'finish_reason':finish,'message':{'role':'assistant','content':text}}]}
  if usage:data['usage']={'prompt_tokens':100,'completion_tokens':40,'total_tokens':140,'completion_tokens_details':{'reasoning_tokens':10}}
  raw=canonical(data);return {'status':200,'complete':True,'raw_base64':base64.b64encode(raw).decode(),'request_id':r['id'],'payload_sha256':r['payload_sha256'],'raw_sha256':hashlib.sha256(raw).hexdigest()}
 def test_evidence_bound_empty_or_truncated_final_never_E8(self):
  for finish,text in (('stop',''),('stop','  '),('length','partial')):
   rt,p,sid,r,c,value=self.flow();cap=self.capture(r,finish=finish,text=text)
   self.assertEqual(rt.settle_native_judge_http(r['id'],cap),'final_missing');a=rt.snapshot()['attempts'][r['id']];self.assertIsNotNone(a['cost_micro']);self.assertEqual(a['http_capture_sha256'],digest(cap));self.assertEqual(rt.snapshot()['slots'][sid]['state'],'lost')
   self.assertTrue(rt.verify()['hold_conservation'])
 def test_bad_accounting_is_unknown_full_reserve(self):
  rt,p,sid,r,c,value=self.flow();held=rt.report()['held_micro'];self.assertEqual(rt.settle_native_judge_http(r['id'],self.capture(r,usage=False)),'unknown');self.assertEqual(rt.report()['held_micro'],held)
 def test_capture_and_settlement_same_transaction_before_and_after_fault(self):
  def crash():raise OSError('synthetic crash')
  rt,p,sid,r,c,value=self.flow();raw=canonical(value)
  with self.assertRaises(OSError):self.settle(rt,r,c,raw,http_capture_sha256='b'*64,accounting={'fixture':True},before_commit=crash)
  a=rt.snapshot()['attempts'][r['id']];self.assertIsNone(a['outcome']);self.assertNotIn('http_capture_sha256',a)
  with self.assertRaises(OSError):self.settle(rt,r,c,raw,http_capture_sha256='b'*64,accounting={'fixture':True},after_commit=crash)
  a=rt.snapshot()['attempts'][r['id']];self.assertEqual(a['outcome'],'accepted');self.assertEqual(a['http_capture_sha256'],'b'*64)
  with self.assertRaises(ValueError):rt.claim(sid,r)
  self.assertTrue(rt.verify()['replay_equal'])
 def test_price_expiry_before_claim_and_commit(self):
  rt,p,sid,r,c,value=self.flow();self.settle(rt,r,c,canonical(value));nextreq=request(p,'f1-m0-en')
  with patch('companions.bank_v2_batch2_m5.runtime.time.time',return_value=time.time()+2000),self.assertRaisesRegex(ValueError,'Price expired'):rt.claim('f1-m0-en',nextreq)
  now=time.time()
  with patch('companions.bank_v2_batch2_m5.runtime.time.time',side_effect=[now,now+2000]),self.assertRaisesRegex(ValueError,'Price expired'):rt.claim('f1-m0-en',nextreq)
  self.assertNotIn(nextreq['id'],rt.snapshot()['attempts'])
 def test_free_checks_all_before_consume_go_age_and_price(self):
  trace=[];go={'owner_go':True,'reviewed_seal':'synthetic','phase':'batch2_flat_fallback','go_message_at':100};price={'observed_at':100,'expires_at':200}
  free_preflight([lambda:trace.append('public price'),lambda:trace.append('credit')],price,go,lambda:150,lambda:trace.append('consume'));self.assertEqual(trace,['public price','credit','consume'])
  for now in (200,30000,99):
   with self.assertRaises(ValueError):free_preflight([],price,go,lambda:now,lambda:self.fail('consumed'))
  def fail():raise ValueError('free check')
  with self.assertRaises(ValueError):free_preflight([fail],price,go,lambda:150,lambda:self.fail('consumed'))
 def test_checkpoint_remains_score_independent(self):
  rt,p,sid,r,c,value=self.flow();state=rt.snapshot()
  for s in p['slots']:
   if s['unit']<=3:state['slots'][s['id']].update(state='accepted',level=4 if s['kind']=='judge' else None)
  state['attempts']={};self.assertEqual(Runtime._dispatch_block(state),'three_unit_collection_validity_review_required');state['meta']['checkpoint_review']={'passed':True};self.assertIsNone(Runtime._dispatch_block(state))
if __name__=='__main__':unittest.main()
