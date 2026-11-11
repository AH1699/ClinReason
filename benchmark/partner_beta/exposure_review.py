"""Exact one-review native binding; default preparation is read-only/offline.

Original contracts replay through their original codecs. A source distinction,
reader installation or passing preflight never admits a paid request. No CLI
sender, retry, fallback, renewal, candidate regeneration or grading adoption.
"""
from contextlib import contextmanager, ExitStack
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
import json
import sqlite3
from types import FunctionType, MappingProxyType, SimpleNamespace
from unittest.mock import patch

from . import canonical_runtime as old
from . import exposure_review_source as source
from . import prospective_review as review

c, s, op, p, epoch = old.c, old.s, old.op, old.p, old.epoch
q, archive = old.prior.q, old.b.archive
VERSION = 'exposure-observation-native-v1'
SELF = 'benchmark/partner_beta/exposure_review.py'
UID = 'medsafe019-en-exposure-observation-m3'
PROJECT, ROLE = old.PROJECT, source.ROLE
PRICE = 'data/proposals/exposure_review_prices.json'
ENVELOPE = 230000  # micro-USD, prospective retained envelope, not a new hold


def selected(plan):
    return plan.get('new_grant', {}).get('version') == VERSION


def sources():
    return {**old.sources(), **review.SOURCES,
        **{name: p.digest(p.ROOT / name) for name in (
            SELF, PRICE, 'benchmark/partner_beta/exposure_review_source.py',
            'benchmark/partner_beta/prospective_review.py')},
        source.PARENT: source.PARENT_SHA, source.ARCHIVE_LEDGER: source.LEDGER_SHA}


def closed_parent():
    """Pinned immutable parent, not a claim about current admission."""
    source.history.closure.mapping.pinned(source.ARCHIVE_LEDGER, source.LEDGER_SHA)
    path = p.ROOT / source.ARCHIVE_LEDGER
    with sqlite3.connect(path.as_uri() + '?mode=ro&immutable=1', uri=True) as db:
        db.execute('PRAGMA query_only=ON'); db.execute('PRAGMA trusted_schema=OFF')
        metadata = json.loads(db.execute("SELECT value FROM meta WHERE key='project'").fetchone()[0])
        tables = {name: {key: json.loads(raw) for key, raw in db.execute('SELECT id,data FROM ' + name)}
                  for name in ('units', 'requests', 'operations')}
        events = list(db.execute('SELECT seq,body,hash FROM events ORDER BY seq'))
    source.history.closure.mapping.pinned(source.ARCHIVE_LEDGER, source.LEDGER_SHA)
    closeout = source.h.read(p.ROOT, source.PARENT, source.PARENT_SHA)
    parent = {'tables': tables, 'event_count': len(events), 'journal_tail': events[-1][2],
              'combined_usd': closeout['allowance']['combined_monitoring_usd']}
    p.require(len(tables['units']) == 4 and len(tables['requests']) == 8, 'Closed parent changed')
    return metadata, parent


def supplier_source():
    # Reuse the existing authorized local source, NOT the consumed review grant.
    value = deepcopy(old.suppliers.sources()[ROLE])
    value.update(version=VERSION, run_id=UID, supplier_handle='exposure-observation-existing-minimax')
    value['source_sha256'][SELF] = p.digest(p.ROOT / SELF)
    return value


def proposal(at):
    """Rebuild this one fixed proposal; no evidence files, grant or holds written."""
    proof = source.inspect(current=False); facts = proof['proposal']
    metadata, parent = closed_parent(); supplier = supplier_source()
    price = p.read(p.ROOT / PRICE); deadline = at + timedelta(hours=1)
    p.require(op.policy.timestamp(price['observed_at']) <= at < deadline <= op.policy.timestamp(price['valid_until']),
              'Current price evidence/window expired')
    p.require((price['provider'], price['model'], price['endpoint'], price['api_shape']) ==
              ('minimax', 'MiniMax-M3', review.wire.ENDPOINTS['minimax'], 'chat_completions') and
              price['standard_input_output_rates'] == ['0.30', '1.20'] and
              price['currency'] == 'USD' and price['per_tokens'] == 1000000,
              'Published rate/route changed; explicit implementation review required')
    account = {k: supplier[k] for k in ('account_ref', 'provider', 'model', 'api_shape', 'supplier_handle')}
    account['endpoint'] = supplier['profile']['endpoint']
    settings = {'generation': {'max_output_tokens': 32768}, 'input_token_ceiling': 200000,
                'billed_output_ceiling': 32768, 'bound_evidence_sha256': p.digest(p.ROOT / PRICE)}
    row = {'id': 'semantic__' + facts['semantic'], 'kind': ROLE, 'stage': 'initial',
           'cell_id': source.TARGET, 'model': 'MiniMax-M3', 'dependencies': []}
    m = {'semantic_version': s.VERSION, 'exposure_observation_version': VERSION,
         'semantic_task': facts['task'], 'semantic_accounts': {ROLE: account}, 'semantic_settings': {ROLE: settings},
         'rows': [row], 'cells': {}, 'fixture_only': False, 'created_at': at.isoformat(), 'deadline': deadline.isoformat(),
         'measurement_sha256': p.sha({'task': facts['task'], 'source': facts['source'], 'review': review.VERSION}),
         'config': {'adapter': {'timeout_seconds': 240, 'max_response_bytes': 2097152}},
         'operator_config': {'unit_max_calls': 1, 'intent_max_calls': 1, 'unit_cap_usd': '0.230000',
                             'intent_cap_usd': '0.230000', 'unit_seconds': 3600},
         'prices': {'roles': {ROLE: price['standard_input_output_rates']}, 'observed_at': price['observed_at'],
                    'expires_at': price['valid_until'], 'source_urls': price['source_urls'],
                    'reserve_multiplier': '1.30', 'reserve_fee_usd': '0.10', 'usage_fee_usd': '0.01',
                    'fees_uncertainty_addressed': True}}
    previous = parent['tables']['units'][old.UID]['plan']
    plan = {'version': c.VERSION, 'project_id': PROJECT, 'run_id': UID, 'manifest': m,
        'accounts': {ROLE: account}, 'model_identities': {ROLE: source.REVIEWER},
        'data_scope': list(c.DATA_SCOPE), 'retries': 0, 'fallback': False, 'resume': False,
        'sources_sha256': sources(), 'history_sha256': p.sha(metadata['history']), 'coverage': deepcopy(s.COVERAGE),
        'saved_source': facts['source'], 'supplier_source': supplier,
        'allowance_epoch': deepcopy(previous['allowance_epoch']), 'allowance_cutover': deepcopy(previous['allowance_cutover']),
        'published_price_evidence': {'path': PRICE, 'sha256': p.digest(p.ROOT / PRICE)},
        'new_grant': {'version': VERSION, 'parent': parent,
                      'history_source': {'kind': 'finite_original_sources_not_global_clearance', 'sha256': p.sha(proof)}}}
    plan['binding'] = {'manifest_sha256': p.sha(m), 'valid_until': m['deadline']}
    return plan


def ensure(plan):
    facts = source.proposed_source()
    p.require(selected(plan) and plan['run_id'] == UID and plan['sources_sha256'] == sources() and
              plan['saved_source'] == facts['source'] and plan['manifest']['semantic_task'] == facts['task'] and
              plan['model_identities'] == {ROLE: source.REVIEWER}, 'Exact exposure source/task required')
    return facts


def identity(plan, row):
    if not selected(plan): return old.identity(plan, row)
    facts = ensure(plan)
    p.require(row == plan['manifest']['rows'][0] and row['id'] == 'semantic__' + facts['semantic'] and
              row['kind'] == ROLE, 'Only the exact one-review identity')
    return facts['semantic']  # Same old semantic namespace, not wire/version novelty.


def context(plan, row, accepted):
    if not selected(plan): return old.context(plan, row, accepted)
    facts = ensure(plan); identity(plan, row)
    p.require(not accepted, 'Saved answer only; no candidate or local dependency')
    a = plan['accounts'][ROLE]
    request = review.compose(facts['item'], source.REVIEWER, a['provider'], a['model'], mode='prompt_only',
        max_output_tokens=plan['manifest']['semantic_settings'][ROLE]['generation']['max_output_tokens'])
    p.require(a['endpoint'] == request['endpoint'], 'Exact observation route required')
    return {'payload': request['body'], 'provider': a['provider'], 'model': a['model'],
        'endpoint_descriptor': a['endpoint'], 'item': facts['item'], 'reviewer_id': source.REVIEWER,
        'quote_request': request, 'quote_contract_version': VERSION}


def evaluate(m, row, ctx, response):
    if m.get('exposure_observation_version') != VERSION: return q.evaluate(m, row, ctx, response)
    p.require(ctx['quote_contract_version'] == VERSION and row['kind'] == ROLE, 'Unbound observation response')
    # Keep original attributable token/fee accounting, including rejected reviews.
    bill = q._evaluate(m, row, ctx, response)[1]
    decoded = review.evaluate(ctx['quote_request'], ctx['item'], ctx['reviewer_id'],
                              response['http_status'], response['raw'])
    if not decoded['machine_checkable']:
        return None, bill, 'prospective_observation_contract_rejected', False
    return {'review': decoded['compiled_review'], 'component_result': decoded['finer_evaluation'],
            'observation_decode': decoded, 'adopted': False}, bill, None, False


def exclusions(record, plan):
    if not selected(plan): return old.exclusions(record, plan)
    proof = source.inspect(current=False); metadata, parent = closed_parent()
    p.require(plan['new_grant'] == {'version': VERSION, 'parent': parent,
              'history_source': {'kind': 'finite_original_sources_not_global_clearance', 'sha256': p.sha(proof)}} and
              c._load(record.metadata_json) == metadata, 'Exact finite source/parent binding required')
    result = {k: set(metadata['history'][k]) for k in source.h.BLOCK_KEYS}
    for request in parent['tables']['requests'].values():
        for key, field in zip(source.h.BLOCK_KEYS, ('logical', 'payload_sha256', 'semantic')):
            result[key].add(request[field])
    for key, values in result.items():
        p.require(proof['parent']['exclusions'][key] == {'count': len(values), 'sha256': p.sha(sorted(values))},
                  'Retained exclusions differ')
    return {k: sorted(v) for k, v in result.items()}


def validate(record, uid, plan, at):
    if not selected(plan): return old.validate(record, uid, plan, at)
    p.require(uid == UID and record.root == p.ROOT and record.project_id == PROJECT and record.domain == 'real-project' and
              plan == c._load(record.plans_json).get(UID) and plan['sources_sha256'] == c._load(record.source_json) and
              plan == proposal(op.policy.timestamp(plan['manifest']['created_at'])), 'Exact installed exposure proposal required')
    m = plan['manifest']
    p.require(op.policy.timestamp(m['created_at']) <= at < op.policy.timestamp(m['deadline']), 'Exposure window expired')
    # Unmodified epoch guard validates original cutover/authority and the one-call cap.
    old.b._bound(record, plan)
    c.experiments.validate_billed_scenario(record, plan['accounts'][ROLE], m['semantic_settings'][ROLE])
    p.require(callable(record.handles.get(plan['accounts'][ROLE]['supplier_handle'])), 'Exact supplier missing')
    blocked = exclusions(record, plan); row = m['rows'][0]; ctx = context(plan, row, {})
    p.require(identity(plan, row) not in blocked['blocked_semantic'] and
              op.policy.logical_id(row['id']) not in blocked['blocked_logical'] and
              p.sha(ctx['payload']) not in blocked['blocked_payload'], 'Consumed observation task/payload')
    p.require(op.policy.ticks(s.quote(m, row, ctx)['maximum_usd']) <= ENVELOPE, 'Estimate exceeds retained envelope')
    return plan


def semantic_validate(record, uid, plan, at):
    # The legacy semantic entry is below c.validate_plan; routing it back to
    # that coordinator entry would recurse for original semantic contracts.
    return validate(record, uid, plan, at) if selected(plan) else old.prior.validate(record, uid, plan, at)


# The same owned HTTPS capture and archive validators, with only the new codec
# selected. Old captures/replays still use their original code and source maps.
_wire = SimpleNamespace(compose=review.compose, encoded=review.wire.encoded)
_capture = FunctionType(q.capture.__code__, {**q.capture.__globals__, 'selected': selected,
    'ensure': ensure, 'codec': _wire, 'bindings': sources, 'VERSION': VERSION})
_exchanges = FunctionType(q.exchanges.__code__, {**q.exchanges.__globals__, 'selected': selected,
    'ensure': ensure, 'VERSION': VERSION})


def capture(reg, *args):
    return _capture(reg, *args) if selected(reg.plan) else old.capture(reg, *args)


def exchanges(folder, registration, coordinator):
    return _exchanges(folder, registration, coordinator) if selected(registration['plan']) else old.exchanges(folder, registration, coordinator)


def report(uid):
    folder, _ = op.paths(uid); plan = p.read(folder / 'registration.json')['plan']
    if not selected(plan): return old.report(uid)
    ensure(plan); result = q._report(uid)
    observations = [r for r in result['review_coverage']['observations'] if r['role'] == ROLE]
    result.update(experiment_version=VERSION, scope='One exposed requirement-specific observation review; not clinical validation or canonical/category scoring',
        review_coverage={'planned': 1, 'observations': observations,
            'determinate': sum(r['level'] is not None for r in observations),
            'unresolved_or_missing': sum(r['level'] is None for r in observations), 'missing_is_zero': False},
        historical_regrade=False, candidate_regenerated=False)
    return result


@contextmanager
def active():
    with old.active(), ExitStack() as stack:
        for obj, name, value in ((s, 'enabled', lambda plan: selected(plan) or old.b.selected(plan) or old.prior.enabled(plan)),
                (s, 'identity', identity), (s, 'context', context), (s, 'evaluate', evaluate),
                (s, 'validate', semantic_validate), (c, 'validate_plan', validate), (s, 'exclusions', exclusions),
                (op, 'sources', sources), (op.Registry, 'capture_wire', capture),
                (archive, 'exchanges', exchanges), (archive, 'report', report)):
            stack.enter_context(patch.object(obj, name, value))
        yield


class Supplier:
    def __init__(self, facts):
        p.require(facts == supplier_source(), 'Exact source metadata required')
        self.source = deepcopy(facts)

    def __repr__(self): return '<ExposureReviewSupplier fixed role; secret not cached>'

    def guard(self):
        runtime = op._RUNNING.get(UID)
        p.require(type(runtime) is op.Runtime and runtime.mode == 'production' and
                  runtime.entry.uid == UID and runtime.entry.record.project_id == PROJECT and
                  runtime.entry.record.root == p.ROOT and runtime.entry.record.domain == 'real-project',
                  'No exact real exposure runtime')
        runtime.admit(); p.require(self.source == supplier_source(), 'Supplier metadata changed')
        reg = runtime.registry
        p.require(reg is not None and selected(reg.plan) and reg.pending_request is not None, 'No exact pending claim')
        snap = runtime.store.snapshot(); claim = snap['tables']['requests'].get(reg.pending_request)
        p.require(claim is not None and claim['unit'] == UID and claim['slot'] == 0 and claim['state'] == 'reserved' and
                  claim['account'] == reg.plan['accounts'][ROLE] and
                  runtime.transport.supplier_handles[claim['account']['supplier_handle']] is self and
                  runtime.entry.record.handles[claim['account']['supplier_handle']] is self, 'Exact reserved supplier claim required')
        s.carry_guard(snap, reg.plan, sending=claim['id'])
        s.no_resend(runtime.entry.record, snap, reg.plan, reg.manifest['rows'][0], claim['context'], sending=claim['id'])
        epoch.guard(runtime.entry.record, snap, reg.plan, runtime.entry.record.clock())
        unit = snap['tables']['units'][UID]
        p.require(unit['state'] == 'running' and runtime.entry.record.clock() < op.policy.timestamp(unit['deadline']),
                  'Closed or expired exposure unit')

    def __call__(self, profile):
        return old.suppliers._read_claimed(self.source, profile, self.guard)


@contextmanager
def installed_reader(plan=None, *, guarded=True):
    """No production operator or transport is installed by this reader."""
    _, parent = closed_parent()
    with old.installed_reader(parent['tables']['units'][old.UID]['plan'], guarded=False) as original:
        plans = c._load(original.plans_json); handles = dict(original.handles)
        if plan is not None:
            p.require(plan['run_id'] == UID and UID not in plans, 'No replaced/renamed exposure unit')
            plans[UID] = deepcopy(plan); account = plan['accounts'][ROLE]
            handles[account['supplier_handle']] = Supplier(plan['supplier_source']) if guarded else old.old_live.old.denied
        record = replace(original, source_json=p.encoded(sources()), plans_json=p.encoded(plans), handles=MappingProxyType(handles))
        before = c._APPLICATION_INSTALLATIONS
        try:
            c._APPLICATION_INSTALLATIONS = MappingProxyType({PROJECT: record})
            yield record
        finally: c._APPLICATION_INSTALLATIONS = before


def current_snapshot(record):
    source.history.closure.mapping.pinned(source.LEDGER, source.LEDGER_SHA)
    snapshot = op.JoinedStore(record, c._APPLICATION_INSTALLATIONS).snapshot()
    source.history.closure.mapping.pinned(source.LEDGER, source.LEDGER_SHA)
    p.require(s.frozen_parent(snapshot) == closed_parent()[1], 'Current parent differs; no automatic rebind')
    return snapshot


def preflight(at=None):
    at = c._utc() if at is None else at; plan = proposal(at)
    with active(), installed_reader(plan) as record:
        validate(record, UID, plan, at); snap = current_snapshot(record)
        s.carry_guard(snap, plan); epoch.guard(record, snap, plan, at, reserve=ENVELOPE)
        row = plan['manifest']['rows'][0]; ctx = context(plan, row, {})
        s.no_resend(record, snap, plan, row, ctx)
        quote = s.quote(plan['manifest'], row, ctx)
        p.require(not op._PRODUCTION_OPERATORS and not op._PRODUCTION_TRANSPORTS and not op._RUNNING,
                  'Offline reader enabled a production route')
    allowance = snap['accounting']['allowance_epoch']
    return {'status': 'native_offline_preflight_passed_no_admission', 'run_id': UID,
        'plan_sha256': p.sha(plan), 'source_ledger_sha256': source.LEDGER_SHA,
        'preserved_units': 4, 'preserved_requests': 8, 'planned_requests': 1, 'quote': quote,
        'additional_estimated_reserved_usd': allowance['new_estimated_reserved_usd'],
        'remaining_usd': allowance['new_remaining_usd'], 'proposed_envelope_usd': op.policy.dollars(ENVELOPE),
        'remaining_if_later_reserved_usd': op.policy.dollars(op.policy.ticks(allowance['new_remaining_usd']) - ENVELOPE),
        'provider_calls': 0, 'new_reservations_usd': '0.000000', 'credentials_read': False, 'live_admission': False,
        'canonical_score': None, 'category_score': None, 'historical_regrade': False}


@contextmanager
def installed_execution(plan):
    """Dormant exact route only: not admission, reservation, dispatch or renewal.

Not invoked by preflight or a CLI. The owned operator would separately repeat
validation and budget/no-resend checks under transaction before sending once.
"""
    p.require(all(not path.exists() for path in (op.BASE / UID, op.ORIGINS / UID)), 'Consumed exposure origin; never resume')
    with installed_reader(plan) as record:
        at = record.clock(); validate(record, UID, plan, at); snap = current_snapshot(record)
        s.carry_guard(snap, plan); epoch.guard(record, snap, plan, at, reserve=ENVELOPE)
        entry = op._Entry(UID, record)
        transport = op._TransportAuthority(PROJECT, UID, p.encoded(plan['accounts']), record.handles, record.source_json)
        before = op._PRODUCTION_OPERATORS, op._PRODUCTION_TRANSPORTS
        try:
            op._PRODUCTION_OPERATORS = MappingProxyType({(PROJECT, UID): entry})
            op._PRODUCTION_TRANSPORTS = MappingProxyType({(PROJECT, UID): transport})
            p.require(not op.bound_authority(entry, transport), 'Only original owned HTTPS route')
            yield entry, transport
        finally:
            p.require(not op._RUNNING and not op._MUTEX.locked(), 'Writer active at route exit')
            op._PRODUCTION_OPERATORS, op._PRODUCTION_TRANSPORTS = before


if __name__ == '__main__':
    print(json.dumps(preflight(), indent=2))
