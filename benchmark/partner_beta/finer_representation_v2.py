"""Minimal prospective representation repair. No transport or mutable budget.

All clinical semantics are delegated to immutable v1 checks using a temporary
validation projection. The returned v2 value is not rewritten. Historical v1
responses are available only through a labelled offline regression helper.
"""
from copy import deepcopy
from decimal import Decimal
import base64
import hashlib
import re

from . import finer_pilot_v1 as v1
from .adapter import strict_json

ROOT=v1.ROOT
VERSION='finer-anchor-pilot-v2-representation'
POLICY='config/finer_anchor_representation_v2_proposed.json'
V1_RECEIPT='data/audit/finer_anchor_pilot_v1_closed_verified.json'
V1_RECEIPT_SHA='4c7b202653034bf95a0ab18d5cb4ca6d72390f6ef133cec9bb632c2edd03bc4b'
V1_MANIFEST='data/audit/finer_anchor_pilot_v1_manifest.json'
NO_CONCERN=('', 'none')
REQUIRED=('anchor_boundary_unresolved','applicability_unknown')
OPTIONAL=('unresolved_anchor','unclear_evidence')
# Same explicit finite grammar in JSON Schema and the local predicate. The final
# negative lookahead makes trailing-newline rejection independent of '$' behavior.
REAL_PATTERN=r'^(?!\s)(?![nN][oO][nN][eE]$)[\s\S]*\S$(?![\s\S])'
RULE='''Representation contract v2 for boundary_concern only: the field is required and must be a JSON string. When there is no concern, use exactly the empty string "" or exactly lowercase "none"; both have the same no-concern meaning. A graded row must use one of those two exact values. A real concern is a nonempty explanation without leading or trailing whitespace, and is never treated as no concern. anchor_boundary_unresolved and applicability_unknown require such an explanation. unresolved_anchor and unclear_evidence may use either an exact no-concern value or a real explanation. Missing field, JSON null, nonstrings, whitespace-only/padded strings and case variants such as "None" or "NONE" are invalid; do not trim or case-fold them. Preserve all other evidence, clinical, ordinal, unresolved, applicability and safety requirements unchanged.'''


def dispatch(*args,**kwargs):
    raise PermissionError('Offline proposal only; no live admission, transport, credential or reservation path')


def concern_kind(value):
    v1.require(type(value) is str,'boundary_concern must be a required string')
    if value in NO_CONCERN:return 'none'
    v1.require(re.fullmatch(REAL_PATTERN,value) is not None,'Ambiguous or malformed concern representation')
    return 'real'


def schema(n):
    value=deepcopy(v1.schema(n));value['properties']['protocol']['enum']=[VERSION]
    item=value['properties']['assessments']['items'];branches=[]
    no={'type':'string','enum':list(NO_CONCERN)}
    real={'type':'string','pattern':REAL_PATTERN}
    for states,contract in ((['graded'],no),(list(REQUIRED),real),(list(OPTIONAL),{'anyOf':[no,real]})):
        b=deepcopy(item);b['properties']['state']['enum']=states;b['properties']['boundary_concern']=deepcopy(contract)
        branches.append(b)
    value['properties']['assessments']['items']={'anyOf':branches}
    return value


def validate(value,packet,supplements):
    v1.require(type(value) is dict and value.get('protocol')==VERSION,'Exact prospective version required')
    legacy=deepcopy(value);legacy['protocol']='finer-anchor-pilot-v1'
    v1.require(type(legacy.get('assessments')) is list,'Assessment list required')
    for row in legacy['assessments']:
        v1.require(type(row) is dict and 'boundary_concern' in row,'Required concern field absent')
        kind=concern_kind(row['boundary_concern']);state=row.get('state')
        if state=='graded':v1.require(kind=='none','Real concern forbids a grade')
        elif state in REQUIRED:v1.require(kind=='real','This state requires an actual concern explanation')
        else:v1.require(state in OPTIONAL,'Unknown assessment state')
        # Narrow internal semantic projection, never a rewrite of raw input or v1.
        if kind=='none':row['boundary_concern']=''
    v1.validate_output(legacy,packet,supplements)
    return deepcopy(value)


def decode_text(raw,packet,supplements):
    return validate(strict_json(raw,2097152),packet,supplements)


def preserved_sources():
    v1.require(v1.digest(ROOT/V1_RECEIPT)==V1_RECEIPT_SHA,'Closed v1 receipt changed')
    result={V1_RECEIPT:V1_RECEIPT_SHA}
    for receipt in (V1_RECEIPT,'data/audit/finer_anchor_pilot_v1_ready.json'):
        for rel,h in v1.read(ROOT/receipt)['artifact_sha256'].items():
            v1.require(v1.digest(ROOT/rel)==h,'Closed source changed: '+rel);result[rel]=h
    a=v1.read(ROOT/'data/audit/finer_anchor_pilot_v1_admission.json')
    for rel,h in {**a['implementation_and_test_sha256'],**a['historical_ledger_sha256']}.items():
        v1.require(v1.digest(ROOT/rel)==h,'Prior source/ledger changed: '+rel);result[rel]=h
    return result


def historical_regression():
    """Immutable bytes stay v1-rejected. The projection is only a parser fixture."""
    preserved_sources();m=v1.read(ROOT/V1_MANIFEST)
    terminal=v1.read(ROOT/'work/finer-anchor-pilot-v1/terminal.json');row=terminal['requests'][0]
    v1.require(row['state']=='rejected' and terminal['dispatches']==1,'Closed result changed')
    body=base64.b64decode(row['capture']['raw_base64']);raw_sha=hashlib.sha256(body).hexdigest()
    v1.require(raw_sha==row['capture']['raw_sha256'],'Response bytes changed')
    raw=strict_json(body,2097152)
    text=''.join(c['text'] for s in raw['steps'] if s.get('type')=='model_output' for c in s.get('content',[]) if c.get('type')=='text')
    old=strict_json(text.encode(),2097152);packet=m['packets'][0]
    try:v1.validate_output(old,packet['packet'],packet['supplements'])
    except ValueError:pass
    else:raise ValueError('Old result must remain rejected')
    projected=deepcopy(old);projected['protocol']=VERSION
    validate(projected,packet['packet'],packet['supplements'])
    return {'role':'offline_regression_only_not_a_paid_judgment_or_historical_score',
        'raw_response_sha256':raw_sha,'original_protocol':old['protocol'],'original_result':'rejected',
        'projection_change':'protocol tag only in memory for the separate parser; original bytes untouched',
        'new_parser_fixture_valid':True,'historical_scores_accepted':0,'calls_sent':0}


def build():
    sources=preserved_sources();old=v1.read(ROOT/V1_MANIFEST);policy=v1.read(ROOT/POLICY)
    v1.require(policy['version']==VERSION and policy['no_concern_exact_values']==list(NO_CONCERN)
        and policy['concern_required_states']==list(REQUIRED) and policy['concern_optional_states']==list(OPTIONAL),'Representation policy drift')
    v1.require(policy['live_authorized'] is False and policy['live_controller_registered'] is False
        and policy['new_reservation_usd']=='0.000000' and policy['is_continuation'] is False
        and policy['proposed_fresh_calls']==16 and policy['total_if_full_fresh_series']==17,'Offline proposal scope drift')
    v1.require(policy['budget']['baseline_estimated_reserved_usd']=='28.724209'
        and policy['budget']['available_usd']=='21.275791' and policy['budget']['incurred_v1_exposure_included_usd']=='0.015304'
        and policy['budget']['historical_holds_usd']=='23.000000' and policy['budget']['aggregate_cap_usd']=='50.000000'
        and policy['budget']['proposed_unit_envelope_usd']=='6.000000','Budget carry-forward drift')
    for rel in (POLICY,'benchmark/partner_beta/finer_representation_v2.py','scripts/finer_representation_v2.py'):
        sources[rel]=v1.digest(ROOT/rel)
    packets=deepcopy(old['packets']);jobs=[];budget=deepcopy(old['plan']['proposed_budget'])
    budget.update(baseline_estimated_reserved_usd='28.724209',baseline_available_usd='21.275791')
    for j in old['requests']:
        payload=deepcopy(j['payload']);data=strict_json(payload['input'].encode(),2097152);data['protocol']=VERSION
        payload['input']=v1.encoded(data);payload['system_instruction']=v1.INSTRUCTION+'\n'+RULE
        packet=next(p for p in packets if p['packet_id']==j['packet_id'])
        payload['response_format']['schema']=schema(len(packet['supplements']))
        jobs.append({'position':j['position'],'request_id':v1.sha({'version':VERSION,'position':j['position'],'payload_sha256':v1.sha(payload)}),
            'packet_id':j['packet_id'],'repeat_of_position':j['repeat_of_position'],'endpoint':j['endpoint'],
            'payload':payload,'payload_sha256':v1.sha(payload),'proposed_cost':v1.cost_envelope(payload,budget),
            'status':'proposed_never_admitted_or_dispatched','v1_identity_reused':False})
    total=sum(Decimal(j['proposed_cost']['proposed_request_reserve_usd']) for j in jobs)
    v1.require(total<=Decimal('6'),'Current proposed envelope insufficient; no live operation permitted')
    v1.require(not ({j['request_id'] for j in jobs}&{j['request_id'] for j in old['requests']}),'No old identity reuse')
    for path,h in sources.items():v1.require(v1.digest(ROOT/path)==h,'Source changed during preparation')
    return {'version':VERSION,'status':'frozen_proposed_only_no_live_authority','live_authorized':False,
        'live_controller_registered':False,'transport_implemented':False,'new_reservation_usd':'0.000000',
        'representation_policy':policy,'packets':packets,'requests':jobs,'clinical_design_unchanged':True,
        'inherited_criteria_design_sha256':old['criteria_design_sha256'],'inherited_canonical_scorer':old['plan']['canonical_scorer'],
        'provider_settings_unchanged_from_v1':deepcopy(old['plan']['provider_proposal']),
        'predeclared_decision_unchanged_from_v1':deepcopy(old['plan']['predeclared_decision']),
        'call_plan':{'fresh_primary':12,'preselected_repeats':4,'fresh_maximum':16,'candidate':0,'retries':0,
            'prior_closed_diagnostic_sends':1,'total_if_full_fresh_series':17,'unused_v1_continuation':False,'calls_sent_this_work':0},
        'budget':{'current_estimated_reserved_usd':'28.724209','available_usd':'21.275791','aggregate_cap_usd':'50.000000',
            'historical_holds_usd':'23.000000','incurred_v1_exposure_already_included_usd':'0.015304',
            'request_scenario_sum_usd':v1.money(total),'proposed_unit_envelope_usd':'6.000000',
            'contingency_above_request_scenarios_usd':v1.money(Decimal('6')-total),
            'hypothetical_active_aggregate_usd':'34.724209','hypothetical_remaining_with_six_reserved_usd':'15.275791',
            'real_reservations_or_releases_this_work':0,'invoice_claim':False,
            'price_evidence':'carried_from_v1_public_evidence_not_a_fresh_live_quote','future_reverification_required':True},
        'historical_regression':historical_regression(),'production_scoring_adopted':False,
        'quality_dimension_totals_enabled':False,'partial_coverage_policy_activated':False,
        'source_sha256':dict(sorted(sources.items()))}
