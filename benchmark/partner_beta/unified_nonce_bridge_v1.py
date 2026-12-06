"""Prospective short-token identity with full host binding; no transport or repair.

Raw provider bytes remain authoritative. Canonical collector receipts below are
explicit host derivations, never claims that the provider echoed long hashes.
Original collector/scoring/rubrics are unchanged. Semantic exclusion IDs remain
identical across wire versions so renaming cannot permit a consumed target.
"""
from copy import deepcopy
from decimal import Decimal
import base64
from . import unified_provider_bridge_v1 as old
from .adapter import strict_json

require=old.require;sha=old.scoring.sha;encoded=old.encoded;digest=old.digest
VERSION='unified-nonce-bridge-v1'


def wrap(bundle, selected_ids, prices, now):
    old.verify(bundle)
    require(selected_ids and len(set(selected_ids))==len(selected_ids),'Distinct fixed selection')
    bank={r['id']:r for r in bundle['requests']};require(set(selected_ids)<=set(bank),'Unknown selection')
    requests=[]
    for ident in selected_ids:
        original=bank[ident];p=deepcopy(original['packet'])
        binding={'protocol':VERSION,'source_packet_sha256':sha(p),'source_bundle_sha256':bundle['bundle_sha256']}
        token='r'+sha(binding)[:16]
        p['payload'].pop('packet_id');p['payload'].pop('answer_sha256');p['payload']['review_token']=token
        schema=p['output_schema'];schema['properties'].pop('packet_id');schema['properties'].pop('answer_sha256')
        schema['properties']['review_token']={'type':'string','enum':[token]}
        schema['required']=[k for k in schema['required'] if k not in ('packet_id','answer_sha256')]+['review_token']
        p['instruction']+=' Echo review_token exactly. The host binds this token to the complete request and answer; do not return packet_id or answer_sha256.'
        settings=bundle['settings_by_judge'][p['judge']];q=old.quote(settings,prices,now);body=old._body(p,settings);raw=encoded(body)
        require(len(raw)+4096<=q['input_scenario_tokens'],'Input exceeds scenario')
        r={'id':sha(binding),'semantic':original['semantic'],'logical':sha({'original_logical':original['logical'],'protocol':VERSION}),
           'payload_sha256':digest(raw),'provider':original['provider'],'judge':original['judge'],'model':original['model'],
           'endpoint':original['endpoint'],'body':body,'request_bytes_base64':base64.b64encode(raw).decode(),
           'quote':q,'quote_micro':int(Decimal(q['conservative_reservation_scenario_usd'])*1000000),
           'review_token':token,'binding':binding,'source_request_id':ident,'packet':deepcopy(original['packet']),
           'collector_payload_sha256':original['collector_payload_sha256']}
        requests.append(r)
    require(len({r['review_token'] for r in requests})==len(requests),'Token collision')
    v={'format':VERSION,'original_bundle':deepcopy(bundle),'selected_ids':list(selected_ids),'prices':deepcopy(prices),
       'prepared_at':now,'requests':requests,'maximum_calls':len(requests),'planned_criterion_observations':len(bundle['plan']['criteria'])*2}
    v['bundle_sha256']=sha(v);return v


def verify(bundle):
    require(bundle==wrap(bundle['original_bundle'],bundle['selected_ids'],bundle['prices'],bundle['prepared_at']),'Identity bundle drift')


def canonical_receipt(bundle,request,text):
    """Validate new wire contract, then bind identities from the frozen host map."""
    value=strict_json(text,old.LIMIT)
    old.collector.exact(value,('review_token','whole_answer_reviewed','criteria','critical_errors'))
    require(value['review_token']==request['review_token'],'Review token mismatch')
    canonical={k:v for k,v in value.items() if k!='review_token'}
    canonical.update(packet_id=request['packet']['id'],answer_sha256=request['packet']['payload']['answer_sha256'])
    return old.collector.capture(bundle['original_bundle']['plan'],request['packet'],encoded(canonical))


def capture(bundle,ident,status,raw,complete=True):
    verify(bundle);require(type(raw) is bytes and len(raw)<=old.LIMIT+1 and type(complete) is bool and
                           type(status) is int and 100<=status<=599,'Bounded exact capture')
    require(len(raw)<=old.LIMIT or not complete,'Oversize complete response')
    r=next((r for r in bundle['requests'] if r['id']==ident),None);require(r is not None,'Unknown request')
    e={'outcome':'rejected','review_receipt':None,'accounting':None,'accounting_error':None,'stop_reasons':[],
       'can_continue':False,'accounting_is_provisional':not complete,'actual_charges_unknown':True,'hold_release_authorized':False,
       'review_receipt_origin':'host_bound_derivation_after_exact_token_validation','review_text_sha256':None}
    def unavailable(state,reason):
        e['outcome']=state;e['review_receipt']={'packet_id':r['packet']['id'],'payload_sha256':r['collector_payload_sha256'],'state':state,'reason':reason}
    try:data=strict_json(raw,old.LIMIT);old.usage.finite_json(data);require(type(data) is dict,'Object required')
    except (ValueError,TypeError,UnicodeError,RecursionError):data=None;e['accounting_error']='unavailable_or_invalid_usage'
    if data is not None:
        try:e['accounting']=old.usage.account({'judge':r['provider'],'model':r['model'],'quote':r['quote']},data)
        except (ValueError,TypeError,KeyError,ArithmeticError):e['accounting_error']='usage_or_fees_unclassified'
    if not complete:
        unavailable('unknown','Incomplete capture; delivery uncertain');e['stop_reasons'].append('incomplete_capture')
    elif status!=200 or data is None or data.get('model')!=r['model']:
        unavailable('rejected','Provider status/model/JSON rejected');e['stop_reasons'].append('provider_envelope_rejected')
    else:
        try:
            text=old.usage.original_wire._text(r['provider'],data).encode();e['review_text_sha256']=digest(text)
            e['review_receipt']=canonical_receipt(bundle,r,text);e['outcome']=e['review_receipt']['state']
            if e['outcome']!='accepted':e['stop_reasons'].append('review_contract_rejected')
        except (ValueError,TypeError,KeyError,UnicodeError,RecursionError):
            unavailable('rejected','Prospective token/output contract rejected; no identity repaired');e['stop_reasons'].append('token_or_output_rejected')
    if e['accounting'] is None:e['stop_reasons'].append('unknown_accounting')
    elif e['accounting']['state']!='consistent_conservative_estimate':e['stop_reasons'].append('outside_reserved_scenario')
    e['can_continue']=not e['stop_reasons']
    return {'format':VERSION+'-capture','bundle_sha256':bundle['bundle_sha256'],'request_id':ident,
            'request_body_sha256':r['payload_sha256'],'http_status':status,'complete':complete,
            'raw_base64':base64.b64encode(raw).decode(),'raw_sha256':digest(raw),'evaluation':e}


def replay(bundle,captures):
    verify(bundle);seen=set();receipts=[];counts={};known=0;unknown=0
    for c in captures:
        ident=c['request_id'];require(ident not in seen,'Duplicate response');seen.add(ident)
        require(c==capture(bundle,ident,c['http_status'],base64.b64decode(c['raw_base64'],validate=True),c['complete']),'Saved bytes/derivation changed')
        e=c['evaluation'];receipts.append(e['review_receipt']);counts[ident]=e['outcome']
        if e['accounting'] is None or e['accounting_is_provisional']:unknown+=1
        else:known+=e['accounting']['estimate_micro']
    original=bundle['original_bundle'];projected=old.collector.project(original['plan'],original['sources'],receipts)
    return {'format':VERSION+'-replay','planned_requests':len(bundle['requests']),'captured_requests':len(captures),
            'outcomes':{r['id']:counts.get(r['id'],'no_saved_capture') for r in bundle['requests']},'collector':projected,
            'known_conservative_usage_estimate_micro':known,'unknown_usage_captures':unknown,
            'host_bound_identity_derivations':True,'wire_protocol_changed':True,'rubric_changed':False,
            'historical_scores_changed':False,'provider_calls_made_by_replay':0}


def software_envelope(request,level=3):
    d=old.software_envelope(request,level)
    text=old.usage.original_wire._text(request['provider'],d);v=__import__('json').loads(text)
    v.pop('packet_id');v.pop('answer_sha256');v['review_token']=request['review_token']
    if request['provider']=='google':d['steps'][0]['content'][0]['text']=encoded(v).decode()
    else:d['choices'][0]['message']['content']=encoded(v).decode()
    return d
