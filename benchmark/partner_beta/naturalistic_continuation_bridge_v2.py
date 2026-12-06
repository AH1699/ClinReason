"""Seven proven-unsent reviews under explicit v2 wire bounds.

Canonical review identities remain the original v1 semantics. The legacy ledger
requires globally unique keys even for never-dispatched rows; its new semantic
column is explicitly an attempt alias, never a new canonical review. Native
admission must prove origin state and absence of any earlier recovery edge.
"""
from copy import deepcopy
from decimal import Decimal
import base64
from . import naturalistic_review_bridge_v1 as v1
from . import naturalistic_unsent_protocol_v2 as recovery
from .adapter import strict_json

old=v1.old;require=v1.require;sha=v1.sha;encoded=v1.encoded;digest=v1.digest
VERSION='naturalistic-continuation-bridge-v2'


def prepare(original,snapshot,prices,now):
    packet=recovery.prepare(original,snapshot,[0]);requests=packet['requests']
    for r in requests:
        q=old.quote(original['settings'][r['judge']],prices,now)
        r['quote']=q;r['quote_micro']=int(Decimal(q['conservative_reservation_scenario_usd'])*1000000)
    v={'format':VERSION,'original_bundle':deepcopy(original),'origin_snapshot':deepcopy(snapshot),
       'prices':deepcopy(prices),'prepared_at':now,'requests':requests,
       'host_only_maps':{r['id']:deepcopy(original['host_only_maps'][r['origin_request_id']]) for r in requests},
       'maximum_calls':7,'planned_example_observations':70,'planned_critique_observations':49,
       'original_planned_requests':8,'original_planned_example_observations':80,'original_planned_critique_observations':56,
       'excluded_consumed_request_id':original['requests'][0]['id']}
    v['bundle_sha256']=sha(v);return v


def verify(bundle):
    require(bundle==prepare(bundle['original_bundle'],bundle['origin_snapshot'],bundle['prices'],bundle['prepared_at']),'Continuation binding changed')


def receipt(request,text):
    require(request.get('ledger_semantic_is_attempt_alias') is True and request['origin_position'] in range(1,8),'Only new linked unsent reviews')
    return recovery.receipt(request,text)


def capture(bundle,ident,status,raw,complete=True):
    verify(bundle);require(type(raw) is bytes and len(raw)<=old.LIMIT+1 and type(complete) is bool and type(status) is int and 100<=status<=599,'Bounded capture')
    require(len(raw)<=old.LIMIT or not complete,'Oversize complete response')
    r=next((r for r in bundle['requests'] if r['id']==ident),None);require(r is not None,'Unknown request')
    e={'outcome':'rejected','review_receipt':None,'accounting':None,'accounting_error':None,'stop_reasons':[],
       'can_continue':False,'accounting_is_provisional':not complete,'actual_charges_unknown':True,'hold_release_authorized':False}
    try:data=strict_json(raw,old.LIMIT);old.usage.finite_json(data);require(type(data) is dict,'Object required')
    except (ValueError,TypeError,UnicodeError,RecursionError):data=None;e['accounting_error']='unavailable_or_invalid_usage'
    if data is not None:
        try:e['accounting']=old.usage.account({'judge':r['provider'],'model':r['model'],'quote':r['quote']},data)
        except (ValueError,TypeError,KeyError,ArithmeticError):e['accounting_error']='usage_or_fees_unclassified'
    if not complete:e['outcome']='unknown';e['stop_reasons'].append('incomplete_capture')
    elif status!=200 or data is None or data.get('model')!=r['model']:e['stop_reasons'].append('provider_envelope_rejected')
    else:
        try:
            text=old.usage.original_wire._text(r['provider'],data).encode();e['review_receipt']=receipt(r,text);e['outcome']='accepted'
        except (ValueError,TypeError,KeyError,UnicodeError,RecursionError):e['stop_reasons'].append('token_or_output_rejected')
    if e['accounting'] is None:e['stop_reasons'].append('unknown_accounting')
    elif e['accounting']['state']!='consistent_conservative_estimate':e['stop_reasons'].append('outside_reserved_scenario')
    e['can_continue']=not e['stop_reasons']
    return {'format':VERSION+'-capture','bundle_sha256':bundle['bundle_sha256'],'request_id':ident,'request_body_sha256':r['payload_sha256'],
            'http_status':status,'complete':complete,'raw_base64':base64.b64encode(raw).decode(),'raw_sha256':digest(raw),'evaluation':e}


def replay(bundle,captures):
    verify(bundle);seen=set();records=[];outcomes={};known=0;unknown=0
    for c in captures:
        ident=c['request_id'];require(ident not in seen,'Duplicate capture');seen.add(ident)
        require(c==capture(bundle,ident,c['http_status'],base64.b64decode(c['raw_base64'],validate=True),c['complete']),'Capture altered')
        e=c['evaluation'];outcomes[ident]=e['outcome']
        if e['accounting'] is None or e['accounting_is_provisional']:unknown+=1
        else:known+=e['accounting']['estimate_micro']
        # Unknown billing/delivery never supplies accepted operational observations.
        if e['outcome']=='accepted' and e['accounting'] is not None and not e['accounting_is_provisional']:
            r=next(r for r in bundle['requests'] if r['id']==ident)
            records.append({'request_id':ident,'canonical_semantic':r['canonical_semantic'],'origin_request_id':r['origin_request_id'],'origin_position':r['origin_position'],'criterion_id':r['criterion_id'],'language':r['language'],'judge':r['judge'],
                            'model':r['model'],'review':e['review_receipt']['review'],'host_map':bundle['host_only_maps'][ident]})
    return {'planned_requests':7,'planned_example_observations':70,'planned_critique_observations':49,
            'captured_requests':len(captures),'outcomes':{r['id']:outcomes.get(r['id'],'no_saved_capture') for r in bundle['requests']},
            'records':records,'known_conservative_usage_estimate_micro':known,'unknown_usage_captures':unknown,
            'original_planned_requests':8,'original_planned_example_observations':80,'original_planned_critique_observations':56,'provider_calls_made_by_replay':0,'drafts_adopted':False,'historical_scores_changed':False}


def software_envelope(request,level=3):
    return v1.software_envelope(request,level)
