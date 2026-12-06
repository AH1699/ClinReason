"""Exact completed judge duplicates stay unsent and missing, never grade aliases.

Only current-run, fully accounted accepted/rejected receipts qualify. Partial
identity collisions and uncertain receipts remain the original claim guard's
responsibility. This module never reads a ledger or performs transport.
"""
from copy import deepcopy

REASON = 'skip_exact_completed_judge_duplicate_no_refill'
FIELDS = ('id', 'logical', 'semantic', 'payload_sha256')
WIRE_FIELDS = FIELDS + ('provider', 'model', 'endpoint', 'body',
                        'request_bytes_base64', 'quote_micro')


def completed_entry(position, request, saved, request_hash, capture_hash):
    """Capture replay/settlement is separately enforced by native execute/replay."""
    if request['kind'] != 'judge':
        return None
    capture = saved['capture']
    evaluation = capture['evaluation']
    accounting = evaluation['accounting']
    if not (saved['decision_state'] in ('accepted', 'rejected_known_charge')
            and capture['complete'] and capture['http_status'] == 200
            and accounting is not None
            and not evaluation['accounting_is_provisional']
            and accounting['state'] == 'consistent_conservative_estimate'):
        return None
    if capture['request_id'] != request['id']:
        raise ValueError('Duplicate source receipt identity differs')
    return {'position': position, 'request': deepcopy(request),
            'request_sha256': request_hash, 'capture_sha256': capture_hash,
            'state': evaluation['outcome'], 'cost': accounting['estimate_micro']}


def evidence(position, request, completed):
    if request['kind'] != 'judge':
        return None
    for source in completed:
        old = source['request']
        if not all(request[k] == old[k] for k in WIRE_FIELDS):
            continue
        if not (source['position'] < position and old['kind'] == 'judge'
                and old['slot_id'] != request['slot_id']
                and source['state'] in ('accepted', 'rejected')
                and type(source['cost']) is int and source['cost'] >= 0):
            raise ValueError('Duplicate source is not an earlier settled distinct slot')
        return {'position': position, 'slot_id': request['slot_id'],
                'reason': REASON, 'source_position': source['position'],
                'source_slot_id': old['slot_id'],
                'source_request_sha256': source['request_sha256'],
                'source_capture_sha256': source['capture_sha256'],
                'source_state': source['state'], 'source_cost_micro': source['cost'],
                'identity': {k: request[k] for k in FIELDS},
                'no_transport': True, 'no_grade_reuse': True,
                'planned_review_remains_missing': True}
    return None
