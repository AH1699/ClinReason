from pathlib import Path
import json
from copy import deepcopy
from benchmark.partner_beta import unified_provider_bridge_v1 as wire,unified_five_level_panel_v1 as original_judges
from benchmark.partner_beta.unified_scoring_design_v1 import require
from benchmark.partner_beta.unified_scoring_v1 import sha
ROOT=Path(__file__).resolve().parents[2];WORK=ROOT/'work/comparable-panel-v1';VERSION='comparable-panel-v1';MATERIAL=Path(__file__).with_name('material.json');digest=wire.digest
MODELS=('gemini-3.1-flash-lite','gemini-3.6-flash','MiniMax-M3')
def settings():
 s=original_judges.settings();s['google']['model']='gemini-4-argon';return s
class judges:
 settings=staticmethod(settings)
def material():
 m=json.loads(MATERIAL.read_bytes());old=json.loads((ROOT/m['source_material_path']).read_bytes());old={c['id']:c for c in old['cases']}
 require(digest((ROOT/m['source_material_path']).read_bytes())==m['source_material_sha256'],'Historical source changed')
 for c in m['cases']:require({k:v for k,v in c.items() if k!='descriptive_obligations'}==old[c['id']],'Original rubric/case changed')
 return m

def build():
 m=material();generation={s['id']:s for s in json.loads((ROOT/'work/common-category-v2/DESIGN.json').read_bytes())['candidate_slots']};inherited=json.loads((WORK/'INHERITED_ANSWERS.json').read_bytes());candidates=[];reviews=[]
 for c in m['cases']:
  for lang in ('en','zh-Hans'):
   for model in MODELS:
    matches=[a for a in inherited.values() if (a['family'],a['language'],a['candidate_model'])==(c['id'],lang,model)];require(len(matches)<=1,'Duplicate source answer')
    ident=matches[0]['slot_id'] if matches else VERSION+'/'+model+'/'+c['id']+'/'+lang
    require(matches or model=='MiniMax-M3','Only8 confirmed new MiniMax candidate slots')
    slot={'id':ident,'family':c['id'],'group':c['group'],'language':lang,'stage':'single','dependency':None,'provider':'minimax' if model=='MiniMax-M3' else 'google','candidate_model':model,'route':'inherited' if matches else 'new_candidate','settings':settings()['minimax'] if model=='MiniMax-M3' else {'source_generation_settings':'work/common-category-v2/DESIGN.json'},'system_instruction':m['candidate_system_instruction'],'prompt':c['prompt'][lang]}
    if model!='MiniMax-M3':
     g=generation[ident];require(g['user_messages']==[{'role':'user','content':slot['prompt']}],'Original generation prompt match');slot['settings']=g['settings'];slot['system_instruction']=g['system_instruction']
    slot['generation_source']='work/common-category-v2/DESIGN.json' if model!='MiniMax-M3' else 'work/natural-category-transfer-v1/DESIGN.json' if matches else 'new_fixed_minimax_profile'
    candidates.append(slot)
    for judge in ('google','minimax'):
     # Existing MiniMax answer/rubric reviews, accepted or rejected, remain consumed.
     if judge=='minimax' and matches:continue
     reviews.append({'id':VERSION+'/'+model+'/'+c['id']+'/'+lang+'/'+judge,'family':c['id'],'group':c['group'],'language':lang,'stage':'single','judge':judge,'answer_slots':[ident],'criterion_ids':[c['criterion']['id']]})
 p={'version':VERSION,'material_sha256':digest(MATERIAL.read_bytes()),'candidate_slots':candidates,'review_slots':reviews,'inherited_answers':inherited,'maximum_new_calls':76,'maximum_new_candidate_calls':8,'maximum_new_review_calls':68,'proposed_hold_micro':25000000,'window_seconds':28800,'coverage':{'planned_criterion_judgments':120,'new_judgments':68},'operational_adoption':False,'source_cases_exposed':True,'missing_no_refill':True,'candidate_provider_overlap_with_judge':True,'first_slot_compatibility_stop_on_failure':True,'secondary_common_availability_families':json.loads((WORK/'SELECTION.json').read_bytes())['common_availability_families']}
 require(len(candidates)==60 and len(reviews)==68 and len(inherited)==52,'Fixed cohort');p['plan_sha256']=sha(p);return p

def candidate_body(plan,slot,accepted):
 require(plan==build() and slot in plan['candidate_slots'] and slot['id'] not in accepted,'Exact new candidate')
 s=slot['settings'];return {'model':s['model'],'messages':[{'role':'system','content':slot['system_instruction']},{'role':'user','content':slot['prompt']}],'temperature':s['temperature'],'max_completion_tokens':s['max_completion_tokens'],'thinking':deepcopy(s['thinking']),'reasoning_split':s['reasoning_split']}

def review_decision(plan,slot,accepted,outcomes):
 require(plan==build() and slot in plan['review_slots'],'Exact planned review')
 prior={s['id'] for s in plan['review_slots'][:plan['review_slots'].index(slot)]}
 require(len({r['slot_id'] for r in outcomes})==len(outcomes) and all(r['slot_id'] in prior for r in outcomes),'Only prior outcomes')
 if any(r['state'] in ('delivery_uncertain','usage_inconsistent','unexpected_fees') for r in outcomes):return 'stop_unit'
 if slot['judge']=='minimax' and sum(r['judge']=='minimax' and r['state']=='complete_overload_charge_unknown' for r in outcomes)>=2:return 'skip_provider_unavailable_no_refill'
 if any(i not in accepted for i in slot['answer_slots']):return 'skip_missing_dependency_no_refill'
 for ident in slot['answer_slots']:
  a=accepted[ident];s=next(x for x in plan['candidate_slots'] if x['id']==ident)
  require(a['state']=='accepted' and a['slot_id']==ident and a['answer_sha256']==digest(a['text'].encode()) and all(a[k]==s[k] for k in ('family','language','stage','candidate_model')),'Exact lineage')
 return 'eligible_pending_native_guards'
