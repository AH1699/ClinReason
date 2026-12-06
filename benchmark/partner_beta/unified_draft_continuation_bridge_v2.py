"""Seven proven-unsent reviews under explicit v2 wire bounds.

Canonical review identities remain the original v1 semantics. The legacy ledger
requires globally unique keys even for never-dispatched rows; its new semantic
column is explicitly an attempt alias, never a new canonical review. Native
admission must prove origin state and absence of any earlier recovery edge.
"""
from copy import deepcopy
from decimal import Decimal
import base64
from . import unified_draft_review_bridge_v1 as v1
from . import unified_draft_review_contract_v2 as contract
from .adapter import strict_json

old=v1.old;require=v1.require;sha=v1.sha;encoded=v1.encoded;digest=v1.digest
VERSION='unified-draft-continuation-bridge-v2'


def prepare(original,prices,now):
    v1.verify(original);require(len(original['requests'])==8,'Exact original eight-review design')
    requests=[];maps={}
    for position,origin in enumerate(original['requests']):
        if position==0:continue
        canonical=origin['semantic']
        bind={'protocol':VERSION,'origin_request_id':origin['id'],'canonical_semantic':canonical,
              'origin_position':position,'original_bundle_sha256':original['bundle_sha256']}
        token='r'+sha(bind)[:16];packet=deepcopy(origin['packet'])
        packet['payload']['review_token']=token;packet['instruction']=contract.INSTRUCTION;packet['output_schema']=contract.schema(token)
        s=original['settings'][origin['judge']];q=old.quote(s,prices,now);body=old._body(packet,s);raw=encoded(body)
        require(len(raw)+4096<=q['input_scenario_tokens'],'Input exceeds fixed scenario')
        r={k:deepcopy(origin[k]) for k in ('provider','judge','model','endpoint','criterion_id','language','source_binding')}
        r.update(id=sha(bind),logical=sha({'origin_logical':origin['logical'],'protocol':VERSION}),
            semantic=sha({'canonical_semantic':canonical,'origin_request_id':origin['id'],'attempt_protocol':VERSION}),
            canonical_semantic=canonical,ledger_semantic_is_attempt_alias=True,origin_request_id=origin['id'],origin_position=position,
            origin_identity={k:origin[k] for k in ('id','logical','semantic','payload_sha256')},
            payload_sha256=digest(raw),body=body,request_bytes_base64=base64.b64encode(raw).decode(),quote=q,
            quote_micro=int(Decimal(q['conservative_reservation_scenario_usd'])*1000000),review_token=token,packet=packet,binding=bind)
        requests.append(r);maps[r['id']]=deepcopy(original['host_only_maps'][origin['id']])
    require(len(requests)==7 and len({r['canonical_semantic'] for r in requests})==7,'Exact seven origins')
    v={'format':VERSION,'original_bundle':deepcopy(original),'prices':deepcopy(prices),'prepared_at':now,
       'requests':requests,'host_only_maps':maps,'maximum_calls':7,'planned_example_observations':70,'planned_critique_observations':49,
       'original_planned_requests':8,'original_planned_example_observations':80,'original_planned_critique_observations':56,
       'excluded_consumed_request_id':original['requests'][0]['id']}
    v['bundle_sha256']=sha(v);return v


def verify(bundle):
    require(bundle==prepare(bundle['original_bundle'],bundle['prices'],bundle['prepared_at']),'Continuation binding changed')


def receipt(request,text):
    require(request.get('ledger_semantic_is_attempt_alias') is True and request['origin_position'] in range(1,8),'Only new linked unsent reviews')
    # Same local validation; v2 now explicitly communicates those bounds.
    # An old request/token cannot enter this path or be reinterpreted.
    return v1.receipt(request,text)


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
    v={'review_token':request['review_token'],'whole_packet_reviewed':True,
       'examples':{k:{'level':level,'status':'unresolved' if level is None else 'resolved','quotes':[text],
                      'rationale':'Authored software fixture, not semantic validation.'} for k,text in request['packet']['payload']['examples'].items()},
       'critique':{k:{'status':'unclear','rationale':'Software fixture only.'} for k in v1.TOPICS},'verdict':'insufficient_information'}
    text=encoded(v).decode();d={'model':request['model'],'service_tier':'standard'}
    if request['provider']=='google':
        d.update(status='completed',steps=[{'type':'model_output','content':[{'type':'text','text':text}]}],usage={'total_tokens':140,'total_input_tokens':100,'total_output_tokens':30,'total_thought_tokens':10,'total_cached_tokens':0,'total_tool_use_tokens':0,'input_tokens_by_modality':[{'modality':'text','tokens':100}]})
    else:d.update(object='chat.completion',choices=[{'finish_reason':'stop','message':{'role':'assistant','content':text}}],usage={'prompt_tokens':100,'completion_tokens':40,'total_tokens':140,'completion_tokens_details':{'reasoning_tokens':10}})
    return d
