"""Finite offline plan for an aligned v3 engineering diagnostic, never dispatch.

Uses sealed saved public/synthetic inputs. Published-price evidence is explicitly
conditional and expired for admission; no network refresh occurs in this module.
"""
from copy import deepcopy
from datetime import datetime, timezone
from decimal import Decimal, ROUND_CEILING

from . import finer_stage_contract_v3 as v3
from . import prospective_reporting_v1 as reporting
from scripts.partner_beta_handoff_summary_v1 import checked

p=v3.v1
VERSION='finer-stage-v3-validation-plan-v1'
PRICE='data/audit/finer_representation_v2_execution_evidence.json'
PRICE_SHA='7e0410ecf0c790352d87ef53dbff88b28cf738f40d3beb8cce84c07697b2d92d'
OLD_EXEC='data/audit/finer_representation_v2_execution_manifest.json'
OLD_EXEC_SHA='5ba02decb3e5b4292dd018f398f2101901d54cfae35f13166a967c3727112ba1'
OLD_V1='data/audit/finer_anchor_pilot_v1_manifest.json'
REPEATS=(0,3,5,10)
NEGATIVE=('HC-MT-REASON-029/en/initial','HC-MT-REASON-029/zh-Hans/initial',
          'HC-MT-TRIAGE-019/en/update','HC-MT-TRIAGE-019/zh-Hans/update')


def dispatch(*args,**kwargs):
    raise PermissionError('Offline plan only; no provider request, reservation, credentials or enrollment')


def build(budget):
    p.require(budget['aggregate_cap_usd']=='50.000000' and budget['historical_holds_usd']=='23.000000'
              and budget['original_5_hold_preserved'] is True,'Original cap/holds required')
    base=Decimal(budget['estimated_reserved_usd']);available=Decimal(budget['available_usd'])
    p.require(base+available==Decimal(50),'Budget totals inconsistent')
    evidence=checked(p.ROOT/PRICE,PRICE_SHA)
    old_exec=checked(p.ROOT/OLD_EXEC,OLD_EXEC_SHA)
    old=p.read(p.ROOT/v3.TEMPLATE);old_v1=p.read(p.ROOT/OLD_V1)
    p.require(p.digest(p.ROOT/v3.TEMPLATE)==v3.TEMPLATE_SHA,'Frozen sample changed')
    for source in (OLD_V1,p.PLAN,'benchmark/partner_beta/finer_pilot_v1.py',
                   'benchmark/partner_beta/finer_representation_v2.py'):
        p.require(p.digest(p.ROOT/source)==old['source_sha256'][source],'Inherited design or validator changed')
    original=p.read(p.ROOT/p.PLAN)
    p.require(original['repeat_primary_indices']==list(REPEATS),'Repeat sample changed')
    provider=deepcopy(original['provider_proposal'])
    p.require(provider['model']==evidence['model']=='gemini-3.8-flash','Exact model required')
    p.require(provider['generation_config']=={'thinking_level':'low','max_output_tokens':8192},'Output/thinking changed')
    priced={
        'input_usd_per_million':evidence['input_usd_per_million'],
        'output_including_thought_usd_per_million':evidence['output_including_thinking_usd_per_million'],
        'reserve_output_tokens':evidence['reserve_output_scenario'],
        'reserve_margin_multiplier':evidence['reserve_margin'],
        'reserve_fixed_usd':evidence['reserve_fixed_usd']}
    prepared=v3.build();payloads={x['packet_id']:x for x in prepared['payloads']}
    packets=deepcopy(old['packets'])
    p.require(len(packets)==12 and {x['packet_id'] for x in packets if all(s['anchorability']=='unresolved' for s in x['supplements'])}==set(NEGATIVE),
              'Exact four unsupported negative controls required')
    requests=[]
    prior_ids={j['request_id'] for m in (old,old_v1,old_exec) for j in m['requests']}
    prior_payloads={j['payload_sha256'] for m in (old,old_v1,old_exec) for j in m['requests']}
    for pos,previous in enumerate(old['requests']):
        packet_id=previous['packet_id'];item=payloads[packet_id]
        repeat=None if pos<12 else REPEATS[pos-12]
        p.require(previous['repeat_of_position']==repeat,'Fixed order changed')
        payload=deepcopy(item['payload']);payload_sha=p.sha(payload)
        p.require(payload_sha not in prior_payloads,'Never resend an old payload under a renamed request')
        link={'prior_v1_request_id':old_v1['requests'][pos]['request_id'],
              'prior_v2_proposal_id':previous['request_id'],
              'prior_v2_execution_id':old_exec['requests'][pos]['request_id']}
        identity=p.sha({'namespace':VERSION,'position':pos,'packet_id':packet_id,
                        'payload_sha256':payload_sha,'prior_links':link})
        p.require(identity not in prior_ids,'Old identity reuse')
        requests.append({'position':pos,'prospective_request_id':identity,'packet_id':packet_id,
            'role':'preselected_repeat' if repeat is not None else 'unsupported_negative_control' if packet_id in NEGATIVE else 'primary_anchorable_packet',
            'repeat_of_position':repeat,'repeat_of_identity':None if repeat is None else requests[repeat]['prospective_request_id'],
            'prior_links':link,'endpoint':provider['endpoint'],'payload':payload,'payload_sha256':payload_sha,
            'serialized_utf8_sha256':p.sha(payload), 'proposed_cost':p.cost_envelope(payload,priced),
            'status':'prospective_not_admitted_not_reserved_not_dispatched'})
    p.require(len(requests)==16 and len({r['prospective_request_id'] for r in requests})==16,'Exact unique sixteen slots')
    for r in requests[12:]:
        p.require(r['payload']==requests[r['repeat_of_position']]['payload'],'Repeat payload must be byte-identical')
    subtotal=sum(Decimal(r['proposed_cost']['proposed_request_reserve_usd']) for r in requests)
    # One finite unit, not sixteen independently reusable allowances. Per-call
    # reserve already has 30% + $0.10; add >=$1 or 10% unit contingency, rounded
    # up to a dime. No historical hold or old closed $6 envelope is recycled.
    contingency_floor=max(Decimal(1),subtotal*Decimal('0.10'))
    envelope=((subtotal+contingency_floor)*10).to_integral_value(rounding=ROUND_CEILING)/10
    p.require(envelope<=available and base+envelope<=Decimal(50),'Proposed exposure exceeds same $50 cap')
    return {'version':VERSION,'protocol':v3.VERSION,'status':'offline_conditional_plan_not_ready_for_dispatch',
        'provider':provider,'packets':packets,'requests':requests,
        'sample':{'primary_packets':12,'preselected_repeats':4,'repeat_primary_indices':list(REPEATS),
                  'unsupported_negative_control_packets':list(NEGATIVE),'factual_corrections':[],
                  'selection':'Same frozen three-family bilingual initial/update sample; no outcome-based replacement'},
        'price_evidence':{'path':PRICE,'sha256':PRICE_SHA,'saved':evidence,
                          'status':'conditional_planning_only_not_fresh_dispatch_evidence',
                          'must_refresh_before_dispatch':True,'network_refresh_performed':False},
        'budget':{'current':deepcopy(budget),'request_scenarios_sum_usd':p.money(subtotal),
                  'additional_unit_contingency_usd':p.money(envelope-subtotal),
                  'proposed_new_unit_envelope_usd':p.money(envelope),
                  'hypothetical_total_exposure_usd':p.money(base+envelope),
                  'hypothetical_remaining_usd':p.money(Decimal(50)-base-envelope),
                  'coherent_usage_margin':evidence['coherent_usage_margin'],
                  'coherent_usage_fixed_usd':evidence['coherent_usage_fixed_usd'],
                  'old_v2_6_dollar_envelope_closed_not_reused':True,'new_reservations_usd':'0.000000',
                  'invoice_claim':False,'provider_billing_hard_bound_claim':False,
                  'actual_usage_policy':'Account actual input plus output INCLUDING thinking at verified Standard prices, then margin and fixed fee cushion; never add usage twice. Unknown/incoherent charges retain at least full request reserve and stop. Unit remainder cannot be reused after closure without a new bounded plan.'},
        'decision':{'structure':'All16 exact v3 outputs: stage flags, criterion order/identity, strict ordinal points/intervals and immutable packet/schema binding.',
            'evidence':'Every resolved point cites current-answer evidence and satisfies its frozen adjacent anchors; semantic boundary/safety review is required separately, not implied by JSON validity.',
            'negative_controls':'All assessments in the four unsupported primary packets must be unresolved_anchor with null level/interval; no fabricated grade.',
            'repeatability':'At least3 of4 preselected resolved vectors identical; any fourth differs by at most1 level per criterion; all repeated configured errors and safety/revision decisions identical.',
            'inconclusive':'Missing/rejected/unknown, unresolved proposed boundary/applicability, unsupported grade, non-adjacent shift, fewer than3 exact pairs, safety mismatch or insufficient semantic review.',
            'success_limit':'Engineering usability for this exposed narrow subset only; no clinical validity, aggregate ordinal score, general model ranking or canonical adoption.',
            'numeric_distribution_target':None,'minimum_coverage_policy':None},
        'stop_before_next':['First transport, incomplete body, model/identity/format/evidence failure',
            'Unknown, inconsistent or out-of-envelope usage/fee/charge; retain uncertain exposure and never resend',
            'Source/payload/manifest/price drift or stale admission evidence',
            'Require the entire240-second request timeout to fit before the one-hour unit deadline AND admission/evidence expiry',
            'Any same-$50 aggregate or proposed-unit envelope risk',
            'First unresolved proposed anchor/applicability or failed negative control',
            'No request after an executor interruption; close/audit, no automatic continuation'],
        'duplicate_prevention':{'idempotency_claim':'Local at-most-once claim only; no provider exactly-once promise',
            'required':'Fresh verified project budget under one exclusive lock, whole-unit reservation counted once, durable per-position dispatch-intent before HTTP, immutable payload hash, and one closed terminal unit. Completed/uncertain identities never sent again.',
            'preselected_repeats_are_not_retries':True,'older_pilots_reopened':False,
            'actual_v3_admission_or_transport_implemented':False},
        'source_sha256':{**prepared_source_hashes(),OLD_EXEC:OLD_EXEC_SHA,PRICE:PRICE_SHA},
        'clinical_design_changed':False,'historical_results_promoted':0,'paid_calls':0,
        'production_registered':False,'live_authorized':False,'automatic_successor':False}


def prepared_source_hashes():
    return {f:p.digest(p.ROOT/f) for f in (v3.TEMPLATE,OLD_V1,p.PLAN,
        'benchmark/partner_beta/finer_stage_contract_v3.py',
        'benchmark/partner_beta/finer_pilot_v1.py',
        'benchmark/partner_beta/finer_representation_v2.py')}


def inspect_results(plan,records,*,semantic_review_complete=False):
    """Offline proposed engineering evaluation; no new grades or imputation."""
    p.require(plan==build(plan['budget']['current']),'Exact immutable plan required')
    p.require(type(semantic_review_complete) is bool,'Explicit semantic review state required')
    diag=reporting.finer_diagnostics(records,protocol=v3.VERSION)
    bank={x['packet_id']:x for x in plan['packets']}
    failures=[]
    for pos,record in records.items():
        if diag['request_states'][str(pos)]!='accepted':continue
        entry=plan['requests'][pos];packet=bank[entry['packet_id']]
        for supplied,row in zip(packet['supplements'],record['value']['assessments']):
            if supplied['anchorability']=='unresolved' and row['state']!='unresolved_anchor':
                failures.append({'position':pos,'criterion_id':row['criterion_id'],'reason':'unsupported_control_not_unresolved'})
            elif supplied['anchorability']=='proposed_five_levels' and row['state']!='graded':
                failures.append({'position':pos,'criterion_id':row['criterion_id'],'reason':'proposed_boundary_or_applicability_unresolved'})
    complete=diag['request_state_counts'].get('accepted',0)==16
    engineering=complete and not failures and diag['repeatability']['repeat_rule_met'] and semantic_review_complete
    return {'diagnostic':diag,'additional_failures':failures,
            'structure_complete':complete,'semantic_review_complete':semantic_review_complete,
            'engineering_rule_met':bool(engineering),'clinical_validation':False,
            'decision':'engineering_rule_met_not_clinical_validation' if engineering else 'inconclusive',
            'scoring_adopted':False,'retry_or_successor':False}


def check_future_admission(plan,*,now,price_evidence,budget,already_claimed_ids=(),elapsed_seconds=0):
    """Pure rejection-oriented rehearsal gate, NOT authority or a live adapter.

    Even a passing result cannot send. The future implementation must verify
    price provenance and budget inventory atomically, not trust caller flags.
    """
    p.require(plan['version']==VERSION and type(elapsed_seconds) in (int,float) and elapsed_seconds>=0,'Invalid proposed state')
    p.require(plan==build(budget),'Changed plan, source, costing or budget: rebuild and verify offline')
    expiry=datetime.fromisoformat(price_evidence['valid_until'])
    p.require(now.tzinfo is not None and expiry.tzinfo is not None and now<expiry,'Expired evidence')
    p.require(price_evidence['model']==plan['provider']['model'],'Model changed')
    for k in ('input_usd_per_million','output_including_thinking_usd_per_million'):
        p.require(price_evidence[k]==plan['price_evidence']['saved'][k],'Reprice and reverify changed rates')
    p.require(budget==plan['budget']['current'],'Fresh budget differs: reverify plan')
    p.require(Decimal(budget['estimated_reserved_usd'])+Decimal(plan['budget']['proposed_new_unit_envelope_usd'])<=50,'Exposure risk')
    p.require(not set(already_claimed_ids)&{j['prospective_request_id'] for j in plan['requests']},'Completed or uncertain identity already claimed')
    timeout=plan['provider']['timeout_seconds']
    p.require(elapsed_seconds+timeout<=plan['provider']['between_request_window_seconds']
              and (expiry-now).total_seconds()>=timeout,'Whole request timeout must fit')
    for path,want in plan['source_sha256'].items():p.require(p.digest(p.ROOT/path)==want,'Frozen source changed')
    for job in plan['requests']:
        p.require(p.sha(job['payload'])==job['payload_sha256'],'Payload changed')
    return {'offline_checks_pass':True,'dispatch_authorized':False,'new_reservations_usd':'0.000000',
            'required_before_live':'Implement/verify exact admission with fresh public evidence, current budget lock, immutable plan/identities and closed-unit safeguards; no billing export prerequisite.'}
