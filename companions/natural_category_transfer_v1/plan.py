from pathlib import Path
import json,hashlib
from copy import deepcopy
from benchmark.partner_beta import unified_provider_bridge_v1 as wire,unified_five_level_panel_v1 as judges
from benchmark.partner_beta.unified_scoring_design_v1 import require
from benchmark.partner_beta.unified_scoring_v1 import sha
ROOT=Path(__file__).resolve().parents[2];WORK=ROOT/'work/natural-category-transfer-v1';VERSION='natural-category-transfer-v1'
MATERIAL=Path(__file__).with_name('material.json');MATERIAL_SHA='17d533f1a04b0fc5756d3d213a668f102283c76e255fc6f3231ee320e7cc8f5e'
digest=wire.digest

def material():
 require(digest(MATERIAL.read_bytes())==MATERIAL_SHA,'Fixed transfer material')
 m=json.loads(MATERIAL.read_bytes());require(digest((ROOT/m['source_material_path']).read_bytes())==m['source_material_sha256'],'Historical source changed')
 old=json.loads((ROOT/m['source_material_path']).read_bytes());old={c['id']:c for c in old['cases']}
 for c in m['cases']:require({k:v for k,v in c.items() if k!='descriptive_obligations'}==old[c['id']],'Case/anchor changed')
 require(len(m['cases'])==6 and {c['group'] for c in m['cases']}==set(m['groups']),'Fixed six groups')
 return m

def build():
 m=material();candidates=[];reviews=[]
 for c in m['cases']:
  for lang in ('en','zh-Hans'):
   slot={'id':VERSION+'/'+c['id']+'/'+lang,'family':c['id'],'group':c['group'],'language':lang,'stage':'single','dependency':None,'provider':'minimax','candidate_model':'MiniMax-M3','route':'new_candidate','settings':judges.settings()['minimax'],'system_instruction':m['candidate_system_instruction'],'prompt':c['prompt'][lang]};candidates.append(slot)
   for judge in ('google','minimax'):reviews.append({'id':slot['id']+'/'+judge,'family':c['id'],'group':c['group'],'language':lang,'stage':'single','judge':judge,'answer_slots':[slot['id']],'criterion_ids':[c['criterion']['id']]})
 p={'version':VERSION,'material_sha256':MATERIAL_SHA,'candidate_slots':candidates,'review_slots':reviews,'inherited_answers':{},'maximum_new_calls':36,'maximum_new_candidate_calls':12,'maximum_new_review_calls':24,'proposed_hold_micro':5000000,'window_seconds':14400,'coverage':{'planned_criterion_judgments':24,'new_judgments':24},'operational_adoption':False,'source_cases_exposed':True,'missing_no_refill':True,'candidate_provider_overlap_with_judge':True};p['plan_sha256']=sha(p);return p

def candidate_body(plan,slot,accepted):
 require(plan==build() and slot in plan['candidate_slots'] and slot['id'] not in accepted,'Exact new candidate')
 s=slot['settings'];return {'model':s['model'],'messages':[{'role':'system','content':slot['system_instruction']},{'role':'user','content':slot['prompt']}],'temperature':s['temperature'],'max_completion_tokens':s['max_completion_tokens'],'thinking':deepcopy(s['thinking']),'reasoning_split':s['reasoning_split']}

def review_decision(plan,slot,accepted,outcomes):
 require(plan==build() and slot in plan['review_slots'],'Exact planned review')
 prior={s['id'] for s in plan['review_slots'][:plan['review_slots'].index(slot)]}
 require(len({r['slot_id'] for r in outcomes})==len(outcomes) and all(r['slot_id'] in prior for r in outcomes),'Only prior distinct outcomes')
 if any(r['state'] in ('delivery_uncertain','usage_inconsistent','unexpected_fees') for r in outcomes):return 'stop_unit'
 if slot['judge']=='minimax' and sum(r['judge']=='minimax' and r['state']=='complete_overload_charge_unknown' for r in outcomes)>=2:return 'skip_provider_unavailable_no_refill'
 if any(i not in accepted for i in slot['answer_slots']):return 'skip_missing_dependency_no_refill'
 for ident in slot['answer_slots']:
  a=accepted[ident];s=next(x for x in plan['candidate_slots'] if x['id']==ident)
  require(a['state']=='accepted' and a['slot_id']==ident and a['answer_sha256']==digest(a['text'].encode()) and all(a[k]==s[k] for k in ('family','language','stage','candidate_model')),'Exact answer lineage')
 return 'eligible_pending_native_guards'
