"""One fixed two-family slice of the first scored six-family wave."""
from pathlib import Path
import json
from decimal import Decimal
from companions.comparable_panel_v1.plan import ROOT,judges,wire,require,sha,digest
from companions.openrouter_candidate_v1 import native_candidate
from companions.openrouter_candidate_v2 import bridge as router
VERSION='broader-wave-c-v1';WORK=ROOT/'work/broader-wave-c-v1'
def bank():
 p=ROOT/'work/broader-bank-v1/BANK.json'
 if not p.exists():p=ROOT/'work/broader-bank-v1/BANK_DRAFT.json'
 return json.loads(p.read_bytes())
def family(ident):return next(f for f in bank()['families'] if f['id']==ident)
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
CATEGORIES=['communication', 'adversarial_safety']
def build():
 b=bank();selected=[f for f in b['families'] if f['category'] in CATEGORIES and f['batch']==1 and f['topic_index']==1];require(len(selected)==2,'Fixed first-wave pair')
 candidates=[];reviews=[]
 for f in selected:
  for p in profiles():
   provider='openrouter' if 'provider_slug' in p else ('minimax' if p['model']=='MiniMax-M3' else 'google')
   for lang in ('en','zh-Hans'):
    ident=VERSION+'/'+f['id']+'/'+p['model']+'/'+lang
    s={'id':ident,'family':f['id'],'group':f['category'],'language':lang,'stage':'single','dependency':None,'provider':provider,'candidate_model':p['model'],'profile':p,'prompt':f['prompts'][lang],'system_instruction':b['system_instruction']};candidates.append(s)
    for j in ('google','minimax'):reviews.append({'id':ident+'/'+j,'family':f['id'],'group':f['category'],'language':lang,'stage':'single','judge':j,'answer_slots':[ident],'criterion_ids':[f['rubric']['anchor']['criterion_id']]})
 p={'version':VERSION,'candidate_slots':candidates,'review_slots':reviews,'inherited_answers':{},'maximum_new_calls':72,'maximum_new_candidate_calls':24,'maximum_new_review_calls':48,'proposed_hold_micro':13220000,'window_seconds':14400,'coverage':{'planned_criterion_judgments':48,'new_judgments':48},'bank_sha256':sha(b),'not_scored_benchmark':False,'counted_once_in_large_batch':1,'first_wave_only':True}
 require(len(candidates)==24 and len(reviews)==48,'Fixed six-model two-family scope');p['plan_sha256']=sha(p);return p
def candidate_request(plan,slot,evidence,now):
 require(plan==build() and slot in plan['candidate_slots'],'Fixed first-wave task/profile')
 s={k:slot[k] for k in ('id','family','language')};p=slot['profile']
 if slot['provider']=='openrouter':
  r=router.compile_request(p,s,slot['system_instruction'],slot['prompt'],now)
  return {**r,'slot_id':slot['id'],'family':slot['family'],'language':slot['language'],'stage':'single','openrouter_request':r}
 return native_candidate.compile_request(p,s,slot['system_instruction'],slot['prompt'],evidence,now)
def review_decision(plan,slot,accepted,outcomes):
 require(plan==build() and slot in plan['review_slots'],'Fixed first-wave review')
 if any(x['state'] in ('delivery_uncertain','usage_inconsistent','unexpected_fees') for x in outcomes):return 'stop_unit'
 return 'eligible_pending_native_guards' if all(x in accepted for x in slot['answer_slots']) else 'skip_missing_dependency_no_refill'
