"""Exact prospective candidate/criterion compilation; no I/O to providers or books."""
from copy import deepcopy
from decimal import Decimal, ROUND_CEILING
import base64
import json
from . import actual_answer_plan_v4 as design
from . import unified_five_level_panel_v1 as original
from . import unified_provider_bridge_v1 as bridge
from . import unified_scoring_v1 as scoring
from .unified_scoring_design_v1 import require


def candidate_quote(model,prices):
    rate=prices['candidate_rates'][model]
    token=(Decimal(rate['input_rate_per_million_usd'])*16000+
           Decimal(rate['output_rate_per_million_usd'])*8192)/1000000
    conservative=(token*Decimal('1.30')+Decimal('.01')).quantize(Decimal('.000001'),rounding=ROUND_CEILING)
    return {'input_scenario_tokens':16000,'billed_output_scenario_tokens':8192,
            'input_rate_per_million_usd':rate['input_rate_per_million_usd'],
            'output_rate_per_million_usd':rate['output_rate_per_million_usd'],
            'conservative_reservation_scenario_usd':str(conservative),'hard_bound':False,'invoice_verified':False}


def candidate_request(slot,accepted,prices):
    body=design.candidate_body(slot,accepted.get(slot['dependency']))
    raw=bridge.encoded(body);quote=candidate_quote(slot['candidate_model'],prices)
    require(len(raw)+4096<=quote['input_scenario_tokens'],'Candidate context exceeds fixed input scenario')
    meaning={'role':'candidate','provider':'google','model':slot['candidate_model'],
             'family':slot['family'],'language':slot['language'],'stage':slot['stage'],
             'input_sha256':scoring.text_sha(body['input']),
             'system_sha256':scoring.text_sha(body['system_instruction'])}
    semantic=scoring.sha(meaning)
    return {'kind':'candidate','slot_id':slot['id'],'provider':'google','model':slot['candidate_model'],
            'family':slot['family'],'language':slot['language'],'stage':slot['stage'],
            'id':scoring.sha({'semantic':semantic,'settings':slot['settings']}),'semantic':semantic,
            'logical':scoring.sha({k:meaning[k] for k in ('role','provider','model','family','language','stage')}),
            'body':body,'payload_sha256':bridge.digest(raw),'request_bytes_base64':base64.b64encode(raw).decode(),
            'endpoint':bridge.ENDPOINTS['google'],'quote':quote,
            'quote_micro':int(Decimal(quote['conservative_reservation_scenario_usd'])*1000000)}


def candidate_capture(request,status,raw,complete):
    require(type(raw) is bytes and len(raw)<=bridge.LIMIT+1,'Bounded original bytes')
    result={'outcome':'unknown' if not complete else 'rejected','answer':None,'accounting':None,
            'accounting_is_provisional':not complete,'can_continue':False,'stop_reasons':[]}
    data=None
    try:
        data=bridge.strict_json(raw,bridge.LIMIT);bridge.usage.finite_json(data)
        require(type(data) is dict,'Provider object required')
        result['accounting']=bridge.usage.account({'judge':'google','model':request['model'],'quote':request['quote']},data)
    except (ValueError,TypeError,KeyError,ArithmeticError,UnicodeError,RecursionError):
        result['stop_reasons'].append('unknown_or_inconsistent_usage')
    try:
        require(complete and status==200 and type(data) is dict and data.get('model')==request['model'],'Incomplete or rejected provider envelope')
        text=bridge.usage.original_wire._text('google',data)
        require(len(text.encode())<=64000,'Candidate answer exceeds fixed collector bound')
        result['answer']={'slot_id':request['slot_id'],'candidate_model':request['model'],'family':request['family'],
             'language':request['language'],'stage':request['stage'],'state':'accepted','text':text,
             'answer_sha256':scoring.text_sha(text),'candidate_request_id':request['id'],
             'candidate_payload_sha256':request['payload_sha256']}
        result['outcome']='accepted'
    except (ValueError,TypeError,KeyError,UnicodeError,RecursionError):
        result['stop_reasons'].append('candidate_envelope_or_output_rejected')
    if not complete:result['stop_reasons'].append('incomplete_capture')
    if result['accounting'] is not None and result['accounting']['state']!='consistent_conservative_estimate':
        result['stop_reasons'].append('outside_reserved_scenario')
    result['can_continue']=not result['stop_reasons']
    return {'kind':'candidate','request_id':request['id'],'request_body_sha256':request['payload_sha256'],
            'http_status':status,'complete':complete,'raw_sha256':bridge.digest(raw),
            'raw_base64':base64.b64encode(raw).decode(),'evaluation':result}


def reviews(plan,accepted,prices,prepared_at):
    from . import actual_answer_bridge_v4 as review
    bundle=review.prepare(plan,accepted,original.settings(),prices,prepared_at)
    requests=[{**r,'bundle_sha256':bundle['bundle_sha256']} for r in bundle['requests']]
    return [bundle],requests
