"""Reuse preserved candidates and the original Batch1 flat output contract.

The evaluator never sees expected anchor grades or reference/weak labels.
Replacement requests have a new host identity and identical wire bytes.
"""
from copy import deepcopy
from decimal import Decimal
import base64
from .common import FIELDS, encoded, sha, require
from companions.openrouter_candidate_v2 import bridge as router
from companions.openrouter_candidate_v1 import native_candidate
from companions.mechanism_check_v1 import base as semantic
from companions.output_reliability_v1 import protocol
from . import collection
from companions.bank_v2_pilot_c2 import content_blocks, transport_unknowns
from . import tuple_contract
from companions.category_boundary_v1.bridge import native_shape
from benchmark.partner_beta import unified_provider_bridge_v1 as wire
from companions.comparable_panel_v1.plan import judges


def candidate(slot, bank, profiles, prices, now):
    family = next(f for f in bank['families'] if f['id'] == slot['family'])
    profile = profiles[slot['model']]
    short = {k: slot[k] for k in ('id', 'family', 'language')}
    args = (profile, short, bank['system_instruction'], family['prompts'][slot['language']])
    if slot['provider'] == 'openrouter':
        result = router.compile_request(*args, now)
    else:
        result = native_candidate.compile_request(*args, prices['native_observation'], now)
    return result


def review(slot, family, answer, prices, now):
    setting = judges.settings()[slot['provider']]
    rub = family['rubric']
    parent = semantic.prepare(rub['definition'], family['prompts'][slot['language']],
        answer['text'], slot['language'], rub['anchor'], rub['critical_definitions'],
        {'judge':slot['provider'], 'model':setting['model'], 'settings_sha256':sha(setting),
         'purpose':'Prospective development-only pilot evaluation; no historical regrading.'})
    version=slot.get('output_contract',tuple_contract.VERSION if slot['provider']=='minimax' else protocol.VERSION)
    require(version in (tuple_contract.VERSION,protocol.VERSION),'Sealed output contract required')
    require(slot['provider']=='minimax' or version==protocol.VERSION,'Google keeps the original contract')
    contract = tuple_contract if version==tuple_contract.VERSION else protocol
    packet = contract.upgrade(parent)
    body = wire._body(packet, setting)
    if slot['provider'] == 'google':
        body['response_format']['schema'] = native_shape(packet['output_schema'])
    identity = sha({'binding':packet['binding_sha256'], 'body':body})
    compiled = {'compact_packet':packet, 'body':body, 'settings':setting,
                'identity_sha256':identity, 'host_map':{slot['answer_slot']:{
                    'answer_sha256':answer['answer_sha256'],
                    'candidate_request_id':answer['candidate_request_id']}}}
    meaning = {'role':'prospective_evidence_entailment_diagnostic', 'protocol_version':contract.VERSION,
        'output_schema_sha256':sha(packet['output_schema']), 'settings':setting,
        'instruction_sha256':wire.digest(packet['instruction'].encode()), 'model':setting['model'],
        **{k:parent['host'][k] for k in ('answer','anchor','definition','context','language')}}
    raw = wire.encoded(body); quote = wire.quote(setting, prices, now)
    require(len(raw)+4096 <= quote['input_scenario_tokens'], 'Judge input exceeds reserved cap; do not truncate')
    return {'kind':'judge', 'slot_id':slot['id'], 'id':identity,
        'logical':sha({'semantic':sha(meaning), 'protocol':contract.VERSION}), 'semantic':sha(meaning),
        'payload_sha256':wire.digest(raw), 'provider':slot['provider'], 'model':setting['model'],
        'endpoint':wire.ENDPOINTS[slot['provider']], 'body':body,
        'request_bytes_base64':base64.b64encode(raw).decode(), 'compiled_review':compiled,
        'language':slot['language'], 'quote':quote,
        'quote_micro':int(Decimal(quote['conservative_reservation_scenario_usd'])*1000000)}


def replacement(request, parent_id):
    require(request['kind'] == 'judge' and 'replacement_of' not in request, 'One judge replacement only')
    result = deepcopy(request)
    result['id'] = sha({'protocol':'bank-v2-one-format-replacement-v1','parent_id':parent_id,
                       'original_id':request['id'],'payload_sha256':request['payload_sha256']})
    result['replacement_of'] = parent_id
    require(result['body'] == request['body'], 'Replacement wire must be identical')
    return result


def _capture_original(request, status, raw, complete):
    """No extraction of a proposed grade from a rejected output (E8)."""
    block=content_blocks.capture(request,status,raw,complete)
    if block is not None:return block
    if status == 0:
        require(complete is False,'Absent HTTP status cannot be a complete response')
        return {'saved':{'request_id':request['id'],'http_status':None,'complete':False,
                'raw_base64':base64.b64encode(raw).decode(),'reason':'no_complete_http_envelope'},
            'outcome':'unknown','cost':None,'format_reject':False,'transport_error':True,
            'answer':None,'review':None}
    if request['kind'] == 'judge':
        saved = collection.capture(request, status, raw, complete)
        ev = saved['evaluation']; cost = ev['accounting']['estimate_micro'] if ev['accounting_known'] else None
        outcome = ev['outcome']
        format_reject = outcome == 'rejected' and status == 200 and bool(ev['validation_error'])
        return {'saved':saved,'outcome':outcome,'cost':cost,
            'format_reject':format_reject,'transport_error':status != 200 or not complete,
            'answer':None,'review':ev['review_receipt'] if outcome == 'accepted' else None}
    if request['provider'] == 'openrouter':
        saved = router.capture(request, status, raw, complete)
        cost = saved['accounting']['conservative_estimate_micro'] if complete and saved['accounting'] else None
        return {'saved':saved,'outcome':saved['state'] if cost is not None else 'unknown',
            'cost':cost,'format_reject':False,'transport_error':status != 200 or not complete,
            'answer':saved['answer'] if saved['state']=='accepted' else None,'review':None}
    saved = native_candidate.capture(request, status, raw, complete)
    ev = saved['evaluation']; known = complete and ev['accounting'] is not None and ev['accounting']['state']=='consistent_conservative_estimate'
    return {'saved':saved,'outcome':ev['outcome'] if known else 'unknown',
        'cost':ev['accounting']['estimate_micro'] if known else None,
        'format_reject':False,'transport_error':status != 200 or not complete,
        'answer':ev['answer'] if known and ev['outcome']=='accepted' else None,'review':None}


def capture(request,status,raw,complete,transport_evidence=None):
    result=_capture_original(request,status,raw,complete)
    if result['outcome']!='unknown':return result
    proof=transport_unknowns.evidence(request,status,raw,complete,transport_evidence)
    if proof is None:return result
    return {**result,'outcome':'transport_unknown','cost':None,'format_reject':False,
        'transport_error':True,'answer':None,'review':None,
        'saved':{'format':'transport-unknown-v1','original_capture':result['saved'],'transport_evidence':proof}}
