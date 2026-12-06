"""Additive, fixture-only coverage binding for the current atomic operator.

The existing manifest, SQL schemas, controller, codecs and scorer are unchanged.
An authenticated sidecar is saved before admission, checked by the existing
runtime admission seam, and joined to exact request identities at closed replay.
This is not a production enrollment or an alternative provider adapter.
"""
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path
import shutil
import tempfile
import threading

from . import atomic_operator_v1 as operator
from . import archived_operator_report_v1 as archive
from . import coverage_policy_v1 as policy
from . import saved_answer_import_v1 as saved
from .saved_coverage_bridge_v1 import pin, read_pin, private_root
from .finer_pilot_live_v1 import write_new

p = archive.p.r
require = p.require
VERSION = 'generic-coverage-v1-offline'
SELF = 'benchmark/partner_beta/generic_coverage_v1.py'
PRODUCTION_ENABLED = False
_FIXTURES = {}


def sources():
    return {**archive.source_hashes(), **policy.sources(),
            **{name: p.digest(p.ROOT/name) for name in
               (SELF, saved.SELF, 'benchmark/partner_beta/archived_operator_report_v1.py',
                'benchmark/partner_beta/saved_coverage_bridge_v1.py')}}


def resolve(run_id):
    # No caller JSON, path, settings or paid authority can enable this registry.
    if run_id not in _FIXTURES:
        raise PermissionError('No active private generic fixture; real/old-run lookup denied before I/O')
    return _FIXTURES[run_id]


def plan_binding(run_id, manifest):
    bundle = p.panel()
    _, _, _, protocol, planned = archive.p.identities(bundle, manifest['config']['adapter']['model'])
    protocol = dict(protocol, candidate_settings_sha256=p.sha({k: v for k, v in
        manifest['config']['adapter'].items() if k != 'model'}))
    return policy.binding_template(run_id, planned, protocol, p.sha(bundle['source_sha256']),
                                   p.sha(archive.p.dimensions.build_mapping(bundle)))


def load_registration(run_id):
    entry = resolve(run_id)
    record = read_pin(entry['registration'], private_root(entry['root']))
    require(record['implementation_sha256'] == sources(), 'Generic policy/source drift')
    require(record['policy_binding'] == plan_binding(run_id, record['manifest']), 'Policy/plan/settings drift')
    require(record['manifest_sha256'] == p.sha(record['manifest']) == entry['intent_digest']
            and record['store_key'] == entry['store_key'] and record['unit_id'] == run_id,
            'Run/storage/original manifest binding changed')
    require(record['stage_origins'] == stage_origins(record), 'Candidate/judge origin plan changed')
    return record


def stage_origins(record):
    return {row['id']: {'run_id': record['unit_id'], 'policy_binding_sha256': p.sha(record['policy_binding']),
        'original_plan_sha256': record['policy_binding']['original_plan_sha256'],
        'manifest_sha256': record['manifest_sha256'], 'implementation_sha256': p.sha(record['implementation_sha256']),
        'slot': slot, 'kind': row['kind'], 'stage': row['stage'], 'cell_id': row['cell_id'],
        'logical_id': operator.p.logical_id(row['id'])}
        for slot, row in enumerate(record['manifest']['rows'])}


@contextmanager
def fixture_enrollment(reader, clock, config, run_id):
    """New isolated enrollment only; fictional candidate enforced by atomic core.

    Memory trust expires at context exit. Persisted artifacts are audit output,
    never a capability to reopen or rebind a run. Historical accounting remains
    explicitly simulated; callers separately verify current actual liabilities.
    """
    require(run_id not in _FIXTURES, 'Duplicate active fixture identity')
    with tempfile.TemporaryDirectory(prefix='clinreason-generic-coverage-') as folder:
        root = private_root(Path(folder).resolve())
        with operator.fixture_enrollment(reader, clock, config) as (resolver, runtime):
            require(not runtime.path.exists(), 'Policy registration must precede execution storage')
            empty = operator.atomic.AdmissionWriter(runtime.store, reader, clock).recover()
            require(empty['claims'] == 0, 'Policy registration cannot adopt existing claims')
            manifest = deepcopy(runtime.manifest)
            record = {'version': VERSION, 'fixture_only': True, 'unit_id': run_id,
                'manifest': manifest, 'manifest_sha256': runtime.digest, 'store_key': runtime.store.key,
                'policy_binding': plan_binding(run_id, manifest), 'implementation_sha256': sources(),
                'pre_admission_claims': 0, 'historical_rebind': False}
            record['stage_origins'] = stage_origins(record)
            path = root/'registration.json'; write_new(path, record)
            entry = {'root': str(root), 'registration': pin(path), 'intent_digest': runtime.digest,
                     'store_key': runtime.store.key, 'resolver': resolver, 'runtime': runtime,
                     'lock': threading.Lock(), 'entered': False, 'closure': None}
            _FIXTURES[run_id] = entry
            original = runtime.admit
            def admit(m=None):
                original(m)
                # Existing guards run first, before every claim/credential/dispatch.
                value = read_pin(entry['registration'], root)
                require(value == record and value['implementation_sha256'] == sources(), 'Pre-dispatch policy/source drift')
                require(runtime.digest == value['manifest_sha256'] and runtime.manifest == value['manifest'],
                        'Runtime not the originally registered candidate/judge plan')
            runtime.admit = admit
            try:
                load_registration(run_id)
                yield entry
            finally:
                runtime.admit = original
                _FIXTURES.pop(run_id, None)


def result_material(record, replay):
    require(replay['archive']['closed_unit_replay'], 'Active checkpoint is not final coverage evidence')
    binding = record['policy_binding']
    for key, expected in (('planned', binding['original_plan']), ('protocol', binding['protocol']),
                         ('measurement_sources_sha256', binding['measurement_sources_sha256']),
                         ('mapping_sha256', binding['mapping_sha256'])):
        require(replay[key] == expected, 'Archived result protocol/source/plan changed: '+key)
    origins = []
    for row in replay['request_outcomes']:
        origin = record['stage_origins'][row['row']['id']]
        require(record['manifest']['rows'][origin['slot']] == row['row'], 'Result row not in original stage plan')
        origins.append({'origin': deepcopy(origin), 'state': row['state'], 'journal_state': row['journal_state'],
                        'attempts': deepcopy(row['attempts']), 'provenance': deepcopy(row['provenance'])})
    records = [{**deepcopy(row), 'origin_run_id': record['unit_id'],
                'origin_binding_sha256': p.sha(binding)} for row in replay['comparison_records']]
    return {'run_id': record['unit_id'], 'binding_sha256': p.sha(binding),
            'archive_reference_sha256': p.sha(replay['archive']['reference']),
            'canonical_scorecard': replay['canonical_scorecard'], 'records': records, 'stage_results': origins}


def run_fixture(run_id, *, faults=None, fault=None):
    entry = resolve(run_id)
    require(entry['lock'].acquire(blocking=False), 'Concurrent fixture execution denied')
    try:
        require(not entry['entered'], 'Consumed fixture never resumed or resent')
        record = load_registration(run_id)
        entry['entered'] = True  # Even a failed admission cannot auto-retry here.
        raw = operator.run_authorized(entry['intent_digest'], run_id, resolver=entry['resolver'], faults=faults, fault=fault)
        load_registration(run_id)
        root = private_root(entry['root']); folder = root/'archive'; folder.mkdir(mode=0o700)
        runtime = entry['runtime']
        shutil.copyfile(runtime.store.path, folder/'admission.sqlite')
        shutil.copyfile(runtime.path, folder/'execution.sqlite')
        for name, value in (('manifest.json', runtime.manifest), ('evidence-binding.json', runtime.binding), ('report.json', raw)):
            write_new(folder/name, value)
        ref = {'version': archive.VERSION, 'fixture_only': True, 'directory': str(folder),
               'artifact_sha256': {f.name: p.digest(f) for f in folder.iterdir()}, 'source_sha256': archive.source_hashes(),
               'origin': {'kind': 'fresh_generic_atomic_controller', 'registration_sha256': entry['registration']['sha256']}}
        replay = archive.report_archive(ref)
        material = result_material(record, replay)
        write_new(root/'stored-scores.json', material)
        closure = {'registration_sha256': entry['registration']['sha256'], 'archive': ref,
                   'stored_scores': pin(root/'stored-scores.json'), 'terminal_reason': raw['terminal_reason'],
                   'fixture_historical_simulation_only': {'baseline_usd': raw['budget']['baseline_usd'],
                       'simulated_total_usd': raw['simulated_total_usd'], 'not_current_project_budget': True}}
        write_new(root/'closure.json', closure); entry['closure'] = pin(root/'closure.json')
        return report(run_id)
    finally:
        entry['lock'].release()


def report(run_id):
    record = load_registration(run_id); entry = resolve(run_id); root = private_root(entry['root'])
    require(entry['closure'] is not None, 'No authenticated closed scores yet')
    closed = read_pin(entry['closure'], root)
    require(closed['registration_sha256'] == entry['registration']['sha256'], 'Closure adopted another run')
    ref = closed['archive']; manifest = p.read(Path(ref['directory'])/'manifest.json')
    require(manifest == record['manifest'], 'Archived manifest not registered before dispatch')
    replay = archive.report_archive(ref)
    material = read_pin(closed['stored_scores'], root)
    require(material == result_material(record, replay), 'Stored score/result origin differs from closed journal replay')
    binding = record['policy_binding']
    units = policy.m.inventory(binding['original_plan'], material['records'], binding['protocol'])
    return {'version': VERSION, 'fixture_only': True, 'measured_model_scores': False,
        'run_id': run_id, 'policy_adopted_for_this_fixture': True, 'policy_sha256': policy.POLICY_SHA256,
        'binding_sha256': p.sha(binding), 'binding': deepcopy(binding), 'floors': binding['config']['minimum_each_language'],
        **policy.aggregate(units, binding['config']), 'canonical_scorecard': replay['canonical_scorecard'],
        'stage_results': material['stage_results'], 'criterion_diagnostic': replay['mapping_diagnostic'],
        'stage_safety': replay['stage_safety'], 'terminal_reason': closed['terminal_reason'],
        'archive': replay['archive'], 'registration_sha256': entry['registration']['sha256'],
        'stored_scores_sha256': closed['stored_scores']['sha256'],
        'historical_fixture_accounting': closed['fixture_historical_simulation_only'],
        'current_budget': None, 'provider_calls': 0, 'production_enabled': False,
        'partner_endpoint_verified': False, 'old_measured_scores_reinterpreted': False}


def common_subset(left, right, config):
    """Pure arithmetic; caller must authenticate protocol and original plan first."""
    require([(r['family_id'], r['language']) for r in left] == [(r['family_id'], r['language']) for r in right],
            'Common subset cannot shrink or reorder original plan')
    common = {(a['family_id'], a['language']) for a, b in zip(left, right) if a['complete'] and b['complete']}
    def select(units):
        units = deepcopy(units)
        for row in units:
            if (row['family_id'], row['language']) not in common:
                row.update(complete=False, score=None, reasons=['not_in_common_complete_subset'])
        return policy.aggregate(units, config)
    a, b = select(left), select(right)
    return {'common_complete': len(common), 'planned': len(left), 'left': a, 'right': b,
            'comparison_eligible': a['overall_eligible'] and b['overall_eligible'],
            'overall_difference': policy.difference(a['overall'], b['overall']),
            'category_differences': {cat: policy.difference(a['categories'][cat]['value'], b['categories'][cat]['value'])
                                     for cat in policy.m.CATEGORIES}, 'ranking': None}


def compare_fixtures(left_id, right_id):
    left, right = report(left_id), report(right_id)
    a, b = left['binding'], right['binding']
    for key in ('original_plan', 'original_plan_sha256', 'measurement_sources_sha256', 'mapping_sha256', 'config', 'policy_sha256'):
        require(a[key] == b[key], 'Exact comparison scope/source mismatch: '+key)
    # Fictional generic adapters only. This is NOT a real-model compatibility
    # exemption; the gate rejects Gemini/MiniMax/unknown real names at enrollment.
    for key in policy.m.PROTOCOL_FIELDS - {'candidate_model'}:
        require(a['protocol'][key] == b['protocol'][key], 'Generic fixture settings/judge/scorer mismatch')
    return {'fixture_only': True, 'real_model_compatibility_verified': False,
            **common_subset(left['units'], right['units'], a['config'])}


def adopted_model_conditions(left, right, left_settings, right_settings, bundle):
    """Keep the established real model-specific rule; no dispatch or fake equality."""
    require(bundle['source_sha256'] == p.panel()['source_sha256'], 'Adopted panel/source mismatch')
    return saved.comparison_conditions(left, right, left_settings, right_settings, bundle)
