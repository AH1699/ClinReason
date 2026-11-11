"""Fixed canonical runtime integration; preparation is offline, never dispatch.

Historical contracts keep their original codecs. This module does not reopen
them or create a ledger. Only the existing owned store/sender may execute a
separately verified, source-bound installation. The default command never
enables a paid entry; scoped execution installation requires an explicit call.
"""
from contextlib import ExitStack, contextmanager
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
import json
import sqlite3
from types import FunctionType, MappingProxyType
from unittest.mock import patch

from . import bounded_canonical as b
from . import canonical_task_history as history
from . import accepted_review_runner_v1 as prior
from . import accepted_review_live_v1 as old_live
from . import semantic_suppliers_v1 as suppliers

c, s, op, epoch = b.c, b.s, b.operator, b.epoch
p = op.p
SELF = 'benchmark/partner_beta/canonical_runtime.py'
UID = 'canonical-m3-medsafe025-en'
PROJECT = old_live.PROJECT
PRICE = 'data/proposals/canonical_medsafe025_prices.json'
PRICE_SHA = 'e9b8b62b7554cbe6e65d0532c5582c35a77c2ffcdc150488bea0dce94fd53caa'
PARENT_ARCHIVE = 'data/fixtures/shared_operator_v1/accepted-source-minimax-review-v1-001/execution.sqlite'
_exclusions = s.exclusions


def sources():
    return {**b.sources(), **prior.bindings(), SELF: p.digest(p.ROOT / SELF), PRICE: PRICE_SHA,
            'benchmark/partner_beta/canonical_task_history.py':
                p.digest(p.ROOT / 'benchmark/partner_beta/canonical_task_history.py')}


def identity(plan, row):
    return b.identity(plan, row) if b.selected(plan) else prior.identity(plan, row)


def context(plan, row, accepted):
    if not b.selected(plan):
        return prior.context(plan, row, accepted)
    result = b.context(plan, row, accepted)
    if row['kind'] == 'candidate':
        result['payload']['messages'].insert(0, {'role': 'system', 'content': plan['manifest']['candidate_instruction']})
        result['payload'].update(thinking={'type': 'adaptive'}, service_tier='standard')
    return result


def frozen_source():
    """Original closed archive, never a copied/repaired or mutable live bank."""
    closeout = history.beta.checked(history.beta.CLOSEOUT, history.beta.CLOSEOUT_SHA)
    digest = closeout['actual_ledger_sha256_before_and_after']
    p.require(closeout['closed_verified'] and closeout['archive']['artifact_sha256']['execution.sqlite'] == digest,
              'Original closed source differs')
    history.closure.mapping.pinned(PARENT_ARCHIVE, digest)
    with sqlite3.connect((p.ROOT / PARENT_ARCHIVE).as_uri() + '?mode=ro&immutable=1', uri=True) as db:
        db.execute('PRAGMA query_only=ON'); db.execute('PRAGMA trusted_schema=OFF')
        metadata = json.loads(db.execute("SELECT value FROM meta WHERE key='project'").fetchone()[0])
        tables = {name: {key: json.loads(raw) for key, raw in db.execute('SELECT id,data FROM ' + name)}
                  for name in ('units', 'requests', 'operations')}
        events = list(db.execute('SELECT seq,body,hash FROM events ORDER BY seq'))
    history.closure.mapping.pinned(PARENT_ARCHIVE, digest)
    parent = {'tables': tables, 'event_count': len(events), 'journal_tail': events[-1][2],
              'combined_usd': closeout['allowance']['combined_monitoring_usd']}
    return metadata, parent


def candidate_style():
    inputs = history.h.public_inputs()
    original = next(r for r in inputs['register']['records']
                    if r['record_id'] == 'work/partner-beta-gemini-v2/run-001/jobs/0088')
    request = history.evidence(original, '/request.json')
    wire = history.evidence(original, '/request.json', transport=True)
    history.bank_join(original, request, wire)
    payload = wire['payload']; messages = payload['messages']
    family = b.preview.catalog()[history.TASK['family_id']]['family']
    p.require([r['role'] for r in messages] == ['system', 'user'] and
              messages[1]['content'] == family['variants']['en']['turns'][0]['user'] and
              payload['max_completion_tokens'] == 32768 and payload['thinking'] == {'type': 'adaptive'} and
              payload['reasoning_effort'] == 'max' and payload['reasoning_split'] is True,
              'Original candidate instructions/settings changed')
    return {'instruction': messages[0]['content'], 'original_record': original['record_id'],
            'original_wire_sha256': original['canonical_payload_sha256'],
            'comparison_limit': 'M3 reasoning_effort has no documented effect; do not claim equal internal thinking or backend revision.'}


def supplier_sources():
    old = suppliers.sources(); result = {}
    for role, previous in (('candidate', 'review_minimax'), ('judge_first', 'review_google')):
        source = deepcopy(old[previous])
        source.update(version='canonical-existing-supplier', run_id=UID, role=role,
                      supplier_handle='canonical-existing-local-' + role)
        source['source_sha256'][SELF] = p.digest(p.ROOT / SELF)
        result[role] = source
    return result


class Supplier:
    """Existing opaque local source, readable only after an exact paid claim."""
    def __init__(self, role, facts):
        p.require(role in ('candidate', 'judge_first') and facts == supplier_sources()[role],
                  'Exact canonical supplier facts required')
        self.role, self.source = role, deepcopy(facts)

    def __repr__(self):
        return '<CanonicalSupplier fixed role; secret not cached>'

    def guard(self):
        runtime = op._RUNNING.get(UID)
        p.require(type(runtime) is op.Runtime and runtime.mode == 'production' and
                  runtime.entry.uid == UID and runtime.entry.record.project_id == PROJECT and
                  runtime.entry.record.root == p.ROOT and runtime.entry.record.domain == 'real-project',
                  'No exact real canonical runtime')
        runtime.admit()
        p.require(supplier_sources()[self.role] == self.source, 'Scoped supplier source changed')
        reg = runtime.registry
        p.require(reg is not None and b.selected(reg.plan) and reg.pending_request is not None,
                  'No exact canonical pre-send claim')
        snap = runtime.store.snapshot(); claim = snap['tables']['requests'].get(reg.pending_request)
        p.require(claim is not None and claim['unit'] == UID and claim['state'] == 'reserved' and
                  not snap['accounting']['financial_uncertainty'] and
                  not snap['accounting']['pending_acknowledgements'] and not snap['accounting']['cap_exceeded'],
                  'No settled canonical reservation')
        row = reg.manifest['rows'][claim['slot']]
        expected = {k: self.source[k] for k in ('account_ref', 'provider', 'model', 'api_shape', 'supplier_handle')}
        expected['endpoint'] = self.source['profile']['endpoint']
        p.require(row['kind'] == self.role and claim['account'] == expected and
                  runtime.transport.supplier_handles[expected['supplier_handle']] is self and
                  runtime.entry.record.handles[expected['supplier_handle']] is self,
                  'Exact canonical role/account/handle required')
        s.carry_guard(snap, reg.plan, sending=claim['id'])
        s.no_resend(runtime.entry.record, snap, reg.plan, row, claim['context'], sending=claim['id'])
        unit = snap['tables']['units'][UID]
        p.require(unit['state'] == 'running' and runtime.entry.record.clock() < op.policy.timestamp(unit['deadline']),
                  'Closed or expired canonical unit')

    def __call__(self, profile):
        return suppliers._read_claimed(self.source, profile, self.guard)


def exclusions(record, plan):
    if not b.selected(plan):
        return _exclusions(record, plan)
    proof = history.inspect(current=False); metadata, parent = frozen_source()
    p.require(plan['run_id'] == UID and plan['manifest']['canonical_task'] == {
              k: proof['task'][k] for k in ('family_id', 'language', 'case_hash')} and
              plan['model_identities'] == {'candidate': 'minimax::MiniMax-M3', 'judge_first': 'google::gemini-3.8-flash'} and
              plan['new_grant']['history_source'] == {'kind': 'independently_rebuilt_finite_original_sources',
                  'sha256': p.sha(proof)} and plan['new_grant']['parent'] == parent and
              c._load(record.metadata_json) == metadata and proof['finite_source_relations_checked'] is True,
              'Exact finite canonical task/source/parent required')
    blocked = {key: set(metadata['history'][key]) for key in history.h.BLOCK_KEYS}
    for row in parent['tables']['requests'].values():
        for key, field in zip(history.h.BLOCK_KEYS, ('logical', 'payload_sha256', 'semantic')):
            blocked[key].add(row[field])
    for key, values in blocked.items():
        p.require(proof['retained_exclusions'][key] == {'count': len(values), 'sha256': p.sha(sorted(values))},
                  'Retained exclusion set differs')
    return {key: sorted(values) for key, values in blocked.items()}


def bound(record, plan):
    if not b.selected(plan):
        return b._bound(record, plan)
    p.require(record.root == p.ROOT and record.project_id == PROJECT and
              c._load(record.metadata_json)['history']['domain'] == 'real-project' and
              plan == c._load(record.plans_json).get(UID) and plan['run_id'] == UID,
              'Exact real canonical installation required')
    authority = b.allowance.authority(); proof = b._evidence(record, plan['allowance_cutover'])
    metadata = c._load(record.metadata_json); parent = proof['parent']
    p.require(proof == {'version': epoch.VERSION, 'domain': 'real-project', 'project_id': PROJECT,
              'authority_sha256': b.allowance.AUTHORITY_SHA, 'metadata_sha256': p.sha(metadata), 'parent': parent} and
              p.sha(parent) == authority['cutover']['parent_sha256'] and
              p.sha(metadata) == authority['cutover']['metadata_sha256'] and
              parent['combined_usd'] == authority['cutover']['prior_estimated_reserved_usd'] and
              plan['allowance_epoch'] == b.allowance.binding(), 'Original allowance/cutover changed')
    source = c._load(record.source_json)
    for name in (epoch.SELF, 'benchmark/partner_beta/allowance_epoch_v1.py', b.allowance.AUTHORITY):
        p.require(source[name] == p.digest(p.ROOT / name), 'Allowance implementation not bound')
    cfg = plan['manifest']['operator_config']
    p.require(cfg == {'unit_max_calls': 4, 'intent_max_calls': 4, 'unit_cap_usd': '2.000000',
                      'intent_cap_usd': '2.000000', 'unit_seconds': 3600}, 'Fixed canonical envelope differs')
    p.require(op.policy.timestamp(plan['manifest']['created_at']) >= op.policy.timestamp(authority['effective_at']),
              'Canonical plan predates allowance')
    return authority, parent


def proposal(at):
    """Pure preparation from fixed saved sources, no installation or admission."""
    price = history.h.read(p.ROOT, PRICE, PRICE_SHA); metadata, parent = frozen_source()
    proof = history.inspect(current=False); style = candidate_style(); source = supplier_sources()
    deadline = at + timedelta(hours=1)
    p.require(op.policy.timestamp(price['observed_at']) <= at < deadline <= op.policy.timestamp(price['valid_until']),
              'Current price evidence/window expired')
    accounts = {role: {key: value[key] for key in ('account_ref', 'provider', 'model', 'api_shape', 'supplier_handle')}
                | {'endpoint': value['profile']['endpoint']} for role, value in source.items()}
    basis = c.experiments.google_billed_basis()
    settings = {
        'candidate': {'generation': {'max_output_tokens': 32768}, 'input_token_ceiling': 100000,
                      'billed_output_ceiling': 32768, 'bound_evidence_sha256': PRICE_SHA},
        'judge_first': {'generation': {'max_output_tokens': 32768, 'thinking_level': 'medium'},
                        'input_token_ceiling': 100000, 'billed_output_ceiling': 65536,
                        'bound_evidence_sha256': p.sha(basis), 'billed_output_basis': basis}}
    m = {'canonical_version': b.VERSION, 'canonical_task': {k: proof['task'][k] for k in ('family_id', 'language', 'case_hash')},
         'canonical_accounts': accounts, 'canonical_settings': settings, 'candidate_instruction': style['instruction'],
         'candidate_style': style, 'fixture_only': False, 'cells': {}, 'rows': [], 'created_at': at.isoformat(),
         'deadline': deadline.isoformat(), 'config': {'adapter': {'timeout_seconds': 240, 'max_response_bytes': 2097152}},
         'operator_config': {'unit_max_calls': 4, 'intent_max_calls': 4, 'unit_cap_usd': '2.000000',
                             'intent_cap_usd': '2.000000', 'unit_seconds': 3600},
         'prices': {'roles': price['rates'], 'observed_at': price['observed_at'], 'expires_at': price['valid_until'],
                    'reserve_multiplier': '1.30', 'reserve_fee_usd': '0.10', 'usage_fee_usd': '0.01',
                    'fees_uncertainty_addressed': True, 'source_urls': price['source_urls']}}
    previous = parent['tables']['units'][old_live.UID]['plan']
    plan = {'version': c.VERSION, 'project_id': PROJECT, 'run_id': UID, 'manifest': m, 'accounts': accounts,
            'model_identities': {'candidate': 'minimax::MiniMax-M3', 'judge_first': 'google::gemini-3.8-flash'},
            'data_scope': list(c.DATA_SCOPE), 'retries': 0, 'fallback': False, 'resume': False,
            'sources_sha256': sources(), 'history_sha256': p.sha(metadata['history']), 'coverage': deepcopy(b.COVERAGE),
            'allowance_epoch': deepcopy(previous['allowance_epoch']), 'allowance_cutover': deepcopy(previous['allowance_cutover']),
            'published_price_evidence': {'path': PRICE, 'sha256': PRICE_SHA},
            'new_grant': {'version': b.VERSION, 'parent': parent,
                         'history_source': {'kind': 'independently_rebuilt_finite_original_sources', 'sha256': p.sha(proof)}}}
    m['rows'] = b.rows(plan)
    m['measurement_sha256'] = p.sha({'base': b.measurement(plan), 'settings': settings, 'style': style})
    plan['binding'] = {'manifest_sha256': p.sha(m), 'valid_until': m['deadline']}
    return plan


def validate(record, uid, plan, at):
    if not b.selected(plan):
        return b._validate(record, uid, plan, at)
    p.require(uid == UID and plan == c._load(record.plans_json).get(UID) and plan == proposal(op.policy.timestamp(plan['manifest']['created_at'])) and
              plan['sources_sha256'] == c._load(record.source_json) and plan['history_sha256'] == p.sha(c._history(record)),
              'Exact independently rebuilt canonical proposal required')
    p.require(op.policy.timestamp(plan['manifest']['created_at']) <= at < op.policy.timestamp(plan['manifest']['deadline']),
              'Canonical window expired')
    bound(record, plan); blocked = exclusions(record, plan); m = plan['manifest']
    for row in m['rows']:
        p.require(b.identity(plan, row) not in blocked['blocked_semantic'] and
                  op.policy.logical_id(row['id']) not in blocked['blocked_logical'], 'Consumed canonical identity')
        account = plan['accounts'][row['kind']]
        p.require(callable(record.handles.get(account['supplier_handle'])), 'Exact supplier missing')
        c.experiments.validate_billed_scenario(record, account, m['canonical_settings'][row['kind']])
    return plan


def capture(reg, *args):
    if b.selected(reg.plan):
        return FunctionType(b.capture.__code__, {**b.capture.__globals__, 'sources': sources})(reg, *args)
    return prior.capture(reg, *args)


def exchanges(folder, registration, coordinator):
    if b.selected(registration['plan']):
        return b.exchanges(folder, registration, coordinator)
    return prior.exchanges(folder, registration, coordinator)


def report(uid):
    folder, _ = op.paths(uid); plan = p.read(folder / 'registration.json')['plan']
    return b.report(uid) if b.selected(plan) else prior.report(uid)


@contextmanager
def active():
    """Explicit version routing, with no installation or financial mutation."""
    p.require(not op._RUNNING and not op._MUTEX.locked() and
              s.enabled is b._enabled and s.identity is b._identity and s.context is b._context and
              c.validate_plan is b._validate and op.sources is b._sources and
              s.evaluate is prior.q._evaluate and s.validate is prior.q._validate and
              s.exclusions is _exclusions and epoch.bound is b._bound,
              'Nested or foreign canonical runtime binding')
    with ExitStack() as stack:
        for obj, name, value in ((s, 'enabled', lambda plan: b.selected(plan) or prior.enabled(plan)),
                (s, 'identity', identity), (s, 'context', context), (s, 'validate', prior.validate),
                (s, 'evaluate', prior.q.evaluate), (c, 'validate_plan', validate),
                (s, 'exclusions', exclusions), (epoch, 'bound', bound),
                (c, 'quote', b.quote), (c, 'evaluate', b.evaluate), (op, 'sources', sources),
                (op, 'request_profile', b.profile), (op.Registry, 'capture_wire', capture),
                (b.archive, 'exchanges', exchanges), (b.archive, 'report', report)):
            stack.enter_context(patch.object(obj, name, value))
        try:
            yield
        finally:
            p.require(not op._RUNNING and not op._MUTEX.locked(), 'Active writer at binding exit')


@contextmanager
def installed_reader(plan=None, *, guarded=True):
    """Read-only installation: no production operator/transport or send entry.

    The optional fixed proposal uses the actual guarded supplier implementation,
    but the missing production route prevents its credential guard succeeding.
    All inherited supplier handles stay denied.
    """
    p.require(not c._APPLICATION_INSTALLATIONS and not op._PRODUCTION_OPERATORS and
              not op._PRODUCTION_TRANSPORTS and not op._RUNNING, 'An installation is already active')
    ready = p.read(p.ROOT / old_live.READY)
    # Pin the old ready record by its own immutable acceptance, not today's UID.
    from .accepted_review_v1_binding import READY_SHA
    p.require(p.digest(p.ROOT / old_live.READY) == READY_SHA, 'Original accepted installation changed')
    record = old_live.record(ready, live=False)
    record = replace(record, source_json=p.encoded(sources()))
    if plan is not None:
        plans = c._load(record.plans_json)
        p.require(plan['run_id'] == UID and UID not in plans, 'Canonical unit already present')
        plans[UID] = deepcopy(plan); handles = dict(record.handles)
        if guarded:
            for role, facts in supplier_sources().items():
                handles[facts['supplier_handle']] = Supplier(role, facts)
        else:
            for account in plan['accounts'].values():
                handles[account['supplier_handle']] = old_live.old.denied
        record = replace(record, plans_json=p.encoded(plans), handles=MappingProxyType(handles))
    before = c._APPLICATION_INSTALLATIONS
    try:
        c._APPLICATION_INSTALLATIONS = MappingProxyType({PROJECT: record})
        yield record
    finally:
        c._APPLICATION_INSTALLATIONS = before


@contextmanager
def installed_execution(plan):
    """Install the exact guarded route, but never admit, reserve or send here.

    An explicit caller would still have to invoke the maintained operator. Its
    transactions repeat the checks under lock; this is not a preflight permit.
    """
    p.require(all(not folder.exists() for folder in (op.BASE / UID, op.ORIGINS / UID)),
              'Consumed canonical origin: never resume or replace')
    with installed_reader(plan) as record:
        at = record.clock(); validate(record, UID, plan, at)
        snap = op.JoinedStore(record, c._APPLICATION_INSTALLATIONS).snapshot()
        p.require(s.frozen_parent(snap) == plan['new_grant']['parent'], 'Current parent changed')
        s.carry_guard(snap, plan); epoch.guard(record, snap, plan, at, reserve=2000000)
        entry = op._Entry(UID, record)
        transport = op._TransportAuthority(PROJECT, UID, p.encoded(plan['accounts']), record.handles, record.source_json)
        old_entries, old_transports = op._PRODUCTION_OPERATORS, op._PRODUCTION_TRANSPORTS
        try:
            op._PRODUCTION_OPERATORS = MappingProxyType({(PROJECT, UID): entry})
            op._PRODUCTION_TRANSPORTS = MappingProxyType({(PROJECT, UID): transport})
            p.require(op.bound_authority(entry, transport) is False, 'Expected original real HTTPS route')
            yield entry, transport
        finally:
            p.require(not op._RUNNING and not op._MUTEX.locked(), 'Writer active at installation exit')
            op._PRODUCTION_OPERATORS, op._PRODUCTION_TRANSPORTS = old_entries, old_transports


@contextmanager
def installed_replay(plan):
    """Consumed producer identity only; every supplier is denied, no renewal."""
    with installed_reader(plan, guarded=False) as record:
        # Validate the original evidence window, not today's send permission.
        # Authenticated archive checks below must separately prove closure.
        validate(record, UID, plan, op.policy.timestamp(plan['manifest']['created_at']))
        entry = op._Entry(UID, record, consumed=True)
        transport = op._TransportAuthority(PROJECT, UID, p.encoded(plan['accounts']), record.handles, record.source_json)
        old_entries, old_transports = op._PRODUCTION_OPERATORS, op._PRODUCTION_TRANSPORTS
        try:
            op._PRODUCTION_OPERATORS = MappingProxyType({(PROJECT, UID): entry})
            op._PRODUCTION_TRANSPORTS = MappingProxyType({(PROJECT, UID): transport})
            yield entry, transport
        finally:
            p.require(not op._RUNNING and not op._MUTEX.locked(), 'Writer active at replay exit')
            op._PRODUCTION_OPERATORS, op._PRODUCTION_TRANSPORTS = old_entries, old_transports


def replay():
    """Only an existing authenticated closed archive; absence is not a failure."""
    path = op.ORIGINS / UID / 'registration.json'
    p.require(path.is_relative_to(p.ROOT) and path.is_file() and not path.is_symlink(),
              'No saved canonical origin; no completion or failure inferred')
    registration = c.strict_json(c._read_file(p.ROOT, str(path.relative_to(p.ROOT))), 32 * 1024 * 1024)
    p.require(registration['run_id'] == UID and registration['project_id'] == PROJECT,
              'Wrong canonical archive identity')
    with active(), installed_replay(registration['plan']):
        return report(UID)


def parent():
    """Read/replay all actual closed rows using original outcome codecs."""
    closeout = history.beta.checked(history.beta.CLOSEOUT, history.beta.CLOSEOUT_SHA)
    want = closeout['actual_ledger_sha256_before_and_after']
    p.require(p.digest(p.ROOT / c.OWNED) == want, 'Current parent changed; no automatic rebinding')
    with active(), installed_reader() as record:
        c._history(record)
        snapshot = op.JoinedStore(record, c._APPLICATION_INSTALLATIONS).snapshot()
    p.require(p.digest(p.ROOT / c.OWNED) == want, 'Read-only parent changed')
    p.require(snapshot['accounting']['allowance_epoch']['new_estimated_reserved_usd'] == '2.230000' and
              snapshot['accounting']['allowance_epoch']['new_remaining_usd'] == '47.770000',
              'Current allowance changed')
    return snapshot, s.frozen_parent(snapshot)


def preflight(at=None):
    """Native read-only source/parent/quote checks, not an admission or test run."""
    at = c._utc() if at is None else at
    snapshot, frozen = parent(); plan = proposal(at)
    p.require(frozen == plan['new_grant']['parent'], 'Current source parent differs')
    with active(), installed_reader(plan) as record:
        validate(record, UID, plan, at)
        actual = op.JoinedStore(record, c._APPLICATION_INSTALLATIONS).snapshot()
        p.require(actual == snapshot, 'Installing proposal altered historical replay')
        s.carry_guard(actual, plan); epoch.guard(record, actual, plan, at, reserve=2000000)
        # Unknown future answers are explicit placeholders for context/size
        # checks, never accepted results or material sent to a provider.
        accepted, quotes = {}, []
        for row in plan['manifest']['rows']:
            ctx = context(plan, row, accepted)
            s.no_resend(record, actual, plan, row, ctx)
            quoted = b.quote(plan['manifest'], row, ctx)
            quotes.append({'kind': row['kind'], 'stage': row['stage'],
                           'maximum_usd': quoted['maximum_usd'],
                           'placeholder_context': bool(accepted)})
            if row['kind'] == 'candidate':
                accepted[row['id']] = {'value': {'text': 'OFFLINE PLACEHOLDER — not a model answer.'}}
        total = sum(op.policy.ticks(q['maximum_usd']) for q in quotes)
        p.require(total <= 2000000, 'Four-stage estimates exceed retained envelope')
        p.require(not op._PRODUCTION_OPERATORS and not op._PRODUCTION_TRANSPORTS and not op._RUNNING,
                  'Offline preflight unexpectedly enabled a paid route')
    p.require(p.digest(p.ROOT / c.OWNED) == history.beta.checked(history.beta.CLOSEOUT, history.beta.CLOSEOUT_SHA)
              ['actual_ledger_sha256_before_and_after'], 'Read-only preflight changed ledger')
    allowance = actual['accounting']['allowance_epoch']
    return {'status': 'native_offline_preflight_passed_no_admission', 'run_id': UID,
            'proposal_sha256': p.sha(plan), 'created_at': plan['manifest']['created_at'],
            'deadline': plan['manifest']['deadline'], 'closed_units_preserved': len(frozen['tables']['units']),
            'requests_preserved': len(frozen['tables']['requests']), 'planned_stages': quotes,
            'planned_maximum_estimate_usd': op.policy.dollars(total),
            'proposed_retained_envelope_usd': '2.000000',
            'additional_estimated_reserved_usd': allowance['new_estimated_reserved_usd'],
            'remaining_additional_usd': allowance['new_remaining_usd'],
            'remaining_if_later_reserved_usd': op.policy.dollars(op.policy.ticks(allowance['new_remaining_usd']) - 2000000),
            'new_reservations_usd': '0.000000', 'new_provider_calls': 0, 'credentials_read': False,
            'live_admission': False, 'historical_scores_changed': False, 'headline_score': None,
            'limitation': 'Native source and parent checks, not a paid execution. Future real answers and usage must pass the same transactional checks at claim/send; a single conversation is not a category or overall score.'}


if __name__ == '__main__':
    print(json.dumps(preflight(), indent=2))
