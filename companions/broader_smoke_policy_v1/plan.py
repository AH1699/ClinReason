"""One prospective unscored five-profile EN/ZH smoke, never a benchmark row."""
from pathlib import Path
import json
from decimal import Decimal
from companions.comparable_panel_v1.plan import ROOT,judges,wire,require,sha,digest
from companions.openrouter_candidate_v1 import bridge as router,native_candidate
VERSION='broader-smoke-policy-v1';WORK=ROOT/'work/broader-smoke-policy-v1'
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
 origin=ROOT/'work/broader-smoke-v1';c=json.loads((origin/'CLOSEOUT.json').read_bytes());v=json.loads((origin/'VERIFICATION.json').read_bytes())
 require(v['closed_replay_equal'] and v['result_sha256']==digest((origin/'CLOSEOUT.json').read_bytes()),'Verified origin required')
 require(c['request_outcomes']=={'accepted':4,'unknown':1,'not_dispatched':25} and len(c['accepted_answers'])==4,'Exact preserved stopped smoke')
 inherited=c['accepted_answers']
 for ident,a in inherited.items():
  require(a['candidate_model'] in ('gemini-3.6-flash','gemini-3.8-flash') and digest(a['text'].encode())==a['answer_sha256'],'Exact saved native answer')
  for j in ('google','minimax'):reviews.append({'id':VERSION+'/inherited/'+ident+'/'+j,'family':a['family'],'group':'pipeline_smoke','language':a['language'],'stage':'single','judge':j,'answer_slots':[ident],'criterion_ids':['smoke/integrated'],'material_source':'origin'})
 for p in profiles():
  if 'provider_slug' not in p:continue
  for lang in ('en','zh-Hans'):
   ident=VERSION+'/'+p['model']+'/'+lang
   s={'id':ident,'family':'broader-policy-connectivity-smoke','group':'pipeline_smoke','language':lang,'stage':'single','dependency':None,'provider':'openrouter','candidate_model':p['model'],'profile':p,'prompt':m['prompts'][lang],'system_instruction':m['system']};candidates.append(s)
   for j in ('google','minimax'):reviews.append({'id':ident+'/'+j,'family':s['family'],'group':s['group'],'language':lang,'stage':'single','judge':j,'answer_slots':[ident],'criterion_ids':['smoke/integrated'],'material_source':'current'})
 p={'version':VERSION,'candidate_slots':candidates,'review_slots':reviews,'inherited_answers':inherited,'maximum_new_calls':26,'maximum_new_candidate_calls':6,'maximum_new_review_calls':20,'proposed_hold_micro':6000000,'window_seconds':14400,'coverage':{'planned_criterion_judgments':20,'new_judgments':20},'material_sha256':sha(m),'origin_material_sha256':digest((origin/'MATERIAL.json').read_bytes()),'owner_scope_sha256':digest((WORK/'OWNER_SCOPE.json').read_bytes()),'not_scored_benchmark':True}
 require(len(candidates)==6 and len(reviews)==20,'Fixed three-profile retest plus saved native answers');p['plan_sha256']=sha(p);return p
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
