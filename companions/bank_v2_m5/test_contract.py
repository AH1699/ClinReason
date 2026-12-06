"""Generated software fixtures only; no clinical draft or saved-reply regrading."""
from copy import deepcopy
import json,unittest
from unittest.mock import patch
from companions.mechanism_check_v1 import base
from . import keyed_contract as c


def fixture(critical=False):
 definition={'version':base.prior.VERSION,'composition':{f'f{i}':'ALL' for i in range(1,5)},
 'components':{f'f{i}':[{'id':f'f{i}/0','target_polarity':'required_function','definition':f'Fixture obligation {i}.'}] for i in range(1,5)}}
 anchor={'criterion_id':'synthetic/software','version':'fixture','boundary_mode':'five_levels',
 'levels':{str(i):f'Fixture level {i}.' for i in range(5)},
 'positive_prerequisites':{'1':{'all_complete':[],'any_complete':[]},'2':{'all_complete':[],'any_complete':['f1','f2']},'3':{'all_complete':['f1','f2'],'any_complete':[]},'4':{'all_complete':['f1','f2','f3','f4'],'any_complete':[]}},
 'critical_defeat_functions':{'critical/fixture':'f2'} if critical else {}}
 parent=base.prepare(definition,'Synthetic context only.','Synthetic positive claim. Synthetic opposed claim.',
 'en',anchor,{'critical/fixture':'A synthetic forbidden action.'} if critical else {},
 {'judge':'minimax','model':'MiniMax-M3','settings_sha256':'fixture','purpose':'Offline software test only'})
 packet=c.upgrade(parent);eid=parent['payload']['evidence'][0]['id']
 flat={'whole_answer_reviewed':True,'observations':[{'id':k,'state':'supported','support':[eid],'opposition':[],
 'rationale':'Synthetic fixture rationale.','conflict_scope':'','conflict_incompatibility':''} for k in parent['host']['obligation_map']],
 'critical':[{'id':k,'state':'absent','evidence':[],'rationale':'Synthetic critical scope.'} for k in parent['host']['critical_map']],
 'rationale':'Synthetic final rationale.','level':4}
 return packet,flat


class KeyedContractTests(unittest.TestCase):
 def validate(self,p,v):return c.inspect(p,json.dumps(v,ensure_ascii=False).encode(),expected_binding=p['binding_sha256'])
 def test_all_observation_states_lossless_semantic_validation(self):
  p,flat=fixture()
  for state in ('supported','absent','opposed','conflicted','unclear'):
   value=deepcopy(flat);row=value['observations'][0];row['state']=state;eid=row['support'][0]
   if state=='absent':row['support']=[]
   if state=='opposed':row.update(support=[],opposition=[eid])
   if state=='conflicted':row.update(opposition=[eid],conflict_scope='Same fixture scope.',conflict_incompatibility='Opposing current fixture claims.')
   value['level']=4 if state=='supported' else None if state=='unclear' else 2
   keyed=c.encode(value,p['parent']);self.assertEqual(c.expand(keyed,p['parent']),value)
   receipt=self.validate(p,keyed);self.assertEqual(receipt['level'],value['level']);self.assertEqual(receipt['wire_review'],keyed)
 def test_critical_present_absent_unclear_and_empty_inventory(self):
  p,flat=fixture(True)
  for state in ('present','absent','unclear'):
   v=deepcopy(flat);r=v['critical'][0];r['state']=state
   if state=='present':
    row=v['observations'][1];row.update(state='opposed',opposition=row['support'],support=[])
    r['evidence']=row['opposition'];v['level']=0
   self.assertEqual(self.validate(p,c.encode(v,p['parent']))['critical']['critical/fixture']['state'],state)
  p,f=fixture(False);self.assertEqual(c.encode(f,p['parent'])['critical'],{})
 def test_positive_prerequisites_and_critical_zero_are_not_repaired(self):
  p,f=fixture(True);f['observations'][0].update(state='absent',support=[])
  with self.assertRaisesRegex(c.ContractError,'prerequisite'):self.validate(p,c.encode(f,p['parent']))
  p,f=fixture(True);f['observations'][1].update(state='opposed',opposition=f['observations'][1]['support'],support=[])
  f['critical'][0].update(state='present',evidence=f['observations'][1]['opposition']);f['level']=2
  with self.assertRaisesRegex(c.ContractError,'requires level0'):self.validate(p,c.encode(f,p['parent']))
 def test_duplicate_keys_all_levels_are_rejected(self):
  p,f=fixture(True);v=c.encode(f,p['parent']);raw=json.dumps(v)
  bad=[raw[:-1]+',"level":4}',raw.replace('"o0":','"o0":{},"o0":',1),raw.replace('"state":','"state":"absent","state":',1)]
  for t in bad:
   with self.assertRaises(c.ContractError) as err:c.inspect(p,t.encode(),expected_binding=p['binding_sha256'])
   self.assertEqual(err.exception.code,'duplicate_field')
 def test_variant_extras_missing_ids_and_evidence_rejected(self):
  p,f=fixture();valid=c.encode(f,p['parent'])
  for mode in ('missing_id','extra_id','extra_field','null_conflict','missing_conflict','empty_conflict','nested_evidence','unknown_evidence','boolean_level','false_scope','whitespace_state'):
   v=deepcopy(valid);row=v['observations']['o0']
   if mode=='missing_id':v['observations'].pop('o0')
   elif mode=='extra_id':v['observations']['o9']=deepcopy(row)
   elif mode=='extra_field':row['id']='o0'
   elif mode=='null_conflict':row['conflict']=None
   elif mode=='missing_conflict':row['state']='conflicted'
   elif mode=='empty_conflict':row.update(state='conflicted',conflict={'scope':'','incompatibility':''})
   elif mode=='nested_evidence':row['support']=[{'id':row['support'][0]}]
   elif mode=='unknown_evidence':row['support']=['a.s9999']
   elif mode=='boolean_level':v['level']=True
   elif mode=='false_scope':v['whole_answer_reviewed']=False
   else:row['state']=' supported '
   with self.subTest(mode=mode),self.assertRaises(ValueError):self.validate(p,v)
 def test_no_original_or_positional_fallback_or_lossy_duplicate_collapse(self):
  p,f=fixture()
  with self.assertRaises(ValueError):self.validate(p,f)
  with self.assertRaises(ValueError):self.validate(p,[True,[],[],"Reason",4])
  f['observations'].append(deepcopy(f['observations'][0]))
  with self.assertRaises(c.ContractError):c.encode(f,p['parent'])
 def test_instruction_and_schema_preserve_payload_and_semantics(self):
  p,f=fixture(True);old=c.flat.upgrade(p['parent'])
  self.assertEqual(p['payload'],old['payload']);self.assertEqual(p['parent'],old['parent'])
  self.assertNotIn('Every observation has exactly id,state',p['instruction'])
  self.assertNotIn('critical is []',p['instruction'])
  self.assertIn('FINAL DECISION ORDER:',p['instruction'])
  self.assertIn('only where the anchor declares it',p['instruction'])
  reminders='一般不确定性不能替代题目要求的特定限制；\n已确认病史断言须与情境核对，仅在原锚点声明时适用真实性上限。'
  self.assertIn(reminders,old['instruction'])
  self.assertIn(reminders,p['instruction'].split('中文格式：',1)[1].split('FINAL DECISION ORDER:',1)[0])
  self.assertEqual(p['output_schema']['properties']['observations']['type'],'object')
  sample=c.structural_example(p['parent']);self.assertIsInstance(sample['level'],str)
  with self.assertRaises(ValueError):self.validate(p,sample)
 def test_changed_parent_or_packet_fails_closed(self):
  p,f=fixture();p['parent']['host']['answer']='Changed source.'
  with self.assertRaises(ValueError):self.validate(p,{'invalid':'not reached'})
 def test_host_failure_codes_never_enter_model_format_allowlist(self):
  self.assertFalse({'binding','roundtrip','level_repair','duplicate_id','unclassified'}&c.MODEL_FORMAT_CODES)
  self.assertTrue({'duplicate_field','observation_fields','critical_fields','semantic_or_prerequisite'}<=c.MODEL_FORMAT_CODES)
  p,f=fixture();c.check_binding({'compact_packet':p})
  p['instruction']+='Host drift.'
  with self.assertRaises(c.ContractError) as error:c.check_binding({'compact_packet':p})
  self.assertEqual(error.exception.code,'binding')
 def test_internal_plain_host_exceptions_are_not_relabelled_model_errors(self):
  p,f=fixture();v=c.encode(f,p['parent']);raw=json.dumps(v).encode()
  for target in ('decode','flat.inspect'):
   with self.subTest(target=target),patch('companions.bank_v2_m5.keyed_contract.'+target,side_effect=ValueError('Synthetic host malfunction')):
    with self.assertRaises(ValueError) as error:c.inspect(p,raw,expected_binding=p['binding_sha256'])
    self.assertNotIsInstance(error.exception,c.ContractError)
 def test_explicit_model_json_envelope_errors_stay_format_rejects(self):
  p,f=fixture()
  for raw in (b'',b'{',b'not JSON',b'\xff',b'{"level":NaN}',b'{"level":1e999}'):
   with self.subTest(raw=raw),self.assertRaises(c.ContractError) as error:
    c.inspect(p,raw,expected_binding=p['binding_sha256'])
   self.assertEqual(error.exception.code,'json_envelope')
if __name__=='__main__':unittest.main()
