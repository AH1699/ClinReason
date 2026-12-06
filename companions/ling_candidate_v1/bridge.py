"""Pinned candidate-only OpenRouter requests and raw usage reconciliation.

No credentials, network, ledger, retry, grade repair or historical mutation here.
Completion tokens include reasoning; cache subdivisions are never added twice.
"""
from copy import deepcopy
from decimal import Decimal,ROUND_CEILING
import base64,hashlib,json,math
VERSION='ling-candidate-v1-enabled-reasoning'
CAPTURE_VERSION='pinned-canonical-metadata-v2'
ENDPOINT='https://openrouter.ai/api/v1/chat/completions'
LIMIT=1024*1024
def require(ok,msg):
 if not ok:raise ValueError(msg)
def encoded(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(b):return hashlib.sha256(b).hexdigest()
def sha(v):return digest(encoded(v))
def strict(raw):
 def pairs(xs):
  d={}
  for k,v in xs:require(k not in d,'Duplicate key');d[k]=v
  return d
 def bad(x):raise ValueError('Nonfinite JSON')
 return json.loads(raw,object_pairs_hook=pairs,parse_constant=bad)
def dec(x):
 require(type(x) in (str,int,float,Decimal) and type(x) is not bool,'Numeric amount required')
 d=Decimal(str(x));require(d.is_finite() and d>=0,'Finite nonnegative amount');return d
def micro(x):return int((x*1000000).to_integral_value(rounding=ROUND_CEILING))
def quote(profile,now):
 require(profile['observed_at']<=now<profile['expires_at'],'Expired public route evidence')
 p=profile['rates_per_million'];tokens=(Decimal(profile['input_cap'])*dec(p['prompt'])+Decimal(profile['completion_cap'])*dec(p['completion']))/1000000
 # Request/API maximum price includes all endpoint charges. Account purchase fees
 # are a separate budget line; do not fabricate them as token usage.
 return {'input_cap':profile['input_cap'],'completion_cap':profile['completion_cap'],'rates_per_million':deepcopy(p),'token_ceiling_usd':str(tokens),'reserve_micro':micro(tokens*Decimal('1.30')+Decimal('.01')),'evidence_sha256':profile['evidence_sha256'],'actual_invoice_unknown':True}
def compile_request(profile,slot,system,prompt,now):
 require(profile['model'] in ('inclusionai/ling-3.1-flash',),'Frozen candidate allowlist')
 require(slot['language'] in ('en','zh-Hans') and type(system) is str and type(prompt) is str and system.strip() and prompt.strip(),'Complete text task')
 require(profile['reasoning_control']=={'enabled':True} and not profile['effort_selection_exposed'] and 'reasoning' in profile['supported_parameters'],'Pinned on/off reasoning capability')
 require(profile['canonical_model']=='inclusionai/ling-3.1-flash-20261002' and profile['provider_slug']=='antdigital/fp8' and profile['provider_name']=='Ant Digital' and profile['quantization']=='fp8','Pinned Ling canonical/provider/precision')
 q=quote(profile,now);rates=q['rates_per_million']
 body={'model':profile['model'],'messages':[{'role':'system','content':system},{'role':'user','content':prompt}],'stream':False,'max_tokens':profile['completion_cap'],'reasoning':{'enabled':True},'provider':{'only':[profile['provider_slug']],'ignore':profile['ignored_variants'],'allow_fallbacks':False,'require_parameters':True,'max_price':{'prompt':float(dec(rates['prompt'])),'completion':float(dec(rates['completion'])),'request':0}},'transforms':[]}
 raw=encoded(body);require(len(raw)+4096<=profile['input_cap'],'Whole payload must fit conservative byte envelope; no truncation')
 meaning={'role':'candidate','version':VERSION,'slot':slot,'model':profile['model'],'canonical_model':profile['canonical_model'],'upstream':profile['provider_slug'],'prompt':digest(prompt.encode()),'system':digest(system.encode())}
 out={'kind':'candidate','provider':'openrouter','endpoint':ENDPOINT,'slot':deepcopy(slot),'model':profile['model'],'profile':deepcopy(profile),'body':body,'quote':q,'quote_micro':q['reserve_micro'],'semantic':sha(meaning),'logical':sha({k:meaning[k] for k in ('role','version','slot','model','upstream')}),'payload_sha256':digest(raw),'request_bytes_base64':base64.b64encode(raw).decode()}
 out['public_headers']={'X-OpenRouter-Metadata':'enabled'}
 out['id']=sha({'semantic':out['semantic'],'payload':out['payload_sha256'],'profile':sha(profile),'public_headers':out['public_headers']});return out
def validate_request(r):
 require(r['kind']=='candidate' and r['provider']=='openrouter' and r['endpoint']==ENDPOINT,'Candidate-only pinned endpoint')
 m=r['body']['messages'];require(len(m)==2 and [x['role'] for x in m]==['system','user'],'Fixed single-turn task')
 expected=compile_request(r['profile'],r['slot'],m[0]['content'],m[1]['content'],r['profile']['observed_at'])
 require(r==expected,'Bound candidate request drift')
def account(r,d):
 u=d['usage'];require(type(u) is dict,'Usage object')
 def integer(v):require(type(v) is int and v>=0,'Nonnegative integer token count');return v
 pt=integer(u['prompt_tokens']);ct=integer(u['completion_tokens']);tt=integer(u['total_tokens'])
 require(pt+ct==tt,'Usage totals inconsistent')
 pd=u.get('prompt_tokens_details');cd=u.get('completion_tokens_details')
 pd={} if pd is None else pd;cd={} if cd is None else cd
 require(type(pd) is dict and type(cd) is dict,'Usage subdivisions must be objects')
 cached=integer(pd.get('cached_tokens',0));writes=integer(pd.get('cache_write_tokens',0));thought=integer(cd.get('reasoning_tokens',0))
 require(cached+writes<=pt and thought<=ct,'Subdivisions exceed inclusive totals')
 require(not writes,'Explicit cache writes not requested')
 for k,v in pd.items():
  if k not in ('cached_tokens','cache_write_tokens'):require(v in (0,None),'Unplanned input usage modality')
 for k,v in cd.items():
  if k not in ('reasoning_tokens',):require(v in (0,None),'Unplanned output usage modality')
 require(u.get('is_byok',False) is False,'Pinned platform billing, no BYOK')
 tool_usage=u.get('server_tool_use_details')
 require(tool_usage is None or type(tool_usage) is dict and all(v in (0,None) for v in tool_usage.values()),'Unplanned server tool usage')
 reported=dec(u['cost']);rates=r['quote']['rates_per_million']
 undiscounted=(Decimal(pt)*dec(rates['prompt'])+Decimal(ct)*dec(rates['completion']))/1000000
 require(pt<=r['quote']['input_cap'] and ct<=r['quote']['completion_cap'],'Usage exceeds bounded envelope')
 require(reported<=undiscounted+Decimal('.000002'),'Reported charge exceeds uncached selected-endpoint token ceiling')
 reserve=micro(max(reported,undiscounted)*Decimal('1.30')+Decimal('.01'))
 require(reserve<=r['quote_micro'],'Accounting exceeds reserved quote')
 return {'prompt_tokens':pt,'completion_tokens_including_reasoning':ct,'reasoning_tokens_subset':thought,'cached_tokens_subset':cached,'visible_tokens_estimate':ct-thought,'reported_usage_cost_usd':str(reported),'uncached_token_estimate_usd':str(undiscounted),'conservative_estimate_micro':reserve,'upstream_cost_details_saved_not_added':u.get('cost_details'),'actual_invoice_unknown':True}
def capture(r,status,raw,complete):
 validate_request(r);require(type(raw) is bytes and len(raw)<=LIMIT+1 and type(complete) is bool,'Bound raw capture')
 out={'request_id':r['id'],'http_status':status,'complete':complete,'raw_base64':base64.b64encode(raw).decode(),'raw_sha256':digest(raw),'state':'unknown','answer':None,'accounting':None,'error':None,'no_retry':True}
 if not complete:out['error']='incomplete_delivery';return out
 try:
  require(status==200,'Non200 response; paid state unknown, no retry');d=strict(raw)
  require(type(d) is dict and not d.get('error'),'Provider error')
  require(d.get('model')==r['model'],'Resolved model drift')
  meta=d.get('openrouter_metadata');require(type(meta) is dict,'Opted-in routing metadata missing')
  require(meta.get('requested')==r['model'] and type(meta.get('attempt')) is int and meta['attempt']==1 and meta.get('is_byok') is False,'Unexpected routing attempt/model/BYOK')
  endpoints=meta.get('endpoints');require(type(endpoints) is dict and type(endpoints.get('available')) is list,'Routing endpoint inventory missing')
  require(all(type(x) is dict for x in endpoints['available']),'Invalid routing endpoint entry')
  selected=[x for x in endpoints['available'] if x.get('selected') is True]
  require(len(selected)==1 and selected[0].get('model') in {r['model'],r['profile']['canonical_model']} and selected[0].get('provider')==r['profile']['provider_name'],'Resolved provider/model drift')
  require('provider' not in d or d['provider']==r['profile']['provider_name'],'Conflicting top-level provider')
  out['routing_metadata']=deepcopy(meta)
  out['identity_match']={'capture_version':CAPTURE_VERSION,'requested_public_model':r['model'],'pinned_canonical_model':r['profile']['canonical_model'],'selected_model':selected[0]['model'],'selected_provider':selected[0]['provider'],'mapping_evidence_sha256':r['profile']['evidence_sha256']}
  require(type(d.get('id')) is str and d['id'],'Provider request ID missing')
  out['provider_request_id']=d['id'];out['accounting']=account(r,d)
 except (ValueError,KeyError,TypeError,ArithmeticError,UnicodeError) as e:out['error']=str(e)[:160];return out
 try:
  choices=d['choices'];require(type(choices) is list and len(choices)==1,'Single completion required');c=choices[0]
  require(type(c) is dict and type(c.get('message')) is dict,'Completion and message objects required');m=c['message']
  require(c.get('finish_reason')=='stop','Truncated/refused/tool completion')
  require(m.get('role')=='assistant' and not m.get('tool_calls') and not m.get('refusal'),'Unexpected tool/refusal')
  text=m['content'];require(type(text) is str and text.strip() and len(text.encode())<=32000,'Missing/oversized final answer; reasoning is not an answer')
  out['answer']={'text':text,'answer_sha256':digest(text.encode()),'candidate_model':r['model'],'family':r['slot']['family'],'language':r['slot']['language'],'candidate_request_id':r['id'],'candidate_payload_sha256':r['payload_sha256'],'route':'openrouter/'+r['profile']['provider_slug']};out['state']='accepted'
 except (ValueError,KeyError,TypeError,UnicodeError) as e:out['state']='rejected';out['error']=str(e)[:160]
 return out
