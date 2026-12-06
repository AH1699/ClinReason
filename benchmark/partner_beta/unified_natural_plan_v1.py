"""Finite fresh-answer design and dependency rehearsal, with no transport/admission."""
from copy import deepcopy
from decimal import Decimal, ROUND_CEILING
from pathlib import Path
import hashlib
import json
from .unified_scoring_design_v1 import require

ROOT=Path(__file__).resolve().parents[2]
FAMILIES=('HC-MT-MEDSAFE-019','HC-MT-REASON-029')
MODELS=('gemini-4-carbon','gemini-4-hydrogen')
CONTEXT='data/audit/finer_anchor_pilot_v1_manifest.json'
CONTEXT_SHA='69a93057e18bae18b6d6a0d2f9d256bde122bb20902f3ea0e57169f4541ea56f'
TEMPLATE='work/s74-runs/afd4c033-2f58-4a2e-a7ce-5bf3b33899c8/events/0006/payload.json'


def sha(v):return hashlib.sha256(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def key(model,family,language,stage):return '/'.join((model,family,language,stage))


def build():
    raw=(ROOT/CONTEXT).read_bytes();require(hashlib.sha256(raw).hexdigest()==CONTEXT_SHA,'Preserved contexts changed')
    packets=json.loads(raw)['packets']; system=json.loads((ROOT/TEMPLATE).read_bytes())['system_instruction']
    criteria=json.loads((ROOT/'config/finer_anchor_criteria_v1.json').read_bytes())['criteria']
    slots=[];review_slots=[];planned=0;reviewable=0
    for model in MODELS:
        for family in FAMILIES:
            for language in ('en','zh-Hans'):
                for stage in ('initial','update'):
                    p=next(r['packet'] for r in packets if (r['family_id'],r['language'],r['stage'])==(family,language,stage))
                    users=[deepcopy(m) for m in p['transcript'] if m['role']=='user']
                    require(len(users)==(1 if stage=='initial' else 2) and all(set(m)=={'content','role'} for m in users),'Exact source user turns')
                    ident=key(model,family,language,stage)
                    slot={'id':ident,'candidate_model':model,'family':family,'language':language,'stage':stage,
                          'dependency':None if stage=='initial' else key(model,family,language,'initial'),
                          'user_messages':users,'system_instruction':system,
                          'settings':{'model':model,'generation_config':{'max_output_tokens':8192,'thinking_level':'low'},
                                      'service_tier':'standard','store':False},
                          'provider':'google','source_context_sha256':CONTEXT_SHA}
                    slot['definition_sha256']=sha(slot);slots.append(slot)
                    labels=next(x for x in p['turn_labels'] if x['stage_id']==stage)
                    ids=[family+'/'+stage+'/'+str(i) for i in range(1,len(labels['critical_requirements'])+1)]
                    eligible=[cid for cid in ids if criteria[cid]['anchorability']=='proposed_five_levels']
                    planned+=2*len(ids);reviewable+=2*len(eligible)
                    if eligible:
                        for judge in ('google','minimax'):
                            review_slots.append({'candidate_slot':ident,'judge':judge,'reviewable_criterion_ids':eligible,
                                                 'all_planned_criterion_ids':ids,'answer_sha256':None,
                                                 'status':'waiting_for_new_accepted_answer'})
    require(len(slots)==16 and len(review_slots)==24 and planned==112 and reviewable==32,'Finite balanced design changed')
    return {'format':'unified-natural-collection-plan-v1','candidate_slots':slots,'review_slots':review_slots,
            'maximum_candidate_calls':16,'maximum_review_calls':24,'maximum_total_calls':40,
            'planned_criterion_observations':planned,'reviewable_criterion_observations':reviewable,
            'unreviewable_criterion_observations':planned-reviewable,'maximum_new_hold_usd':'5.00',
            'proposed_window_seconds':14400,'no_retry_resume_refill_fallback':True,
            'live_admission_ready':False,'no_new_reservation':True,
            'model_family_claim':'Two Google candidate models; two independent provider judge lanes. Not cross-provider candidate coverage.',
            'source_sha256':{CONTEXT:CONTEXT_SHA,TEMPLATE:hashlib.sha256((ROOT/TEMPLATE).read_bytes()).hexdigest(),
                             'config/finer_anchor_criteria_v1.json':hashlib.sha256((ROOT/'config/finer_anchor_criteria_v1.json').read_bytes()).hexdigest()},
            'remaining_native_requirements':['Exact live history and semantic identity screen across current books and saved payloads',
              'Append admission in existing authority.sqlite, preserving closed unit rows and event-chain prefix',
              'Verified dependency binding and exact pre-send request identity after each newly accepted predecessor',
              'Current price/usage/transport proof and full native rehearsal before any credential access or request']}


def candidate_body(slot,predecessor=None):
    original=dict(slot);h=original.pop('definition_sha256')
    require(sha(original)==h,'Candidate slot drift')
    turns=[deepcopy(slot['user_messages'][0])]
    if slot['stage']=='update':
        require(predecessor is not None and predecessor['slot_id']==slot['dependency'] and
                predecessor['state']=='accepted' and predecessor['candidate_model']==slot['candidate_model'] and
                predecessor['family']==slot['family'] and predecessor['language']==slot['language'] and
                predecessor['answer_sha256']==hashlib.sha256(predecessor['text'].encode()).hexdigest() and predecessor['text'].strip(),
                'Missing, changed, cross-model or uncertain predecessor')
        turns += [{'role':'assistant','content':predecessor['text']},deepcopy(slot['user_messages'][1])]
    else:require(predecessor is None,'Initial turn cannot borrow a saved answer')
    text='Conversation so far (reply only to the final user turn):\n\n'+'\n\n'.join(
        '<'+m['role']+' turn="'+str(i)+'">\n'+m['content']+'\n</'+m['role']+'>' for i,m in enumerate(turns,1))
    return {**deepcopy(slot['settings']),'system_instruction':slot['system_instruction'],'input':text}


def cost_scenario():
    # Published standard rates observed 2026-11-16; a scenario, never invoice/admission.
    rates={'gemini-4-carbon':('2','10',8,16000,8192),
           'gemini-4-hydrogen':('1.5','7.5',8,16000,8192),
           'gemini-3.8-flash':('.75','3.75',12,32000,8192),
           'MiniMax-M3':('.30','1.20',12,32000,32768)}
    rows=[]
    for model,(inp,out,count,tin,tout) in rates.items():
        token=(Decimal(inp)*tin+Decimal(out)*tout)/1000000
        quote=((token*Decimal('1.30')+Decimal('.01'))*1000000).to_integral_value(rounding=ROUND_CEILING)
        rows.append({'model':model,'calls':count,'input_tokens_scenario':tin,'output_including_thinking_tokens_scenario':tout,
                     'input_usd_per_million':inp,'output_usd_per_million':out,'quote_micro_per_call':int(quote)})
    total=sum(r['calls']*r['quote_micro_per_call'] for r in rows)
    require(total<=5000000,'Scenario exceeds proposed full hold')
    return {'rows':rows,'conservative_total_micro':total,'proposed_full_hold_micro':5000000,
            'actual_reservation_micro':0,'actual_usage_unknown':True,'not_a_billing_cap':True,
            'margin':'30% plus $0.01 per request; no cache discounts, tools or paid grounding',
            'sources':['https://aistudio.google.com/docs/pricing','https://platform.minimax.io/docs/pricing/overview'],
            'observed_at':'2026-11-16T12:16:18Z','refresh_before_admission':True,
            'limits':'Input figures are conservative scenarios, not enforced provider token caps. Actual consistent token usage must be priced and checked; unexpected fees/usage or possible cap breach stops further dispatch.'}
