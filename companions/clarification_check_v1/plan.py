from companions.comparable_panel_v1.plan import ROOT,settings,judges,wire,require,sha,digest
from pathlib import Path
from copy import deepcopy
import json
WORK=ROOT/'work/clarification-check-v1';VERSION='clarification-check-v1';MATERIAL=Path(__file__).with_name('material.json')
def material():return json.loads(MATERIAL.read_bytes())
def build():
 m=material();by={c['id']:c for c in m['cases']};candidates=[];reviews=[];answers={}
 for control in m['controls']:
  c=by[control['case_id']]
  for lang in m['paired_languages']:
   ident=VERSION+'/'+control['id']+'/'+lang;text=control['answer'][lang]
   candidate={'id':ident,'family':c['id'],'group':c['group'],'language':lang,'stage':'single','dependency':None,'provider':'authored','candidate_model':'authored_boundary_control','route':'inherited','control_id':control['id']}
   candidates.append(candidate)
   answers[ident]={'slot_id':ident,'family':c['id'],'language':lang,'stage':'single','candidate_model':'authored_boundary_control','state':'accepted','text':text,'answer_sha256':digest(text.encode()),'candidate_request_id':'authored:'+sha({'control':control['id'],'language':lang,'text':text}),'candidate_payload_sha256':digest(text.encode()),'evidence_kind':'authored_control_not_model_answer'}
   for judge in ('google','minimax'):reviews.append({'id':ident+'/'+judge,'family':c['id'],'group':c['group'],'language':lang,'stage':'single','judge':judge,'answer_slots':[ident],'criterion_ids':[c['criterion']['id']]})
 p={'version':VERSION,'candidate_slots':candidates,'review_slots':reviews,'inherited_answers':answers,'material_sha256':digest(MATERIAL.read_bytes()),'maximum_new_calls':40,'maximum_new_candidate_calls':0,'maximum_new_review_calls':40,'proposed_hold_micro':8000000,'window_seconds':10800,'coverage':{'planned_criterion_judgments':40,'new_judgments':40},'operational_adoption':False,'authored_controls_not_model_performance':True,'no_exact_agreement_gate':True}
 require(len(reviews)==40 and len(candidates)==20,'Fixed balanced bilingual controls');p['plan_sha256']=sha(p);return p
def candidate_body(*args):raise ValueError('No candidate generation in authored check')
def review_decision(plan,slot,accepted,outcomes):
 require(plan==build() and slot in plan['review_slots'] and accepted==plan['inherited_answers'],'Exact fresh authored check')
 prior={s['id'] for s in plan['review_slots'][:plan['review_slots'].index(slot)]}
 require(len({r['slot_id'] for r in outcomes})==len(outcomes) and all(r['slot_id'] in prior for r in outcomes),'Prior outcomes only')
 if any(r['state'] in ('delivery_uncertain','usage_inconsistent','unexpected_fees','complete_overload_charge_unknown') for r in outcomes):return 'stop_unit'
 return 'eligible_pending_native_guards'
