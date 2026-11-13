"""Second explicit $50 epoch, preserving both earlier liability generations.

Reuses the frozen epoch arithmetic. This is an installed accounting definition,
not a ledger reset, request reservation, supplier grant or transport permit.
"""
from types import FunctionType

from . import allowance_epoch_v1 as old

p, c = old.p, old.c
VERSION = 'prospective-allowance-20261113-1'
SELF = 'benchmark/partner_beta/allowance_20261113.py'
AUTHORITY = 'data/proposals/project_allowance_20261113_v1.json'
AUTHORITY_SHA = 'ae89d1d3a1da66d6ece0fcf3795b0d375ca085b6c80f5968638593b408e980f8'


def authority():
    import hashlib
    raw = c._read_file(p.ROOT, AUTHORITY)
    p.require(hashlib.sha256(raw).hexdigest() == AUTHORITY_SHA, 'New allowance authority changed')
    value = c.strict_json(raw, 65536)
    note = value['authority_note']
    p.require(hashlib.sha256(c._read_file(p.ROOT, note['path'])).hexdigest() == note['sha256'],
              'Owner authority record changed')
    return value


def binding():
    a = authority()
    return {'epoch_id': a['epoch_id'], 'authority_sha256': AUTHORITY_SHA,
            'cutover_parent_sha256': a['cutover']['parent_sha256']}


def assess(snapshot, parent):
    # Use the same preserved row/prefix/outer-vs-child calculations with the new
    # explicit authority constant. Never mutate the old module or its authority.
    arithmetic = FunctionType(old._assess.__code__,
        {**old._assess.__globals__, 'AUTHORITY_SHA': AUTHORITY_SHA, 'VERSION': VERSION})
    result = arithmetic(snapshot, parent, authority())
    own = [r for r in snapshot['tables']['requests'].values() if r['unit'] not in parent['tables']['units']]
    unknown = sorted(r['id'] for r in own if r['state'] == 'unknown')
    result['new_unknown_requests'] = unknown
    result['new_financial_uncertainty'] |= bool(unknown)
    result['prior_epoch_retained_usd'] = '39.330000'
    result['older_liabilities_retained_usd'] = '41.923258'
    p.require(result['combined_monitoring_usd'] == snapshot['accounting']['combined_usd'],
              'New epoch and authoritative ledger accounting differ')
    return result


def check(snapshot, parent, at, *, reserve=0):
    result = assess(snapshot, parent)
    p.require(type(reserve) is int and reserve >= 0 and
              at >= p.timestamp(result['effective_at']) and not result['cap_exceeded'] and
              not result['new_financial_uncertainty'] and reserve <= p.ticks(result['new_remaining_usd']),
              'Fresh allowance or uncertainty limit reached')
    return result


def project(snapshot, parent):
    """Derived current balance on authenticated data; not a second ledger."""
    result = assess(snapshot, parent)
    accounting = snapshot['accounting']
    accounting['legacy_cap_exceeded'] = accounting['cap_exceeded']
    accounting['legacy_remaining_usd'] = accounting['remaining_usd']
    accounting['allowance_epoch'] = result
    accounting['remaining_usd'] = result['new_remaining_usd']
    accounting['cap_exceeded'] = result['cap_exceeded']
    return snapshot


def native_status():
    """Verify the new epoch using the already-supported CLOSED native catalogue.

    No new plan is inserted; the new batch's separate catalogue-size failure
    does not prevent verifying its budget cutover. Never reserve or send here.
    """
    from contextlib import ExitStack
    from unittest.mock import patch
    from . import action_observation_binding as proposed
    previous, op = proposed.previous, proposed.op
    wanted = authority()['cutover']['ledger_sha256']
    before = proposed.p.digest(proposed.p.ROOT / c.OWNED)
    p.require(before == wanted, 'Cutover ledger changed; use authenticated current assessment')
    fixed = proposed.facts()
    with ExitStack() as stack:
        for name in ('socket.socket', 'socket.create_connection', 'benchmark.local_settings.read_setting',
                     'benchmark.partner_beta.semantic_suppliers_v1._read_claimed'):
            stack.enter_context(patch(name, side_effect=proposed.denied))
        stack.enter_context(patch.object(c.OwnedCoordinator, '_write', side_effect=proposed.denied))
        stack.enter_context(patch.object(op, 'run', side_effect=proposed.denied))
        with previous.installed(fixed['registration']['plan'], replay=True) as scope:
            store = op.JoinedStore(scope['record'], c._APPLICATION_INSTALLATIONS)
            snapshot = store.snapshot()
            p.require(proposed.s.frozen_parent(snapshot) == fixed['parent'], 'Native closed cutover differs')
            result = assess(snapshot, fixed['parent'])
    p.require(proposed.p.digest(proposed.p.ROOT / c.OWNED) == before, 'Budget read changed native ledger')
    return {'version': VERSION, 'state': 'new_epoch_definition_verified_on_native_cutover',
        'authority_path': AUTHORITY, 'authority_sha256': AUTHORITY_SHA,
        'ledger_sha256': before, 'budget': result,
        'new_unit_installed': False, 'new_unit_admitted': False, 'new_reservation_usd': '0.000000',
        'new_paid_calls': 0, 'historical_catalogue_changed': False,
        'first_attempt_blocker_preserved': 'embedded_parent_exceeded_frozen_64_MiB_reader',
        'runtime_readiness_established_by_this_budget_read': False}
