"""Six verified-unsent first reviews; attempt aliases retain canonical origins."""
from copy import deepcopy
import base64,json
from . import actual_answer_review_carry_v4 as original
from .adapter import strict_json
old=original.old;require=original.require;sha=original.sha;encoded=original.encoded;digest=original.digest
VERSION='actual-answer-remaining-v4'
FIELDS=('id','logical','semantic','payload_sha256')


def prepare(bundle,snapshot,prices,now):
    original.verify(bundle);rows=snapshot['tables']['requests'];units=snapshot['tables']['units']
    first=[next(x for x in rows if x['id']==r['id']) for r in bundle['requests']]
    unit=first[0]['unit'];require(next(u for u in units if u['id']==unit)['state']=='closed','Closed origin required')
    require(first[0]['state']=='accepted' and first[1]['state']=='unknown','Completed and charge-unknown requests excluded')
    requests=[];host={}
    for pos,r in enumerate(bundle['requests'][2:],2):
        row=first[pos]
        require(row['unit']==unit and row['position']==pos and row['state']=='not_dispatched' and row['cost'] is None and row['result_hash'] is None,'Only verified unsent origins')
        require(all(row[k]==r[k] for k in FIELDS),'Original identity changed')
        for u in units:require(r['semantic'] not in {e['canonical_semantic'] for e in json.loads(u['spec']).get('recovery_origins',[])},'Origin already attempted')
        edge={'origin_unit':unit,'origin_position':pos,'origin_identity':{k:r[k] for k in FIELDS},'canonical_semantic':r['semantic']}
        binding={'protocol':VERSION,'original_bundle_sha256':bundle['bundle_sha256'],**edge};token='r'+sha(binding)[:16]
        packet=deepcopy(r['packet']);packet['payload']['review_token']=token
        packet['output_schema']=original.schema(token,packet['payload']['evidence_catalogue'],[e['id'] for e in packet['payload']['critical_error_definitions']])
        body=old._body(packet,bundle['settings'][r['judge']])
        if r['judge']=='google':body['response_format']['schema']=original.native_shape(packet['output_schema'])
        raw=encoded(body);q=original.quote(bundle['settings'][r['judge']],prices,now)
        require(len(raw)+4096<=q['input_scenario_tokens'],'Exact bounded scenario')
        v=deepcopy(r);v.update(id=sha(binding),logical=sha({'origin_logical':r['logical'],'attempt_protocol':VERSION}),
            semantic=sha({'canonical_semantic':r['semantic'],'attempt_protocol':VERSION}),canonical_semantic=r['semantic'],origin_request_id=r['id'],origin_position=pos,
            origin_identity=edge['origin_identity'],ledger_semantic_is_attempt_alias=True,binding=binding,review_token=token,packet=packet,body=body,
            payload_sha256=digest(raw),request_bytes_base64=base64.b64encode(raw).decode(),quote=q,quote_micro=int(original.Decimal(q['conservative_reservation_scenario_usd'])*1000000))
        requests.append(v);host[v['id']]=deepcopy(bundle['host_only_maps'][r['id']])
    v={'format':VERSION,'original_bundle':deepcopy(bundle),'origin_snapshot':deepcopy(snapshot),'prices':deepcopy(prices),'prepared_at':now,
        'config':deepcopy(bundle['config']),'accepted':deepcopy(bundle['accepted']),'settings':deepcopy(bundle['settings']),
        'requests':requests,'host_only_maps':host,'maximum_calls':6,'planned_example_observations':12,'planned_critique_observations':42,
        'excluded_consumed_request_ids':[r['id'] for r in bundle['requests'][:2]]}
    v['bundle_sha256']=sha(v);return v


def verify(bundle):
    if bundle['format']==original.VERSION:return original.verify(bundle)
    require(bundle==prepare(bundle['original_bundle'],bundle['origin_snapshot'],bundle['prices'],bundle['prepared_at']),'Exact unsent-origin binding')


receipt=original.receipt
software_envelope=original.software_envelope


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
            records.append({'request_id':ident,'criterion_id':r['criterion_id'],'language':r['language'],'judge':r['judge'],
                            'model':r['model'],'review':e['review_receipt']['review'],'host_map':bundle['host_only_maps'][ident]})
    return {'planned_requests':6,'planned_example_observations':12,'planned_critique_observations':42,
            'captured_requests':len(captures),'outcomes':{r['id']:outcomes.get(r['id'],'no_saved_capture') for r in bundle['requests']},
            'records':records,'known_conservative_usage_estimate_micro':known,'unknown_usage_captures':unknown,
            'provider_calls_made_by_replay':0,'drafts_adopted':False,'historical_scores_changed':False}


