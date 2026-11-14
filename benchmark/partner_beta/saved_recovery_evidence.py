"""One snapshot-bound recovery-evidence design, with no operational authority.

This is a derivative of two pinned saved-data artifacts, not provider provenance,
a recovered runtime permit, a producer seal or a replacement archive format.
There is deliberately no ledger connection, capture builder or closure method.
"""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = 'reports/saved_assessment_discrimination_v1/RECOVERED_READOUT.json'
SOURCE_SHA = 'a4a0bcf22a439488931279489365b06388b5f2375562c490d878d1f9433ee487'
PROOF = 'data/audit/saved_assessment_recovery_readout_v1.json'
PROOF_SHA = 'ccbeb5f362a0fa05b0726b862790c51e5736cfa3152445686c74a5b2f513d808'
VERSION = 'clinreason-saved-recovery-evidence-v1-offline'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def build(source_bytes, proof_bytes):
    """A local documentary record for this exact interrupted snapshot only."""
    require(sha(source_bytes) == SOURCE_SHA and sha(proof_bytes) == PROOF_SHA,
            'Recovery source/proof changed; not the verified interrupted snapshot')
    source, proof = json.loads(source_bytes), json.loads(proof_bytes)
    require(proof['passed'] is True and proof['report_sha256'] == SOURCE_SHA and
            proof['actual_ledger_sha256'] == source['source']['ledger_sha256'],
            'Independent evidence binding differs')
    require(source['unit_state'] == 'running' and source['unit_closure'] is None and
            source['authenticated_archive'] is False and source['original_capture_present'] is False,
            'Original interruption or missing provenance cannot be upgraded')
    require(source['counts'] == {'planned': 14, 'accepted': 1, 'rejected': 0,
            'unknown': 0, 'not_dispatched': 13, 'missing_observations': 13},
            'Fixed interrupted scope differs')
    rows = source['positions']
    require([r['slot'] for r in rows] == list(range(14)) and rows[0]['state'] == 'accepted' and
            all(r['state'] == 'not_dispatched' and r['request_id'] is None and
                r['saved_observation'] is None for r in rows[1:]), 'Unsent positions cannot supply evidence')
    body = {
        'version': VERSION, 'unit_id': source['unit_id'],
        'evidence_kind': 'recovery_derivative_of_saved_ledger_response',
        'scope': 'Offline documentary evidence only; not a closure record or execution capability',
        'source_bindings': {SOURCE: SOURCE_SHA, PROOF: PROOF_SHA,
                           source['source']['snapshot']: source['source']['ledger_sha256']},
        'original_history': {
            'ledger_event_count': source['source']['event_count'],
            'ledger_event_tail_sha256': source['source']['event_tail_sha256'],
            'unit_state_at_snapshot': 'running', 'closure_at_snapshot': None,
            'pending_acknowledgements_at_snapshot': 0,
            'exchange_actions': deepcopy(source['source']['original_exchange_actions']),
            'original_capture': 'missing', 'producer_closed_seal': 'missing',
            'original_runtime_permit': 'lost_not_recreated',
            'original_return_token': 'not_recovered',
            'initiating_exception': 'unknown_not_retained',
            'saved_state_does_not_prove_process_liveness': True},
        'preserved_response': {
            'slot': 0, 'request_id': rows[0]['request_id'],
            'raw_response_sha256': source['source']['raw_response_sha256'],
            'observation_pointer': SOURCE + '#/positions/0/saved_observation',
            'use': 'unadopted_descriptive_observation_only',
            'original_http_capture_reconstructed': False},
        'positions': [{k: deepcopy(row[k]) for k in
            ('slot', 'answer_position', 'language', 'judge', 'state', 'request_id')}
            for row in rows],
        'counts': deepcopy(source['counts']),
        'budget_at_snapshot': deepcopy(source['budget']),
        'effects': {'ledger_transition': False, 'original_artifact_write': False,
            'authenticated_archive': False, 'provider_provenance_authenticated': False,
            'permit_created': False, 'execution_authorized': False, 'resume_authorized': False,
            'successor_authorized': False, 'hold_release_authorized': False,
            'historical_scores_changed': False, 'score_adoption': False},
        'overall_score': None, 'category_scores': None,
        'residual_boundary': 'A real recovery-close transaction is not implemented or authorized by this record. '
            'It would require a separately tested non-execution recovery transition and a distinct provenance '
            'consumer that preserves the missing capture/seal and all original history; the original archive '
            'reader must continue to reject this record.'}
    return body


def verify(record, source_bytes, proof_bytes):
    """Reject added authority, altered source identity or promoted missing data."""
    expected = build(source_bytes, proof_bytes)
    # Canonical bytes also distinguish false from 0 and true from 1.
    encoded = lambda value: json.dumps(value, sort_keys=True, ensure_ascii=False,
                                      allow_nan=False, separators=(',', ':')).encode()
    require(encoded(record) == encoded(expected), 'Recovery record changed or claims unsupported authority/evidence')
    return {'documentary_evidence_verified': True,
            'record_sha256': sha(encoded(record)), 'real_closure_verified': False,
            'execution_authorized': False, 'fresh_budget_or_liveness_verified': False}


def read(root=ROOT):
    source, proof = ((Path(root) / name).read_bytes() for name in (SOURCE, PROOF))
    record = build(source, proof)
    return record, verify(record, source, proof)
