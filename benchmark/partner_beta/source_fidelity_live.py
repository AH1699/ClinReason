"""One explicit production installation for the fixed source-fidelity design.

Keeps the offline binding/proof immutable. No sender, credential reader or ledger
is replaced. check() and replay() cannot activate; activate() is one finite cycle.
"""
from contextlib import contextmanager, ExitStack
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
from decimal import Decimal
import sys
from types import MappingProxyType, FunctionType
from unittest.mock import patch

from . import source_fidelity_binding as offline
from . import source_fidelity_transactions as latch

codec = offline.codec
c, s, p, op, epoch, h = offline.c, offline.s, offline.p, offline.op, offline.epoch, offline.h
archive = offline.n.archive
VERSION = 'authored-source-fidelity-production-v1'
UID = codec.UID
SELF = 'benchmark/partner_beta/source_fidelity_live.py'
AUTH = 'data/proposals/source_fidelity_production_authority_v1.json'
PRICE = 'data/proposals/source_fidelity_public_evidence_v1.json'
PROOF = 'data/audit/source_fidelity_offline_v1.json'
ENVELOPE = offline.ENVELOPE
_scope = None
_prior = {}
facts = offline.facts
denied = offline.denied


def selected(plan): return plan.get('new_grant', {}).get('version') == VERSION


def authority():
    a = p.read(p.ROOT / AUTH)
    p.require(a['proposal_sha256'] == codec.SOURCE_SHA and a['maximum_requests'] == 16 and
        a['maximum_seconds'] == 3600 and a['maximum_outer_reservation_usd'] == '2.560000' and
        a['additional_project_cap_usd'] == '50.000000' and a['parent_ledger_sha256'] == offline.PARENT_SHA and
        a['same_scientific_contexts_and_original_slot_ids'] and a['one_cycle_only'] and
        a['stop_at_first_rejection_or_new_uncertainty'] and not a['retry_resume_refill_fallback_replacement_successor'] and
        a['preserve_all_stopped_96_identities'] and a['preserve_stopped_30_87_hold_and_all_prior_liabilities'] and
        a['no_old_grant_or_offline_binding_activation'] and a['requires_fresh_production_checks_and_atomic_admission'],
        'Only the exact delegated first production installation')
    return a


def sources():
    authority()
    proof = p.read(p.ROOT / PROOF)
    for name, digest in proof['implementation_and_artifact_sha256'].items():
        p.require(p.digest(p.ROOT / name) == digest, 'Original offline generation changed')
    return {**offline.sources(), **{name: p.digest(p.ROOT / name) for name in (SELF, AUTH, PRICE, PROOF)}}


def suppliers():
    result = deepcopy(offline.suppliers())
    for role, value in result.items():
        value.update(version=VERSION, supplier_handle='source-fidelity-production-v1-' + role)
        value['source_sha256'].update({name: p.digest(p.ROOT / name) for name in (SELF, AUTH, PRICE)})
    return result


def build(at):
    # Reuse only the checked structural template, not its offline installation or
    # grant. New production authority/source binding keeps all semantic IDs fixed.
    authority(); rate = p.read(p.ROOT / PRICE); plan = offline.build(at)
    p.require(op.policy.timestamp(rate['observed_at']) <= at and
        at + timedelta(hours=1) <= op.policy.timestamp(rate['valid_until']), 'Public evidence lacks one bounded hour')
    plan['sources_sha256'] = sources(); plan['supplier_sources'] = suppliers()
    accounts = {}
    for role, value in plan['supplier_sources'].items():
        account = {k: value[k] for k in ('provider', 'model', 'account_ref', 'api_shape', 'supplier_handle')}
        account['endpoint'] = value['profile']['endpoint']; accounts[role] = account
    plan['accounts'] = accounts; m = plan['manifest']; m['semantic_accounts'] = accounts
    m['prices'].update(observed_at=rate['observed_at'], expires_at=rate['valid_until'], source_urls=rate['source_urls'])
    plan['production_authority_sha256'] = p.digest(p.ROOT / AUTH)
    plan['new_grant']['version'] = VERSION
    e = plan['experiment']; e['version'] = VERSION; e['production_authority_sha256'] = plan['production_authority_sha256']
    e.pop('grant_sha256'); e['grant_sha256'] = p.sha(e)
    plan['binding'] = {'manifest_sha256': p.sha(m), 'valid_until': m['deadline']}
    p.require(m['rows'] == codec.rows() and m['operator_config']['unit_max_calls'] == 16 and
              m['operator_config']['unit_cap_usd'] == '2.560000', 'Frozen finite design differs')
    return plan


def ensure(plan):
    p.require(selected(plan) and plan == build(op.policy.timestamp(plan['manifest']['created_at'])),
              'Exact distinct production installation required')


def production_record(record):
    p.require(_scope is not None and record is _scope['record'] and record.root == p.ROOT and
        record.domain == 'real-project' and c._APPLICATION_INSTALLATIONS.get(record.project_id) is record and
        record.plans_json == _scope['plans_json'] and record.source_json == p.encoded(sources()),
        'No exact production record; offline copies cannot activate')


def decision(record, snapshot, plan, at, *, reserve=0):
    production_record(record)
    p.require(plan == _scope['plan'] and plan[h.FIELD] == facts()['held_binding'], 'Uninstalled production scope')
    inherited = epoch.assessment(record, snapshot, plan)
    result = h._decision(snapshot, inherited, plan, facts()['parent'], h.RID)
    p.require(type(reserve) is int and reserve in (0, ENVELOPE) and
        at >= op.policy.timestamp(result['effective_at']) and
        not result['held_unknown_policy']['blocking_financial_uncertainty'] and
        reserve <= op.policy.ticks(result['new_remaining_usd']), 'Budget or new uncertainty blocks production')
    return result


def validate(record, uid, plan, at):
    if not selected(plan): return _prior['validate'](record, uid, plan, at)
    production_record(record)
    p.require(uid == UID and plan == _scope['plan'], 'Only installed original production plan')
    ensure(plan); m = plan['manifest']
    p.require(op.policy.timestamp(m['created_at']) <= at < op.policy.timestamp(m['deadline']) and
              at < op.policy.timestamp(m['prices']['expires_at']), 'Production window or public evidence expired')
    bound(record, plan)
    return plan


def identity(plan, row):
    if not selected(plan): return _prior['identity'](plan, row)
    p.require(row in plan['manifest']['rows'] and row in codec.rows(), 'Unknown original replicate slot')
    return row['id'].removeprefix('semantic__')

def no_resend(record, snap, plan, row, ctx, *, sending=None):
    if not selected(plan): return _prior['no_resend'](record, snap, plan, row, ctx, sending=sending)
    p.require(_scope is not None and plan == _scope['plan'] and record is _scope['record'],
              'Uninstalled source-fidelity no-resend check')
    p.require(ctx == codec.context(plan, row), 'Changed authored context')
    blocked = facts()['blocked']; logical = op.policy.logical_id(row['id']); sem = identity(plan, row)
    payload = p.sha(ctx['payload']); slot = plan['manifest']['rows'].index(row)
    p.require(logical not in blocked['blocked_logical'] and sem not in blocked['blocked_semantic'] and
              payload not in blocked['blocked_payload'], 'Consumed finite-history identity; no resend')
    for request in snap['tables']['requests'].values():
        if request['id'] == sending:
            p.require(request['unit'] == UID and request['job_id'] == row['id'] and request['context'] == ctx,
                      'Foreign sending exemption')
            continue
        p.require(request['logical'] != logical and request['semantic'] != sem, 'Consumed slot; no resend')
        if request['payload_sha256'] == payload:
            prior_slot = request['slot']
            p.require(request['unit'] == UID and snap['tables']['units'][UID]['plan'] == plan and
                      request['state'] == 'accepted' and prior_slot < slot and
                      plan['manifest']['rows'][prior_slot]['item']['context_key'] == row['item']['context_key'] and
                      plan['manifest']['rows'][prior_slot]['item']['replicate'] != row['item']['replicate'],
                      'Duplicate payload outside exact original successful replicate; no resend')

def bound(record, plan):
    p.require(_scope is not None and record is _scope['record'] and
              plan == _scope['installed_plans'].get(plan['run_id']), 'Unknown current installed allowance plan')
    # Historical static validation uses the exact catalogue its producer bound.
    # Its plan equality against the NEW immutable installation was checked above.
    # Do not pass recursively enlarged future plans into historical readers.
    registration = _scope['historical_registration']
    view = replace(record, root=p.ROOT, source_json=registration['source_json'],
                   plans_json=registration['plans_json'])
    if not selected(plan): return _prior['bound'](view, plan)
    ensure(plan)
    p.require(plan['sources_sha256'] == c._load(record.source_json),
              'Uninstalled authored-source allowance binding')
    return _prior['bound'](view, registration['plan'])

def guard(record, snapshot, plan, at, *, reserve=0):
    if not selected(plan): return _prior['guard'](record, snapshot, plan, at, reserve=reserve)
    runtime = op._RUNNING.get(UID)
    p.require(_scope is not None and _scope['live'] and type(runtime) is op.Runtime and
              runtime.store is _scope['store'] and runtime.entry.record is record and
              runtime.entry.uid == UID and runtime.entry.consumed and op._MUTEX.locked() and
              _scope['store'].record is record and _scope['store']._transaction_open,
              'Production source-fidelity guard requires the actual writer transaction')
    result = decision(record, snapshot, plan, at, reserve=reserve)
    own = {r['job_id']: r for r in snapshot['tables']['requests'].values() if r['unit'] == UID}
    pending = any(r['state'] in ('reserved', 'dispatched', 'sent') for r in own.values())
    # Completed original slots are protected by immutable journal replay. Check
    # remaining slots plus the pending sending slot, with no future-slot refill.
    blocked = facts()['blocked']
    for slot, row in enumerate(plan['manifest']['rows']):
        ctx = codec.context(plan, row)
        p.require(op.policy.logical_id(row['id']) not in blocked['blocked_logical'] and
                  identity(plan, row) not in blocked['blocked_semantic'] and
                  p.sha(ctx['payload']) not in blocked['blocked_payload'], 'Consumed historical identity')
        current = own.get(row['id'])
        if current and current['state'] in ('accepted', 'rejected', 'unknown'): continue
        if current is None and (pending or slot != len(own)): continue
        no_resend(record, snapshot, plan, row, codec.context(plan, row),
                  sending=current['id'] if current else None)
    return result

def capture(reg, *args):
    if not selected(reg.plan): return _prior['capture'](reg, *args)
    # Existing exact HTTPS observer, with this distinct source/plan dispatch.
    observer = FunctionType(offline.n.capture.__code__, {**offline.n.capture.__globals__,
        'selected': selected, 'sources': sources, '_prior': _prior})
    return observer(reg, *args)


def exchanges(folder, registration, coordinator):
    observed = _prior['exchanges'](folder, registration, coordinator)
    if selected(registration['plan']):
        for rid, value in observed.items():
            if value['wire'] is not None:
                p.require(value['wire']['calibration_headers'] ==
                    coordinator['tables']['requests'][rid]['context']['headers_without_auth'],
                    'Public API revision differs from consumed context')
    return observed


def report(uid):
    if uid != UID: return _prior['report'](uid)
    folder, m, _, snap, _, _, _, _ = archive._load(archive.reference(uid))
    plan = p.read(folder / 'registration.json')['plan']; ensure(plan); rows = snap['requests']
    return {'version': VERSION, 'run_id': uid, 'closed_verified': True, 'planned_requests': 16,
        'accepted': sum(r['state'] == 'accepted' for r in rows),
        'rejected': sum(r['state'] == 'rejected' for r in rows),
        'unknown': sum(r['state'] == 'unknown' for r in rows), 'unclaimed': 16 - len(rows),
        'wire_entries': snap['dispatches'], 'single_use_claims': len(rows),
        'terminal_reason': p.read(folder / 'closure.json')['terminal_reason'],
        'observations': codec.analyze(rows), 'budget': snap['owned_accounting'],
        'provider_origin_verified_by_existing_archive': True,
        'known_token_cost_estimate_usd': str(sum((Decimal(r['billing']['token_estimate_usd'])
            for r in rows if r['billing'] is not None), Decimal(0))),
        'known_fee_adjusted_estimate_usd': str(sum((Decimal(r['billing']['estimated_reserved_usd'])
            for r in rows if r['billing'] is not None), Decimal(0))),
        'unknown_charge_requests': sum(r['billing'] is None or r['billing']['unexpected'] for r in rows),
        'canonical_score': None, 'category_score': None, 'clinical_validation': False,
        'historical_scores_changed': False, 'holds_released': False, 'resume_supported': False, 'replay_calls': 0}


@contextmanager
def hooks(record, plan, *, live=False):
    global _scope, _prior
    p.require(_scope is None, 'No nested production source-fidelity scope')
    targets = [('identity', s, 'identity'), ('context', s, 'context'), ('evaluate', s, 'evaluate'),
        ('enabled', s, 'enabled'), ('no_resend', s, 'no_resend'), ('validate', c, 'validate_plan'),
        ('bound', epoch, 'bound'), ('guard', epoch, 'guard'),
        ('experiment_enabled', c.experiments, 'enabled'), ('experiment_identity', c.experiments, 'identity'),
        ('capture', op.Registry, 'capture_wire'), ('exchanges', archive, 'exchanges'), ('report', archive, 'report')]
    _prior = {key: getattr(obj, name) for key, obj, name in targets}
    _scope = {'record': record, 'plan': plan, 'live': live, 'plans_json': record.plans_json,
              'installed_plans': c._load(record.plans_json), 'historical_registration': facts()['registration']}
    try:
        with ExitStack() as stack:
            values = {'identity': identity, 'no_resend': no_resend, 'validate': validate, 'bound': bound, 'guard': guard,
                'enabled': lambda v: selected(v) or _prior['enabled'](v),
                'context': lambda v, r, a: codec.context(v, r, a) if selected(v) else _prior['context'](v, r, a),
                'evaluate': lambda m, r, x, y: codec.evaluate(m, r, x, y) if m.get('source_fidelity_version') == codec.VERSION
                    else _prior['evaluate'](m, r, x, y),
                'experiment_enabled': lambda v: selected(v) or _prior['experiment_enabled'](v),
                'experiment_identity': lambda v, r: identity(v, r) if selected(v) else _prior['experiment_identity'](v, r),
                'capture': capture, 'exchanges': exchanges, 'report': report}
            for key, obj, name in targets: stack.enter_context(patch.object(obj, name, values[key]))
            stack.enter_context(patch.object(op, 'sources', sources))
            yield _scope
    finally: _scope = None


class Supplier:
    def __init__(self, role): self.role = role; self.source = suppliers()[role]
    def __repr__(self): return '<SourceFidelitySupplier; secret not cached>'
    def guard(self):
        runtime = op._RUNNING.get(UID)
        p.require(_scope and _scope['live'] and type(runtime) is op.Runtime and runtime.mode == 'production' and
            runtime.entry.record is _scope['record'], 'No exact source-fidelity production runtime')
        production_record(runtime.entry.record); runtime.admit(); reg = runtime.registry
        p.require(reg and reg.pending_request, 'No admitted claim before credential access')
        snap = runtime.store.snapshot(); request = snap['tables']['requests'][reg.pending_request]
        p.require(request['unit'] == UID and request['state'] == 'reserved' and
            request['account'] == reg.plan['accounts'][self.role] and
            runtime.transport.supplier_handles[request['account']['supplier_handle']] is self and
            runtime.entry.record.handles[request['account']['supplier_handle']] is self and
            self.source == suppliers()[self.role], 'Exact reserved role and supplier source required')
        decision(runtime.entry.record, snap, reg.plan, runtime.entry.record.clock())
        s.carry_guard(snap, reg.plan, sending=request['id'])
        no_resend(runtime.entry.record, snap, reg.plan, reg.manifest['rows'][request['slot']],
                  request['context'], sending=request['id'])
    def __call__(self, profile):
        return offline.n.previous.original.old.suppliers._read_claimed(self.source, profile, self.guard)


@contextmanager
def installed(plan, *, live=False, replay=False):
    ensure(plan)
    if not replay:
        p.require(p.digest(p.ROOT / c.OWNED) == offline.PARENT_SHA and
            not (op.BASE / UID).exists() and not (op.ORIGINS / UID).exists(), 'Changed parent or consumed origin; no resume')
    with offline.parent_catalogue() as base:
        plans = c._load(base.plans_json); p.require(UID not in plans, 'Production unit already installed'); plans[UID] = plan
        handles = dict(base.handles)
        for role, account in plan['accounts'].items():
            handles[account['supplier_handle']] = Supplier(role) if live else denied
        record = replace(base, plans_json=p.encoded(plans), source_json=p.encoded(sources()), handles=MappingProxyType(handles))
        with patch.object(c, '_APPLICATION_INSTALLATIONS', MappingProxyType({record.project_id: record})):
            with hooks(record, plan, live=live) as scope:
                scope['store'] = None if replay else op.JoinedStore(record, c._APPLICATION_INSTALLATIONS)
                if not replay:
                    snap = scope['store'].snapshot()
                    p.require(s.frozen_parent(snap) == facts()['parent'], 'Fresh complete parent differs')
                    validate(record, UID, plan, record.clock()); decision(record, snap, plan, record.clock(), reserve=ENVELOPE)
                yield scope


@contextmanager
def production_entry(scope, *, consumed=False):
    record = scope['record']; entry = op._Entry(UID, record, consumed=consumed)
    transport = op._TransportAuthority(record.project_id, UID, p.encoded(scope['plan']['accounts']), record.handles, record.source_json)
    with patch.object(op, '_PRODUCTION_OPERATORS', MappingProxyType({(record.project_id, UID): entry})), \
         patch.object(op, '_PRODUCTION_TRANSPORTS', MappingProxyType({(record.project_id, UID): transport})):
        yield entry


def check():
    from scripts.audit_source_fidelity_history import inspect
    before = p.digest(p.ROOT / c.OWNED)
    with ExitStack() as stack:
        for name in ('socket.socket', 'socket.create_connection', 'benchmark.local_settings.read_setting',
                     'benchmark.partner_beta.semantic_suppliers_v1._read_claimed'):
            stack.enter_context(patch(name, side_effect=denied))
        p.require(not op._RUNNING and not op._MUTEX.locked(), 'Another writer is active')
        material = inspect()
        p.require(not material['exact_normalized_matches'] and not material['possible_related_sodium137_139_payloads'],
                  'Substantive finite-history collision; no new eligibility from naming')
        plan = build(c._utc())
        with installed(plan) as scope:
            snap = scope['store'].snapshot(); budget = decision(scope['record'], snap, plan, scope['record'].clock(), reserve=ENVELOPE)
            quotes = []
            for row in plan['manifest']['rows']:
                ctx = codec.context(plan, row); no_resend(scope['record'], snap, plan, row, ctx)
                quotes.append(s.quote(plan['manifest'], row, ctx)['maximum_usd'])
            p.require(sum(map(Decimal, quotes)) <= Decimal('2.56'), 'Fixed outer envelope insufficient')
            p.require(not op._PRODUCTION_OPERATORS and not op._PRODUCTION_TRANSPORTS, 'Check installed a paid entry')
    p.require(p.digest(p.ROOT / c.OWNED) == before == offline.PARENT_SHA, 'Readiness check mutated parent')
    return {'version': VERSION, 'status': 'checked_not_admitted', 'checked_at': c._utc().isoformat(),
        'source_sha256': sources(), 'parent_sha256': before, 'finite_history': material,
        'planned': 16, 'scenario_usd': str(sum(map(Decimal, quotes))), 'maximum_reservation_usd': '2.560000',
        'existing_estimated_reserved_usd': budget['new_estimated_reserved_usd'],
        'current_remaining_usd': budget['new_remaining_usd'], 'paid_calls': 0, 'new_reservations_usd': '0.000000'}


def activate():
    plan = build(c._utc())
    with installed(plan, live=True) as scope, production_entry(scope):
        # The latch is dependency-bound to this explicit production scope. The
        # offline module and its copy_only() gate are neither patched nor invoked.
        with patch.object(latch, 'native', sys.modules[__name__]), latch.bind_writer(scope):
            return op.run(scope['record'].project_id, UID)


def replay():
    plan = p.read(op.BASE / UID / 'registration.json')['plan']
    before = p.digest(p.ROOT / c.OWNED)
    with ExitStack() as stack:
        for name in ('socket.socket', 'socket.create_connection', 'benchmark.local_settings.read_setting',
                     'benchmark.partner_beta.semantic_suppliers_v1._read_claimed'):
            stack.enter_context(patch(name, side_effect=denied))
        with installed(plan, replay=True) as scope, production_entry(scope, consumed=True):
            result = report(UID)
            p.require(result == p.read(op.BASE / UID / 'analysis.json'), 'Cold replay differs from saved report')
    p.require(p.digest(p.ROOT / c.OWNED) == before, 'Replay changed actual ledger')
    return result


if __name__ == '__main__':
    import argparse, json
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', nargs='?', choices=('check', 'activate', 'replay'), default='check')
    args = parser.parse_args()
    print(json.dumps(globals()[args.command](), ensure_ascii=False, sort_keys=True))
