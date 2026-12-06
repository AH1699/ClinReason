"""Fixed prospective pilot: three models, six task groups, two languages/judges."""
from pathlib import Path
from copy import deepcopy
import json
from companions.comparable_panel_v1.plan import ROOT,wire,require,sha,digest,settings,judges
WORK=ROOT/'work/knowledge-panel-v1';VERSION='knowledge-panel-v1';MATERIAL=Path(__file__).with_name('material.json')
MODELS=('gemini-3.1-flash-lite','gemini-3.6-flash','MiniMax-M3')
def material():return json.loads(MATERIAL.read_bytes())
def candidate_settings(model):
 provider='minimax' if model=='MiniMax-M3' else 'google'
 s=deepcopy(settings()[provider]);s['model']=model;return s

def build():
 m=material();candidates=[];reviews=[]
 for c in m['cases']:
  for lang in m['paired_languages']:
   for model in MODELS:
    ident='/'.join((VERSION,model,c['id'],lang));s=candidate_settings(model)
    slot={'id':ident,'family':c['id'],'group':c['group'],'language':lang,'stage':'single','dependency':None,'provider':s['provider'],'candidate_model':model,'route':'new_candidate','settings':s,'system_instruction':m['candidate_system_instruction'],'prompt':c['prompt'][lang]}
    candidates.append(slot)
    for judge in ('google','minimax'):reviews.append({'id':ident+'/'+judge,'family':c['id'],'group':c['group'],'language':lang,'stage':'single','judge':judge,'answer_slots':[ident],'criterion_ids':[c['criterion']['id']]})
 p={'version':VERSION,'material_sha256':digest(MATERIAL.read_bytes()),'candidate_slots':candidates,'review_slots':reviews,'inherited_answers':{},'maximum_new_calls':90,'maximum_new_candidate_calls':30,'maximum_new_review_calls':60,'proposed_hold_micro':20000000,'window_seconds':14400,'coverage':{'planned_criterion_judgments':60,'new_judgments':60},'operational_adoption':False,'source_templates_exposed':False,'development_design_informed_by_prior_results':True,'missing_no_refill':True,'candidate_provider_overlap_with_judge':True,'both_judges_same_single_answer_protocol':True,'historical_grades_changed':False}
 require(len(candidates)==30 and len(reviews)==60 and len(m['cases'])==5 and {c['group'] for c in m['cases']}=={'clinical_knowledge'},'Fixed balanced scope');p['plan_sha256']=sha(p);return p

def candidate_body(plan,slot,accepted):
 require(plan==build() and slot in plan['candidate_slots'] and slot['id'] not in accepted,'Exact unconsumed candidate')
 s=slot['settings']
 if slot['provider']=='google':return {'model':s['model'],'store':False,'stream':False,'service_tier':'standard','generation_config':deepcopy(s['generation_config']),'system_instruction':slot['system_instruction'],'input':slot['prompt']}
 return {'model':s['model'],'stream':False,'service_tier':'standard','messages':[{'role':'system','content':slot['system_instruction']},{'role':'user','content':slot['prompt']}],'temperature':s['temperature'],'max_completion_tokens':s['max_completion_tokens'],'thinking':deepcopy(s['thinking']),'reasoning_split':s['reasoning_split']}

def review_decision(plan,slot,accepted,outcomes):
 require(plan==build() and slot in plan['review_slots'],'Exact planned review')
 prior={s['id'] for s in plan['review_slots'][:plan['review_slots'].index(slot)]}
 require(len({r['slot_id'] for r in outcomes})==len(outcomes) and all(r['slot_id'] in prior for r in outcomes),'Prior outcomes only')
 if any(r['state'] in ('delivery_uncertain','usage_inconsistent','unexpected_fees','complete_overload_charge_unknown') for r in outcomes):return 'stop_unit'
 if any(i not in accepted for i in slot['answer_slots']):return 'skip_missing_dependency_no_refill'
 for ident in slot['answer_slots']:
  a=accepted[ident];s=next(x for x in plan['candidate_slots'] if x['id']==ident)
  require(a['state']=='accepted' and a['slot_id']==ident and a['answer_sha256']==digest(a['text'].encode()) and all(a[k]==s[k] for k in ('family','language','stage','candidate_model')),'Exact lineage')
 return 'eligible_pending_native_guards'
