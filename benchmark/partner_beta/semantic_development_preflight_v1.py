"""Saved-data-only preparation snapshot. No grant, enrollment or sender.

Known hash exclusions are reported as exclusions, NOT a completeness proof.
The dynamic review family still needs source-bound finite producer coverage.
"""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import json
from pathlib import Path
import sqlite3

from . import semantic_suppliers_v1 as suppliers
from . import triage_probe_readout_v1 as closed

op, p, semantic = suppliers.op, suppliers.p, suppliers.op.owned.semantic
FREEZE = suppliers.FREEZE
PRICES = 'data/audit/semantic_development_public_prices_v1.json'
REGISTER = 'data/audit/real_history_protocol_lookup_v1_requests.json'
REGISTER_SHA = 'b4c6be10077cd4805540200d78e8e2a1f172af8638842aaa9a66958c45304ef7'


def parent_snapshot():
    """Read the SAME actual ledger; require equality with its known closed copy."""
    actual = p.ROOT / op.owned.OWNED
    with closed._closed_binding():
        ref = closed.archive.reference(closed.live.UID)
        closed.archive._check(ref)
        before = p.digest(actual)
        p.require(before == ref['artifact_sha256']['execution.sqlite'],
                  'Actual ledger differs from the known closed parent; no stale liability admission')
        p.require(not any(Path(str(actual)+s).exists() for s in ('-wal', '-shm', '-journal')),
                  'Actual ledger has an unresolved sidecar')
        registration = p.read(Path(ref['directory']) / 'registration.json')
        reader = closed.archive._ArchivedCoordinator(ref, registration)
        with sqlite3.connect(actual.as_uri()+'?mode=ro&immutable=1', uri=True) as db:
            db.row_factory = sqlite3.Row
            db.execute('PRAGMA query_only=ON'); db.execute('PRAGMA trusted_schema=OFF')
            p.require(db.execute('PRAGMA integrity_check').fetchone()[0] == 'ok', 'Actual ledger corrupt')
            snapshot = reader._read(db)
        p.require(p.digest(actual) == before, 'Actual ledger changed during read')
        parent = semantic.frozen_parent(snapshot)
        return snapshot, parent, before


def build():
    at = datetime.now(timezone.utc)
    freeze, price = p.read(p.ROOT/FREEZE), p.read(p.ROOT/PRICES)
    p.require(freeze['implementation_sha256'] == p.digest(p.ROOT/'benchmark/partner_beta/semantic_unit_v1.py')
              and freeze['candidate_instruction'] == semantic.INSTRUCTION
              and freeze['review_instruction_sha256'] == semantic.REVIEW_SHA,
              'Frozen semantic implementation/instruction changed')
    semantic.definition(freeze['task'])
    p.require(set(price['quotes']) == set(semantic.ROLES) and all(
        {k: price['quotes'][r][k] for k in ('provider', 'model')} == freeze['model_roles'][r]
        for r in semantic.ROLES), 'Prices are not for the frozen roles')
    source = suppliers.sources()
    p.require(source == p.read(p.ROOT/'data/audit/semantic_development_supplier_sources_v1.json'),
              'Frozen nonsecret supplier source changed')
    accounts = {r: {k: source[r][k] for k in ('account_ref', 'provider', 'model', 'api_shape', 'supplier_handle')}
                for r in semantic.ROLES}
    for role, account in accounts.items(): account['endpoint'] = source[role]['profile']['endpoint']
    models = {r: a['provider']+'::'+a['model'] for r, a in accounts.items()}
    prices = {'roles': {r: [price['quotes'][r]['input_per_million'], price['quotes'][r]['output_per_million']]
                       for r in semantic.ROLES},
              **{k: price[k] for k in ('reserve_multiplier', 'reserve_fee_usd', 'usage_fee_usd')}}
    m = {'semantic_task': freeze['task'], 'semantic_accounts': accounts,
         'semantic_settings': freeze['settings'], 'prices': prices, 'rows': []}
    plan = {'manifest': m, 'accounts': accounts, 'model_identities': models}
    for role in semantic.ROLES:
        row = {'kind': role}; row['id'] = 'semantic__'+semantic.identity(plan, row)
        m['rows'].append(row)
    candidate = semantic.context(plan, m['rows'][0], {})
    # An inert sentinel inspects the payload template only. It is NEVER an
    # accepted answer, stored model result, or proof of future payload novelty.
    sentinel = {m['rows'][0]['id']: {'value': {'text': 'OFFLINE TEMPLATE SENTINEL; NOT A MODEL ANSWER'}}}
    contexts = {r['kind']: semantic.context(plan, r, {} if r['kind'] == 'candidate' else sentinel)
                for r in m['rows']}
    quotes = {r['kind']: semantic.quote(m, r, contexts[r['kind']]) for r in m['rows']}
    for role in ('review_google', 'review_minimax'):
        quotes[role]['payload_sha256'] = None
        quotes[role]['input_fit_scope'] = 'inert_template_only; actual new answer must pass the send-time input guard'
    total = sum(Decimal(q['maximum_usd']) for q in quotes.values())
    snap, parent, ledger_sha = parent_snapshot()
    history = snap['metadata']['history']
    for name, want in history['sources_sha256'].items():
        p.require(p.digest(p.ROOT/name) == want, 'Inherited exclusion evidence changed: '+name)
    register_sha = p.digest(p.ROOT/REGISTER)
    p.require(register_sha == REGISTER_SHA, 'Saved original request register changed')
    old = p.read(p.ROOT/REGISTER)
    # This is the exact register pinned in its original verification receipt.
    # Its admitted limitations remain; it is NOT installed as a new history grant.
    blocked = {k: set(history[k]) for k in ('blocked_logical', 'blocked_payload', 'blocked_semantic')}
    for request in snap['tables']['requests'].values():
        for key, field in (('blocked_logical', 'logical'), ('blocked_payload', 'payload_sha256'), ('blocked_semantic', 'semantic')):
            blocked[key].add(request[field])
    observed = [r for r in old['records'] if r.get('canonical_payload_sha256')]
    candidate_hash = p.sha(candidate['payload'])
    present = sum(r['canonical_payload_sha256'] == candidate_hash for r in observed)
    by_role = {}
    for row in m['rows']:
        role = row['kind']; identity = semantic.identity(plan, row)
        by_role[role] = {'substantive_identity': identity, 'logical_id': op.policy.logical_id(row['id']),
                        'known_semantic_block': identity in blocked['blocked_semantic'],
                        'known_logical_block': op.policy.logical_id(row['id']) in blocked['blocked_logical'],
                        'wire_fields': sorted(contexts[role]['payload']),
                        'payload_sha256': candidate_hash if role == 'candidate' else None,
                        'known_payload_block': candidate_hash in blocked['blocked_payload'] if role == 'candidate' else None}
    limit = Decimal(freeze['unit_limits']['outer_usd'])
    exposure = Decimal(snap['accounting']['combined_usd'])
    expiry = datetime.fromisoformat(price['observed_at'].replace('Z', '+00:00')) + timedelta(hours=price['evidence_validity_hours'])
    return {
        'version': 'semantic-development-preflight-v1', 'observed_at': at.isoformat(),
        'status': 'offline_prepared_not_admitted', 'run_id': freeze['run_id'],
        'task': {'criterion_id': freeze['task']['criterion_id'], 'language': freeze['task']['language'],
                 'task_sha256': p.sha(freeze['task']), 'exposed_development_case': True},
        'request_roles': by_role, 'role_source_sha256': p.digest(p.ROOT/'data/audit/semantic_development_supplier_sources_v1.json'),
        'finite_history': {'global_complete': False, 'scope_complete': False,
                           'register_sha256': register_sha, 'representations': len(old['records']),
                           'representations_with_canonical_payload_hash': len(observed),
                           'exact_candidate_hash_matches_in_observed_register': present,
                           'exclusion_counts': {k: len(v) for k, v in blocked.items()},
                           'limitation': 'Known hash nonmatch is not proof of never dispatching the task. '
                              'The source-bound finite producer mapping for the new candidate and dynamic review family is not yet completed. '
                              'Old unknowns and all inherited exclusions remain blocked; no private/global audit is requested.'},
        'parent': {'ledger_path': op.owned.OWNED, 'ledger_sha256': ledger_sha,
                   'closed_parent_sha256': p.sha(parent), 'accounting': deepcopy(snap['accounting']),
                   'request_states': {r['id']: r['state'] for r in snap['tables']['requests'].values()}},
        'planning': {'request_quotes': quotes, 'three_call_conservative_scenario_usd': str(total),
                     'possible_outer_hold_usd': str(limit), 'estimated_reserved_before_usd': str(exposure),
                     'remaining_before_usd': str(Decimal('50')-exposure),
                     'if_outer_reserved_exposure_usd': str(exposure+limit),
                     'if_outer_reserved_remaining_usd': str(Decimal('50')-exposure-limit),
                     'fits_outer_and_project_cap_now': total <= limit and exposure+limit <= 50,
                     'price_evidence_expires_at': expiry.isoformat(),
                     'price_window_covers_one_hour_from_observation': at+timedelta(hours=1) <= expiry,
                     'estimate_not_invoice_or_hard_billing_cap': True,
                     'scope_clearance_and_actual_admission_still_required': True},
        'frozen_sources': {FREEZE: p.digest(p.ROOT/FREEZE), PRICES: p.digest(p.ROOT/PRICES)},
        'real_supplier_installation': False, 'source_history_clearance': False,
        'paid_calls': 0, 'secret_reads': 0, 'real_ledger_writes': 0,
        'new_cost_usd': '0.000000', 'new_reservations_usd': '0.000000', 'holds_released': False,
        'partner_api_required': False, 'user_action_required_for_offline_work': False,
    }


if __name__ == '__main__':
    print(json.dumps(build(), ensure_ascii=False, indent=2))
