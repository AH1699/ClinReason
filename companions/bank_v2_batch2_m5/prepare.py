"""Write-once, unpaid Batch 2 review package. No transport or account access."""
import base64,hashlib,json,sqlite3,time
from collections import Counter
from copy import deepcopy
from pathlib import Path
from .common import ROOT,WORK,BANK,read,save,file_hash,require,digest,canonical
from .prices import bind,quote
from companions.bank_v2_m5.admission import validate_plan
from companions.openrouter_candidate_v2 import bridge as router
from companions.openrouter_candidate_v1 import native_candidate
from companions.ling_candidate_v1 import bridge as ling
from companions.bank_v2_round2_m2_r1 import requests as original
from companions.output_reliability_v1 import protocol as flat
from companions.comparable_panel_v1.plan import judges

FIELDS=('id','logical','semantic','payload_sha256')
R2=BANK/'m5-engineering/revision-2/execution/remeasure'
REGISTRY=ROOT/'work/bank-v2-pilot-capacity-transfers-v1/allocation-authority.sqlite'

def closed_book(path):
 with sqlite3.connect(path.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:
  state={n:{k:json.loads(v) for k,v in db.execute('SELECT * FROM '+n)} for n in ('meta','slots','attempts')}
 require(state['meta']['closed'] and all(a['outcome'] is not None for a in state['attempts'].values()),'Closed drained donor required')
 return state

def load_families():
 result=[]
 for directory in (BANK/'families',BANK/'m4b-part1/families',BANK/'m4b-part2/families'):
  for path in sorted(directory.glob('*.json')):
   f=read(path)
   if f['batch']==2:result.append((path,f))
 require(len(result)==36 and Counter(f['category'] for _,f in result)=={c:6 for c in ('triage','medication_safety','adversarial_safety','knowledge','reasoning','communication')},'All six per category; no selection by score')
 return sorted(result,key=lambda pf:(int(pf[1]['id'][-2:]),pf[1]['category']))

def candidate(spec,family,system,profiles,prices):
 p=profiles[spec['model']];short={'id':spec['id'],'family':family['id'],'language':spec['language']}
 args=(p,short,system,family['prompts'][spec['language']]);now=prices['observed_at']
 if spec['provider']!='openrouter':r=native_candidate.compile_request(*args,prices['native_observation'],now)
 else:r=(ling if spec['model'].startswith('inclusionai/') else router).compile_request(*args,now)
 return {**r,'wire_base64':r['request_bytes_base64']}

def review(spec,family,answer,prices,now):
 """Exact original pilot wire/compiler; only host slot/answer identities are new."""
 slot={'id':spec['id'],'answer_slot':spec['parent_slot'],'provider':spec['provider'],'language':spec['language'],'output_contract':flat.VERSION}
 r=original.review(slot,family,answer,prices,now)
 return {**r,'wire_base64':r['request_bytes_base64'],'compiled_review_sha256':digest(r['compiled_review']),
         'candidate_answer_sha256':answer['answer_sha256'],'contract_version':flat.VERSION}

def releases():
 r3=read(BANK/'m5-proposal/HOLD_RELEASE_PROPOSAL.json')
 donors=[{'name':'round3','amount_micro':68305098,'source_proposal_path':str((BANK/'m5-proposal/HOLD_RELEASE_PROPOSAL.json').relative_to(ROOT)),
          'source_proposal_sha256':file_hash(BANK/'m5-proposal/HOLD_RELEASE_PROPOSAL.json'),'reservation_units':211,
          'description':'Only the existing individually enumerated proven-unused first/E8 units; no sent or uncertain cost.'}]
 for revision in (1,2):
  path=BANK/f'm5-engineering/revision-{revision}/execution/remeasure';s=closed_book(path/'book.sqlite')
  readout=read(path/'READOUT.json');verification=read(path/'VERIFICATION.json')
  require(verification['hold_conservation'] and verification['replay_equal'],'Verified donor book')
  specs={x['id']:x for x in s['meta']['plan']['slots']};parts=[]
  for sid,spec in sorted(specs.items()):
   attempts=[a for a in s['attempts'].values() if a['slot_id']==sid]
   for replacement in (False,True):
    xs=[a for a in attempts if a['replacement']==replacement];require(len(xs)<=1,'No repeated reservation')
    a=xs[0] if xs else None
    require(a is None or type(a['cost_micro']) is int,'Never release unproven charge')
    retained=a['cost_micro'] if a else 0;amount=spec['quote_micro']-retained
    parts.append({'exclusive_unit_key':f'revision-{revision}:{sid}:{"E8" if replacement else "first"}',
     'slot_id':sid,'replacement':replacement,'disposition':'release','amount_micro':amount,'retained_known_cost_micro':retained,
     'basis':'known settlement margin' if a else 'proven never sent','attempt_id':a['id'] if a else None})
  amount=sum(p['amount_micro'] for p in parts)
  require(amount+readout['known_cost_micro']==4160544 and len(parts)==48,'Full retained measurement ceiling reconciled')
  donors.append({'name':f'measurement_revision_{revision}','amount_micro':amount,'reservation_units':len(parts),
    'book_path':str((path/'book.sqlite').relative_to(ROOT)),'book_sha256':file_hash(path/'book.sqlite'),
    'readout_sha256':file_hash(path/'READOUT.json'),'verification_sha256':file_hash(path/'VERIFICATION.json'),'units':parts})
 return {'status':'proposal_only_not_applied','disposition':'release','exclusive_single_use':True,'total_micro':sum(d['amount_micro'] for d in donors),
  'donors':donors,'registry_path':str(REGISTRY.relative_to(ROOT)),'registry_sha256_before':file_hash(REGISTRY),
  'requirements':['one exclusive donor/book/unit key across release and transfer dispositions','never claim both full quote and its settlement margin',
  'lease, atomic commit, uncertain-commit reconciliation and duplicate refusal before any later application','sent identity protections survive settlement-margin release',
  'measurement JSON books require a reviewed donor adapter; existing registry alone is not an application authorization'],
  'untouched':'all known costs, unproven charges, historical holds, identities and active allowance'}

def build():
 require(not (WORK/'PLAN.json').exists(),'Consumed preparation destination; do not overwrite')
 guard=read(WORK/'HISTORY_GUARD.json');require(all(file_hash(ROOT/p)==h for p,h in guard['sha256'].items()),'Protected history drift')
 prices,profiles=bind();settings=judges.settings();families=load_families();system=read(BANK/'INVARIANTS.json')['candidate_system_instruction']
 save(WORK/'PRICES.json',prices);save(WORK/'PROFILES.json',profiles);save(WORK/'JUDGE_SETTINGS.json',settings)
 inputs=[];slots=[];requests=[];bounds=[];templates=[];unitmap={i:[] for i in range(1,7)}
 models=list(profiles);now=prices['observed_at'];judgequotes={p:quote(65536,8192 if p=='google' else 32768,prices['rates'][p]['input_rate_per_million_usd'],prices['rates'][p]['output_rate_per_million_usd']) for p in ('google','minimax')}
 for source,f in families:
  target=WORK/'inputs'/source.name;target.parent.mkdir(exist_ok=True)
  with target.open('xb') as out:out.write(source.read_bytes())
  unit=int(f['id'][-2:]);unitmap[unit].append(f['id']);inputs.append({'family':f['id'],'v1_family_id':f['v1_family_id'],'category':f['category'],'unit':unit,'source':str(source.relative_to(ROOT)),'source_sha256':file_hash(source),'copy':str(target.relative_to(ROOT))})
  for mi,model in enumerate(models):
   provider='minimax' if model=='MiniMax-M3' else 'google' if model.startswith('gemini') else 'openrouter'
   for lang in ('en','zh-Hans'):
    sid=f'B2-{f["id"]}-m{mi}-{lang}';common={'family_id':f['id'],'category':f['category'],'unit':unit,'model':model,'language':lang}
    s={**common,'id':sid,'kind':'candidate','provider':provider,'request_model':model,'parent_slot':None,'quote_micro':profiles[model]['conservative_quote_micro']}
    slots.append(s);r=candidate(s,f,system,profiles,prices);require(r['quote_micro']==s['quote_micro'],'Candidate quote consistency')
    target=WORK/'candidate-requests'/f'{sid}.json';save(target,r);raw=base64.b64decode(r['request_bytes_base64'])
    requests.append({'slot_id':sid,'path':str(target.relative_to(ROOT)),'sha256':file_hash(target),**{k:r[k] for k in FIELDS}})
    bounds.append({'slot_id':sid,'bytes':len(raw),'overhead':4096,'input_cap':profiles[model]['input_cap'],'fits':len(raw)+4096<=profiles[model]['input_cap']})
    for p in ('google','minimax'):
     js={**common,'id':sid+'-'+p,'kind':'judge','provider':p,'request_model':settings[p]['model'],'parent_slot':sid,'quote_micro':judgequotes[p]};slots.append(js)
     templates.append({'slot_id':js['id'],'parent_slot':sid,'family_sha256':file_hash(source),'language':lang,'provider':p,'settings_sha256':digest(settings[p]),'output_contract':flat.VERSION,'E8':'single identical wire after known-charge decoder rejection only','input_cap':65536,'output_cap':8192 if p=='google' else 32768})
 # Pure serialization witnesses, not candidate/judge pre-tests or model answers.
 # Shared per-family/language/provider payloads are independent of candidate model.
 witness=[]
 for source,f in families:
  for lang in ('en','zh-Hans'):
   for p in ('google','minimax'):
    s=next(x for x in slots if x['kind']=='judge' and x['family_id']==f['id'] and x['language']==lang and x['provider']==p)
    text='Serialization witness only.';answer={'text':text,'answer_sha256':hashlib.sha256(text.encode()).hexdigest(),'candidate_request_id':'0'*64}
    r=review(s,f,answer,prices,now);witness.append({'family':f['id'],'language':lang,'provider':p,'bytes':len(base64.b64decode(r['wire_base64'])),'input_cap':65536,'overhead':4096,'template_binding':r['compiled_review_sha256'],'witness_only':True})
 prior=closed_book(R2/'book.sqlite');blocked=deepcopy(prior['meta']['plan']['historical_blocked_identities'])
 for field in FIELDS:blocked[field]=sorted(set(blocked[field])|{a['request'][field] for a in prior['attempts'].values()})
 save(WORK/'HISTORICAL_IDENTITIES.json',{'source_book_sha256':file_hash(R2/'book.sqlite'),'blocked':blocked})
 # Explicit prospective forecast: the existing long-reasoning scenario with
 # conservative accounting and 20% replacements for BOTH judges, rounded up.
 forecast_first=sum(72*quote(3000,8000,p['rates_per_million']['prompt'],p['rates_per_million']['completion']) for p in profiles.values())
 forecast_first+=sum(504*quote(6000,2500,prices['rates'][p]['input_rate_per_million_usd'],prices['rates'][p]['output_rate_per_million_usd']) for p in ('google','minimax'))
 forecast_E8=sum(101*quote(6000,2500,prices['rates'][p]['input_rate_per_million_usd'],prices['rates'][p]['output_rate_per_million_usd']) for p in ('google','minimax'))
 total=sum(s['quote_micro']*(2 if s['kind']=='judge' else 1) for s in slots)
 plan={'version':'bank-v2-M5-offline-plan-v1','offline_only':True,'review_proposal_not_execution_seal':True,'batch':2,'candidate_models':models,'slots':slots,'maximum_hold_micro':total,'forecast_micro':forecast_first+forecast_E8,'price_evidence_hash':file_hash(WORK/'PRICES.json'),'historical_blocked_identities':blocked,'lifetime_counters_before':prior['meta']['plan']['lifetime_counters_before']}
 required=validate_plan(plan);require(total==734664672,'Price change requires renewed cap evaluation')
 require(read(R2/'READOUT.json')['aggregate_protected_micro']==read(R2/'VERIFICATION.json')['aggregate_maximum_protection_micro']==283964212,'Own revision-2 protected base')
 proposed=releases();conditional=283964212-proposed['total_micro']+total
 budget={'active_cap_micro':300000000,'protected_base_micro':283964212,'uncommitted_micro':16035788,'protected_source':{'readout_path':str((R2/'READOUT.json').relative_to(ROOT)),'readout_sha256':file_hash(R2/'READOUT.json'),'verification_path':str((R2/'VERIFICATION.json').relative_to(ROOT)),'verification_sha256':file_hash(R2/'VERIFICATION.json')},'batch_ceiling_micro':total,'incremental_provider_hold_minimum_micro':required,'unreleased_required_cap_micro':283964212+total,'conditional_required_cap_after_all_proposed_releases_micro':conditional,'round3_only_required_cap_micro':283964212-68305098+total,'proposed_releases_micro':proposed['total_micro'],'planning_limit_micro':950000000,'conditional_planning_fits':conditional<=950000000,'unreleased_planning_fits':283964212+total<=950000000,'cap_interpretation':'Conditional planning comparison follows prior post-release forecast; actual unreleased total exceeds 950. No admission until owner resolves/releases and separate reviewed freeze/go.','forecast_micro':plan['forecast_micro'],'forecast_stop_micro':plan['forecast_micro']*3//2,'forecast_basis':{'candidate_input':3000,'candidate_output_including_reasoning':8000,'judge_input':6000,'judge_output_including_reasoning':2500,'replacement_allowance_each_judge':101,'first_micro':forecast_first,'E8_micro':forecast_E8,'formula':'per-call ceil(1.30*token cost + 10000 micro); 101 = ceil(20% of 504); not fit to Batch 2 outcomes','full_ceiling_not_reduced':True},'paid_calls':0,'new_reserve_admitted_micro':0,'release_applied_micro':0,'cap_changed':False}
 save(WORK/'RELEASE_PROPOSALS.json',proposed);save(WORK/'BUDGET.json',budget)
 save(WORK/'INPUTS.json',{'system_instruction':system,'families':inputs,'no_content_edits':True,'Batch3_excluded':True})
 save(WORK/'UNIT_MEMBERSHIP.json',{'units':unitmap,'method':'Within-category v1 slot ordinal 01..06, one family/category/unit; same unit in EN/ZH/all models/judges.','per_unit':{'families':6,'answers':84,'first_reviews':168,'E8_reserves':168},'checkpoint_after':[1,2,3]})
 save(WORK/'CANDIDATE_REQUESTS.json',requests);save(WORK/'JUDGE_TEMPLATES.json',templates)
 save(WORK/'BOUNDS.json',{'candidates':bounds,'judge_serialization_witnesses':witness,'judge_witness_is_paid_pretest':False,'actual_judge_wire_pending_candidate_answer':True,'dynamic_guard':'Original compiler: exact serialized bytes +4096 <=65536 before claim. Overflow pauses for owner before send, no truncation/bound increase. A 32000-byte accepted final is NOT guaranteed to fit after evidence duplication.','all_candidate_bounds_fit':all(b['fits'] for b in bounds),'all_static_judge_witnesses_fit':all(w['bytes']+4096<=w['input_cap'] for w in witness)})
 save(WORK/'PLAN.json',plan)
 require(conditional<=950000000,'Conditional planning cap exceeds owner limit; stop')
 return {'families':len(inputs),'answers':len(requests),'reviews':len(templates),'maximum_attempts':2520,'ceiling_micro':total,'conditional_cap_micro':conditional,'forecast_micro':plan['forecast_micro']}

if __name__=='__main__':print(json.dumps(build(),sort_keys=True))
