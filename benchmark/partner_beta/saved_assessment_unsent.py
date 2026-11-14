"""Read-only exact unsent selection, never a new grant or admission route.

The current finite scope prohibits a successor. This module makes the thirteen
remaining identities reviewable and fails on contradictory delivery evidence;
it cannot resolve that scope constraint or supply a runtime permit.
"""
from collections import Counter
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import sqlite3

from . import budget as p
from .gated_policy_v1 import logical_id

ROOT = Path(__file__).resolve().parents[2]
UID = 'saved-assessment-discrimination-v1'
LEDGER = 'work/partner-beta-project-ledger-v3/aggregate.sqlite'
LEDGER_SHA = 'a8300b0ba1285dbfccc9a22987d42b532cf3388e0a772483dbbde77727c5ddd3'
PROPOSAL = 'data/proposals/saved_assessment_panel_v1.json'
PROPOSAL_SHA = '9b4e98c1cef9ba461992920a2a750437c00ce3aaa3ec22f4b7242136fc79f5ff'
SCOPE = 'data/proposals/saved_assessment_native_scope_v2.json'
SCOPE_SHA = '1b1ae0571c397fc981fa38cab5be6aa656903ac0dce7e7dacea6d4fadc6b2226'
OWNER = 'data/proposals/conservative_estimate_authority_v1.json'
OWNER_SHA = '134ec7efb43e63615b614beac564133654c76982f088e548805c96451a30357f'
EVENTS = 'data/fixtures/shared_operator_v1/' + UID + '/exchange-events.jsonl'


def digest(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def identities(row):
    semantic = row['proposed_content_key']
    job = 'semantic__' + semantic
    logical = logical_id(job)
    return {'job_id': job, 'logical': logical, 'semantic': semantic,
            'request_id': p.sha({'logical': logical, 'attempt': 0}),
            'payload_sha256': p.sha(row['request']['body'])}


def select(proposal, unit, requests, operations, history, exchange_events):
    """No new unit identifier, reminted request identity, changed payload or grant."""
    rows = proposal['rows']
    p.require(proposal['unit_id'] == UID and [r['slot'] for r in rows] == list(range(14)),
              'Exact ordered fourteen-position panel required')
    p.require(unit['id'] == UID and unit['state'] == 'running' and unit['closure'] is None and
              unit['reserve'] == 2660000, 'Interrupted unit and full hold must remain intact')
    p.require(not any(o['state'] != 'acknowledged' for o in operations), 'Unresolved operation; no selection')
    own = [r for r in requests if r['unit'] == UID]
    p.require(len(own) == 1 and own[0]['slot'] == 0 and own[0]['state'] == 'accepted',
              'Changed or uncertain dispatch history; do not infer a new unsent set')
    first = identities(rows[0]); claim = own[0]
    p.require(all(claim['id' if key == 'request_id' else key] == value for key, value in first.items()),
              'Accepted request identity differs')
    p.require([e['body']['action'] for e in exchange_events] ==
              ['claimed', 'single_use_send_consumed', 'wire_entered'] and
              all(e['body']['request_id'] == claim['id'] for e in exchange_events),
              'Unexpected exchange evidence; delivery cannot be assumed absent')
    for row, original in zip(rows, unit['plan']['manifest']['rows'], strict=True):
        key = identities(row)
        p.require(original['original_slot'] == row['slot'] and original['id'] == key['job_id'] and
                  original['kind'] == row['role'] and original['model'] == row['request']['model'] and
                  row['request']['body_sha256'] == key['payload_sha256'],
                  'Frozen order/model/payload changed')
    blocked = {key: set(history['blocked_' + key]) for key in ('logical', 'semantic', 'payload')}
    for request in requests:
        for key, field in (('logical', 'logical'), ('semantic', 'semantic'), ('payload', 'payload_sha256')):
            blocked[key].add(request[field])
    output = []; seen = {k: set() for k in blocked}
    for row in rows[1:]:
        key = identities(row)
        for kind, field in (('logical', 'logical'), ('semantic', 'semantic'), ('payload', 'payload_sha256')):
            p.require(key[field] not in blocked[kind] and key[field] not in seen[kind],
                      'Completed, uncertain, historical or duplicate identity/payload; no resend')
            seen[kind].add(key[field])
        output.append({'original_slot': row['slot'], 'answer_position': row['answer_position_local_only'],
            'language': row['item']['definition']['language'], 'reviewer': row['reviewer_id'],
            **key, 'frozen_estimated_request_exposure_usd': row['conservative_request_exposure_usd']})
    return output


def assess(root=ROOT, at=None):
    """Saved-source assessment only; no exclusive ownership or atomic admission."""
    root = Path(root); at = at or datetime.now(timezone.utc)
    p.require(at.tzinfo is not None, 'Explicit timezone required')
    checked = {}
    for name, want in ((PROPOSAL, PROPOSAL_SHA), (SCOPE, SCOPE_SHA), (OWNER, OWNER_SHA)):
        p.require(digest(root/name) == want, 'Scope/owner/proposal source changed')
        checked[name] = json.loads((root/name).read_text())
    proof = json.loads((root/'data/audit/saved_outcome_ack_real_v1_started.json').read_text())
    p.require(all(digest(root/n) == h for n, h in proof['immutable_sha256'].items()), 'Protected evidence changed')
    p.require(digest(root/LEDGER) == LEDGER_SHA, 'Ledger moved; stop instead of selecting from stale state')
    with sqlite3.connect((root/LEDGER).as_uri()+'?mode=ro&immutable=1', uri=True) as db:
        db.execute('PRAGMA query_only=ON')
        unit = json.loads(db.execute('SELECT data FROM units WHERE id=?', (UID,)).fetchone()[0])
        requests = [json.loads(v) for v, in db.execute('SELECT data FROM requests')]
        operations = [json.loads(v) for v, in db.execute('SELECT data FROM operations')]
        meta = json.loads(db.execute("SELECT value FROM meta WHERE key='project'").fetchone()[0])
        tail = db.execute('SELECT seq,hash FROM events ORDER BY seq DESC LIMIT 1').fetchone()
    events = [json.loads(line) for line in (root/EVENTS).read_text().splitlines()]
    rows = select(checked[PROPOSAL], unit, requests, operations, meta['history'], events)
    p.require(digest(root/LEDGER) == LEDGER_SHA and len(rows) == 13 and tail[0] == 462,
              'Concurrent/stale state or changed remaining scope')
    scope = checked[SCOPE]; expiry = datetime.fromisoformat(scope['expires_at'].replace('Z', '+00:00'))
    total = sum((Decimal(x['frozen_estimated_request_exposure_usd']) for x in rows), Decimal(0))
    p.require(total == Decimal('2.402239') and total <= Decimal('2.66'), 'Frozen quote arithmetic differs')
    p.require(scope['no_retry_fallback_resume_replacement_refill_successor'] is True,
              'Do not silently weaken the existing finite scope')
    return {'version': 'saved-assessment-unsent-route-assessment-1', 'assessed_at': at.isoformat(),
        'state': 'blocked_no_supported_prospective_admission', 'original_unit': UID,
        'ledger_sha256': LEDGER_SHA, 'event_count': tail[0], 'event_tail_sha256': tail[1],
        'source_sha256': {PROPOSAL: PROPOSAL_SHA, SCOPE: SCOPE_SHA, OWNER: OWNER_SHA, EVENTS: digest(root/EVENTS)},
        'exact_unsent_rows': rows, 'excluded_completed_original_slot': 0,
        'request_identities_reminted': False, 'payloads_changed': False,
        'judge_counts': dict(Counter(r['reviewer'] for r in rows)),
        'standing_owner_budget_authority_exists': True, 'software_permit_exists': False,
        'finite_scope_prohibits_successor': True,
        'scope_decision': 'Explicitly resolve whether these exact thirteen never-dispatched judgments may use a separately bounded prospective unit despite the frozen no-successor scope. This is not a new per-call spending approval or a release of old holds.',
        'implementation_boundary': 'Original entry requires the old closed 444-event parent and unused origin. No installed source-bound admission accepts this interrupted 462-event parent. New exclusive ownership and original atomic source/history/no-resend/budget guards are not implemented or proven for this route.',
        'required_native_checks': ['fresh exclusive owner/installation and existing writer lock',
            'explicit interrupted-parent provenance, preserving missing capture/seal',
            'atomic recheck of exact source and ledger identities',
            'atomic exclusion of every completed/uncertain request and original slot zero',
            'atomic retention of all prior holds plus any prospective reservation',
            'unchanged payloads, settings, order and no retry/fallback/refill'],
        'frozen_price_snapshot_expires_at': scope['expires_at'],
        'latest_full_eight_hour_start': (expiry-timedelta(hours=8)).isoformat(),
        'snapshot_full_window_still_fits': at+timedelta(hours=8) <= expiry,
        'current_public_prices_or_accounts_rechecked': False,
        'budget_scenario_only': {'retained_usd': '3.200000', 'available_usd': '46.800000',
            'old_panel_hold_retained_usd': '2.660000', 'thirteen_frozen_quote_total_usd': str(total),
            'separate_prospective_hold_if_later_admitted_usd': '2.660000',
            'retained_if_separately_admitted_usd': '5.860000', 'available_if_separately_admitted_usd': '44.140000',
            'old_hold_reused_or_released': False, 'estimate_not_invoice': True, 'actual_charges': 'unknown'},
        'proof_limits': ['Read-only eligibility scan, not fresh ownership or native history clearance',
            'No atomic reservation, native transaction, closure or send-path proof',
            'Headroom does not override the current finite scope; snapshots cannot authorize execution'],
        'activation_ready': False, 'new_grant': False, 'new_calls': 0, 'real_admission': False,
        'new_cost_usd': '0.000000', 'new_reservations_usd': '0.000000', 'hold_release': False}


if __name__ == '__main__':
    print(json.dumps(assess(), ensure_ascii=False, indent=2))
