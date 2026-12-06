"""Exact request/capture construction for the fixed broader unit; no transport."""
from decimal import Decimal, ROUND_CEILING
import base64
from . import plan as design, review
from benchmark.partner_beta import actual_answer_collection_v4 as prior
from benchmark.partner_beta import unified_provider_bridge_v1 as wire
from benchmark.partner_beta import unified_five_level_panel_v1 as judges

require=design.require


def quote(kind, model, provider, prices, now):
    if kind=='candidate':
        require(provider=='google' and model in design.MODELS, 'Fixed candidate models')
        setting={**judges.settings()['google'],'model':model}
        sheet={**prices,'rates':{**prices['rates'],'google':prices['candidate_rates'][model]}}
        wire.quote(setting,sheet,now)
        rate=prices['candidate_rates'][model];inputs=98304;outputs=8192
    else:
        setting=judges.settings()[provider];require(setting['model']==model,'Fixed judge model')
        wire.quote(setting,prices,now);rate=prices['rates'][provider]
        inputs=262144;outputs=8192 if provider=='google' else 32768
    token=(Decimal(rate['input_rate_per_million_usd'])*inputs+Decimal(rate['output_rate_per_million_usd'])*outputs)/1000000
    reserve=(token*Decimal('1.30')+Decimal('.01')).quantize(Decimal('.000001'),rounding=ROUND_CEILING)
    return {'input_scenario_tokens':inputs,'billed_output_scenario_tokens':outputs,
        'input_rate_per_million_usd':rate['input_rate_per_million_usd'],
        'output_rate_per_million_usd':rate['output_rate_per_million_usd'],
        'token_scenario_usd':str(token),'conservative_reservation_scenario_usd':str(reserve),
        'hard_bound':False,'invoice_verified':False}


def request(plan, template, accepted, prices, now):
    if template['kind']=='candidate':
        slot=next(s for s in plan['candidate_slots'] if s['id']==template['slot_id'])
        body=design.candidate_body(plan,slot,accepted);provider='google';model=slot['candidate_model']
        meaning={'role':'candidate','provider':provider,'model':model,'family':slot['family'],
                 'language':slot['language'],'stage':slot['stage'],
                 'input_sha256':design.digest(body['input'].encode()),
                 'system_sha256':design.digest(body['system_instruction'].encode())}
        semantic=design.sha(meaning);logical=design.sha({k:meaning[k] for k in ('role','provider','model','family','language','stage')})
        ident=design.sha({'semantic':semantic,'settings':slot['settings']})
        extra={k:slot[k] for k in ('family','language','stage')}
    else:
        slot=next(s for s in plan['review_slots'] if s['id']==template['slot_id'])
        compiled=review.prepare(plan,slot,accepted);body=review.provider_body(compiled)
        provider=slot['judge'];model=compiled['settings']['model'];ident=compiled['identity_sha256']
        # Canonical scope includes exactly the unreviewed criterion set, not an attempt nonce.
        semantic=design.sha({'role':'broader_multicriterion_review','model':model,
                            'answers':sorted(a['answer_sha256'] for a in compiled['host_map'].values()),
                            'criteria':slot['criterion_ids'],'stage':slot['stage'],'language':slot['language']})
        logical=design.sha({'semantic':semantic,'protocol':design.VERSION})
        extra={'compiled_review':compiled,'language':slot['language']}
    q=quote(template['kind'],model,provider,prices,now);raw=wire.encoded(body)
    require(len(raw)+4096<=q['input_scenario_tokens'],'Whole payload outside declared scenario; no truncation')
    return {'kind':template['kind'],'slot_id':template['slot_id'],'id':ident,'logical':logical,'semantic':semantic,
            'payload_sha256':wire.digest(raw),'provider':provider,'model':model,'body':body,
            'request_bytes_base64':base64.b64encode(raw).decode(),'endpoint':wire.ENDPOINTS[provider],
            'quote':q,'quote_micro':int(Decimal(q['conservative_reservation_scenario_usd'])*1000000),**extra}


def capture(r,status,raw,complete):
    if r['kind']=='candidate':return prior.candidate_capture(r,status,raw,complete)
    require(type(raw) is bytes and len(raw)<=wire.LIMIT+1 and type(complete) is bool and type(status) is int and 100<=status<=599,'Bounded capture')
    require(len(raw)<=wire.LIMIT or not complete,'Oversize complete response')
    e={'outcome':'rejected','review_receipt':None,'accounting':None,'accounting_error':None,'stop_reasons':[],
       'can_continue':False,'accounting_is_provisional':not complete,'actual_charges_unknown':True,'hold_release_authorized':False}
    try:
        data=wire.strict_json(raw,wire.LIMIT);wire.usage.finite_json(data);require(type(data) is dict,'Provider object')
    except (ValueError,TypeError,UnicodeError,RecursionError):data=None;e['accounting_error']='unavailable_or_invalid_usage'
    if data is not None:
        try:e['accounting']=wire.usage.account({'judge':r['provider'],'model':r['model'],'quote':r['quote']},data)
        except (ValueError,TypeError,KeyError,ArithmeticError):e['accounting_error']='usage_or_fees_unclassified'
    if not complete:e['outcome']='unknown';e['stop_reasons'].append('incomplete_capture')
    elif status!=200 or data is None or data.get('model')!=r['model']:e['stop_reasons'].append('provider_envelope_rejected')
    else:
        try:
            text=wire.usage.original_wire._text(r['provider'],data).encode()
            e['review_receipt']=review.validate(r['compiled_review'],text);e['outcome']='accepted'
        except (ValueError,TypeError,KeyError,UnicodeError,RecursionError):e['stop_reasons'].append('token_or_output_rejected')
    if e['accounting'] is None:e['stop_reasons'].append('unknown_accounting')
    elif e['accounting']['state']!='consistent_conservative_estimate':e['stop_reasons'].append('outside_reserved_scenario')
    e['can_continue']=not e['stop_reasons']
    return {'format':'common-category-answers-capture-v1','request_id':r['id'],'request_body_sha256':r['payload_sha256'],
            'http_status':status,'complete':complete,'raw_base64':base64.b64encode(raw).decode(),
            'raw_sha256':wire.digest(raw),'evaluation':e}
