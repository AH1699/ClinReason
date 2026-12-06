"""Future free preflight only. Network occurs only when explicitly called by launch."""
import json,subprocess,time,hashlib
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from .common import *
from . import releases
from .native import validate_plan,allocations
from .prices import bind
from companions.bank_v2_m5 import release_registry as registry
from companions.bank_v2_pilot_c2.preflight import observe_router_credit,guard as credit_guard

URLS={'google-pricing.txt':'https://aistudio.google.com/docs/pricing','minimax-pricing.txt':'https://platform.minimax.io/docs/pricing/overview','catalog.json':'https://openrouter.ai/api/v1/models','opus.json':'https://openrouter.ai/api/v1/models/anthropic/claude-opus-5.5/endpoints','deepseek.json':'https://openrouter.ai/api/v1/models/deepseek/deepseek-v4-pro-0813/endpoints','glm.json':'https://openrouter.ai/api/v1/models/z-ai/glm-5.3-flash/endpoints','ling.json':'https://openrouter.ai/api/v1/models/inclusionai/ling-3.1-flash/endpoints'}

def observe_prices(directory):
 directory=Path(directory);directory.mkdir(parents=True,exist_ok=False)
 def fetch(pair):
  name,url=pair;at=time.time();r=subprocess.run(['curl','--fail','--location','--max-time','45','--silent','--show-error',url],capture_output=True,timeout=50)
  with (directory/name).open('xb') as f:f.write(r.stdout)
  row={'url':url,'observed_at':at,'exit_code':r.returncode,'sha256':hashlib.sha256(r.stdout).hexdigest(),'bytes':len(r.stdout)}
  save(directory/(name+'.fetch.json'),row)
  require(r.returncode==0,'Public price GET failed:'+name)
  if name.endswith('.json'):json.loads(r.stdout)
  return name,row
 with ThreadPoolExecutor(max_workers=7) as pool:rows=dict(pool.map(fetch,URLS.items()))
 save(directory/'PUBLIC_FETCH.json',{'sources':rows,'all_succeeded':True,'paid_calls':0,'authenticated_requests':0})
 price,profiles=bind(directory)
 catalog={r['id']:r for r in read(directory/'catalog.json')['data']}
 for model,p in profiles.items():
  if 'supported_efforts' in p:require(catalog[model]['reasoning']['supported_efforts']==p['supported_efforts'],'Pinned reasoning capability')
 save(directory/'BOUND_PRICES.json',price);return price,profiles

def check_prices(price,profiles,bindings,now):
 reference=bindings['reference_prices'];old=bindings['profiles']
 require(price['observed_at']<=now<price['expires_at'] and now<1798761600,'Fresh evidence and no crossing reviewed 1 January price boundary')
 for p in ('google','minimax'):
  for k in ('model','input_rate_per_million_usd','output_rate_per_million_usd'):
   a,b=price['rates'][p][k],reference['rates'][p][k];require(a==b if k=='model' else Decimal(a)==Decimal(b),'Judge price changed; return before send')
 for model,p in profiles.items():
  require(model in old and p['conservative_quote_micro']==old[model]['conservative_quote_micro'],'Full candidate quote changed')
  for k in ('rates_per_million','canonical_model','provider_slug','provider_name','supported_parameters','supported_efforts','quantization','input_cap','completion_cap','completion_cap_including_reasoning','settings','reasoning_control'):
   require(p.get(k)==old[model].get(k),'Route/settings/bounds changed:'+k)
 require(set(profiles)==set(old),'Full seven-model roster')
 return True

def verify_preparation(root,directory):
 prep=read(directory/'EXECUTION_PREPARATION.json');require(prep['state']=='PREPARED_NOT_AUTHORIZED' and prep['phase']==PHASE,'Prospective preparation only')
 for rel,h in prep['source_pins'].items():require(file_hash(local(root,rel))==h,'Prepared source drift:'+rel)
 p=read(directory/'PLAN.json');b=read(directory/'EXECUTION_BINDINGS.json');validate_plan(p)
 require(digest(p)==prep['plan_sha256'] and digest(b)==prep['bindings_sha256'],'Exact plan/bindings')
 require(file_hash(directory/'RULES.json')==p['rules_sha256'] and file_hash(directory/'UNIT_MEMBERSHIP.json')==p['unit_membership_sha256'],'Pinned rules/unit membership')
 for row in read(directory/'INPUTS.json')['families']:require(file_hash(local(root,row['copy']))==row['source_sha256'],'Exact frozen input copy')
 for sid,path in b['candidate_request_paths'].items():require(digest(read(local(root,path)))==b['candidate_request_digests'][sid],'Exact prepared candidate')
 units=read(directory/'UNIT_MEMBERSHIP.json')['units']
 for s in p['slots']:require(s['family_id'] in units[str(s['unit'])],'Exact frozen unit assignment')
 return prep,p,b

def applied_route(root,directory):
 route=read(directory/'RELEASE_ROUTE.json');receipts={}
 for item in route['route']:
  path=directory/item['proposal'];r=(registry.reconcile_release if item['adapter']=='existing_registry' else releases.reconcile)(root,path)
  require(r['state']=='APPLIED' and r['amount_micro']==item['amount_micro'],'Every chosen release must already be committed')
  receipts[item['claim_id']]=r
 audit=registry.inspect_registry(root)
 require(sorted(audit['claim_amounts'])==route['expected_final_claim_ids'] and sum(r['amount_micro'] for r in receipts.values())==RELEASE,'Exact selected chain; no margin or extra release')
 return receipts

def authorize(go,prep,plan,bindings,root,directory,now):
 require(go.get('owner_go') is True and go.get('phase')==PHASE and go.get('contract_version')=='source-evidence-flat-output-v1','New Batch2 paid go only')
 require(go.get('execution_preparation_sha256')==file_hash(directory/'EXECUTION_PREPARATION.json') and go.get('plan_sha256')==digest(plan) and go.get('rules_sha256')==plan['rules_sha256'] and go.get('unit_membership_sha256')==plan['unit_membership_sha256'],'Exact preparation/plan/rules/units')
 require(go.get('cap_micro')==CAP and go.get('protected_before_release_micro')==PROTECTED and go.get('retained_after_release_micro')==RETAINED and go.get('maximum_new_hold_micro')==plan['maximum_hold_micro'],'Whole batch and retained protection')
 require(go.get('owner_balance_confirmation') is True and go.get('no_competing_spend') is True and go.get('confirmed_minimum_micro')==prep['confirmed_minimum_micro'],'Exact full account minima and no competing spend')
 require(prep['confirmed_minimum_micro']==MINIMA,'Incremental full holds only; historical reconciliation is audit only')
 at=go.get('go_message_at');require(type(at) in (int,float) and 0<=now-at<=21600 and type(go.get('owner_evidence')) is str and go['owner_evidence'].strip(),'Actual owner message within six hours')
 e=go.get('claude_evidence',{});require(go.get('claude_check') is True and e.get('path') and file_hash(local(root,e['path']))==e.get('sha256'),'Native preparation Claude approval evidence')
 seal=read(directory/'SEAL.json');activation=read(directory/'CAP_ACTIVATION.json')
 require(seal['state']=='FROZEN' and seal['execution_preparation_sha256']==file_hash(directory/'EXECUTION_PREPARATION.json') and seal['source_pins']==prep['source_pins'] and go.get('seal_sha256')==file_hash(directory/'SEAL.json'),'Future exact freeze seal required')
 require(activation['owner_authorized'] is True and activation['owner_evidence'] and activation['cap_micro']==CAP and activation['retained_after_release_micro']==RETAINED and activation['execution_preparation_sha256']==file_hash(directory/'EXECUTION_PREPARATION.json') and seal['cap_activation_sha256']==go.get('cap_activation_sha256')==file_hash(directory/'CAP_ACTIVATION.json'),'Future cap activation, never the active $300')
 receipts=applied_route(root,directory);hashes={k:digest(v) for k,v in receipts.items()}
 require(go.get('release_receipt_hashes')==seal['release_receipt_hashes']==activation['release_receipt_hashes']==hashes,'Every applied receipt bound exactly once')
 prior=prep['protection_sources']
 require(go.get('prior_readout_sha256')==prior['readout_sha256'] and go.get('prior_verification_sha256')==prior['verification_sha256'],'Authoritative revision2 protection sources')
 require(read(local(root,prior['readout_path']))['aggregate_protected_micro']==PROTECTED and read(local(root,prior['verification_path']))['aggregate_maximum_protection_micro']==PROTECTED,'Closed revision2 own protected base')
 recon=read(directory/'PROVIDER_RECONCILIATION.json')
 return {'native_admitted':True,'cap_micro':CAP,'protected_before_release_micro':PROTECTED,'historical_aggregate_micro':RETAINED,'maximum_new_hold_micro':plan['maximum_hold_micro'],'plan_sha256':digest(plan),'bindings_sha256':digest(bindings),'go_sha256':digest(go),'seal_sha256':file_hash(directory/'SEAL.json'),'release_receipt_hashes':hashes,'historical_attributed_micro':recon['attributable_retained_after_micro'],'shared_buffer_micro':recon['unallocated_historical_rounding_buffer_micro'],'owner_observations':{p:{'provider':p,'remaining_micro':n,'observed_at':at,'observer':'owner','source':go['owner_evidence']} for p,n in prep['confirmed_minimum_micro'].items()},'no_competing_spend':True}

def check_credentials(root):
 from benchmark.local_settings import read_setting
 from companions.openrouter_candidate_v1.credentials import read_api_key
 for name in ('GEMINI_API_KEY','MINIMAX_API_KEY'):
  key=read_setting(root/'.env.local',name,environ={},secret=True)
  try:require(type(key) is str and key and key.isascii() and not any(c.isspace() for c in key),'Native credential unavailable')
  finally:key=None
 key=read_api_key()
 try:require(type(key) is str and key and key.isascii() and not any(c.isspace() for c in key),'OpenRouter credential unavailable')
 finally:key=None

def run_preflight(root,directory,go_path,evidence,observe=observe_prices,credit=observe_router_credit,credentials=check_credentials):
 prep,plan,bindings=verify_preparation(root,directory);go=read(go_path);admission=authorize(go,prep,plan,bindings,root,directory,time.time())
 credentials(root);fresh,profiles=observe(evidence/'prices');check_prices(fresh,profiles,bindings,time.time())
 balance=credit();credit_guard(fresh,balance,prep['confirmed_minimum_micro']['openrouter'],time.time())
 verify_preparation(root,directory);require(read(go_path)==go,'Go changed during free checks')
 admission=authorize(go,prep,plan,bindings,root,directory,time.time());check_prices(fresh,profiles,bindings,time.time())
 admission.update(fresh_prices=fresh,openrouter_observation=balance)
 save(evidence/'PREFLIGHT_PASSED.json',{'go_sha256':digest(go),'admission':admission,'paid_calls':0,'go_consumed':False,'execution_created':False})
 return plan,bindings,go,admission

def boundary(runtime,directory,root=ROOT,observe=observe_prices,credit=observe_router_credit,package=WORK,resume_pause_sha256=None):
 state=runtime.snapshot();prep,plan,bindings=verify_preparation(root,package)
 require(digest(plan)==state['meta']['plan_hash'] and digest(bindings)==state['meta']['admission']['bindings_sha256'],'Source binding before unit/resume')
 fresh,profiles=observe(directory/'prices');check_prices(fresh,profiles,bindings,time.time());balance=credit();save(directory/'OPENROUTER_OBSERVATION.json',balance);a=allocations(state)
 credit_guard(fresh,balance,a['openrouter']['current_account_minimum_micro'],time.time())
 evidence={'plan_sha256':state['meta']['plan_hash'],'fresh_prices':fresh,'openrouter':balance,'allocations':a,'at':time.time(),'resume_pause_sha256':resume_pause_sha256}
 save(directory/'BOUNDARY.json',evidence);runtime.record_boundary(evidence);return evidence
