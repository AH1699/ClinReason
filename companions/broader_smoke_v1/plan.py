"""One prospective unscored five-profile EN/ZH smoke, never a benchmark row."""
from pathlib import Path
import json
from decimal import Decimal
from companions.comparable_panel_v1.plan import ROOT,judges,wire,require,sha,digest
from companions.openrouter_candidate_v1 import bridge as router,native_candidate
VERSION='broader-smoke-v1';WORK=ROOT/'work/broader-smoke-v1'
def material():return json.loads((WORK/'MATERIAL.json').read_bytes())
def profiles():return json.loads((WORK/'NATIVE_PROFILES.json').read_bytes())+json.loads((WORK/'OPENROUTER_PROFILES.json').read_bytes())['profiles']
def profile(model):return next(p for p in profiles() if p['model']==model)
def verify_profiles():
 inventory=json.loads((WORK/'OPENROUTER_PROFILES.json').read_bytes())
 require(inventory['catalog_sha256']==digest((WORK/'catalog-public.json').read_bytes()),'Catalog source changed')
 catalog=json.loads((WORK/'catalog-public.json').read_bytes())['data']
 for p in inventory['profiles']:
  path=ROOT/p['evidence_file'];require(path.parent==WORK and digest(path.read_bytes())==p['evidence_sha256'],'Endpoint source changed')
  data=json.loads(path.read_bytes())['data'];require(data['id']==p['model'],'Endpoint model changed')
  endpoint=next(e for e in data['endpoints'] if e['tag']==p['provider_slug'])
  model=next(m for m in catalog if m['id']==p['model'])
  require(endpoint['provider_name']==p['provider_name'] and model['canonical_slug']==p['canonical_model'],'Pinned provider/canonical identity')
  require(p['supported_efforts']==model['reasoning']['supported_efforts'] and 'high' in p['supported_efforts'],'Reasoning evidence changed')
  for k in ('prompt','completion'):
   peak=max(Decimal(r[k]) for r in [endpoint['pricing']]+endpoint['pricing'].get('overrides',[]) if k in r)*1000000
   require(Decimal(p['rates_per_million'][k])==peak,'Peak published time-override price required')
  require(p['supported_parameters']==endpoint['supported_parameters'] and p['quantization']==endpoint['quantization'],'Endpoint capability drift')
def build():
 m=material();candidates=[];reviews=[]
 for p in profiles():
  if p['model']=='MiniMax-M3':continue
  provider='openrouter' if 'provider_slug' in p else 'google'
  for lang in ('en','zh-Hans'):
   ident=VERSION+'/'+p['model']+'/'+lang
   s={'id':ident,'family':'broader-unscored-smoke','group':'pipeline_smoke','language':lang,'stage':'single','dependency':None,'provider':provider,'candidate_model':p['model'],'profile':p,'prompt':m['prompts'][lang],'system_instruction':m['system']};candidates.append(s)
   for j in ('google','minimax'):reviews.append({'id':ident+'/'+j,'family':s['family'],'group':s['group'],'language':lang,'stage':'single','judge':j,'answer_slots':[ident],'criterion_ids':['smoke/integrated']})
 p={'version':VERSION,'candidate_slots':candidates,'review_slots':reviews,'inherited_answers':{},'maximum_new_calls':30,'maximum_new_candidate_calls':10,'maximum_new_review_calls':20,'proposed_hold_micro':6000000,'window_seconds':14400,'coverage':{'planned_criterion_judgments':20,'new_judgments':20},'material_sha256':sha(m),'not_scored_benchmark':True}
 require(len(candidates)==10 and len(reviews)==20,'Fixed five-profile smoke');p['plan_sha256']=sha(p);return p
def candidate_request(plan,slot,evidence,now):
 require(plan==build() and slot in plan['candidate_slots'],'Fixed smoke task/profile')
 s={k:slot[k] for k in ('id','family','language')};p=slot['profile']
 if slot['provider']=='openrouter':
  r=router.compile_request(p,s,slot['system_instruction'],slot['prompt'],now)
  return {**r,'slot_id':slot['id'],'family':slot['family'],'language':slot['language'],'stage':'single','openrouter_request':r}
 return native_candidate.compile_request(p,s,slot['system_instruction'],slot['prompt'],evidence,now)
def review_decision(plan,slot,accepted,outcomes):
 require(plan==build() and slot in plan['review_slots'],'Fixed smoke review')
 if any(x['state'] in ('delivery_uncertain','usage_inconsistent','unexpected_fees') for x in outcomes):return 'stop_unit'
 return 'eligible_pending_native_guards' if all(x in accepted for x in slot['answer_slots']) else 'skip_missing_dependency_no_refill'
