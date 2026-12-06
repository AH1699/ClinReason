"""Offline-only seven-origin recovery packet. No admission, transport or unblock.

The legacy unique semantic column is an attempt alias; canonical origin remains
explicit. This package cannot authorize/execute a request or repair any receipt.
"""
from copy import deepcopy
from decimal import Decimal
import base64
from . import naturalistic_review_bridge_v1 as original

require=original.require;sha=original.sha;encoded=original.encoded
VERSION='naturalistic-unsent-evidence-id-v2-offline'
FIELDS=('id','logical','semantic','payload_sha256')


def native_shape(schema):
    """Constrain JSON structure only; exact values/bounds stay prompt+local rules."""
    if isinstance(schema,list):return [native_shape(x) for x in schema]
    if not isinstance(schema,dict):return schema
    removed={'enum','const','minimum','maximum','minLength','maxLength','minItems','maxItems','uniqueItems','pattern','format'}
    return {k:native_shape(v) for k,v in schema.items() if k not in removed}


def origin_proof(bundle,snapshot,captured_positions):
    original.verify(bundle)
    rows=snapshot['tables']['requests'];units=snapshot['tables']['units']
    original_ids={r['id'] for r in bundle['requests']}
    candidates=[r for r in rows if r['id'] in original_ids]
    require(len(candidates)==8 and captured_positions==[0],'Exact closed original scope/capture inventory')
    origin_unit=next(r['unit'] for r in candidates if r['position']==0)
    require(next(u for u in units if u['id']==origin_unit)['state']=='closed','Original unit not closed')
    excluded=bundle['requests'][0];first=next(r for r in candidates if r['id']==excluded['id'])
    require(first['state']=='unknown' and first['result_hash'] and first['cost'] is None,'Unknown first request remains protected')
    selected=[]
    for pos,r in enumerate(bundle['requests'][1:],1):
        row=next(x for x in candidates if x['id']==r['id'])
        require(row['unit']==origin_unit and row['position']==pos and row['state']=='not_dispatched' and row['cost'] is None and row['result_hash'] is None,'Only exact never-dispatched origin')
        require(all(row[k]==r[k] for k in FIELDS),'Origin identity drift')
        selected.append({'origin_unit':origin_unit,'origin_position':pos,'origin_identity':{k:r[k] for k in FIELDS},'canonical_semantic':r['semantic']})
    canonical={r['canonical_semantic'] for r in selected}
    import json
    for unit in units:
        require(not canonical&{e['canonical_semantic'] for e in json.loads(unit['spec']).get('recovery_origins',[])},'Origin already has recovery attempt')
    return {'selected':selected,'excluded_identity':{k:excluded[k] for k in FIELDS},'excluded_position':0,
            'blocked_reason':snapshot['tables']['epoch'][0]['blocked_reason'],'old_hold_release':False}


def prepare(bundle,snapshot,captured_positions):
    proof=origin_proof(bundle,snapshot,captured_positions);requests=[]
    for edge in proof['selected']:
        origin=bundle['requests'][edge['origin_position']]
        binding={'protocol':VERSION,'original_bundle_sha256':bundle['bundle_sha256'],**edge}
        token='r'+sha(binding)[:16];packet=deepcopy(origin['packet']);packet['payload']['review_token']=token
        packet['output_schema']=original.schema(token,packet['payload']['evidence_catalogue'])
        body=original.old._body(packet,bundle['settings'][origin['judge']])
        if origin['judge']=='google':body['response_format']['schema']=native_shape(packet['output_schema'])
        raw=encoded(body);require(len(raw)+4096<=origin['quote']['input_scenario_tokens'],'Fixed token scenario')
        r=deepcopy(origin)
        r.update(id=sha(binding),logical=sha({'origin_logical':origin['logical'],'protocol':VERSION}),
            semantic=sha({'canonical_semantic':origin['semantic'],'attempt_protocol':VERSION}),
            canonical_semantic=origin['semantic'],origin_request_id=origin['id'],origin_position=edge['origin_position'],
            origin_identity=edge['origin_identity'],ledger_semantic_is_attempt_alias=True,
            binding=binding,review_token=token,packet=packet,body=body,
            payload_sha256=original.digest(raw),request_bytes_base64=base64.b64encode(raw).decode())
        requests.append(r)
    return {'version':VERSION,'requests':requests,'origin_proof':proof,'maximum_calls':7,
            'planned_observations':70,'original_planned_observations':80,'permanently_missing_from_excluded_review':10,
            'conservative_scenario_micro':sum(r['quote_micro'] for r in requests),'proposed_new_hold_micro':1000000,
            'existing_holds_released':False,'native_schema_service_acceptance_proven':False,
            'ready_for_paid_admission':False,'provider_calls':0,'unblock_operation':False}


def receipt(request,raw):
    require(request.get('ledger_semantic_is_attempt_alias') is True and request['origin_position'] in range(1,8),'Consumed/unknown origin excluded')
    return original.receipt(request,raw)
