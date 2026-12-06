"""Read-only v3 outcome distinctions; never rewrite a run or admit a score."""
from collections import Counter
from copy import deepcopy
import base64
import hashlib
import json

from . import finer_atomic_v3 as frozen
from . import finer_production_v2 as production

p = frozen.p
VERSION = 'finer-outcome-diagnostics-v1'
PRIOR = 'data/audit/rubric_clarification_v1_verified.json'
PRIOR_SHA = '1f88f9eba755fd2e2cdb36e67a0191845ca67820bfa04a2ae9cf68aac40b1707'
TERMINAL = 'work/finer-stage-v3-live-001/terminal.json'
SAVED_CLOSEOUT = 'data/audit/finer_live_v3_closed_readout.json'


def preserved():
    p.require(p.digest(p.ROOT / PRIOR) == PRIOR_SHA, 'Clarification receipt changed')
    prior = p.read(p.ROOT / PRIOR)
    pins = {**prior['protected_sha256'], **prior['artifact_sha256'], PRIOR: PRIOR_SHA}
    for path, want in pins.items(): p.require(p.digest(p.ROOT / path) == want, 'Preserved history changed: ' + path)
    return pins, deepcopy(prior['budget'])


def classify(plan, job, row, *, fixture_only=False):
    """Independent local validation plus unchanged strict-decoder replay.

    Capture bytes stay in their original record; hashes and exact historical
    state/failure/value/billing are retained here. Local validity is not semantic
    adequacy, provider enforcement, historical acceptance or retry permission.
    """
    before = deepcopy(row)
    p.require(p.sha(job['payload']) == job['payload_sha256'], 'Payload changed')
    packet = next(x for x in plan['packets'] if x['packet_id'] == job['packet_id'])
    result = {'version': VERSION, 'fixture_only': fixture_only, 'position': job['position'],
        'packet_id': job['packet_id'], 'payload_sha256': job['payload_sha256'],
        'historical_record_present': row is not None, 'historical': None,
        'capture': {'outcome': 'not_reached_in_closed_unit', 'integrity_verified': None},
        'provider': {'envelope_json_valid': None, 'envelope_object_valid': None, 'reported_model': None, 'expected_model': plan['provider']['model'],
                     'identity_matches': None, 'completed_response_observed': None},
        'local_contract': {'valid': None, 'classification': 'not_assessable', 'detail': 'No captured complete output',
                           'value': None, 'schema_enforcement_by_provider_verified': False, 'semantic_adequacy_verified': False},
        'assessment_content': {'rows': [], 'state_counts': {}, 'provider_and_local_contract_valid': False,
                               'aggregate_score': None, 'interval_midpoint_used': False},
        'strict_fixed_pilot': {'historically_accepted': False, 'states_eligible': None,
            'state_mismatches': [], 'body_meets_unchanged_decoder_rules': None, 'replayed_failure': None,
            'historical_rejection_or_unknown_overridden': False},
        'usage': {'status': 'not_assessable', 'redecoded_billing': None, 'invoice_verified': False,
                  'historical_reservation_released': False},
        'retry_permitted': False, 'resume_permitted': False, 'scoring_policy_adopted': False}
    if row is None: return result
    p.require(row['position'] == job['position'] and row['id'] == job['prospective_request_id']
              and row['payload_sha256'] == job['payload_sha256'], 'Historical request identity mismatch')
    result['historical'] = {key: deepcopy(row[key]) for key in ('position', 'id', 'state', 'failure', 'value', 'billing', 'exposure', 'payload_sha256')}
    result['historical_row_sha256'] = p.sha(row)
    result['sealed_acceptance_projection'] = None
    result['sealed_acceptance_projection_error'] = None
    try:
        result['sealed_acceptance_projection'] = production.request_acceptance(plan, row)
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        result['sealed_acceptance_projection_error'] = {'type': type(exc).__name__, 'detail': str(exc),
                                                        'scope': 'Sealed helper projection only; historical record unchanged'}
    result['strict_fixed_pilot']['historically_accepted'] = row['state'] == 'accepted'
    capture = row['capture']
    result['capture'] = {'outcome': 'no_capture_unknown' if row['state'] == 'unknown' else
                         'no_capture_known_not_sent' if row['state'] == 'not_sent' else 'no_capture',
                         'integrity_verified': None}
    result['usage']['status'] = ('known_not_sent_allocation_retained' if row['state'] == 'not_sent'
                                 else 'unknown_charge_no_complete_capture')
    if capture is None: return result
    raw = base64.b64decode(capture['raw_base64'], validate=True)
    p.require(hashlib.sha256(raw).hexdigest() == capture['raw_sha256'] and len(raw) == capture['captured_bytes'],
              'Capture integrity mismatch')
    result['capture'] = {key: deepcopy(capture[key]) for key in ('status', 'complete', 'raw_sha256', 'captured_bytes')}
    result['capture'].update(integrity_verified=True, outcome='empty_capture' if not raw else
                             'complete_capture' if capture['complete'] is True else 'incomplete_capture')
    if not raw or capture['complete'] is not True: return result

    # Frozen decoder is deliberately stricter than the local output contract.
    # Preserve its exact outputs/reason rather than substituting new eligibility.
    old_value, bill, reason = frozen.decode(plan, job, capture['status'], raw)
    result['strict_fixed_pilot'].update(body_meets_unchanged_decoder_rules=reason is None, replayed_failure=reason)
    result['usage'].update(status='unknown_or_incoherent_usage' if bill is None else
                           'unexpected_usage_or_http_status' if bill['unexpected'] else 'known_conservative_estimate',
                           redecoded_billing=deepcopy(bill))
    result['strict_decoder_value_sha256'] = None if old_value is None else p.sha(old_value)
    try:
        envelope = frozen.strict_json(raw, 2097152)
    except (ValueError, TypeError) as exc:
        result['provider']['envelope_json_valid'] = False
        result['local_contract']['detail'] = 'No usable provider envelope: ' + str(exc)
        return result
    result['provider']['envelope_json_valid'] = True
    result['provider']['envelope_object_valid'] = type(envelope) is dict
    if type(envelope) is not dict:
        result['local_contract']['detail'] = 'Valid JSON but the provider envelope is not an object'
        return result
    provider = result['provider']
    provider.update(envelope_json_valid=True, reported_model=deepcopy(envelope.get('model')),
                    identity_matches=envelope.get('model') == plan['provider']['model'])
    provider['completed_response_observed'] = capture['status'] == 200 and provider['identity_matches'] and envelope.get('status') == 'completed'
    try:
        steps = envelope['steps']; p.require(type(steps) is list, 'Output steps must be a list')
        pieces = []
        for step in steps:
            p.require(type(step) is dict, 'Output step must be an object')
            if step.get('type') != 'model_output': continue
            content = step.get('content', []); p.require(type(content) is list, 'Output content must be a list')
            for item in content:
                p.require(type(item) is dict, 'Output content item must be an object')
                if item.get('type') == 'text':
                    p.require(type(item.get('text')) is str, 'Output text must be a string'); pieces.append(item['text'])
        p.require(bool(pieces), 'No model-output text')
    except (ValueError, KeyError, TypeError) as exc:
        result['local_contract']['detail'] = 'No extractable complete model output: ' + str(exc)
        return result
    try:
        value = frozen.proposal.v3.decode_text(''.join(pieces).encode(), packet['packet'], packet['supplements'])
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        result['local_contract'].update(valid=False, classification='invalid_local_output_contract', detail=str(exc))
        return result
    result['local_contract'].update(valid=True, classification='valid_local_output_contract', detail=None, value=deepcopy(value))
    # Keep every interval and explanation intact. These rows are diagnostic
    # content, not new accepted historical scores or clinical ground truth.
    content = result['assessment_content']
    content['rows'] = [{**deepcopy(a), 'content_kind': 'point' if a['state'] == 'graded' else
                       'interval' if a['state'] == 'unclear_evidence' else 'unresolved'} for a in value['assessments']]
    content['state_counts'] = dict(Counter(a['state'] for a in value['assessments']))
    content['provider_and_local_contract_valid'] = provider['completed_response_observed'] is True
    mismatches = []
    for supplied, observed in zip(packet['supplements'], value['assessments']):
        expected = 'unresolved_anchor' if supplied['anchorability'] == 'unresolved' else 'graded'
        if observed['state'] != expected:
            mismatches.append({'criterion_id': supplied['criterion_id'], 'expected': expected,
                               'observed': observed['state'], 'unsupported_control_rule': supplied['anchorability'] == 'unresolved'})
    result['strict_fixed_pilot'].update(states_eligible=not mismatches, state_mismatches=mismatches)
    p.require(row == before, 'Diagnostic changed original record')
    return result


def diagnose_closed(plan, terminal):
    p.require(terminal['snapshot']['unit']['closed'] is True and terminal['no_resume'] is True, 'Only a confirmed closed unit')
    rows = {r['position']: r for r in terminal['snapshot']['requests']}
    p.require(len(rows) == len(terminal['snapshot']['requests']), 'Duplicate historical position')
    outcomes = [classify(plan, job, rows.get(job['position'])) for job in plan['requests']]
    for r in outcomes:
        r['historical_source'] = {'path': TERMINAL, 'json_pointer': '/snapshot/requests/' + str(r['position']) if r['historical_record_present'] else None}
    return {'version': VERSION, 'fixture_only': False, 'planned': len(outcomes),
            'historical_record_count': len(rows), 'historical_state_counts': dict(Counter(r['state'] for r in rows.values())),
            'local_contract_valid_count': sum(r['local_contract']['valid'] is True for r in outcomes),
            'local_contract_invalid_count': sum(r['local_contract']['valid'] is False for r in outcomes),
            'local_contract_not_assessable_count': sum(r['local_contract']['valid'] is None for r in outcomes),
            'diagnostic_assessment_states': dict(Counter(a['state'] for r in outcomes for a in r['assessment_content']['rows'])),
            'historical_stop_reason': terminal['terminal_reason'], 'outcomes': outcomes,
            'historical_results_rewritten': False, 'pilot_success_claim': False,
            'new_calls': 0, 'new_reservations_usd': '0.000000', 'retry_permitted': False,
            'ordinal_aggregate': None, 'clinical_validation': False}
