"""UNACCEPTED DRAFT: stopped before verification at the real-authority boundary.

This source-gated join over v5 does NOT implement real-mode admission. No
acceptance, lifecycle or installation was run; see direct_operator_v7_design_stop.

Real installation is absent. Only the code-owned isolated proof namespace can
enter, and it cannot confer authority on real or unverified historical work.
No alternate sender, controller, scorer, archive format or renderer is added.
"""
from contextlib import ExitStack, contextmanager
from copy import deepcopy
from dataclasses import dataclass, field
from pathlib import Path
import json
import shutil
import threading
from unittest.mock import patch

from . import canonical_runtime_v5 as c
from . import gated_http_v1 as http
from . import provider_installation_v6 as v6

p = c.p
s = c.audit.coordinator
VERSION = 'direct-partner-operator-v7-synthetic-join'
SELF = 'benchmark/partner_beta/direct_operator_v7.py'
CLI = 'scripts/direct_operator_v7.py'
BASE = p.ROOT / 'data/fixtures/direct_operator_v7'
PROJECT = 'isolated-direct-operator-v7'
NAMESPACE = 'code-owned-offline-direct-v7-not-provider-history'
RUNS = {'direct-v7-normal': ('neutral', 4, '2.000000'),
        'direct-v7-unknown': ('interval-unknown', 6, '2.000000')}
TRANSACTIONS = ('direct-v7-race', 'direct-v7-ack', 'direct-v7-small', 'direct-v7-cap')
SOURCE_MODE = 'complete_exact_fictional_namespace_only'
REAL_HISTORY = 'KNOWN_INCOMPLETE_REAL_HISTORY_NEVER_AUTHORIZES_A_REQUEST'
_ACTIVE = {}
_LAYOUT_LOCK = threading.RLock()
_CORE_PROFILE = c.source_profile
_CORE_ADMIT = s.ProjectStore.admit_unit
_CORE_ELIGIBILITY = s.ProjectStore._eligibility
_CORE_SET = s.ProjectStore._set
_CORE_HTTP = http.HTTPAttempt.exchange
_CORE_CREDENTIAL = http.MockHTTPFactory.credential
_CORE_SEND = c.SEND


@dataclass(eq=False)
class _SyntheticAuthority:
    store: object
    sources: dict
    mode: str = SOURCE_MODE
    namespace: str = NAMESPACE
    allowed: tuple = tuple(RUNS) + TRANSACTIONS
    used: set = field(default_factory=set)
    trace: list = field(default_factory=list)
    counters: dict = field(default_factory=lambda: dict.fromkeys(
        ('unit_gate', 'transaction_gate', 'unit_insertions', 'request_insertions',
         'http_entries', 'credential_callbacks', 'wire_entries'), 0))


def source_profile():
    return {**_CORE_PROFILE(), **{name: p.digest(p.ROOT / name) for name in (SELF, CLI)}}


def _scope(authority=None, store=None, uid=None):
    """Identity-based application catalog, not complete=True or caller hashes."""
    actual = _ACTIVE.get(NAMESPACE)
    if actual is None or (authority is not None and authority is not actual):
        raise PermissionError('No application-owned synthetic authority; real installation/history is unverified')
    p.require(type(actual) is _SyntheticAuthority and actual.namespace == NAMESPACE and actual.mode == SOURCE_MODE
              and actual.allowed == tuple(RUNS) + TRANSACTIONS, 'Real/unverified inventory cannot enter the synthetic namespace')
    p.require(actual.sources == source_profile(), 'Joined operator source identity changed')
    if store is not None:
        p.require(store.authority is actual.store.authority and
                  store.authority.metadata['project_id'] == PROJECT and
                  store.authority.metadata['scope'] == 'isolated_synthetic_installation_no_real_authority' and
                  store.authority.metadata['source_sha256'] == actual.sources and
                  store.authority.accounts == c.audit.ACCOUNTS,
                  'Exact synthetic project/account/source binding required')
    if uid is not None:
        p.require(uid in actual.allowed, 'Unit outside complete fictional namespace')
    return actual


class OperatorResolver:
    def resolve(self, run_id):
        # Before any path resolution, DB claim, credential callback or send.
        a = _scope(uid=run_id)
        p.require(run_id in RUNS, 'Transaction fixture is not a benchmark execution')
        return a


@contextmanager
def _layout():
    """Only relocates the reused implementation into this additive artifact root."""
    with _LAYOUT_LOCK, ExitStack() as stack:
        for name, value in (('BASE', BASE), ('REGISTRY', BASE / 'registrations'),
                            ('PACKAGES', BASE / 'results'), ('source_profile', source_profile)):
            stack.enter_context(patch.object(c, name, value))
        stack.enter_context(patch.object(c.audit, 'PROJECT_ID', PROJECT))
        stack.enter_context(patch.object(c.audit, 'ENVELOPES', {name: spec[2] for name, spec in RUNS.items()}))
        yield


def _projection(manifest, row, context, accepted):
    if row['kind'] != 'candidate':
        return
    bundle = c.g.operator.p.shared.runner.panel()
    cell = manifest['cells'][row['cell_id']]
    family = bundle['catalog'][cell['family_id']]['family']
    initial_key = 'candidate__' + row['cell_id'] + '__initial'
    initial = accepted[initial_key]['value']['text'] if row['stage'] == 'update' else None
    history = p.wire.old.pilot.candidate_history(family, cell['language'], row['stage'], initial)
    instruction = (p.ROOT / 'config/candidate_prompt_bilingual_v2.txt').read_text()
    expected = p.adapter.request(manifest['config']['adapter'], history, instruction)
    p.require(context['packet'] is None and context['payload'] == expected,
              'Candidate role must contain only stage-visible history, never future/reference/judge material')


def _gate_admit(store, uid, contract, reserve_usd, *, fault=None):
    a = _scope(store=store, uid=uid)
    a.counters['unit_gate'] += 1
    cfg = contract['registration']['manifest']['config']['adapter']
    p.require(cfg['model'] == 'fixture-canonical-' + uid and cfg['endpoint'] is None and cfg['credentials_env'] is None,
              'Real model/endpoint/settings cannot borrow fictional authority')
    return _CORE_ADMIT(store, uid, contract, reserve_usd, fault=fault)


def _gate_eligibility(store, snapshot, uid, row, context, quote_usd):
    # Called by v5 INSIDE the same exclusive BEGIN IMMEDIATE transaction as _set.
    a = _scope(store=store, uid=uid)
    a.counters['transaction_gate'] += 1
    manifest = snapshot['tables']['units'][uid]['contract']['registration']['manifest']
    p.require(manifest['fixture_only'] is True and
              manifest['config']['adapter']['model'] == 'fixture-canonical-' + uid,
              'Real or unverified measurement rejected inside claim transaction')
    verified = _CORE_ELIGIBILITY(store, snapshot, uid, row, context, quote_usd)
    accepted = {r['job_id']: r for r in snapshot['tables']['requests'].values()
                if r['unit'] == uid and r['state'] == 'accepted'}
    _projection(manifest, row, context, accepted)
    a.trace.append({'phase': 'eligibility_before_insert', 'unit': uid, 'job': row['id'],
                    'payload_sha256': p.sha(context['payload']), 'domain': NAMESPACE})
    return verified


def _observed_set(store, db, table, key, value):
    a = _scope(store=store)
    if table == 'units' and value['state'] == 'admitted':
        a.counters['unit_insertions'] += 1
    if table == 'requests' and value['state'] == 'reserved':
        p.require(any(t['phase'] == 'eligibility_before_insert' and t['job'] == value['job_id']
                      and t['unit'] == value['unit'] for t in a.trace), 'No joined source gate before durable claim')
        a.counters['request_insertions'] += 1
        a.trace.append({'phase': 'durable_claim_insertion', 'unit': value['unit'], 'job': value['job_id'], 'request': key})
    return _CORE_SET(store, db, table, key, value)


def _http_entry(attempt, iid, uid, slot, sequence, context):
    a = _scope(uid=uid)
    p.require(attempt.runtime.mode == 'mock_http' and type(attempt.factory) is http.MockHTTPFactory
              and attempt.credential_supplier is None, 'Only existing injected synthetic HTTP; real sender admission closed')
    a.counters['http_entries'] += 1
    return _CORE_HTTP(attempt, iid, uid, slot, sequence, context)


def _credential(factory, profile):
    a = _scope()
    row = factory.row
    claims = [x for x in a.store.snapshot()['tables']['requests'].values() if x['job_id'] == row['id']]
    p.require(len(claims) == 1 and claims[0]['state'] == 'reserved' and claims[0]['profile'] == profile,
              'Exact atomic account claim must precede even fictional credential callback')
    a.counters['credential_callbacks'] += 1
    a.trace.append({'phase': 'fictional_credential_after_claim', 'unit': claims[0]['unit'], 'job': row['id'],
                    'profile': deepcopy(profile)})
    return _CORE_CREDENTIAL(factory, profile)


def _wire_send(connection, *args, **kwargs):
    a = _scope(); row = connection.f.row
    claims = [x for x in a.store.snapshot()['tables']['requests'].values() if x['job_id'] == row['id']]
    p.require(len(claims) == 1 and claims[0]['state'] == 'dispatched' and claims[0].get('send_consumed') is True,
              'Acknowledged exact dispatch/send claim must precede wire entry')
    a.counters['wire_entries'] += 1
    p.require(a.counters['wire_entries'] <= 10, 'Finite synthetic wire ceiling')
    a.trace.append({'phase': 'wire_after_dispatch', 'unit': claims[0]['unit'], 'job': row['id'],
                    'request': claims[0]['id'], 'account': deepcopy(claims[0]['account'])})
    return _CORE_SEND(connection, *args, **kwargs)


@contextmanager
def synthetic_installation():
    """Explicit independent test authority. No caller config, path or real access.

    Completeness applies ONLY to these fixed fictional unit identities. Actual
    v5 exclusions are retained but are not promoted to complete real history.
    """
    p.require(not _ACTIVE and not BASE.exists(), 'Prior/uncertain proof namespace must not be reset')
    with _layout(), s.isolated_project(PROJECT, source_profile(), c.audit.ACCOUNTS,
                                     tuple(RUNS) + TRANSACTIONS, clock=lambda: c.proven.FIXTURE_TIME) as store:
        a = _SyntheticAuthority(store, source_profile())
        _ACTIVE[NAMESPACE] = a
        try:
            with ExitStack() as stack:
                stack.enter_context(patch.object(s.ProjectStore, 'admit_unit', _gate_admit))
                stack.enter_context(patch.object(s.ProjectStore, '_eligibility', _gate_eligibility))
                stack.enter_context(patch.object(s.ProjectStore, '_set', _observed_set))
                stack.enter_context(patch.object(http.HTTPAttempt, 'exchange', _http_entry))
                stack.enter_context(patch.object(http.MockHTTPFactory, 'credential', _credential))
                stack.enter_context(patch.object(c, 'SEND', _wire_send))
                yield a
        finally:
            # Isolated evidence only. Persist unknown claims as unknown/consumed;
            # copying never creates a resumable installation or frees a hold.
            if BASE.exists():
                c.proven.write_new(BASE / 'final-project-snapshot.json', store.snapshot())
                c.proven.write_new(BASE / 'joined-trace.json', {'namespace': NAMESPACE, 'counters': a.counters, 'events': a.trace})
                with store.locked():
                    shutil.copyfile(store.path, BASE / 'project.sqlite')
            _ACTIVE.pop(NAMESPACE, None)


def _origin_dir(name):
    p.require(name in RUNS, 'Only fixed independently registered synthetic results are readable')
    folder = BASE / 'direct-authority' / name
    p.require(folder == folder.resolve(), 'Linked operator origin denied')
    return folder


def run(run_id):
    a = OperatorResolver().resolve(run_id)
    p.require(run_id not in a.used, 'Consumed or uncertain joined run; no retry/resume')
    mode, maximum, _ = RUNS[run_id]
    a.used.add(run_id)  # Consumed even if a later write or acknowledgement fails.
    origin = _origin_dir(run_id)
    p.require(not origin.exists(), 'Existing operator origin cannot be overwritten')
    origin.mkdir(mode=0o700, parents=True)
    before = deepcopy(a.counters)
    intent = {'version': VERSION, 'run_id': run_id, 'namespace': NAMESPACE, 'source_mode': SOURCE_MODE,
        'source_sha256': source_profile(), 'maximum_inert_wire_entries': maximum,
        'actual_history_status': REAL_HISTORY, 'real_history_complete': False,
        'synthetic_accounts': deepcopy(c.audit.ACCOUNTS), 'production_activation': False,
        'new_provider_calls': 0, 'new_real_reservations_usd': '0.000000'}
    c.proven.write_new(origin / 'intent.json', intent)
    try:
        with _layout():
            value = c.execute(run_id, c.InertTransport(mode), maximum_requests=maximum)
            reg, folder = c.paths(run_id)
            p.require(value['closed_verified'] is True, 'Unknown closure cannot become a saved closed result')
            trace = [x for x in a.trace if x.get('unit') == run_id]
            c.proven.write_new(origin / 'closed.json', {
                'version': VERSION, 'run_id': run_id, 'namespace': NAMESPACE, 'state': 'known_closed',
                'intent_sha256': p.digest(origin / 'intent.json'), 'canonical_closed_sha256': p.digest(reg / 'closed.json'),
                'canonical_binding_sha256': p.digest(reg / 'binding.json'), 'analysis_sha256': p.sha(value),
                'artifact_analysis_file_sha256': p.digest(folder / 'analysis.json'),
                'joined_trace': trace, 'counter_delta': {k: a.counters[k] - before[k] for k in before},
                'new_provider_calls': 0, 'actual_activation': False, 'resume': False})
    except BaseException as exc:
        c.proven.write_new(origin / 'interrupted.json', {'version': VERSION, 'run_id': run_id,
            'exception_type': type(exc).__name__, 'known_closed': False, 'consumed': True, 'resume': False})
        raise
    return report(run_id)


def _read_origin(name):
    directory = _origin_dir(name)
    p.require((directory / 'closed.json').is_file() and not (directory / 'interrupted.json').exists(),
              'No known joined closure; missing/uncertain origin is not completion')
    intent = p.read(directory / 'intent.json'); closed = p.read(directory / 'closed.json')
    p.require(intent['version'] == closed['version'] == VERSION and intent['run_id'] == closed['run_id'] == name
              and intent['namespace'] == closed['namespace'] == NAMESPACE and intent['source_mode'] == SOURCE_MODE
              and intent['source_sha256'] == source_profile() and intent['real_history_complete'] is False
              and intent['actual_history_status'] == REAL_HISTORY and intent['production_activation'] is False
              and intent['synthetic_accounts'] == c.audit.ACCOUNTS and closed['state'] == 'known_closed'
              and closed['intent_sha256'] == p.digest(directory / 'intent.json'), 'Joined source/account/closure differs')
    reg, folder = c.paths(name)
    p.require(closed['canonical_closed_sha256'] == p.digest(reg / 'closed.json')
              and closed['canonical_binding_sha256'] == p.digest(reg / 'binding.json')
              and closed['artifact_analysis_file_sha256'] == p.digest(folder / 'analysis.json'), 'Foreign report origin')
    return intent, closed


def report(run_id):
    with _layout():
        intent, closed = _read_origin(run_id)
        existing = c.report(run_id)
        p.require(p.sha(existing) == closed['analysis_sha256'], 'Independent saved report changed')
        return {'version': VERSION, 'run_id': run_id, 'source_mode': SOURCE_MODE,
            'production_compatibility': False, 'real_history_complete': False, 'new_provider_calls': 0,
            'operator_origin': closed, 'report': existing,
            'bilingual_reports': {lang: str(c.paths(run_id)[1] / ('ANALYSIS_' + lang + '.md')) for lang in ('EN', 'ZH')}}


def compare(left, right):
    a, b = report(left), report(right)
    with _layout():
        value = c.compare(left, right)
    return {'version': VERSION, 'synthetic_only': True, 'real_model_comparison': False,
            'comparison': value, 'original_plan_preserved': True,
            'source_runs': [a['run_id'], b['run_id']]}


def preservation():
    """Use the proven source-domain readers; never import stopped verifiers."""
    before = v6.history()
    receipt = 'data/audit/provider_installation_v6_verified.json'
    expected = '5febb2cdfd197efad0bb72a423c57f76bc6be3f6a84f490006cb160ea5e15787'
    p.require(p.digest(p.ROOT / receipt) == expected, 'Accepted v6 receipt changed')
    frozen = p.read(p.ROOT / receipt)
    walk_path = 'data/audit/offline_scoring_walkthrough_verified.json'
    walk_sha = '05b331f39dadb027603130366f1ba404fae3acea67eed893d3bbb704b9e4e67d'
    p.require(p.digest(p.ROOT / walk_path) == walk_sha, 'Offline walkthrough receipt changed')
    walk = p.read(p.ROOT / walk_path)
    failed_path = 'data/audit/m3_import_compatibility_v1_verified.json'
    failed_sha = '75059b504ce6ffaafdf47d81de6e05e2fb623fd2f60f11b1a7e36347e2a0ae95'
    p.require(p.digest(p.ROOT / failed_path) == failed_sha, 'Stopped M3 evidence changed')
    failed = p.read(p.ROOT / failed_path)
    p.require(failed['passed'] is False and failed['tests_run'] == 0 and
              not (p.ROOT / 'data/audit/m3_import_compatibility_v1_readout.json').exists() and
              not (p.ROOT / 'data/audit/m3_legacy_exclusion_v1_manifest.json').exists(), 'Stopped M3 status changed')
    files = {**before['files'], **frozen['artifact_sha256'], receipt: expected,
             **walk['source_sha256'], walk_path: walk_sha, **failed['source_sha256'], failed_path: failed_sha}
    for lang, wanted in walk['document_sha256'].items():
        files['docs/OFFLINE_SCORING_WALKTHROUGH_' + lang.upper() + '.md'] = wanted
    for name, wanted in files.items():
        p.require(p.digest(p.ROOT / name) == wanted, 'Frozen history changed: ' + name)
    return {**before, 'files': files}
