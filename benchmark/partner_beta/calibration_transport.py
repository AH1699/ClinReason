"""Fixed calibration payload/usage adapter for the existing owned operator.

No networking, credentials, ledger, score adoption or mutable experiment design.
The only transport representation is stateless JSON context, as in prior units.
"""
from copy import deepcopy
from decimal import Decimal, ROUND_CEILING
import hashlib
import json

from . import interpretation_calibration as local
from . import semantic_quote_provider_v3 as wire

VERSION='fresh-interpretation-native-1'
UID='fresh-interpretation-calibration-v1'
PRICE='data/proposals/fresh_calibration_prices.json'
ROLES={'candidate_lite':('google','gemini-3.5-flash-lite'),
       'candidate_argon':('google','gemini-4-argon'),
       'review_google':('google','gemini-3.8-flash'),
       'review_minimax':('minimax','MiniMax-M3')}
require=local.require
money=lambda x:str(Decimal(x).quantize(Decimal('.000001'),rounding=ROUND_CEILING))


def prices():
    v=json.loads((local.ROOT/PRICE).read_bytes())
    require(v['standard_rates']=={'gemini-3.5-flash-lite':['0.30','2.50'],'gemini-4-argon':['2.00','10.00'],
            'gemini-3.8-flash':['0.75','3.75'],'MiniMax-M3':['0.30','1.20']},'Price design changed')
    require((v['input_token_scenario'],v['serialized_payload_byte_limit'],v['billed_output_scenario'],
        v['reserve_multiplier'],v['reserve_fee_per_request_usd'],v['usage_fee_per_request_usd'],
        v['unit_envelope_usd'],v['unit_seconds'])==(65536,61440,32768,'1.30','0.10','0.01','30.870000',3600),
        'Fixed conservative envelope changed')
    return v


def rows():
    result=[];prior={};d=local.design()
    for item in local.inventory(d):
        f=next(f for f in d['families'] if f['id']==item['family'])
        role='candidate_lite' if item['candidate']==d['protocol']['candidates'][0] else 'candidate_argon'
        # Content identity is independent of run/version/family wrapper names.
        descriptor={'facts':f['facts'][item['language']],
            'requests':f['requests'][item['language']][item['condition']],
            'language':item['language'],'stage':item['stage'],'candidate':item['candidate']}
        candidate_id='semantic__'+local.sha({**descriptor,'role':'candidate'})
        parent=[] if item['stage']=='initial' else [prior[item['id'].rsplit('__',1)[0]+'__initial']]
        result.append({'id':candidate_id,'kind':role,'stage':item['stage'],'cell_id':item['id'],
            'model':item['candidate'],'dependencies':parent,'task':'candidate','item':item})
        prior[item['id']]=candidate_id
        for judge_role in ('review_google','review_minimax'):
            judge=ROLES[judge_role][1]
            result.append({'id':'semantic__'+local.sha({**descriptor,'role':'review','judge':judge}),
                'kind':judge_role,'stage':item['stage'],'cell_id':item['id'],'model':judge,
                'dependencies':[candidate_id,*parent],'task':'review','item':item})
    require(len(result)==96 and len({r['id'] for r in result})==96,'Exact finite cycle required')
    return result


def local_input(planned,claims,*,include_reviews=False):
    value=local.template();bank={r['id']:r for r in value['records']};byjob={r['job_id']:r for r in claims}
    for row in planned:
        claim=byjob.get(row['id']);dst=bank[row['cell_id']]
        if row['task']=='review':dst=dst['reviews'][row['model']]
        if claim is None:continue
        state=claim['state'];require(state in ('accepted','rejected','unknown'),'Active evidence has no closed readout')
        if state!='accepted':dst['state']=state;continue
        if row['task']=='candidate':
            dst.update(state='provided',answer=deepcopy(claim['value']['answer']),
                       context_sha256=claim['context']['context_sha256'])
        elif include_reviews:
            dst.update(state='provided',answer_sha256=claim['context']['answer']['sha256'],
                context_sha256=claim['context']['context_sha256'],value=deepcopy(claim['value']['review']))
    return value


def context(plan,row,accepted):
    require(row in plan['manifest']['rows'],'Unknown fixed row')
    # The operator supplies accepted records only, with immutable origin bindings.
    value=local_input(plan['manifest']['rows'],list(accepted.values()))
    item=row['item'];d=local.design();bank={r['id']:r for r in value['records']}
    ctx=local.context(d,item,bank);require(ctx is not None,'Missing own complete initial answer')
    ch=local.sha(ctx);provider,model=ROLES[row['kind']]
    answer=None;payload_data=None
    if row['task']=='candidate':
        instruction=ctx[0]['content'];payload_data={'conversation':ctx[1:]}
    else:
        require(bank[item['id']]['state']=='provided','Missing complete candidate answer')
        answer=bank[item['id']]['answer']
        packet=next(p for p in local.analyze(value)['judge_packets']
                    if p['binding']['record_id']==item['id'] and p['reviewer']==model)
        payload_data=deepcopy(packet['payload']);instruction=payload_data.pop('instruction')
        # Mechanical state vocabulary, not an added grade/clinical requirement.
        payload_data['observation_contract']={
            'states':sorted(local.evidence.STATES),'stance_by_state':{
                'supported':['support'],'opposed':['oppose'],'conflicting':['support','oppose'],
                'unclear':['unclear'],'not_observed':[],'not_reviewed':[]},
            'rules':'Return only the exact completed review_template JSON. Keep all keys and reviewer identity. '
                'Every reviewed feature needs rationale. Evidence uses exact answer substrings and Unicode codepoint '
                'start/end offsets. not_observed requires whole-answer review. Only unclear may have possible_states '
                '(2–4 distinct supported/not_observed/opposed/conflicting alternatives). Other states use []. '
                'Keep unresolved meanings unresolved; do not force a classification. No numerical scores.'}
    if provider=='google':
        body={'model':model,'system_instruction':instruction,'input':wire.encoded(payload_data).decode(),
              'store':False,'stream':False,'generation_config':{'max_output_tokens':32768,'thinking_level':'medium'}}
    else:
        body={'model':model,'messages':[{'role':'system','content':instruction},
            {'role':'user','content':wire.encoded(payload_data).decode()}],
            'max_completion_tokens':32768,'stream':False,'reasoning_split':True,
            'thinking':{'type':'adaptive'},'service_tier':'standard'}
    require(len(wire.encoded(body))<=prices()['serialized_payload_byte_limit'],
            'Payload exceeds fixed byte allowance; stop without truncation or refill')
    return {'payload':body,'provider':provider,'model':model,'endpoint_descriptor':wire.ENDPOINTS[provider],
        'context_sha256':ch,'visible_context':ctx,'answer':deepcopy(answer),
        'reviewer_id':None if row['task']=='candidate' else model,
        'headers_without_auth':{'Api-Revision':'2026-05-20'} if provider=='google' else {}}


def cost():
    rate=prices();counts={k:sum(r['kind']==k for r in rows()) for k in ROLES};result=[]
    for role,(_,model) in ROLES.items():
        ri,ro=map(Decimal,rate['standard_rates'][model])
        q=money((65536*ri+32768*ro)/1000000*Decimal('1.30')+Decimal('.10'))
        result.append({'role':role,'model':model,'calls':counts[role],'per_request_usd':q,
                       'sum_usd':money(Decimal(q)*counts[role])})
    total=sum(Decimal(r['sum_usd']) for r in result)
    require(total<=Decimal(rate['unit_envelope_usd']),'Envelope insufficient')
    return {'roles':result,'request_sum_usd':money(total),'outer_reservation_usd':rate['unit_envelope_usd'],
            'input_token_scenario':65536,'payload_byte_limit':61440,'billed_output_scenario':32768,
            'invoice_verified':False,'actual_reservation':False}


def evaluate(m,row,ctx,response):
    value=bill=None;failure='provider_or_observation_contract'
    try:
        raw=local.inputs.decode(response['raw'])
        require(type(raw) is dict and raw.get('model')==row['model'],'Unattributable model')
        u=wire._usage(ctx['provider'],raw)
        # Reuse checked provider totals; MiniMax completion already includes thinking.
        inp=u['total_input_tokens'] if ctx['provider']=='google' else u['prompt_tokens']
        out=u['total_output_tokens']+u['total_thought_tokens'] if ctx['provider']=='google' else u['completion_tokens']
        ri,ro=map(Decimal,m['prices']['roles'][row['kind']]);token=(inp*ri+out*ro)/1000000
        amount=money(token*Decimal('1.30')+Decimal('.01'))
        maximum=next(r['per_request_usd'] for r in cost()['roles'] if r['role']==row['kind'])
        bill={'token_estimate_usd':money(token),'estimated_reserved_usd':amount,'invoice_verified':False,
            'unexpected':response['http_status']!=200 or raw.get('fees_uncertain',False) is not False or
                inp>65536 or out>32768 or Decimal(amount)>Decimal(maximum) or
                u.get('total_tool_use_tokens',0)!=0,'usage':u}
        require(response['http_status']==200,'Provider rejection')
        text=wire._text(ctx['provider'],raw)
        require('<think>' not in text and '</think>' not in text,'Visible text only')
        if row['task']=='candidate':
            value={'answer':{'text':text,'sha256':local.evidence.text_sha(text),'complete':True}}
        else:
            rv=local.inputs.decode(text.encode())
            interpreted=local.evaluate(local.design(),row['item'],ctx['answer'],rv,row['model'])
            value={'review':rv,'interpretation':interpreted,'canonical_score':None,'adopted':False}
        failure=None
    except (ValueError,KeyError,TypeError,AttributeError,IndexError):pass
    return value,bill,failure,False


def readout(plan,claims):
    value=local_input(plan['manifest']['rows'],claims,include_reviews=True)
    supplied={r['job_id'] for r in claims}
    for row in plan['manifest']['rows']:
        if row['id'] in supplied:continue
        r=next(r for r in value['records'] if r['id']==row['cell_id'])
        (r if row['task']=='candidate' else r['reviews'][row['model']])['state']='not_dispatched'
    out=local.analyze(value)
    # This pure converter never confers provider provenance; the existing
    # authenticated archive caller supplies that separately after closed replay.
    out['candidate_packets']=[];out['judge_packets']=[]
    return out
