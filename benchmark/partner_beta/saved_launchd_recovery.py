"""One new, source-bound unit for original unsent positions 1–13 only.

The interrupted unit stays interrupted. This route retains its full hold and
missing original capture/seal/permit; no historical closure is manufactured.
Transport, atomic reservation, request IDs and outcome decoding remain native.
Import and build never install a sender or create a reservation.
"""
from contextlib import contextmanager, ExitStack
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
from decimal import Decimal
from functools import lru_cache
import json
import sqlite3
import sys
from types import FunctionType, MappingProxyType, SimpleNamespace
from unittest.mock import patch

from . import saved_assessment_live as previous
from . import saved_assessment_continuation as prior_continuation
from . import saved_supervised_recovery as unadmitted
from . import recovery_boundary
from . import saved_assessment_unsent as unsent
from . import estimated_cost_admission as original_cost
from . import streamed_journal_snapshot as streamed

prototype = previous.prototype
c, s, p, op, epoch, h = previous.c, previous.s, previous.p, previous.op, previous.epoch, previous.h
archive, closed, latch, offline = previous.archive, previous.closed, previous.latch, previous.offline
JournalReadConnection, JournalPrefix = previous.JournalReadConnection, previous.JournalPrefix
accounting, context_binding, readout = previous.accounting, previous.context_binding, previous.readout
native_policy, proposal = previous.native_policy, previous.proposal
VERSION = 'saved-assessment-launchd-recovery-1'
UID = 'saved-assessment-launchd-recovery-v1'
SELF = 'benchmark/partner_beta/saved_launchd_recovery.py'
SOURCE, SOURCE_SHA = previous.SOURCE, previous.SOURCE_SHA
SCOPE = 'data/proposals/saved_launchd_recovery_scope_v1.json'
SCOPE_SHA = '39f2ab2460a3e9eff668a60e91b51b68bec4b5855948f2d6ae32d3246bf42677'
PARENT = 'data/fixtures/saved_supervised_recovery_v1/parent.sqlite'
PARENT_SHA = '044072447b4440ff69311f75ac906c5fdc02089eb7d71d9a8d234f3aa5967f66'
ENVELOPE, SECONDS = 2660000, 28800
_REAL_CLOCK = c._utc
_scope = None
_prior = {}
denied = previous.denied


def design():
    return original_cost.checked(SOURCE, SOURCE_SHA)


def authority():
    a = original_cost.checked(SCOPE, SCOPE_SHA)
    original_cost.approval()
    p.require(a['unit_id'] == UID and a['maximum_calls'] == 13 and
              a['maximum_seconds'] == SECONDS and a['per_request_seconds'] == 240 and
              a['original_slots'] == list(range(1, 14)) and a['excluded_original_slot'] == 0 and
              a['parent_ledger_sha256'] == PARENT_SHA and a['outer_hold_usd'] == '2.660000' and
              a['prior_scope_sha256'] == prior_continuation.SCOPE_SHA and
              a['fresh_initial_exposure_usd'] == '5.860000' and
              a['fresh_total_after_admission_usd'] == '8.520000' and
              a['no_retry_fallback_resume_replacement_refill_successor'],
              'Exact separately authorized thirteen-position scope required')
    return a


@lru_cache(maxsize=1)
def _facts_json():
    authority()
    pins = p.read(p.ROOT/'data/audit/saved_outcome_ack_real_v1_started.json')['immutable_sha256']
    # Preserve expected old digests; never substitute a newly observed value.
    p.require(pins[unsent.EVENTS] == '04e6c580efb7123c265bcb474f68c63aaee182cd4dc5cbba6e9bf43b74e11be6',
              'Original exchange journal pin changed')
    pins = {**pins, **prior_continuation.sources(), PARENT: PARENT_SHA}
    p.require(len(pins) >= 571 and c.OWNED not in pins, 'Immutable interrupted-parent pins required')
    for name, digest in pins.items():
        p.require(p.digest(p.ROOT/name) == digest, 'Protected interrupted history changed: '+name)
    with sqlite3.connect((p.ROOT/PARENT).as_uri()+'?mode=ro&immutable=1', uri=True) as db:
        db.execute('PRAGMA query_only=ON')
        metadata = json.loads(db.execute("SELECT value FROM meta WHERE key='project'").fetchone()[0])
        tables = {n: {k: json.loads(v) for k, v in db.execute('SELECT id,data FROM '+n)}
                  for n in ('units', 'requests', 'operations')}
        events = list(db.execute('SELECT seq,hash FROM events ORDER BY seq'))
    old = tables['units'][unsent.UID]
    exchanges = [json.loads(line) for line in (p.ROOT/unsent.EVENTS).read_text().splitlines()]
    selection = recovery_boundary.inspect(design(), tables['units'], list(tables['requests'].values()),
                             list(tables['operations'].values()), metadata['history'], exchanges,
                             [json.loads(line) for line in (op.BASE/prior_continuation.UID/'exchange-events.jsonl').read_text().splitlines()])['exact_unsent_rows']
    p.require(len(tables['units']) == 14 and len(tables['requests']) == 29 and
              len(events) == 468 and events[-1][1] == authority()['interrupted_parent']['event_tail_sha256'],
              'Exact acknowledged interrupted parent required')
    # The old finite plan is not blanket-blocked: only these separately approved,
    # never-dispatched identities survive. All previous history and claims block.
    blocked = {k: set(v) for k, v in previous.facts()['blocked'].items()}
    for request in tables['requests'].values():
        for key, field in zip(('blocked_logical', 'blocked_semantic', 'blocked_payload'),
                              ('logical', 'semantic', 'payload_sha256')):
            blocked[key].add(request[field])
    for item in selection:
        p.require(all(item[field] not in blocked[key] for key, field in
                      (('blocked_logical', 'logical'), ('blocked_semantic', 'semantic'),
                       ('blocked_payload', 'payload_sha256'))), 'Prior native history excludes a selected request')
    return p.encoded({'registration': {'plan': tables['units'][prior_continuation.UID]['plan']}, 'metadata': metadata,
        'pins': pins, 'selection': selection, 'held_binding': h.binding(),
        'parent': {'tables': tables, 'event_count': 468, 'journal_tail': events[-1][1],
                   'combined_usd': '87.113258'},
        'blocked': {k: sorted(v) for k, v in blocked.items()}})


def facts():
    return json.loads(_facts_json())


def sources():
    authority()
    pins = {**unadmitted.sources(), **facts()['pins'], SOURCE: SOURCE_SHA, SCOPE: SCOPE_SHA}
    for name in (SELF, unsent.__file__, original_cost.SELF, native_policy.SELF,
                 'tests/test_saved_assessment_continuation.py',
                 'tests/saved_launchd_recovery_native.py', 'benchmark/partner_beta/recovery_boundary.py',
                 'scripts/run_launchd_recovery.py', 'scripts/verify_launchd_recovery.py',
                 'scripts/observe_process.py', streamed.SELF,
                 'tests/test_streamed_journal_snapshot.py'):
        from pathlib import Path
        path = str(Path(name).relative_to(p.ROOT)) if Path(name).is_absolute() else name
        pins[path] = p.digest(p.ROOT/path)
    for name, digest in pins.items():
        p.require(p.digest(p.ROOT/name) == digest, 'Continuation source changed: '+name)
    return pins


@lru_cache(maxsize=1)
def _raw_journal_prefix():
    return JournalPrefix.read(p.ROOT/PARENT, PARENT_SHA, 468, facts()['parent']['journal_tail'])


def journal_prefix():
    if _scope is not None and 'streamed_retention' in _scope:
        return _scope['streamed_retention']
    return _raw_journal_prefix()


def preserve_parent(snapshot):
    journal_prefix().check(snapshot['events'])
    for name, rows in facts()['parent']['tables'].items():
        p.require(all(snapshot['tables'][name].get(k) == v for k, v in rows.items()),
                  'Interrupted parent, accepted response, acknowledgement or hold changed')


def classify(snapshot, run_id):
    p.require(run_id == UID, 'Only the exact prospective continuation')
    preserve_parent(snapshot)
    fixed = facts()
    return simple_cost(snapshot, fixed['parent'], fixed['selection'],
                       original_cost.facts()['risk'], original_cost.allowance.authority()['effective_at'])


def simple_cost(snapshot, parent, selection, retained_risks, effective_at):
    """Small estimated-exposure calculation, never integrity or send authority.

    Owner direction: carry the authenticated $3.20 bank, then add only increases
    in max(unit hold, child exposure). Keep unknown actual charges as unknown.
    The native caller still owns journal/source/usage/time/identity validation.
    """
    bank = snapshot['tables']; old = parent['tables']; raw = snapshot['accounting']
    for table, entries in old.items():
        p.require(all(bank[table].get(key) == value for key, value in entries.items()),
                  'Interrupted parent, accepted response, acknowledgement or hold changed')

    def held(tables):
        children = {uid: 0 for uid in tables['units']}
        for request in tables['requests'].values():
            p.require(request['unit'] in children and type(request['exposure']) is int and request['exposure'] >= 0,
                      'Unattributed or invalid request exposure')
            children[request['unit']] += request['exposure']
        for unit in tables['units'].values():
            p.require(type(unit['reserve']) is int and unit['reserve'] > 0, 'Invalid retained unit hold')
        return sum(max(unit['reserve'], children[uid]) for uid, unit in tables['units'].items()), children

    parent_held, _ = held(old); current_held, children = held(bank)
    increase = current_held-parent_held
    p.require(increase >= 0, 'Retained exposure cannot be released')
    total = 5860000+increase; cap = 50000000
    combined = original_cost.t.ticks(parent['combined_usd'])+increase
    p.require(original_cost.t.ticks(raw['combined_usd']) == combined and
              raw['original_five_dollar_reservation_retained'] is True,
              'Native accounting or original hold differs')
    blockers = []
    added_units = set(bank['units'])-set(old['units'])
    if added_units-{UID}: blockers.append('foreign_new_unit')
    unit = bank['units'].get(UID)
    if unit is not None:
        if unit['reserve'] != ENVELOPE: blockers.append('unit_envelope_mismatch')
        if unit['state'] in ('closed', 'closed_uncertain'): blockers.append('consumed_unit')
        if children[UID] > unit['reserve']: blockers.append('uncovered_child')
    added = [r for key, r in bank['requests'].items() if key not in old['requests']]
    own = [r for r in added if r['unit'] == UID]
    if len(own) != len(added): blockers.append('foreign_new_request')
    if len(own) > 13: blockers.append('request_cap')
    for request in own:
        slot = request.get('slot')
        if type(slot) is not int or not 0 <= slot < len(selection):
            blockers.append('request_identity_changed'); continue
        exact = selection[slot]
        if any(request.get(field) != exact[source] for field, source in (
                ('id', 'request_id'), ('job_id', 'job_id'), ('logical', 'logical'),
                ('semantic', 'semantic'), ('payload_sha256', 'payload_sha256'))):
            blockers.append('request_identity_changed')
    for field in ('logical', 'semantic', 'payload_sha256'):
        inherited = {r[field] for r in old['requests'].values()}
        values = [r.get(field) for r in added]
        if inherited.intersection(values) or len(values) != len(set(values)):
            blockers.append('duplicate_'+field)
    if raw['financial_uncertainty'] != retained_risks:
        blockers.append('new_or_changed_financial_uncertainty')
    if raw['pending_acknowledgements']: blockers.append('pending_acknowledgements')
    unknown = sorted(r['id'] for r in added if r['state'] == 'unknown')
    if unknown: blockers.append('uncertain_delivery')
    if any(r['state'] in ('unknown', 'rejected') for r in own):
        blockers.append('current_terminal_failure_no_resume')
    if total > cap: blockers.append('allowance_exceeded')
    money = original_cost.t.dollars
    return {'version': 'simple-continuation-estimate-1', 'effective_at': effective_at,
        'retained_parent_usd': '5.860000', 'new_allowance_usd': '50.000000',
        'new_estimated_reserved_usd': money(total), 'new_remaining_usd': money(max(0, cap-total)),
        'combined_monitoring_usd': money(combined), 'older_liabilities_retained_usd': '81.253258',
        'new_unit_outer_usd': money(unit['reserve'] if unit else 0),
        'new_unit_child_usd': money(children.get(UID, 0)), 'added_exposure_usd': money(increase),
        'cap_exceeded': total > cap, 'new_unknown_requests': unknown,
        'new_financial_uncertainty': bool(raw['financial_uncertainty'] or unknown or raw['pending_acknowledgements']),
        'old_holds_retained': True, 'child_counted_twice': False, 'invoice_verified': False,
        'actual_admission': False, 'actual_charges_unknown': True,
        'estimated_cost_policy': {'version': 'simple-continuation-estimate-1',
            'blocking_reasons': sorted(set(blockers)), 'blocking_financial_uncertainty': bool(blockers),
            'original_uncertainty_retained': True, 'hold_released': False,
            'prospective_interrupted_parent_scope_sha256': SCOPE_SHA,
            'interrupted_parent_closed_or_permit_recreated': False}}


def cost_check(snapshot, run_id, at, *, reserve=0):
    result = classify(snapshot, run_id)
    p.require(type(reserve) is int and reserve in (0, ENVELOPE) and
              (reserve == 0 or UID not in snapshot['tables']['units']) and
              at >= original_cost.t.timestamp(result['effective_at']) and
              not result['estimated_cost_policy']['blocking_financial_uncertainty'] and
              reserve <= original_cost.t.ticks(result['new_remaining_usd']),
              'Continuation budget/uncertainty stop: '+','.join(result['estimated_cost_policy']['blocking_reasons']))
    return result


def cost_carry(snapshot, plan, *, sending=None):
    p.require(selected(plan) and plan.get(original_cost.FIELD) == original_cost.binding(),
              'Exact native estimate authority required')
    result = cost_check(snapshot, UID, op.policy.timestamp(plan['manifest']['created_at']))
    own = [r for r in snapshot['tables']['requests'].values() if r['unit'] == UID]
    p.require(all(r['state'] == 'accepted' or
                  (r['id'] == sending and r['state'] in ('reserved', 'dispatched')) for r in own),
              'No continuation after rejection, uncertainty or unresolved delivery')
    return result


carry = SimpleNamespace(**{**vars(original_cost), 'classify': classify, 'check': cost_check, 'carry': cost_carry})


def rows():
    return [deepcopy(r) for r in previous.rows() if r['original_slot'] in range(1, 14)]


def context(plan, row, accepted=None):
    p.require(row in rows(), 'Accepted original slot zero permanently excluded')
    return previous.context(plan, row, accepted)


def suppliers():
    result = deepcopy(previous.suppliers())
    for role, value in result.items():
        value.update(version=VERSION, run_id=UID, supplier_handle=UID+'-guarded-'+role)
        value['source_sha256'].update({SELF: p.digest(p.ROOT/SELF), SCOPE: SCOPE_SHA})
    return result


def parent_reference():
    return {'path': PARENT, 'sha256': PARENT_SHA, 'parent_sha256': p.sha(facts()['parent']),
            'provenance_kind': 'interrupted_acknowledged_snapshot', 'closed_origin': None,
            'missing_original_capture_and_seal': True, 'original_unit': unsent.UID,
            'prospective_scope': {'path': SCOPE, 'sha256': SCOPE_SHA}}


def progress_binding():
    return {'version': VERSION, 'unit_id': UID, 'scope_sha256': SCOPE_SHA,
            'source_sha256': {SELF: p.digest(p.ROOT/SELF)}}


progress = SimpleNamespace(FIELD=previous.progress.FIELD, binding=progress_binding)


def _reuse(function):
    result = FunctionType(function.__code__, globals(), function.__name__, function.__defaults__, function.__closure__)
    result.__kwdefaults__ = deepcopy(function.__kwdefaults__)
    return result


_build = _reuse(previous.build)


def build(at):
    plan = _build(at)
    plan['manifest']['operator_config'].update(unit_max_calls=13, intent_max_calls=13)
    plan['new_grant']['prospective_scope_sha256'] = SCOPE_SHA
    plan['binding']['manifest_sha256'] = p.sha(plan['manifest'])
    return plan


for _name in ('selected', 'ensure', 'record_boundary', 'validate', 'resolved_parent', 'identity',
              'no_resend', 'guard', 'capture', 'exchanges', 'production_record', 'carry_guard',
              'decision', 'bound', 'evaluate', 'report'):
    globals()[_name] = _reuse(getattr(previous, _name))


def project(snapshot, parent):
    p.require(parent == facts()['parent'], 'Wrong authenticated current parent')
    result = classify(snapshot, UID)
    raw = snapshot['accounting']
    raw['legacy_cap_exceeded'], raw['legacy_remaining_usd'] = raw['cap_exceeded'], raw['remaining_usd']
    raw['allowance_epoch'] = result
    raw['remaining_usd'], raw['cap_exceeded'] = result['new_remaining_usd'], result['cap_exceeded']
    return snapshot

codec = SimpleNamespace(rows=rows, context=context, evaluate=evaluate)
allowance = SimpleNamespace(project=project)
_original_hooks = contextmanager(_reuse(prototype.hooks.__wrapped__))


@contextmanager
def progress_scope():
    original = op.Registry.snapshot
    def snapshot(registry):
        if not selected(registry.plan):
            return original(registry)
        p.require(registry.uid == UID and registry.plan == _scope['plan'] and
                  registry.store.record is _scope['record'] and op._RUNNING.get(UID) is registry.runtime,
                  'Unbound prospective progress')
        record_boundary(registry.store.record)
        snap = registry.store.snapshot()
        preserve_parent(snap)
        projected = op.projection_snapshot(registry.registration, snap, registry._requests(snap), registry.closed)
        unit = snap['tables']['units'].get(UID)
        if registry.closed is not None or unit is None or unit['state'] != 'running':
            return projected
        policy = classify(snap, UID)['estimated_cost_policy']
        projected['historical_projection_halted'] = projected['halted']
        projected['halted'] = policy['blocking_financial_uncertainty'] or any(
            r['state'] != 'accepted' for r in snap['tables']['requests'].values() if r['unit'] == UID)
        projected[progress.FIELD] = policy
        return projected
    with patch.object(op.Registry, 'snapshot', snapshot):
        yield


@contextmanager
def hooks(record, plan, base, *, copy_test=False):
    with _original_hooks(record, plan, base, copy_test=copy_test) as scope:
        with streamed.installed(sys.modules[__name__], scope, _raw_journal_prefix()), \
                native_policy.installed(sys.modules[__name__]), progress_scope():
            yield scope


class Supplier:
    def __init__(self, role):
        p.require(role in proposal.REVIEWERS, 'Only fixed original reviewers')
        self.role = role
        self.source = suppliers()[role]
    def __repr__(self):
        return '<UnsentContinuationSupplier; secret not cached>'
    guard = _reuse(previous.Supplier.guard)
    __call__ = _reuse(previous.Supplier.__call__)


@contextmanager
def parent_catalogue():
    # Reconstruct old plans as history, without acquiring the old permit,
    # registering its producer, closing it, or executing any of its requests.
    with prior_continuation.installed(facts()['registration']['plan'], replay=True) as old:
        yield old['record']


@contextmanager
def installed(plan, *, live=False, replay=False):
    ensure(plan)
    if not replay:
        p.require(p.digest(p.ROOT/c.OWNED) == PARENT_SHA and not (op.BASE/UID).exists() and
                  not (op.ORIGINS/UID).exists(), 'Changed parent or consumed new origin; no resume')
    with parent_catalogue() as base:
        plans = c._load(base.plans_json)
        p.require(UID not in plans, 'Already installed')
        plans[UID] = plan
        encoded = p.encoded(plans)
        p.require(len(encoded.encode()) <= 64*1024*1024, 'Catalogue exceeds original reader limit')
        handles = dict(base.handles)
        for role, account in plan['accounts'].items():
            handles[account['supplier_handle']] = Supplier(role) if live else denied
        record = replace(base, plans_json=encoded, source_json=p.encoded(sources()), handles=MappingProxyType(handles))
        with patch.object(c, '_APPLICATION_INSTALLATIONS', MappingProxyType({record.project_id: record})):
            with hooks(record, plan, base) as scope:
                scope['live'] = live
                scope['store'] = None if replay else op.JoinedStore(record, c._APPLICATION_INSTALLATIONS)
                if not replay:
                    snap = scope['store'].snapshot()
                    p.require(snap['tables'] == facts()['parent']['tables'] and len(snap['events']) == 468,
                              'Exact fresh interrupted parent required')
                    validate(record, UID, plan, record.clock())
                    decision(record, snap, plan, record.clock(), reserve=ENVELOPE)
                yield scope


_entry = contextmanager(_reuse(previous._entry.__wrapped__))
production_entry = contextmanager(_reuse(previous.production_entry.__wrapped__))


def observation_summary(claims):
    p.require(len(claims) <= 13 and all(r['unit'] == UID and type(r['slot']) is int and
              0 <= r['slot'] < 13 for r in claims) and len({r['slot'] for r in claims}) == len(claims),
              'Only distinct new unit outcomes')
    mapped = [{**deepcopy(r), 'slot': rows()[r['slot']]['original_slot']} for r in claims]
    # Preserve the original pure evaluation checks, then expose only the actual
    # thirteen requested positions. The recovered old observation stays separate.
    summary = previous.observation_summary(mapped)
    bank = {r['slot']: r for r in claims}
    positions = []
    by_group = {}
    for slot, row in enumerate(rows()):
        source = design()['rows'][row['original_slot']]
        claim = bank.get(slot)
        state = claim['state'] if claim else 'not_dispatched'
        language, reviewer = source['item']['definition']['language'], source['reviewer_id']
        positions.append({'original_slot': row['original_slot'], 'answer_position': row['cell_id'],
            'language': language, 'reviewer': reviewer, 'state': state,
            'component_result': deepcopy(claim['value']['component_result']) if state == 'accepted' else None})
        key = (reviewer, language)
        group = by_group.setdefault(key, {'reviewer': reviewer, 'language': language, 'planned': 0,
            'accepted': 0, 'rejected': 0, 'unknown': 0, 'not_dispatched': 0})
        group['planned'] += 1
        group[state] += 1
    summary['observations'] = {'population': 'new_unit_original_slots_1_through_13',
        'positions': positions, 'by_reviewer_language': list(by_group.values()),
        'previously_accepted_original_slot_zero': {'state': 'excluded_from_new_unit',
            'source': 'reports/saved_assessment_discrimination_v1/RECOVERED_READOUT.json',
            'included_in_new_unit_counts': False, 'historical_archive_created': False}}
    summary.update(planned_requests=13, not_dispatched=13-len(claims),
                   original_slot_zero_excluded=True, interrupted_parent_archived=False)
    return summary


def check():
    """Read-only exact installation and native guards; no producer installation."""
    before = p.digest(p.ROOT/c.OWNED)
    with ExitStack() as stack:
        for name in ('socket.socket', 'socket.create_connection', 'benchmark.local_settings.read_setting',
                     'benchmark.partner_beta.semantic_suppliers_v1._read_claimed'):
            stack.enter_context(patch(name, side_effect=denied))
        stack.enter_context(patch.object(c.OwnedCoordinator, '_write', side_effect=denied))
        p.require(not op._RUNNING and not op._MUTEX.locked(), 'Another native writer active')
        plan = build(c._utc())
        with installed(plan) as scope:
            snap = scope['store'].snapshot()
            quotes = []
            for row in rows():
                ctx = context(plan, row)
                no_resend(scope['record'], snap, plan, row, ctx)
                quotes.append(Decimal(s.quote(plan['manifest'], row, ctx)['maximum_usd']))
            budget = decision(scope['record'], snap, plan, scope['record'].clock(), reserve=ENVELOPE)
            p.require(sum(quotes) <= Decimal('2.66') and not op._PRODUCTION_OPERATORS,
                      'Finite quote or read-only boundary differs')
    p.require(p.digest(p.ROOT/c.OWNED) == before == PARENT_SHA, 'Preflight changed ledger')
    return {'version': VERSION, 'state': 'checked_not_admitted', 'source_sha256': sources(),
            'parent_sha256': before, 'plan_sha256': p.sha(plan), 'planned_calls': 13,
            'quote_total_usd': str(sum(quotes)), 'budget': budget, 'real_provider_calls': 0,
            'new_reservations_usd': '0.000000', 'native_transaction_proof_passed': False}
