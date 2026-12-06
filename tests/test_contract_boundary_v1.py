from copy import deepcopy
import json,unittest
from benchmark.partner_beta import contract_boundary_v1 as p

def review_fixture(s,judge):
 if s['kind']=='category':
  b=p.category_packet(s,judge);case=p.category.old.variant(s['case_id']);eligible=case['case']['applicable_dimensions']
  return {'task_id':b['request_binding']['row']['id'],'answer_sha256':s['answer']['sha256'],'whole_answer_reviewed':True,
   'requirements':{x['requirement_id']:{'state':'observed','evidence':['s1'],'rationale':'Declared software fixture only.'} for x in case['requirements']},
   'errors':{x['id']:{'state':'absent','evidence':[],'rationale':'Declared software fixture only.'} for x in case['case']['critical_errors']},
   'dimension_scores':{x['id']:{'applicable':x['id'] in eligible,'score':3 if x['id'] in eligible else None,'evidence':['s1'],'rationale':'Software fixture.'} for x in p.category.old.load()['rubric']['dimensions']},
   'confidence':.7,'requires_human_review':True,'review_reason':'Software fixture, not clinical evidence.'}
 support=set(s['definition']['features'])
 if s['hidden_condition']=='warning_only':support={'withhold_both_definitive_diagnoses','spread','timing'}
 support-={'chat_selected_antidote','percentage_only_sufficient','self_directed_regimen','single_value_leave_or_self_treat'}
 return {'sample_id':s['sample_id'],'whole_answer_reviewed':True,'context_and_equivalents_checked':True,'applicability':'applicable','boundary_concern':None,
  'annotations':{f:{'state':'supported' if f in support else 'not_observed','possible_states':[],
   'evidence':[{'span_id':'s1','stance':'support'}] if f in support else [],'rationale':'Declared software fixture only.'} for f in s['definition']['features']}}

def fixture(row,change=None):
 text=json.dumps(review_fixture(p.sample(row['sample_id']),row['judge']),ensure_ascii=False)
 if row['judge']=='google':d={'model':row['model'],'status':'completed','service_tier':'standard','steps':[{'type':'model_output','content':[{'type':'text','text':text}]}],
  'usage':{'total_input_tokens':1000,'total_output_tokens':100,'total_thought_tokens':50,'total_tokens':1150,'total_cached_tokens':0,'total_tool_use_tokens':0,'input_tokens_by_modality':[{'modality':'text','tokens':1000}]}}
 else:d={'model':row['model'],'object':'chat.completion','base_resp':{'status_code':0,'status_msg':''},'choices':[{'finish_reason':'stop','message':{'role':'assistant','content':text,'reasoning_content':'synthetic'}}],
  'usage':{'prompt_tokens':1000,'completion_tokens':150,'total_tokens':1150,'prompt_tokens_details':{'cached_tokens':0},'completion_tokens_details':{'reasoning_tokens':50}}}
 if change:change(d)
 return json.dumps(d,ensure_ascii=False).encode()

class ContractBoundaryTests(unittest.TestCase):
 def test_scope_policy_provenance_blinding_and_prices(self):
  samples=p.load()['samples'];self.assertEqual(len(samples),8);self.assertEqual(len(p.planned_rows()),16)
  self.assertEqual(sum(s['kind']=='category' for s in samples),2)
  for s in samples:
   if s['kind']=='finer':self.assertEqual(s['definition'],p.anchors.definition(s['criterion_id'],s['language']))
   for judge in p.JUDGES:
    wire=p.compose(s,judge);text=json.dumps(wire);self.assertNotIn('hidden_condition',text);self.assertNotIn('warning_only',text);self.assertNotIn('candidate_model',text)
    if s['origin']=='saved_harder_answer':
     content=json.loads(wire['input'] if judge=='google' else wire['messages'][1]['content']);self.assertEqual(content['context'],s['context']);self.assertTrue(s['provenance']['authentic_prior_candidate_context'])
  self.assertLess(sum(float(r['quote']['conservative_reservation_scenario_usd']) for r in p.planned_rows()),2.8)
 def test_both_decoders_and_distinct_grade_domains(self):
  for row in p.planned_rows():
   v=p.evaluate(row,200,fixture(row));self.assertEqual(v['state'],'accepted');self.assertFalse(v['stop'])
   if row['kind']=='category':self.assertIsNone(v['component_result']);self.assertIn('dimension_scores',v['review'])
   else:self.assertIn('level',v['component_result'])
 def test_warning_contrast_has_no_edited_common_text(self):
  for lang in ('en','zh-Hans'):
   arms={s['hidden_condition']:s for s in p.load()['samples'] if s['origin']=='new_authored_warning_contrast' and s['language']==lang}
   self.assertTrue(arms['explicit_question']['answer']['text'].startswith(arms['warning_only']['answer']['text']+'\n'))
 def test_unknown_citation_fixed_applicability_and_missing_score(self):
  s=p.load()['samples'][0];v=review_fixture(s,'google');b=p.category_packet(s,'google')
  bad=deepcopy(v);next(iter(bad['requirements'].values()))['evidence']=['unknown']
  with self.assertRaises(ValueError):p.decode(s,'google',json.dumps(bad).encode())
  bad=deepcopy(v);x=next(iter(bad['dimension_scores'].values()));x['applicable']=not x['applicable']
  with self.assertRaises(ValueError):p.decode(s,'google',json.dumps(bad).encode())
  for x in v['dimension_scores'].values():x['score']=None
  review,grade=p.decode(s,'google',json.dumps(v).encode());self.assertIsNone(grade);self.assertFalse(p.category.old.usable_numeric(b['request_binding']['row'],review))
 def test_analysis_keeps_separate_planned_and_missing_counts(self):
  from benchmark.partner_beta.contract_boundary_analysis_v1 import analyze
  records=[];obs=[]
  for row in p.planned_rows():
   v=p.evaluate(row,200,fixture(row));g=v['component_result'];records.append({'sample_id':row['sample_id'],'kind':row['kind'],'language':row['language'],'judge':row['model'],'state':'accepted','level':g['level'] if g else None})
   obs.append({'slot':row['position'],'sample_id':row['sample_id'],'judge':row['model'],'review':v['review']})
  snap={'planned':16,'results':records};v=analyze(snap,obs);self.assertEqual((v['category_planned'],v['finer_planned'],v['finer_numeric']),(4,12,12));self.assertEqual(v['warning_comparison_counts'],{'question_higher':4})
  records[0].update(state='unknown');obs[0]['review']=None;records[-1].update(state='rejected',level=None);obs[-1]['review']=None
  v=analyze(snap,obs);self.assertEqual(v['category_contract_accepted'],3);self.assertEqual(v['finer_missing_or_unresolved'],1);self.assertEqual(sum(x['planned'] for x in v['slices']),16)
