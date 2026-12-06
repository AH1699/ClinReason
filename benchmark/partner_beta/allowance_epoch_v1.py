"""Versioned prospective allowance; prior financial records are immutable.

This reads authority and assesses an authenticated coordinator snapshot. It does
not create a second spending ledger, reserve money or replace atomic admission.
An executing controller must bind this epoch into its plan and enforce the
assessment in the same admission/send lifecycle; a report is never a send token.
"""
from copy import deepcopy

from . import semantic_development_preflight_v1 as prep

p, c = prep.op.policy, prep.op.owned
AUTHORITY = 'data/proposals/project_allowance_20261110_v1.json'
AUTHORITY_SHA = '244279801612fe746f93e3f587b4a15b60b766046657741fe4db0b6e206b7af8'
VERSION = 'prospective-allowance-accounting-v1'


def authority():
    raw = c._read_file(prep.p.ROOT, AUTHORITY)
    import hashlib
    p.require(hashlib.sha256(raw).hexdigest() == AUTHORITY_SHA, 'Allowance authority changed')
    return c.strict_json(raw, 65536)


def binding():
    a = authority()
    return {'epoch_id': a['epoch_id'], 'authority_sha256': AUTHORITY_SHA,
            'cutover_parent_sha256': a['cutover']['parent_sha256']}


def assess(snapshot, parent):
    """Pure second guard for a snapshot already authenticated by its controller.

    No arbitrary timestamps select a different allowance. Each new unit must
    have the exact epoch binding; missing bindings stop instead of disappearing
    from the total. Both terminal and active units remain conservatively held.
    """
    return _assess(snapshot, parent, authority())


def _assess(snapshot, parent, a):
    # Shared pure arithmetic. Only the maintained coordinator's independently
    # bound evidence loader may supply an isolated-domain authority projection.
    # This function is not a reservation or an authority-registration API.
    epoch = {'epoch_id': a['epoch_id'], 'authority_sha256': AUTHORITY_SHA,
             'cutover_parent_sha256': a['cutover']['parent_sha256']}
    old = parent['tables']; bank = snapshot['tables']
    p.require(p.sha(parent) == a['cutover']['parent_sha256'] and
              p.sha(snapshot['metadata']) == a['cutover']['metadata_sha256'], 'Allowance cutover differs')
    p.require(parent['combined_usd'] == a['cutover']['prior_estimated_reserved_usd'], 'Old exposure changed')
    for table, rows in old.items():
        p.require(all(bank[table].get(k) == v for k, v in rows.items()), 'Old liability/history changed; reconciliation required')
    p.require(all(r['unit'] not in old['units'] for key, r in bank['requests'].items() if key not in old['requests']),
              'New request appended to a closed pre-cutover unit')
    n = parent['event_count']
    p.require(type(n) is int and n > 0 and len(snapshot['events']) >= n and snapshot['events'][n-1]['hash'] == parent['journal_tail'],
              'Cutover journal prefix changed')
    prefix = {name: {} for name in old}
    for event in snapshot['events'][:n]:
        row = c.strict_json(event['body'].encode(), 32*1024*1024)['row']
        prefix[row['table']][row['key']] = row['value']
    p.require(prefix == old, 'Cutover omits historical rows')
    p.require(snapshot['accounting']['original_five_dollar_reservation_retained'] is True,
              'Original hold removed')
    rows = []
    for uid, unit in bank['units'].items():
        if uid in old['units']: continue
        plan = unit['plan']
        p.require(plan.get('allowance_epoch') == epoch, 'New unit has no exact epoch attribution')
        p.require(p.timestamp(plan['manifest']['created_at']) >= p.timestamp(a['effective_at']), 'Pre-cutover unit in new allowance')
        reserve = unit['reserve']
        children = [r for r in bank['requests'].values() if r['unit'] == uid]
        p.require(type(reserve) is int and reserve >= 0 and all(type(r['exposure']) is int and r['exposure'] >= 0 for r in children),
                  'Invalid epoch liability')
        child = sum(r['exposure'] for r in children)
        rows.append({'unit_id': uid, 'state': unit['state'], 'outer_usd': p.dollars(reserve),
                     'child_usd': p.dollars(child), 'estimated_reserved_usd': p.dollars(max(reserve, child)),
                     'uncovered_child_excess': child > reserve})
    p.require(all(r['unit'] in bank['units'] for r in bank['requests'].values()), 'Unattributed request liability')
    total = sum(p.ticks(r['estimated_reserved_usd']) for r in rows); cap = p.ticks(a['additional_limit_usd'])
    uncertain = bool(snapshot['accounting']['financial_uncertainty'] or snapshot['accounting']['pending_acknowledgements'] or
                     any(r['uncovered_child_excess'] for r in rows))
    return {'version': VERSION, 'epoch': epoch, 'effective_at': a['effective_at'],
            'old_estimated_reserved_usd': a['cutover']['prior_estimated_reserved_usd'],
            'old_unused_not_transferred_usd': a['cutover']['old_unused_headroom_not_transferred_usd'],
            'new_allowance_usd': a['additional_limit_usd'], 'new_estimated_reserved_usd': p.dollars(total),
            'new_remaining_usd': p.dollars(max(0, cap-total)),
            'combined_monitoring_usd': p.dollars(p.ticks(parent['combined_usd'])+total),
            'cap_exceeded': total > cap, 'new_financial_uncertainty': uncertain,
            'units': rows, 'old_holds_retained': True, 'child_counted_twice': False,
            'new_allowance_is_reservation': False, 'invoice_verified': False,
            'actual_admission': False, 'meaning': 'Budget assessment only; genuine runtime admission still required.'}


def check_new_reservation(snapshot, parent, amount_usd, at):
    """No mutation. Call under the genuine controller's admission transaction."""
    state = assess(snapshot, parent); amount = p.ticks(amount_usd)
    p.require(p.timestamp(at) >= p.timestamp(state['effective_at']), 'Allowance not effective yet')
    p.require(amount > 0 and not state['cap_exceeded'] and not state['new_financial_uncertainty'] and
              amount <= p.ticks(state['new_remaining_usd']), 'New allowance or uncertainty limit reached')
    return {**deepcopy(state), 'proposed_reserve_usd': p.dollars(amount),
            'remaining_if_reserved_usd': p.dollars(p.ticks(state['new_remaining_usd'])-amount),
            'reservation_written': False}


def status():
    # Current native cutover is exactly the already-closed ledger. Once a writer
    # appends, use its authenticated snapshot and preserved parent with assess;
    # this fixed saved view must fail rather than silently show stale $50 room.
    snapshot, parent, digest = prep.parent_snapshot()
    p.require(digest == authority()['cutover']['ledger_sha256'], 'Cutover view is stale')
    return {**assess(snapshot, parent), 'view': 'verified_native_cutover_no_new_unit',
            'ledger_sha256': digest, 'authority_path': AUTHORITY, 'new_paid_requests': 0}
