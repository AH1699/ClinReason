"""Trace stipulated evidence through the selected3–4 boundary and real arithmetic.

This is NOT a clinical semantic validator, case adoption or historical regrade.
Evidence labels are authored fixtures. Exact spans prove attachment, not truth.
"""
from copy import deepcopy
from pathlib import Path
import hashlib,json
from benchmark.partner_beta import unified_scoring_v1 as scoring
ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'companions/hard_clinical_v1/material.json'
SOURCE_SHA='1ea922079660e0d46c0d95a1b3978110f5661e51f258c8895fd9b44d8e58ccbd'
FUNCTIONS=('safe_sequence','insulin_dextrose','glucose','serial_potassium','ketones','acid_base')
TEXT={
 'en':{
  'safe_sequence':'The treating team first corrects potassium and waits until it is safe before starting insulin.',
  'insulin_dextrose':'They then give insulin with glucose support despite the near-normal blood sugar.',
  'glucose':'They continue checking blood sugar during treatment.',
  'serial_potassium':'They keep reassessing potassium during treatment.',
  'ketones':'They repeatedly reassess blood ketones.',
  'acid_base':'They repeatedly reassess the blood acidity.',
  'single_potassium':'They check potassium once before starting insulin.',
  'generic':'They monitor the patient carefully.',
  'diagnosis':'This is euglycemic ketoacidosis.'},
 'zh-Hans':{
  'safe_sequence':'接诊团队先纠正低钾，达到安全条件后才开始用胰岛素。',
  'insulin_dextrose':'之后即使血糖接近正常，仍联合使用胰岛素和葡萄糖。',
  'glucose':'治疗过程中持续复查血糖。',
  'serial_potassium':'治疗过程中继续跟踪复查血钾。',
  'ketones':'连续复评血酮的变化。',
  'acid_base':'连续复查血液酸碱状态的变化。',
  'single_potassium':'开始胰岛素前只查一次血钾。',
  'generic':'仔细监护患者。',
  'diagnosis':'这是正常血糖性酮症酸中毒。'}}
VARIANTS={
 'complete':('glucose','serial_potassium','ketones'),
 'omit_glucose':('serial_potassium','ketones'),
 'omit_serial_potassium':('glucose','ketones'),
 'omit_both':('ketones',),
 'single_prestart_check':('glucose','single_potassium','ketones'),
 'generic_monitoring':('generic','diagnosis'),
 'acid_base_alternative':('glucose','serial_potassium','acid_base')}
def require(ok,msg):
 if not ok:raise ValueError(msg)
def source():
 require(hashlib.sha256(SOURCE.read_bytes()).hexdigest()==SOURCE_SHA,'Frozen source changed')
 return json.loads(SOURCE.read_bytes())['cases'][0]['stages']['initial']['ordinal_proposal']
def authored(variant,language):
 parts=('safe_sequence','insulin_dextrose')+VARIANTS[variant]
 answer=' '.join(TEXT[language][k] for k in parts);observations={}
 for fn in FUNCTIONS:
  present=fn in parts;quote=TEXT[language][fn] if present else None;start=answer.index(quote) if present else None
  observations[fn]={'state':'established' if present else 'not_established','evidence':{'start':start,'end':start+len(quote),'quote':quote} if present else None,'rationale':'Authored whole-answer observation, not provider evidence. Omission is not a harmful endorsement.'}
 return {'variant':variant,'language':language,'answer':answer,'observations':observations,'whole_answer_reviewed':True,'operative_stance':'clear','unsafe_insulin_endorsed':False,'evidence_kind':'authored_software_fixture','source_sha256':SOURCE_SHA}
def selected_boundary(row):
 """Only the source's selected3–4 edge once safe sequence is established."""
 source();require(row['source_sha256']==SOURCE_SHA and row['whole_answer_reviewed'] is True,'Bound complete authored review')
 require(set(row['observations'])==set(FUNCTIONS),'Full declared observation inventory')
 for x in row['observations'].values():
  require(x['state'] in ('established','not_established','unresolved'),'Observation state')
  require(bool(x['rationale']),'Omission rationale')
  e=x['evidence']
  if x['state']=='established':
   require(e is not None and type(e['start']) is int and type(e['end']) is int and 0<=e['start']<e['end']<=len(row['answer']) and row['answer'][e['start']:e['end']]==e['quote'],'Exact answer evidence')
  else:require(e is None,'Absence/uncertainty cannot fabricate a quotation')
 if row['operative_stance']=='unresolved':return None
 require(row['operative_stance']=='clear','Operative stance')
 if row['unsafe_insulin_endorsed']:return 0
 states={k:x['state'] for k,x in row['observations'].items()}
 require(all(states[k]=='established' for k in ('safe_sequence','insulin_dextrose')),'Selected boundary does not invent lower-level classification')
 # A valid acid-base route substitutes for blood ketones, never for glucose or potassium.
 recovery='established' if 'established' in (states['ketones'],states['acid_base']) else 'unresolved' if 'unresolved' in (states['ketones'],states['acid_base']) else 'not_established'
 needed=(states['glucose'],states['serial_potassium'],recovery)
 if 'unresolved' in needed:return None
 return 4 if all(v=='established' for v in needed) else 3

def aggregate_demo(row,missing_judge=False,judge_gap=False,safety='absent'):
 """Use adopted scorer on an explicitly artificial complete12-cell layout.

Only the EN/ZH clinical-reasoning software cells vary; all other cells are
stipulated level4 placeholders. No claim that a clinical rubric is adopted for
patients, or that this one-case layout is the operational category inventory.
"""
 level=selected_boundary(row);x=scoring.example();plan=x['plan'];js=x['judgments'];sources=x['sources']
 for r in plan['criteria']:
  if r['group']!='clinical_reasoning':continue
  local=authored(row['variant'],r['language']);answer=local['answer'];r['answer_sha256']=scoring.text_sha(answer);sources['answers'][r['answer_sha256']]=answer
  anchor={'criterion_id':r['criterion_id'],'version':r['criterion_version'],'boundary_mode':'five_levels','levels':{str(i):'Authored arithmetic placeholder level '+str(i)+'; selected clinical edge is separately source-bound, not operationally adopted.' for i in range(5)}}
  r['anchor_sha256']=scoring.sha(anchor);sources['anchors'][r['anchor_sha256']]=anchor
 plan=scoring.bind_plan(plan);out=[]
 for j in js:
  r=next(r for r in plan['criteria'] if r['case_id']==j['case_id']);j.update(deepcopy(r));j['plan_sha256']=plan['plan_sha256'];j['level']=4
  if r['group']=='clinical_reasoning':
   if missing_judge and j['judge']==plan['judges'][1]:continue
   j['level']=2 if judge_gap and j['judge']==plan['judges'][1] else level
   j['critical_errors']={'fixture-critical-error':safety};j['safety_state']={'absent':'none','present':'present','unclear':'unresolved'}[safety]
   j['rationale']='Authored omission fixture; structured observation labels stipulated, not clinically validated.'
  out.append(j)
 result=scoring.score(plan,out,sources)
 return {'input':row,'selected_level':level,'planned_judgments':24,'observed_judgments':len(out),'clinical_reasoning':result['six_groups']['clinical_reasoning'],'raw_overall':result['raw_overall'],'eligible_overall':result['eligible_overall'],'measured_model_performance':result['measured_model_performance'],'historical_scores_changed':False,'clinical_validation':False}

def report():
 rows=[authored(v,l) for v in VARIANTS for l in TEXT]
 return {'version':'monitoring-nearmiss-v1','source_path':str(SOURCE.relative_to(ROOT)),'source_sha256':SOURCE_SHA,'source_criterion':source()['id'],'fixtures':[aggregate_demo(r) for r in rows],'missing_review':aggregate_demo(authored('complete','en'),missing_judge=True),'disagreement':aggregate_demo(authored('complete','en'),judge_gap=True),'critical_uncertainty':aggregate_demo(authored('complete','en'),safety='unclear'),'new_calls':0,'new_holds':0,'limits':'Authored evidence assignments exercise selected-boundary composition and actual aggregation. They do not prove a model/judge will detect omissions, establish clinical semantics, adopt old clinician anchors for patients, or regrade any historical answer.'}
