"""Unaccepted one-batch native integration; supplier and paid entry disabled.

Real-project inspection is read-only. Native-copy tests exercise the existing
writer, atomic transactions and closure without changing frozen generations.
The original embedded-parent attempt exceeded the frozen 64 MiB reader. The
new plan references that complete immutable parent; guards resolve it without
changing historical plans or reader limits. No activate command exists.
"""
from contextlib import contextmanager, ExitStack
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
from decimal import Decimal
from functools import lru_cache
import json
from pathlib import Path
import sqlite3
import tempfile
from types import FunctionType, MappingProxyType, SimpleNamespace
from unittest.mock import patch

from . import saved_finer_pair_live as previous
from . import action_observation_batch as batch
from . import allowance_20261113 as allowance
from .journal_prefix_identity import JournalPrefix
from .exact_journal_bytes import JournalReadConnection

c, s, p, op, epoch, h = previous.c, previous.s, previous.p, previous.op, previous.epoch, previous.h
archive, closed, latch, offline = previous.archive, previous.closed, previous.latch, previous.offline
VERSION = 'action-observation-native-offline-1'
UID = 'action-observation-eight-records-v1'
SELF = 'benchmark/partner_beta/action_observation_binding.py'
PARENT_DIR = 'data/fixtures/shared_operator_v1/' + previous.UID
CLOSED = 'data/provenance/shared_operator_v1/' + previous.UID + '/closed.json'
CLOSED_SHA = 'c5dc9565e42e87715e54c98b296cbdad1920a338fd80e399c36e19d3f8b8384c'
PARENT_SHA = '78c36ea6e0b022494e7d9be5e2e219f8d31059f18cb4b89ad0e3a849bb63b792'
SCREEN = 'data/audit/prospective_action_observation_eligibility_v1.json'
SCREEN_SHA = '8a286ad2e0b1f080805a6dde585f80df2e7ff68ee8517774d1ee50964cfe0e19'
ENVELOPE = 180000
_scope = None
_prior = {}


def denied(*args, **kwargs):
    raise PermissionError('Offline integration: no supplier or paid activation')


def selected(plan):
    return plan.get('new_grant', {}).get('version') == VERSION


@lru_cache(maxsize=1)
def _facts_json():
    checked = previous.proposal.checked
    seal = checked(CLOSED, CLOSED_SHA)
    pins = {CLOSED: CLOSED_SHA, **seal['source_sha256'], SCREEN: SCREEN_SHA}
    pins.update({PARENT_DIR + '/' + k: v for k, v in seal['artifact_sha256'].items()})
    screen = checked(SCREEN, SCREEN_SHA)
    pins.update({k: v for k, v in screen['input_sha256'].items() if k != c.OWNED})
    p.require(not screen['source_context_matches'] and not screen['standalone_statement_matches'],
              'Finite source screen found a collision')
    registration = checked(PARENT_DIR + '/registration.json', seal['registration_sha256'])
    for path, digest in pins.items():
        p.require(p.digest(p.ROOT / path) == digest, 'Closed source/screen changed: ' + path)
    db_path = p.ROOT / PARENT_DIR / 'execution.sqlite'
    with sqlite3.connect(db_path.as_uri() + '?mode=ro&immutable=1', uri=True) as db:
        db.execute('PRAGMA query_only=ON'); db.execute('PRAGMA trusted_schema=OFF')
        metadata = json.loads(db.execute("SELECT value FROM meta WHERE key='project'").fetchone()[0])
        tables = {n: {k: json.loads(v) for k, v in db.execute('SELECT id,data FROM ' + n)}
                  for n in ('units', 'requests', 'operations')}
        events = list(db.execute('SELECT seq,hash FROM events ORDER BY seq'))
    p.require(p.digest(db_path) == PARENT_SHA and len(tables['units']) == 9 and
              len(tables['requests']) == 25 and len(events) == 381 and
              all(u['state'] in ('closed', 'closed_uncertain') and u['closure'] for u in tables['units'].values()),
              'Complete closed cutover required')
    parent = {'tables': tables, 'event_count': len(events), 'journal_tail': events[-1][1],
              'combined_usd': '81.253258'}
    a = allowance.authority()
    p.require(p.sha(parent) == a['cutover']['parent_sha256'] and
              p.sha(metadata) == a['cutover']['metadata_sha256'], 'New epoch cutover differs')
    blocked = {k: set(v) for k, v in previous.facts()['blocked'].items()}
    for r in tables['requests'].values():
        for key, field in zip(('blocked_logical', 'blocked_semantic', 'blocked_payload'),
                              ('logical', 'semantic', 'payload_sha256')):
            blocked[key].add(r[field])
    # Protect all four old jobs, including the final never-sent MiniMax review.
    for row in registration['plan']['manifest']['rows']:
        blocked['blocked_logical'].add(op.policy.logical_id(row['id']))
        blocked['blocked_semantic'].add(row['id'].removeprefix('semantic__'))
        blocked['blocked_payload'].add(p.sha(previous.context(registration['plan'], row)['payload']))
    return p.encoded({'metadata': metadata, 'parent': parent, 'registration': registration,
        'pins': pins, 'blocked': {k: sorted(v) for k, v in blocked.items()}, 'held_binding': h.binding()})


def facts():
    return json.loads(_facts_json())


def sources():
    pins = dict(facts()['pins'])
    note = allowance.authority()['authority_note']
    pins[note['path']] = note['sha256']
    pins[allowance.AUTHORITY] = allowance.AUTHORITY_SHA
    pins[batch.SPEC_PATH] = batch.SPEC_SHA256
    for path, digest in pins.items():
        p.require(p.digest(p.ROOT / path) == digest, 'Preserved source changed: ' + path)
    pins.update({path: p.digest(p.ROOT / path) for path in
        (SELF, allowance.SELF, 'benchmark/partner_beta/action_observation_batch.py',
         'benchmark/partner_beta/journal_prefix_identity.py')})
    pins['benchmark/partner_beta/exact_journal_bytes.py'] = p.digest(
        p.ROOT / 'benchmark/partner_beta/exact_journal_bytes.py')
    p.require(c.OWNED not in pins, 'Mutable ledger cannot be a frozen source')
    return pins


def rows():
    spec = batch.specification()
    semantic = p.sha({'construct': spec['construct'], 'source': spec['source']['text'],
        'records': [{k: r[k] for k in ('statement', 'language')} for r in spec['fixed_items']],
        'role': 'action_observer', 'model': 'google::' + batch.MODEL})
    return [{'id': 'semantic__' + semantic, 'kind': 'review_google', 'model': batch.MODEL,
        'dependencies': [], 'stage': 'initial', 'cell_id': spec['source']['id'], 'original_slot': 0}]


def context(plan, row, accepted=None):
    p.require(row in rows() and row in plan['manifest']['rows'], 'Only the fixed original batch')
    request = batch.compose()
    return {'payload': deepcopy(request['body']), 'quote_request': request,
        'provider': 'google', 'model': batch.MODEL, 'endpoint_descriptor': request['endpoint'],
        'headers_without_auth': {k: v for k, v in request['headers_without_auth'].items() if k != 'Content-Type'}}


def evaluate(m, row, ctx, response):
    result = batch.decode(ctx['quote_request'], response['http_status'], response['raw'])
    bill = None
    if result['usage_model_attributable']:
        raw = batch.inherited._strict(response['raw']); usage = result['usage']
        inp = usage['total_input_tokens']; out = usage['total_output_tokens'] + usage['total_thought_tokens']
        ri, ro = map(Decimal, m['prices']['roles'][row['kind']])
        token = (inp * ri + out * ro) / 1000000
        amount = op.policy.dollars(op.policy.ticks(token * Decimal('1.30') + Decimal('.01')))
        bill = {'token_estimate_usd': op.policy.dollars(op.policy.ticks(token)), 'estimated_reserved_usd': amount,
            'invoice_verified': False, 'usage': usage,
            'unexpected': bool(result['unclassified_usage_fields']) or
                raw.get('fees_uncertain', False) is not False or not result['usage_within_planning_bounds'] or
                Decimal(amount) > Decimal(s.quote(m, row, ctx)['maximum_usd'])}
    value = {'observation_decode': result, 'adopted': False} if result['machine_checkable'] else None
    return value, bill, None if value else 'action_batch_contract_rejected', False


codec = SimpleNamespace(rows=rows, context=context, evaluate=evaluate)


def suppliers():
    source = deepcopy(previous.suppliers()['review_google'])
    p.require(source['provider'] == 'google' and source['model'] == batch.MODEL and
              source['profile']['endpoint'] == batch.wire.ENDPOINTS['google'], 'Original route/model differs')
    source.update(version=VERSION, run_id=UID, supplier_handle=UID + '-google-denied')
    return {'review_google': source}


def parent_reference():
    return {'path': PARENT_DIR + '/execution.sqlite', 'sha256': PARENT_SHA,
        'parent_sha256': allowance.authority()['cutover']['parent_sha256'],
        'closed_origin': CLOSED, 'closed_origin_sha256': CLOSED_SHA}


def resolved_parent(plan):
    """Resolve the complete closed parent; a reference never substitutes a subset."""
    p.require(selected(plan) and plan['new_grant'].get('parent_reference') == parent_reference()
              and 'parent' not in plan['new_grant'], 'Exact closed-parent source reference required')
    parent = facts()['parent']
    p.require(p.sha(parent) == parent_reference()['parent_sha256'], 'Resolved complete parent differs')
    return parent


def carry_guard(snapshot, plan, *, sending=None):
    if not selected(plan):
        return _prior['carry_guard'](snapshot, plan, sending=sending)
    p.require(_scope and plan == _scope['plan'], 'Uninstalled referenced-parent plan')
    hydrated = {**plan, 'new_grant': {**plan['new_grant'], 'parent': resolved_parent(plan)}}
    # This temporary predicate input is never persisted as a replacement plan.
    # The unchanged guard still verifies EVERY old table and original event prefix.
    return _prior['carry_guard'](snapshot, hydrated, sending=sending)


def build(at):
    fixed = facts(); old = fixed['registration']['plan']; supp = suppliers()
    # Cached, source-bound prices are for OFFLINE rehearsal only; no live authority.
    a = previous.authority()
    accounts = {role: {**{k: v[k] for k in ('provider', 'model', 'account_ref', 'api_shape', 'supplier_handle')},
                      'endpoint': v['profile']['endpoint']} for role, v in supp.items()}
    m = {'semantic_version': s.VERSION, 'action_batch_version': VERSION, 'rows': rows(), 'cells': {},
        'fixture_only': False, 'measurement_sha256': batch.SPEC_SHA256,
        'created_at': at.isoformat(), 'deadline': (at + timedelta(hours=1)).isoformat(),
        'semantic_accounts': accounts, 'semantic_settings': {'review_google': {
            'generation': {'max_output_tokens': 8192}, 'input_token_ceiling': 32768, 'billed_output_ceiling': 8192}},
        'config': {'adapter': {'timeout_seconds': 240, 'max_response_bytes': 2097152}},
        'operator_config': {'unit_max_calls': 1, 'intent_max_calls': 1, 'unit_cap_usd': '0.180000',
                           'intent_cap_usd': '0.180000', 'unit_seconds': 3600},
        'prices': {'roles': {'review_google': a['prices_per_million']['review_google']},
            'observed_at': a['price_observed_at'], 'expires_at': a['price_valid_until'],
            'source_urls': a['price_urls'][:1], 'reserve_multiplier': '1.30',
            'reserve_fee_usd': '0.10', 'usage_fee_usd': '0.01', 'fees_uncertainty_addressed': True}}
    plan = {'version': c.VERSION, 'project_id': old['project_id'], 'run_id': UID, 'manifest': m,
        'accounts': accounts, 'model_identities': {'review_google': 'google::' + batch.MODEL},
        'data_scope': list(c.DATA_SCOPE), 'retries': 0, 'fallback': False, 'resume': False,
        'sources_sha256': sources(), 'history_sha256': p.sha(fixed['metadata']['history']),
        'coverage': deepcopy(s.COVERAGE), 'supplier_sources': supp, 'allowance_epoch': allowance.binding(),
        'allowance_cutover': {'path': allowance.AUTHORITY, 'sha256': allowance.AUTHORITY_SHA},
        h.FIELD: fixed['held_binding'], 'new_grant': {'version': VERSION, 'parent_reference': parent_reference()},
        'offline_native_integration_only': True}
    plan['binding'] = {'manifest_sha256': p.sha(m), 'valid_until': m['deadline']}
    return plan


def ensure(plan):
    p.require(selected(plan) and plan == build(op.policy.timestamp(plan['manifest']['created_at'])),
              'Exact offline action plan required')


def record_boundary(record):
    p.require(_scope and record is _scope['record'] and record.plans_json == _scope['plans_json'] and
              record.source_json == p.encoded(sources()), 'Uninstalled exact action scope')


@lru_cache(maxsize=1)
def journal_prefix():
    return JournalPrefix.read(p.ROOT / PARENT_DIR / 'execution.sqlite', PARENT_SHA,
                              381, facts()['parent']['journal_tail'])


def production_record(record):
    # Used by the original transaction predicates ONLY in disposable native tests.
    record_boundary(record)
    p.require(_scope['copy_test'] and record.root.is_relative_to(Path(tempfile.gettempdir()).resolve()) and
              not record.root.is_relative_to(p.ROOT) and
              c._ISOLATED_INSTALLATIONS.get(record.project_id) is record and
              all(v is denied for v in record.handles.values()), 'Offline native-copy writer only')


def bound(record, plan):
    if record is not _scope['record']:
        p.require(_scope.get('views') is not None, 'Uncertified archive view')
        record = _scope['views'].resolve(record)
    p.require(plan == _scope['installed_plans'].get(plan['run_id']), 'Uninstalled plan')
    if not selected(plan):
        return _prior['bound'](_scope['historical_record'], plan)
    record_boundary(record); ensure(plan)
    p.require(plan['allowance_epoch'] == allowance.binding() and
              resolved_parent(plan) == facts()['parent'], 'New allowance/source cutover differs')
    return allowance.authority(), facts()['parent']


def decision(record, snapshot, plan, at, *, reserve=0):
    record_boundary(record); bound(record, plan)
    journal_prefix().check(snapshot['events'])
    p.require(plan == _scope['plan'] and type(reserve) is int and reserve in (0, ENVELOPE),
              'Only one exact batch reservation')
    result = allowance.check(snapshot, facts()['parent'], at, reserve=reserve)
    # The unchanged carry guard protects terminal old unknowns and every old hold.
    # It also rejects foreign/new unresolved work; no named risk is erased.
    if not any(r['state'] in ('reserved', 'dispatched', 'sent') and r['unit'] == UID
               for r in snapshot['tables']['requests'].values()):
        s.carry_guard(snapshot, plan)
    return result


def validate(record, uid, plan, at):
    if not selected(plan):
        return _prior['validate'](record, uid, plan, at)
    record_boundary(record); ensure(plan); bound(record, plan)
    p.require(uid == UID and op.policy.timestamp(plan['manifest']['created_at']) <= at <
              op.policy.timestamp(plan['manifest']['deadline']) and
              at < op.policy.timestamp(plan['manifest']['prices']['expires_at']), 'Offline window/evidence expired')
    return plan


def _reuse(function):
    value = FunctionType(function.__code__, globals(), function.__name__, function.__defaults__, function.__closure__)
    value.__kwdefaults__ = deepcopy(function.__kwdefaults__)
    return value


identity = _reuse(previous.identity)
no_resend = _reuse(previous.no_resend)
guard = _reuse(previous.guard)
capture = _reuse(previous.capture)
exchanges = _reuse(previous.exchanges)
production_entry = contextmanager(_reuse(previous.production_entry.__wrapped__))


def observation_summary(claims):
    """Pure saved-result projection, never proof of closure or provider origin."""
    p.require(type(claims) is list and len(claims) <= 1 and
              all(r.get('slot') == 0 and r.get('state') in ('accepted', 'rejected', 'unknown')
                  for r in claims), 'Only the single terminal planned slot can be summarized')
    request = batch.compose()
    if not claims:
        result = batch.unavailable(request, 'not_dispatched')
    elif claims[0]['state'] == 'unknown':
        # Even plausible captured content cannot promote an uncertain outcome.
        result = batch.unavailable(request, 'unknown')
    else:
        claim = claims[0]; outcome = claim['outcome']
        result = batch.decode(request, outcome['http_status'], bytes.fromhex(outcome['raw_hex']))
        p.require(result['machine_checkable'] == (claim['state'] == 'accepted'),
                  'Saved terminal state and strict observation decode differ')
        p.require(claim['value'] == ({'observation_decode': result, 'adopted': False}
                                    if claim['state'] == 'accepted' else None),
                  'Saved observation value differs; no retrospective repair')
    return {'planned_requests': 1,
        'accepted': sum(r['state'] == 'accepted' for r in claims),
        'rejected': sum(r['state'] == 'rejected' for r in claims),
        'unknown': sum(r['state'] == 'unknown' for r in claims),
        'not_dispatched': 1 - len(claims), 'observations': result,
        'overall_score': None, 'category_scores': None}


def report(uid):
    if uid != UID:
        return _prior['report'](uid)
    registration = p.read(op.BASE / UID / 'registration.json'); reference = archive.reference(uid)
    views = closed._Views(_scope['record']); original = archive._ArchivedCoordinator.__init__
    def init(view, ref, saved):
        p.require(type(view) is archive._ArchivedCoordinator and ref == reference and saved == registration,
                  'Exact original archived projection required')
        original(view, ref, saved); views.certify(view.record)
    _scope['views'] = views
    try:
        with patch.object(archive._ArchivedCoordinator, '__init__', init):
            folder, _, _, snap, _, _, _, _ = archive._load(reference)
        p.require(len(views.allowed) == 1, 'One authenticated archive projection')
    finally:
        _scope['views'] = None
    claims = snap['requests']; ensure(registration['plan'])
    return {'version': VERSION, 'run_id': UID, 'closed_verified': not _scope['copy_test'],
        'copy_closed_verified': _scope['copy_test'],
        'offline_native_copy': _scope['record'].root != p.ROOT, **observation_summary(claims),
        'wire_entries': snap['dispatches'], 'terminal_reason': p.read(folder / 'closure.json')['terminal_reason'],
        'budget': snap['owned_accounting'], 'holds_released': False, 'replay_calls': 0}


@contextmanager
def hooks(record, plan, base, *, copy_test=False):
    global _scope, _prior
    p.require(_scope is None, 'No nested action installation')
    targets = [('identity', s, 'identity'), ('context', s, 'context'), ('evaluate', s, 'evaluate'),
        ('enabled', s, 'enabled'), ('no_resend', s, 'no_resend'), ('carry_guard', s, 'carry_guard'),
        ('validate', c, 'validate_plan'),
        ('bound', epoch, 'bound'), ('guard', epoch, 'guard'), ('project', epoch, 'project'),
        ('native_read', c.OwnedCoordinator, '_read'), ('archive_read', archive._ArchivedCoordinator, '_read'),
        ('capture', op.Registry, 'capture_wire'), ('exchanges', archive, 'exchanges'), ('report', archive, 'report')]
    _prior = {k: getattr(obj, name) for k, obj, name in targets}
    _scope = {'record': record, 'plan': plan, 'live': copy_test, 'copy_test': copy_test,
        'plans_json': record.plans_json, 'installed_plans': c._load(record.plans_json), 'historical_record': base}
    def project(r, snap):
        if r is not record:
            p.require(_scope.get('views') is not None, 'Uncertified accounting view')
            r = _scope['views'].resolve(r)
        record_boundary(r)
        journal_prefix().check(snap['events'])
        return allowance.project(snap, facts()['parent'])
    def read_with_exact_bytes(reader, db, key):
        if reader.record is not record:
            views = _scope.get('views')
            if views is None or not any(reader.record is item for item in views.allowed):
                return _prior[key](reader, db)
            views.resolve(reader.record)
        # Same original coordinator/archive reader and every original check.
        # Only this prospective scope retains the exact SQLite bytes as bodies.
        return _prior[key](reader, JournalReadConnection(db))
    values = {'identity': identity, 'context': lambda v, r, a: context(v, r, a) if selected(v) else _prior['context'](v, r, a),
        'evaluate': lambda m, r, x, y: evaluate(m, r, x, y) if m.get('action_batch_version') == VERSION else _prior['evaluate'](m, r, x, y),
        'enabled': lambda v: selected(v) or _prior['enabled'](v), 'no_resend': no_resend, 'carry_guard': carry_guard,
        'validate': validate, 'bound': bound, 'guard': guard, 'project': project,
        'native_read': lambda reader, db: read_with_exact_bytes(reader, db, 'native_read'),
        'archive_read': lambda reader, db: read_with_exact_bytes(reader, db, 'archive_read'),
        'capture': capture, 'exchanges': exchanges, 'report': report}
    try:
        with ExitStack() as stack:
            for key, obj, name in targets:
                stack.enter_context(patch.object(obj, name, values[key]))
            stack.enter_context(patch.object(op, 'sources', sources))
            yield _scope
    finally:
        _scope = None


@contextmanager
def installed(plan):
    """Native READ-ONLY installation; never grants the new writer a supplier."""
    ensure(plan)
    p.require(p.digest(p.ROOT / c.OWNED) == PARENT_SHA and not (op.BASE / UID).exists() and
              not (op.ORIGINS / UID).exists(), 'Changed cutover or consumed origin')
    with previous.installed(facts()['registration']['plan'], replay=True) as old:
        base = old['record']; plans = c._load(base.plans_json)
        p.require(UID not in plans, 'Already installed'); plans[UID] = plan
        encoded_plans = p.encoded(plans)
        # Fail before installing any hook. Do not raise the frozen reader limit,
        # omit history, or claim the existing codec tests cover this boundary.
        p.require(len(encoded_plans.encode()) <= 64 * 1024 * 1024,
                  'New catalogue exceeds frozen 64 MiB reader; native integration is not ready')
        handles = {a['supplier_handle']: denied for v in plans.values() for a in v['accounts'].values()}
        record = replace(base, plans_json=encoded_plans, source_json=p.encoded(sources()),
                         handles=MappingProxyType(handles))
        with patch.object(c, '_APPLICATION_INSTALLATIONS', MappingProxyType({record.project_id: record})):
            with hooks(record, plan, base) as scope:
                scope['store'] = op.JoinedStore(record, c._APPLICATION_INSTALLATIONS)
                yield scope


def status():
    """Verify new-epoch accounting against the genuine unchanged native ledger."""
    before = p.digest(p.ROOT / c.OWNED)
    with ExitStack() as stack:
        for name in ('socket.socket', 'socket.create_connection', 'benchmark.local_settings.read_setting'):
            stack.enter_context(patch(name, side_effect=denied))
        plan = build(c._utc())
        with installed(plan) as scope:
            snap = scope['store'].snapshot()
            p.require(s.frozen_parent(snap) == facts()['parent'], 'Fresh complete cutover differs')
            result = decision(scope['record'], snap, plan, scope['record'].clock(), reserve=ENVELOPE)
            no_resend(scope['record'], snap, plan, rows()[0], context(plan, rows()[0]))
    p.require(p.digest(p.ROOT / c.OWNED) == before == PARENT_SHA, 'Read-only inspection mutated ledger')
    return {'version': VERSION, 'state': 'epoch_bound_native_read_only_not_admitted',
        'budget': result, 'planned_calls': 1, 'planned_outer_usd': '0.180000',
        'ledger_sha256': before, 'paid_calls': 0, 'new_reserved_usd': '0.000000',
        'supplier_installed': False, 'paid_entry_installed': False}
