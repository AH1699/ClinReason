"""Canonical local operator lifecycle; inert transport only in this version.

Additive successor of canonical v3. A concrete shared project coordinator is
now authoritative over the established operational journals and controller.
Current liability inspection is performed only for NEW inert admission. Reports
retain their ORIGINAL snapshot and never reinterpret it as current headroom.
The application retains registration/start/closure outside result packages.
Reports resolve that fixed local origin by run ID, never a caller receipt hash.
Trust is the local application/host, NOT hostile-host tamper/rollback resistance.
No stopped witness/outcome implementation is imported or resumed.
"""
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
from unittest.mock import patch

from . import offline_operator_v1 as proven
from . import project_bridge_v5 as audit

g = proven.g
p = g.p
VERSION = 'canonical-runtime-v5-inert'
SELF = 'benchmark/partner_beta/canonical_runtime_v5.py'
CLI = 'scripts/canonical_runtime_v5.py'
BASE = p.ROOT / 'data/fixtures/canonical_runtime_v5'
REGISTRY = BASE / 'registrations'
PACKAGES = BASE / 'results'
CORE = {'registration.json', 'closure.json', 'stored-scores.json',
        *('archive/' + name for name in g.archive.REQUIRED | {'report.json'})}
ARTIFACTS = CORE | {'analysis.json', 'ANALYSIS_EN.md', 'ANALYSIS_ZH.md', 'project-snapshot.json'}
SEND = proven.MockConnection.request
RECEIVE = proven.MockConnection.getresponse
TRUST = 'Trusted local application/host; no protection against coherent malicious code/registry/archive rewrite or rollback.'


@dataclass(frozen=True)
class InertTransport:
    """Replaceable send/receive boundary. Only this concrete inert implementation is admitted.

    It delegates to the proven mocked HTTP connection and preserves that
    controller's capture/codec/error handling. No network backend is installed.
    """
    mode: str = 'neutral'

    def descriptor(self):
        p.require(type(self) is InertTransport and self.mode in
                  ('neutral', 'interval-unknown'), 'Only the concrete inert boundary is admitted')
        return {'implementation': VERSION + '-transport', 'mode': self.mode, 'network': False,
                'accounts': deepcopy(audit.ACCOUNTS)}

    def faults(self):
        self.descriptor()
        if self.mode == 'interval-unknown':
            return [{'slot': 1, 'attempt': 0, 'fault': 'unclear'}, {'slot': 5, 'attempt': 0, 'fault': 'timeout'}]
        return []

    def send(self, connection, *args, **kwargs):
        return SEND(connection, *args, **kwargs)

    def receive(self, connection):
        return RECEIVE(connection)


def source_profile():
    return {**audit.old.source_profile(), **{name: p.digest(p.ROOT / name) for name in (SELF, CLI, audit.SELF, audit.coordinator.SELF)}}


def paths(name):
    p.require(type(name) is str and re.fullmatch(r'[a-z][a-z0-9-]{0,63}', name), 'Simple exact local run ID required')
    p.require(BASE == BASE.resolve(), 'Linked canonical root denied')
    registration, package = REGISTRY / name, PACKAGES / name
    p.require(registration == registration.resolve() and package == package.resolve(), 'Linked local origin denied')
    return registration, package


@contextmanager
def locked(*, writer=False):
    if writer:
        BASE.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = BASE / 'operator.lock'
    p.require(BASE == BASE.resolve() and path == path.resolve() and (writer or path.is_file()), 'No retained local operator origin')
    flags = os.O_RDWR | (os.O_CREAT if writer else 0) | os.O_NOFOLLOW
    fd = os.open(path, flags, 0o600)
    try:
        p.require(os.fstat(fd).st_nlink == 1, 'Linked operator lock denied')
        try:
            fcntl.flock(fd, (fcntl.LOCK_EX if writer else fcntl.LOCK_SH) | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError('Canonical operator busy; no concurrent writer/reader') from None
        yield
    finally:
        os.close(fd)


def _runtime(entry, run_id):
    p.require(g._FIXTURES.get(run_id) is entry and type(entry['runtime']) is g.operator.FixtureRuntime,
              'Exact currently registered inert runtime required')
    entry['runtime'].admit()
    return g.load_registration(run_id)


def _check_binding(binding, registration):
    audit.historical_snapshot(binding['actual_budget_anchor'])
    p.require(binding['version'] == VERSION and binding['fixture_only'] is True and
              binding['producer_sources'] == source_profile(), 'Producer version/source mismatch')
    p.require(registration['version'] == g.VERSION and registration['fixture_only'] is True and
              registration['pre_admission_claims'] == 0 and registration['historical_rebind'] is False and
              registration['unit_id'] == binding['run_id'], 'Original pre-claim registration missing')
    p.require(registration['implementation_sha256'] == g.sources() and
              registration['manifest_sha256'] == p.sha(registration['manifest']) and
              registration['policy_binding'] == g.plan_binding(binding['run_id'], registration['manifest']) and
              registration['stage_origins'] == g.stage_origins(registration), 'Exact source/plan/stage binding changed')
    p.require(binding['registration_canonical_sha256'] == p.sha(registration) and
              binding['runtime_identity'] == {'store_key': registration['store_key'],
                                             'intent_digest': registration['manifest_sha256']}, 'Runtime identity mismatch')
    b = registration['policy_binding']
    p.require(len(b['original_plan']) == 68 and len(registration['manifest']['rows']) == 272 and
              b['config']['minimum_each_language'] == {
                  'triage': {'en': 7, 'zh-Hans': 7}, 'medication_safety': {'en': 12, 'zh-Hans': 12},
                  'clinical_reasoning': {'en': 13, 'zh-Hans': 13}}, 'Original full-panel/floor invariant changed')
    cfg = registration['manifest']['config']['adapter']
    p.require(cfg['model'] == 'fixture-canonical-' + binding['run_id'] and cfg['endpoint'] is None and
              cfg['credentials_env'] is None and binding['observed_before_execution'] is True,
              'Only new fictional canonical runtime identity admitted')
    InertTransport(binding['transport']['mode']).descriptor()
    p.require(binding['transport'] == InertTransport(binding['transport']['mode']).descriptor(), 'Transport profile changed')


def _check_package(binding, closed, folder):
    """Private consistency check, not an import/admission API."""
    p.require(closed['version'] == VERSION and closed['run_id'] == binding['run_id'] and
              closed['binding_canonical_sha256'] == p.sha(binding) and closed['state'] == 'closed' and
              closed['observed_private_closure'] is True, 'Unknown or foreign closure')
    p.require(set(closed['artifact_sha256']) == ARTIFACTS and
              proven._files(folder, ARTIFACTS) == closed['artifact_sha256'], 'Saved evidence/report bytes changed')


def _replay(binding, folder):
    registration = p.read(folder / 'registration.json')
    _check_binding(binding, registration)
    p.require(p.digest(folder / 'registration.json') == binding['registration_file_sha256'], 'Original registration bytes differ')
    closed = p.read(folder / 'closure.json'); stored = p.read(folder / 'stored-scores.json')
    p.require(closed['registration_sha256'] == binding['registration_file_sha256'] and
              closed['stored_scores']['sha256'] == p.digest(folder / 'stored-scores.json'), 'Stored-score closure origin differs')
    original_ref = closed['archive']; reference = deepcopy(original_ref)
    p.require(original_ref['origin'] == {'kind': 'fresh_generic_atomic_controller',
              'registration_sha256': binding['registration_file_sha256']}, 'Archive producer origin differs')
    p.require(proven._files(folder / 'archive', original_ref['artifact_sha256']) == original_ref['artifact_sha256'],
              'Original closed-journal bytes changed')
    reference['directory'] = str(folder / 'archive')
    replay = g.archive.report_archive(reference)
    p.require(replay['archive']['closed_unit_replay'] and
              p.read(folder / 'archive/manifest.json') == registration['manifest'], 'Known exact closed original plan required')
    p.require(closed['terminal_reason'] == p.read(folder / 'archive/report.json')['terminal_reason'], 'Terminal reason changed')
    coordinates = deepcopy(replay)
    coordinates['archive']['reference'] = deepcopy(original_ref)
    for q in coordinates['request_outcomes']:
        p.require(q['provenance']['archive_directory'] == reference['directory'], 'Unexpected raw/capture locator')
        q['provenance']['archive_directory'] = original_ref['directory']
        if q['state'] == 'accepted':
            p.require(q['reason'] is None and any(x['state'] == 'accepted' for x in q['attempts']) and
                      all(x['failure'] is None for x in q['attempts'] if x['state'] == 'accepted'),
                      'Accepted plus failed outcome contradiction')
    p.require(stored == g.result_material(registration, coordinates), 'Stored scores do not match ordinary closed replay')
    b = registration['policy_binding']
    units = g.policy.m.inventory(b['original_plan'], stored['records'], b['protocol'])
    return registration, closed, replay, g.policy.aggregate(units, b['config'])


def _analysis(binding, folder):
    registration, closure, replay, aggregation = _replay(binding, folder)
    from collections import Counter
    regdir, _ = paths(binding['run_id'])
    events = [p.read(path) for path in sorted((regdir / 'dispatches').glob('*.json'))]
    wire_outcomes = audit.outcomes(folder, registration, events)
    storage = audit.saved_storage(binding, registration, folder, events)
    project = audit.saved_project(binding, registration, folder, events)
    commit_file = regdir / 'commit-uncertainty.json'
    commit_uncertainty = p.read(commit_file) if commit_file.exists() else None
    return {'version': VERSION, 'run_id': binding['run_id'], 'fixture_only': True, 'measured_model_scores': False,
        'producer_origin': 'fixed_local_registration_not_caller_receipt', 'trust_scope': TRUST,
        'binding_canonical_sha256': p.sha(binding), 'transport': binding['transport'],
        'closed_verified': True, 'terminal_reason': closure['terminal_reason'], 'planned_requests': 272,
        'dispatches': replay['archive']['dispatches'], 'request_states': replay['archive']['original_request_states'],
        'aggregation': aggregation, 'protocol': registration['policy_binding']['protocol'],
        'policy_sha256': g.policy.POLICY_SHA256, 'policy_applies_only_to_this_new_fixture': True,
        'canonical_scorecard': replay['canonical_scorecard'], 'stage_safety': replay['stage_safety'],
        'request_outcomes': replay['request_outcomes'], 'request_coverage': replay['request_coverage'],
        'criterion_diagnostic': replay['mapping_diagnostic'],
        'missing_reasons': dict(Counter(x for u in aggregation['units'] if not u['complete'] for x in u['reasons'])),
        'historical_fixture_accounting': closure['fixture_historical_simulation_only'],
        'admission_project_budget': binding['actual_budget_anchor']['cost'],
        'original_budget_snapshot_sha256': binding['actual_budget_anchor']['snapshot_sha256'],
        'budget_is_historical_not_current_headroom': True, 'wire_outcomes': wire_outcomes,
        'storage_binding': storage, 'project_coordinator': project, 'commit_acknowledgement_uncertainty': commit_uncertainty,
        'new_provider_calls': 0, 'new_cost_usd': '0.000000', 'new_reservations_usd': '0.000000',
        'holds_released': False, 'runtime_reenrolled': False, 'resume_supported': False,
        'partner_endpoint_verified': False, 'historical_scores_changed': False, 'clinical_validation': False}


def render(value, language='en'):
    p.require(value['version'] == VERSION, 'Canonical report required')
    # Formatting-only reuse; the persisted JSON retains its NEW producer version.
    display = {**value, 'version': proven.VERSION, 'scenario': value['transport']['mode'],
               'current_project_budget': value['admission_project_budget']}
    heading = ('Canonical runtime v5 — isolated account/claim binding; ORIGINAL admission budget.\n\n' if language == 'en' else
               '统一本地运行流程v5：隔离账户与占用绑定；保留准入时原始预算。\n\n')
    project = value['project_coordinator']['accounting']
    heading += (('Shared synthetic project snapshot: $' + project['combined_usd'] + '; remaining $' + project['remaining_usd'] + '. Children are inside retained envelopes. This is not a real reservation.\n\n') if language == 'en' else
                ('共享隔离项目快照：占用 $' + project['combined_usd'] + '，剩余 $' + project['remaining_usd'] + '。子请求计入外层预留内；这里没有新增真实预留。\n\n'))
    return heading + proven.render(display, language).replace('Current estimated/reserved project exposure',
        'ORIGINAL admission estimated/reserved project exposure').replace('当前项目估算及预留占用', '准入时原始项目估算及预留占用')


def execute(name, transport=None, *, maximum_requests=272, progress=None):
    transport = InertTransport() if transport is None else transport
    p.require(type(transport) is InertTransport, 'No arbitrary or live transport admitted')
    description = transport.descriptor()
    p.require(type(maximum_requests) is int and 1 <= maximum_requests <= 272, 'Bounded original-plan traversal only')
    regdir, folder = paths(name)
    with locked(writer=True):
        p.require(not regdir.exists() and not folder.exists(), 'Consumed/uncertain run identity; no overwrite, resume or repeat')
        before = audit.history(); profile = source_profile(); budget = audit.current_snapshot()
        REGISTRY.mkdir(mode=0o700, exist_ok=True); PACKAGES.mkdir(mode=0o700, exist_ok=True)
        regdir.mkdir(mode=0o700); folder.mkdir(mode=0o700); (regdir / 'dispatches').mkdir(mode=0o700)
        proven.write_new(regdir / 'intent.json', {'version': VERSION, 'run_id': name, 'producer_sources': profile,
            'transport': description, 'maximum_requests': maximum_requests, 'created_at': datetime.now(timezone.utc).isoformat(),
            'actual_budget_anchor': budget, 'inert_only': True, 'resume': False})
        observed = []
        with audit.offline(folder / 'archive', writing=True) as boundaries:
            reader = proven.CachedFixtureEvidence()
            old = json.loads(reader.read(g.operator.atomic.liability.POLICY)[0])
            reader.inventory = tuple(sorted(old['ledger_inventory_sha256']))  # Fictional historical accounting only.
            cfg = p.read(p.ROOT / g.operator.shared.EXAMPLE)
            cfg.update(unit_cap_usd=audit.unit_envelope(name), intent_max_calls=272, unit_max_calls=maximum_requests)
            cfg['candidate']['model'] = 'fixture-canonical-' + name
            audit.verify_current(budget)
            with g.fixture_enrollment(reader, lambda: proven.FIXTURE_TIME, cfg, name) as entry:
                try:
                    record = _runtime(entry, name)
                    p.require(not entry['runtime'].path.exists() and record['pre_admission_claims'] == 0,
                              'Registration must precede execution and every private claim')
                    shutil.copyfile(entry['registration']['path'], regdir / 'generic-registration.json')
                    shutil.copyfile(entry['registration']['path'], folder / 'registration.json')
                    binding = {'version': VERSION, 'run_id': name, 'fixture_only': True, 'producer_sources': profile,
                        'runtime_identity': {'store_key': record['store_key'], 'intent_digest': record['manifest_sha256']},
                        'registration_file_sha256': p.digest(folder / 'registration.json'),
                        'registration_canonical_sha256': p.sha(record), 'transport': description,
                        'actual_budget_anchor': budget, 'observed_before_execution': True,
                        'project_identity': audit.project().key,
                        'project_history_sha256': audit.project().authority.metadata['history_exclusions_sha256']}
                    _check_binding(binding, record)
                    proven.write_new(regdir / 'binding.json', binding)
                    binding_file_hash = p.digest(regdir / 'binding.json')
                    proven.write_new(regdir / 'start.json', {'version': VERSION, 'run_id': name,
                        'binding_file_sha256': binding_file_hash, 'before_execution': True,
                        'observed_at': datetime.now(timezone.utc).isoformat()})
                    def send(connection, *args, **kwargs):
                        current = _runtime(entry, name)
                        row = connection.f.row
                        p.require(current == record and p.digest(regdir / 'binding.json') == binding_file_hash and
                                  entry['runtime'].active and g.operator._EXECUTING.get(record['store_key']) == name,
                                  'No current bound executing private runtime')
                        p.require(row in record['manifest']['rows'] and row['id'] not in {x['job_id'] for x in observed}
                                  and len(observed) < maximum_requests, 'No duplicate sends or ceiling overrun')
                        wire = audit.request_contract(record, row, connection.f.ctx, *args, **kwargs)
                        storage = audit.before_send(entry, description, row, wire)
                        event = {'storage': storage, 'wire': wire, 'run_id': name, 'job_id': row['id'], 'stage_origin': record['stage_origins'][row['id']],
                                 'request_payload_sha256': p.sha(connection.f.ctx['payload']),
                                 'inert_send_entry': len(observed), 'binding_file_sha256': binding_file_hash}
                        proven.write_new(regdir / 'dispatches' / f'{len(observed):04d}.json', event)
                        observed.append(event)
                        if progress and (len(observed) == 1 or len(observed) % 32 == 0):
                            progress(name, len(observed), maximum_requests)
                        return transport.send(connection, *args, **kwargs)
                    def receive(connection):
                        return transport.receive(connection)
                    audit.verify_current(budget)
                    with audit.installed(entry, binding, regdir), patch.object(proven.MockConnection, 'request', send), patch.object(proven.MockConnection, 'getresponse', receive):
                        live = g.run_fixture(name, faults=transport.faults())
                    p.require(_runtime(entry, name) == record, 'Private origin lost before closure observation')
                    closed = g.read_pin(entry['closure'], Path(entry['root']))
                    shutil.copyfile(entry['closure']['path'], folder / 'closure.json')
                    shutil.copyfile(closed['stored_scores']['path'], folder / 'stored-scores.json')
                    (folder / 'archive').mkdir(mode=0o700)
                    for file in closed['archive']['artifact_sha256']:
                        shutil.copyfile(Path(closed['archive']['directory']) / file, folder / 'archive' / file)
                    audit.finish_project_unit(binding, folder)
                    view = _analysis(binding, folder)
                    p.require(view['canonical_scorecard'] == live['canonical_scorecard'] and
                              all(live[k] == v for k, v in view['aggregation'].items()) and
                              view['dispatches'] == len(observed), 'Persisted/actual private closed outcome differs')
                    proven.write_new(folder / 'analysis.json', view)
                    for language in ('en', 'zh'):
                        proven.new_text(folder / ('ANALYSIS_' + language.upper() + '.md'), render(view, language))
                    p.require(before == audit.history() and profile == source_profile(), 'Actual budget/history/source changed')
                    authority = {'version': VERSION, 'run_id': name, 'state': 'closed',
                        'binding_canonical_sha256': p.sha(binding), 'binding_file_sha256': binding_file_hash,
                        'intent_file_sha256': p.digest(regdir / 'intent.json'),
                        'start_file_sha256': p.digest(regdir / 'start.json'), 'observed_private_closure': True,
                        'observed_at': datetime.now(timezone.utc).isoformat(), 'runtime_identity': binding['runtime_identity'],
                        'artifact_sha256': proven._files(folder, ARTIFACTS),
                        'dispatch_file_sha256': proven._files(regdir / 'dispatches', {f'{i:04d}.json' for i in range(len(observed))}),
                        'observed_inert_requests': len(observed), 'boundary_counts': deepcopy(boundaries),
                        'commit_uncertainty_sha256': p.digest(regdir / 'commit-uncertainty.json') if (regdir / 'commit-uncertainty.json').exists() else None,
                        'private_runtime_present_at_publication': g._FIXTURES.get(name) is entry}
                    proven.write_new(regdir / 'closed.json', authority)
                except BaseException as exc:
                    copied = {}
                    for label, file in (('admission', entry['runtime'].store.path), ('execution', entry['runtime'].path)):
                        if file.exists():
                            target = folder / ('interrupted-' + label + '.sqlite')
                            shutil.copyfile(file, target); copied[target.name] = p.digest(target)
                    proven.write_new(regdir / 'interrupted.json', {'version': VERSION, 'run_id': name,
                        'exception_type': type(exc).__name__, 'observed_inert_requests': len(observed),
                        'closed_published': (regdir / 'closed.json').exists(), 'resume': False,
                        'retained_private_artifact_sha256': copied})
                    raise
            p.require(not g._FIXTURES and before == audit.history() and boundaries['network_or_credentials'] == 0,
                      'Cleanup/history or offline boundary failed')
    # Public reader executes AFTER private capabilities/temp stores are gone.
    return report(name)


def report(name):
    regdir, folder = paths(name)
    p.require((regdir / 'closed.json').is_file(), 'No retained known closed local origin; no imported receipt authority')
    with locked():
        before = source_profile(); audit.reader_sources()
        hashes = proven._files(regdir, {'intent.json', 'binding.json', 'start.json', 'closed.json', 'generic-registration.json'})
        binding = p.read(regdir / 'binding.json'); closed = p.read(regdir / 'closed.json'); start = p.read(regdir / 'start.json')
        _check_binding(binding, p.read(regdir / 'generic-registration.json'))
        p.require(binding['run_id'] == name and
                  closed['binding_file_sha256'] == hashes['binding.json'] and closed['start_file_sha256'] == hashes['start.json'] and
                  closed['intent_file_sha256'] == hashes['intent.json'] and start['version'] == VERSION and start['run_id'] == name and
                  start['binding_file_sha256'] == hashes['binding.json'] and start['before_execution'] is True and
                  closed['runtime_identity'] == binding['runtime_identity'] and closed['private_runtime_present_at_publication'] is True,
                  'Retained producer start/closure/budget origin differs')
        p.require(hashes['generic-registration.json'] == binding['registration_file_sha256'] and name not in g._FIXTURES,
                  'Original registration or cleanup differs')
        _check_package(binding, closed, folder)
        commit_file = regdir / 'commit-uncertainty.json'
        p.require(closed['commit_uncertainty_sha256'] == (p.digest(commit_file) if commit_file.exists() else None),
                  'Commit acknowledgement history changed')
        dispatches = closed['dispatch_file_sha256']
        p.require({f.name for f in (regdir / 'dispatches').iterdir()} == set(dispatches) and
                  proven._files(regdir / 'dispatches', dispatches) == dispatches and
                  len(dispatches) == closed['observed_inert_requests'], 'Observed send evidence changed')
        with audit.offline(folder / 'archive') as boundaries:
            value = _analysis(binding, folder)
            p.require(value == p.read(folder / 'analysis.json') and value['dispatches'] == len(dispatches), 'Independent saved replay differs')
            for language in ('en', 'zh'):
                p.require((folder / ('ANALYSIS_' + language.upper() + '.md')).read_text() == render(value, language), 'Bilingual saved report differs')
        p.require(boundaries['private_fixture_sql'] == boundaries['network_or_credentials'] == 0 and
                  before == source_profile() and hashes == proven._files(regdir, hashes), 'Reader activated execution or origin changed')
        return value


def compatible_bindings(left, right):
    """Strict pure check; only report()/compare() resolves local provenance."""
    p.require(left['version'] == right['version'] == VERSION and left['producer_sources'] == right['producer_sources'],
              'Cross-version/source comparison forbidden')
    a = left['registration']; b = right['registration']
    for key in ('original_plan', 'original_plan_sha256', 'measurement_sources_sha256', 'mapping_sha256',
                'policy_sha256', 'config', 'implementation_sha256'):
        p.require(a['policy_binding'][key] == b['policy_binding'][key], 'Comparison original source/policy/denominator mismatch')
    for key in g.policy.m.PROTOCOL_FIELDS - {'candidate_model'}:
        p.require(a['policy_binding']['protocol'][key] == b['policy_binding']['protocol'][key], 'Settings/judge/scorer/protocol mismatch')
    for record in (a, b):
        p.require(record['policy_binding']['protocol']['candidate_model'].startswith('fixture-canonical-'),
                  'No real-model compatibility exemption')


def compare(left, right):
    p.require(left != right, 'A run or its copies cannot count as independent models')
    a = report(left); b = report(right)
    bindings = []
    for name in (left, right):
        directory, _ = paths(name)
        binding = p.read(directory / 'binding.json')
        binding['registration'] = p.read(directory / 'generic-registration.json')
        bindings.append(binding)
    compatible_bindings(*bindings)
    config = bindings[0]['registration']['policy_binding']['config']
    return {'version': VERSION, 'fixture_only': True, 'measured_model_scores': False,
            'left_run_id': left, 'right_run_id': right, 'original_floors': config['minimum_each_language'],
            **g.common_subset(a['aggregation']['units'], b['aggregation']['units'], config),
            'real_model_compatibility_verified': False, 'historical_scores_changed': False,
            'comparison_scope': 'two_distinct_locally_registered_inert_runs_common_original_plan'}
