"""Epoch checks used INSIDE the maintained coordinator's transactions.

No runner, alternate ledger, credential access or installation API. Cutover
evidence is pinned in an already code-owned semantic plan. Synthetic projection
is confined to the existing isolated domain; it cannot grant real authority.
"""
from copy import deepcopy
import hashlib

from . import gated_policy_v1 as p

SELF = 'benchmark/partner_beta/allowance_enforcement_v1.py'
VERSION = 'atomic-prospective-allowance-v1'
ISOLATED = 'isolated-synthetic-no-real-novelty'


def enabled(plan):
    # A malformed or half-present opt-in must fail, never fall back to legacy.
    return 'allowance_epoch' in plan or 'allowance_cutover' in plan


def bound(record, plan):
    from . import owned_coordinator_v1 as c
    from . import allowance_epoch_v1 as a
    p.require(c.semantic.enabled(plan), 'Allowance applies only to the bounded semantic contract')
    p.require(plan == c._load(record.plans_json).get(plan['run_id']), 'Epoch requires an exact installed plan')
    source = c._load(record.source_json)
    p.require(source.get(SELF) == c.p.digest(p.ROOT/SELF) and
              source.get('benchmark/partner_beta/allowance_epoch_v1.py') ==
              c.p.digest(p.ROOT/'benchmark/partner_beta/allowance_epoch_v1.py') and
              source.get(a.AUTHORITY) == a.AUTHORITY_SHA, 'Epoch implementation/authority not source-bound')
    ref = plan.get('allowance_cutover')
    p.require(type(ref) is dict and set(ref) == {'path', 'sha256'} and
              type(ref['path']) is str and ref['path'].startswith('data/audit/'), 'Missing bound allowance cutover')
    raw = c._read_file(record.root, ref['path'])
    p.require(hashlib.sha256(raw).hexdigest() == ref['sha256'], 'Allowance cutover source changed')
    evidence = c.strict_json(raw, 32*1024*1024)
    p.require(set(evidence) == {'version', 'domain', 'project_id', 'authority_sha256', 'metadata_sha256', 'parent'} and
              evidence['version'] == VERSION and evidence['project_id'] == record.project_id and
              evidence['authority_sha256'] == a.AUTHORITY_SHA, 'Epoch cutover identity changed')
    authority = a.authority(); metadata = c._load(record.metadata_json)
    domain = metadata['history']['domain']
    p.require(domain == evidence['domain'] == getattr(record, 'domain', domain) and
              evidence['metadata_sha256'] == p.sha(metadata), 'Epoch cutover metadata/domain changed')
    parent = evidence['parent']
    if domain == 'real-project':
        p.require(record.root == p.ROOT and record.project_id == 'ClinReason-triage-probe-v1' and
                  p.sha(parent) == authority['cutover']['parent_sha256'] and
                  p.sha(metadata) == authority['cutover']['metadata_sha256'], 'Not the authorized real cutover')
    else:
        p.require(domain == ISOLATED and record.project_id.startswith('isolated-owned-') and record.root != p.ROOT,
                  'Isolated projection cannot authorize a real project')
        p.mock_location(record.root/c.OWNED)
        # All policy/rate/cap fields stay fixed; only the independent isolated
        # parent and metadata identities differ. The same event replay verifies
        # the full prefix, old holds, accounting and immutable rows below.
        authority = deepcopy(authority)
        authority['cutover'].update(parent_sha256=p.sha(parent), metadata_sha256=p.sha(metadata))
    epoch = {'epoch_id': authority['epoch_id'], 'authority_sha256': a.AUTHORITY_SHA,
             'cutover_parent_sha256': authority['cutover']['parent_sha256']}
    p.require(plan.get('allowance_epoch') == epoch, 'Exact allowance epoch attribution required')
    p.require(parent['combined_usd'] == authority['cutover']['prior_estimated_reserved_usd'], 'Cutover liabilities changed')
    cfg = plan['manifest']['operator_config']
    p.require(cfg['unit_max_calls'] <= 3 and cfg['intent_max_calls'] <= 3 and
              p.ticks(cfg['unit_cap_usd']) <= 2000000 and p.ticks(cfg['intent_cap_usd']) <= 2000000,
              'Fresh allowance does not increase the semantic three-call/two-dollar envelope')
    p.require(p.timestamp(plan['manifest']['created_at']) >= p.timestamp(authority['effective_at']),
              'Epoch plan predates authority')
    return authority, parent


def assessment(record, snapshot, plan):
    from . import allowance_epoch_v1 as a
    authority, parent = bound(record, plan)
    # No new unit can escape attribution or choose a different cutover source.
    for uid, unit in snapshot['tables']['units'].items():
        if uid not in parent['tables']['units']:
            other = unit['plan']
            p.require(other.get('allowance_cutover') == plan['allowance_cutover'], 'Conflicting epoch cutover')
            bound(record, other)
    result = a._assess(snapshot, parent, authority)
    unknown = [r['id'] for r in snapshot['tables']['requests'].values()
               if r['unit'] not in parent['tables']['units'] and r['state'] == 'unknown']
    result['new_unknown_requests'] = unknown
    result['new_financial_uncertainty'] |= bool(unknown)
    result.update(atomic_enforcement=VERSION, domain=record.domain if hasattr(record, 'domain') else
                  snapshot['metadata']['history']['domain'], admitted_unit_count=len(result['units']))
    result['actual_admission'] = result['domain'] == 'real-project' and bool(result['units'])
    result['meaning'] = 'Derived from the maintained journal; no separate ledger or send permit. Isolated admission is not real admission.'
    p.require(result['combined_monitoring_usd'] == snapshot['accounting']['combined_usd'], 'Epoch/ledger accounting differs')
    return result


def project(record, snapshot):
    """Derived view, not a second balance. Legacy snapshots stay byte-equivalent."""
    plans = [u['plan'] for u in snapshot['tables']['units'].values() if enabled(u['plan'])]
    if not plans:
        return snapshot
    state = assessment(record, snapshot, plans[0]); accounting = snapshot['accounting']
    accounting['legacy_cap_exceeded'] = accounting['cap_exceeded']
    accounting['legacy_remaining_usd'] = accounting['remaining_usd']
    accounting['allowance_epoch'] = state
    accounting['remaining_usd'] = state['new_remaining_usd']
    accounting['cap_exceeded'] = state['cap_exceeded']
    return snapshot


def guard(record, snapshot, plan, at, *, reserve=0):
    """Called under BEGIN IMMEDIATE for admission, claim and both send phases."""
    accounting = snapshot['accounting']
    if not enabled(plan):
        # An admitted new epoch must never increase an unbound legacy plan's cap.
        p.require(p.ticks(accounting['combined_usd']) + reserve <= 50000000,
                  'Legacy shared project cap exhausted')
        return
    state = assessment(record, snapshot, plan)
    p.require(at >= p.timestamp(state['effective_at']), 'Allowance not effective yet')
    p.require(not state['cap_exceeded'] and not state['new_financial_uncertainty'] and
              0 <= reserve <= p.ticks(state['new_remaining_usd']), 'Epoch allowance or financial uncertainty limit reached')
