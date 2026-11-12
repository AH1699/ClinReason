"""Exact source-fidelity binding over the maintained coordinator.

This increment is offline only: no paid entry, credential handle or sender is
installed. Native-copy tests run the real entry/transactions with network denied.
Historical plans/codecs retain their original metadata and source generations.
"""
from contextlib import contextmanager, ExitStack
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
from functools import lru_cache
import json
import sqlite3
from pathlib import Path
import tempfile
from types import MappingProxyType
from unittest.mock import patch

from . import calibration_closed as closed
from . import source_fidelity as codec

n = closed.n
c, s, p, op, epoch, h = n.c, n.s, n.p, n.op, n.epoch, n.h
VERSION, UID = codec.VERSION, codec.UID
SELF = 'benchmark/partner_beta/source_fidelity_binding.py'
CODEC = 'benchmark/partner_beta/source_fidelity.py'
PARENT_UID = closed.recovery.UID
PARENT_DIR = 'data/fixtures/shared_operator_v1/' + PARENT_UID
PARENT = PARENT_DIR + '/execution.sqlite'
PARENT_SHA = '55a71e79ec190277090657f6174277a6ccadade8b14bd8fe68902c012ec13ebc'
CLOSEOUT = 'data/audit/calibration_corrected_closeout.json'
CLOSEOUT_SHA = '17c3f958403cbcdd9996420c03a71888966584c144fcb7065554f41755fa257e'
AUTHORITY = 'data/proposals/source_fidelity_scope_v1.json'
ENVELOPE = 2560000
_scope = None
_prior = {}


def denied(*a, **kw):
    raise PermissionError('Source-fidelity offline binding: no credentials, provider or paid activation')


def selected(plan):
    return plan.get('new_grant', {}).get('version') == VERSION


def copy_only(record):
    p.require(record.root == record.root.resolve() and
              record.root.is_relative_to(Path(tempfile.gettempdir()).resolve()) and
              not record.root.is_relative_to(p.ROOT) and
              c._ISOLATED_INSTALLATIONS.get(record.project_id) is record and
              all(handle is denied for handle in record.handles.values()),
              'Offline native-copy binding only; no real ledger or suppliers')


@lru_cache(maxsize=1)
def _facts_json():
    p.require(p.digest(p.ROOT / CLOSEOUT) == CLOSEOUT_SHA, 'Closed parent receipt changed')
    receipt = p.read(p.ROOT / CLOSEOUT)
    registration = p.read(p.ROOT / PARENT_DIR / 'registration.json')
    pins = {**registration['source_sha256'], CLOSEOUT: CLOSEOUT_SHA,
            'benchmark/partner_beta/calibration_closed.py':
            '90ec36931245002b7e8831d84384c1dfd18e075f3a820ca8e3e93190442950d8'}
    pins.update({PARENT_DIR + '/' + k: v for k, v in receipt['archive_artifact_sha256'].items()})
    pins['data/provenance/shared_operator_v1/' + PARENT_UID + '/closed.json'] = closed.CLOSED_SHA
    pins[PARENT_DIR + '/analysis.json'] = closed.ANALYSIS_SHA
    for path, digest in pins.items(): p.require(p.digest(p.ROOT / path) == digest, 'Preserved parent/source changed')
    with sqlite3.connect((p.ROOT / PARENT).as_uri() + '?mode=ro&immutable=1', uri=True) as db:
        db.execute('PRAGMA query_only=ON'); db.execute('PRAGMA trusted_schema=OFF')
        metadata = json.loads(db.execute("SELECT value FROM meta WHERE key='project'").fetchone()[0])
        tables = {name: {k: json.loads(v) for k, v in db.execute('SELECT id,data FROM ' + name)}
                  for name in ('units', 'requests', 'operations')}
        events = list(db.execute('SELECT seq,body,hash FROM events ORDER BY seq'))
    p.require(p.digest(p.ROOT / PARENT) == PARENT_SHA and len(tables['requests']) == 15 and
              all(u['state'] in ('closed', 'closed_uncertain') and u['closure'] for u in tables['units'].values()),
              'Incomplete/changed latest parent')
    blocked = {k: set(v) for k, v in n.facts()['blocked'].items()}
    for request in tables['requests'].values():
        for k, field in zip(('blocked_logical', 'blocked_payload', 'blocked_semantic'),
                            ('logical', 'payload_sha256', 'semantic')):
            blocked[k].add(request[field])
    # ALL 96 stopped design identities remain excluded, including 94 unsent.
    for row in registration['plan']['manifest']['rows']:
        blocked['blocked_logical'].add(op.policy.logical_id(row['id']))
        blocked['blocked_semantic'].add(row['id'].removeprefix('semantic__'))
    return p.encoded({'metadata': metadata, 'registration': registration, 'pins': pins,
        'parent': {'tables': tables, 'event_count': len(events), 'journal_tail': events[-1][2],
                   'combined_usd': receipt['allowance']['combined_monitoring_usd']},
        'blocked': {k: sorted(v) for k, v in blocked.items()}, 'held_binding': h.binding()})


def facts(): return json.loads(_facts_json())


def sources():
    return {**facts()['pins'], **{path: p.digest(p.ROOT / path) for path in (
        SELF, CODEC, AUTHORITY, 'benchmark/partner_beta/source_fidelity_transactions.py')},
            codec.SOURCE: codec.SOURCE_SHA}


def suppliers():
    # Non-secret existing source/route metadata only; no handle is constructed.
    old = n.previous.original.old.suppliers.sources(); out = {}
    for role, (provider, model) in codec.ROLES.items():
        value = deepcopy(old[role])
        p.require((value['provider'], value['model'], value['profile']['endpoint']) ==
                  (provider, model, codec.wire.ENDPOINTS[provider]), 'Existing supplier route/model changed')
        value.update(version=VERSION, run_id=UID, supplier_handle='source-fidelity-v1-' + role)
        value['source_sha256'].update({SELF: p.digest(p.ROOT / SELF), CODEC: p.digest(p.ROOT / CODEC)})
        out[role] = value
    return out


def build(at):
    d = codec.design(); fixed = facts(); authority = p.read(p.ROOT / AUTHORITY)
    p.require(authority['proposal_sha256'] == codec.SOURCE_SHA and authority['max_calls'] == 16 and
              authority['max_outer_reservation_usd'] == '2.560000' and authority['max_seconds'] == 3600 and
              authority['offline_implementation_only'] is True, 'Exact offline scope record required')
    accounts = {}
    for role, value in suppliers().items():
        accounts[role] = {k: value[k] for k in ('provider', 'model', 'account_ref', 'api_shape', 'supplier_handle')}
        accounts[role]['endpoint'] = value['profile']['endpoint']
    m = {'semantic_version': s.VERSION, 'source_fidelity_version': VERSION,
         'rows': codec.rows(), 'cells': {}, 'fixture_only': False,
         'measurement_sha256': p.sha({'proposal': codec.SOURCE_SHA, 'codec': p.digest(p.ROOT / CODEC)}),
         'created_at': at.isoformat(), 'deadline': (at + timedelta(hours=1)).isoformat(),
         'semantic_accounts': accounts, 'semantic_settings': {role: {
             'generation': {'max_output_tokens': 8192}, 'input_token_ceiling': 32768,
             'billed_output_ceiling': 8192} for role in accounts},
         'config': {'adapter': {'timeout_seconds': 240, 'max_response_bytes': 2097152}},
         'operator_config': {'unit_max_calls': 16, 'intent_max_calls': 16, 'unit_cap_usd': '2.560000',
                             'intent_cap_usd': '2.560000', 'unit_seconds': 3600},
         'prices': {'roles': {r: d['cost_scenario']['prices_per_million'][model] for r, (_, model) in codec.ROLES.items()},
                    'observed_at': d['cost_scenario']['observed_public_prices_at'],
                    'expires_at': authority['price_evidence_expires_at'],
                    'source_urls': d['cost_scenario']['public_sources'], 'reserve_multiplier': '1.30',
                    'reserve_fee_usd': '0.10', 'usage_fee_usd': '0.01', 'fees_uncertainty_addressed': True}}
    parent_plan = fixed['registration']['plan']
    # Adapter fields have their original legacy names. This is explicitly an
    # authored origin, NEVER an accepted model answer or old-source grant.
    source = {'origin': 'new_authored_deterministic_control',
              'historical_semantic': p.sha({'facts': d['facts'], 'records': d['records']}),
              'original_logical': p.sha(d['records']), 'original_payload': p.sha(d['judge_contexts'])}
    experiment = {'version': VERSION, 'source': source, 'proposal_sha256': codec.SOURCE_SHA,
                  'slots': [{'id': r['id'], 'slot': r['experiment_slot'],
                             'context_sha256': p.sha(d['judge_contexts'][r['item']['context_key']])} for r in m['rows']]}
    experiment['grant_sha256'] = p.sha(experiment)
    plan = {'version': c.VERSION, 'project_id': parent_plan['project_id'], 'run_id': UID, 'manifest': m,
            'accounts': accounts, 'model_identities': {r: v[1] for r, v in codec.ROLES.items()},
            'data_scope': list(c.DATA_SCOPE), 'retries': 0, 'fallback': False, 'resume': False,
            'sources_sha256': sources(), 'history_sha256': p.sha(fixed['metadata']['history']),
            'coverage': deepcopy(s.COVERAGE), 'experiment': experiment, 'supplier_sources': suppliers(),
            'allowance_epoch': deepcopy(parent_plan['allowance_epoch']),
            'allowance_cutover': deepcopy(parent_plan['allowance_cutover']), h.FIELD: fixed['held_binding'],
            'new_grant': {'version': VERSION, 'parent': fixed['parent']}}
    plan['binding'] = {'manifest_sha256': p.sha(m), 'valid_until': m['deadline']}
    return plan


def ensure(plan):
    p.require(selected(plan) and plan == build(op.policy.timestamp(plan['manifest']['created_at'])),
              'Exact independent authored-source contract required')


@contextmanager
def parent_catalogue():
    """Read-only reconstruction of the archived producer; no old entry is run."""
    fixed = facts(); registration = fixed['registration']; old_plan = registration['plan']
    with ExitStack() as stack:
        stack.enter_context(closed.recovery.binding())  # Historical codec/version dispatch only.
        n.ensure(old_plan)
        previous = n.previous
        previous_plan = n.facts()['parent']['tables']['units'][previous.UID]['plan']
        stack.enter_context(previous.original.active())
        base = stack.enter_context(previous.original.installed_reader(
            previous.facts()['parent']['tables']['units'][h.UID]['plan'], guarded=False))
        plans = c._load(base.plans_json); plans[previous.UID] = previous_plan; plans[PARENT_UID] = old_plan
        handles = {a['supplier_handle']: denied for v in plans.values() for a in v['accounts'].values()}
        record = replace(base, plans_json=p.encoded(plans), source_json=registration['source_json'],
                         handles=MappingProxyType(handles))
        p.require(record.plans_json == registration['plans_json'] and record.metadata_json == registration['metadata_json']
                  and record.source_json == p.encoded(n.sources()), 'Historical catalogue differs from original producer')
        stack.enter_context(patch.object(c, '_APPLICATION_INSTALLATIONS', MappingProxyType({record.project_id: record})))
        stack.enter_context(previous.hooks(record, previous_plan)); stack.enter_context(n.hooks(record, old_plan))
        yield record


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


def decision(record, snapshot, plan, at, *, reserve=0):
    copy_only(record)
    p.require(_scope is not None and record is _scope['record'] and plan == _scope['plan'] and
              plan[h.FIELD] == facts()['held_binding'], 'Exact source-fidelity scope required')
    inherited = epoch.assessment(record, snapshot, plan)
    result = h._decision(snapshot, inherited, plan, facts()['parent'], h.RID)
    p.require(type(reserve) is int and reserve in (0, ENVELOPE) and
              at >= op.policy.timestamp(result['effective_at']) and
              not result['held_unknown_policy']['blocking_financial_uncertainty'] and
              reserve <= op.policy.ticks(result['new_remaining_usd']), 'Budget or new uncertainty blocks source fidelity')
    return result


def guard(record, snapshot, plan, at, *, reserve=0):
    if not selected(plan): return _prior['guard'](record, snapshot, plan, at, reserve=reserve)
    p.require(_scope is not None and _scope['store'].record is record and _scope['store']._transaction_open,
              'Source-fidelity guard requires actual owned transaction')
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


def validate(record, uid, plan, at):
    if not selected(plan): return _prior['validate'](record, uid, plan, at)
    copy_only(record)
    p.require(_scope is not None and record is _scope['record'] and uid == UID and plan == _scope['plan'],
              'Exact installed authored-source plan required')
    ensure(plan); m = plan['manifest']
    p.require(op.policy.timestamp(m['created_at']) <= at < op.policy.timestamp(m['deadline']) and
              at < op.policy.timestamp(m['prices']['expires_at']), 'Offline plan clock/price boundary expired')
    bound(record, plan)
    return plan


@contextmanager
def hooks(record, plan):
    """Distinct version dispatch; NEVER enables the old accepted-answer validator."""
    global _scope, _prior
    p.require(_scope is None, 'No nested source-fidelity scope')
    copy_only(record)
    ensure(plan)
    targets = [('identity', s, 'identity'), ('context', s, 'context'), ('evaluate', s, 'evaluate'),
               ('enabled', s, 'enabled'), ('no_resend', s, 'no_resend'), ('validate', c, 'validate_plan'),
               ('bound', epoch, 'bound'), ('guard', epoch, 'guard'),
               ('experiment_enabled', c.experiments, 'enabled'), ('experiment_identity', c.experiments, 'identity')]
    _prior = {key: getattr(obj, attr) for key, obj, attr in targets}
    _scope = {'record': record, 'plan': plan, 'live': False,
              'installed_plans': c._load(record.plans_json),
              'historical_registration': facts()['registration']}
    try:
        with ExitStack() as stack:
            values = {'identity': identity, 'no_resend': no_resend, 'validate': validate, 'bound': bound, 'guard': guard,
                      'enabled': lambda v: selected(v) or _prior['enabled'](v),
                      'context': lambda v, r, a: codec.context(v, r, a) if selected(v) else _prior['context'](v, r, a),
                      'evaluate': lambda m, r, x, y: codec.evaluate(m, r, x, y) if m.get('source_fidelity_version') == VERSION
                                  else _prior['evaluate'](m, r, x, y),
                      'experiment_enabled': lambda v: selected(v) or _prior['experiment_enabled'](v),
                      'experiment_identity': lambda v, r: identity(v, r) if selected(v) else _prior['experiment_identity'](v, r)}
            for key, obj, attr in targets: stack.enter_context(patch.object(obj, attr, values[key]))
            stack.enter_context(patch.object(op, 'sources', sources))
            yield _scope
    finally: _scope = None
