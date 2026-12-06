"""Private persisted coverage bridge for the prospective saved-answer controller.

No production enrollment or live entry. Existing timing, policy, decoder and
comparison sources stay sealed. Profile-only fixtures are never result evidence.
"""
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
import sqlite3
import tempfile

from . import saved_answer_timing_v1 as timing
from . import coverage_policy_v1 as policy
from . import saved_answer_import_v1 as saved
from . import saved_extension_report_v1 as grades
from .finer_pilot_live_v1 import write_new

p = timing.p
VERSION = 'saved-coverage-bridge-v1-offline'
SELF = 'benchmark/partner_beta/saved_coverage_bridge_v1.py'
TRUSTED_FIXTURES = None
PRODUCTION_ENABLED = False


def sources():
    return {**timing.sources(), **policy.sources(), saved.SELF: p.digest(p.ROOT/saved.SELF),
            SELF: p.digest(p.ROOT/SELF)}


def private_root(root):
    root = timing.persisted.canonical_path(str(root))
    base = Path(tempfile.gettempdir()).resolve()
    p.require(root != base and root.is_relative_to(base) and not root.is_relative_to(p.ROOT),
              'Private temporary fixture root only')
    return root


def pin(path):
    return {'path': str(path), 'sha256': p.digest(path),
            'metadata': timing.exact.verify(str(path), timing.exact.capture(path))}


def read_pin(value, root):
    path = timing.persisted.canonical_path(value['path'])
    p.require(path.is_relative_to(root), 'Fixture artifact escaped its root')
    metadata = timing.exact.dumps(value['metadata'])
    timing.exact.verify(str(path), metadata)
    p.require(p.digest(path) == value['sha256'], 'Persisted artifact hash changed')
    result = p.read(path)
    timing.exact.verify(str(path), metadata)
    p.require(p.digest(path) == value['sha256'], 'Persisted artifact changed during read')
    return result


def trusted(run_id):
    if TRUSTED_FIXTURES is None:
        raise PermissionError('No private coverage registration; real lookup denied before I/O')
    p.require(run_id in TRUSTED_FIXTURES, 'Unregistered run; no historical activation')
    value = TRUSTED_FIXTURES[run_id]
    p.require(value['fixture_only'] is True, 'No real enrollment in this bridge')
    private_root(value['root'])
    return value


def profile(model, planned):
    bundle = saved.r.panel()
    original = p.read(p.ROOT/timing.e.PLAN)['import_snapshot']
    settings = saved.expected_candidate_settings(bundle, model)
    protocol = {**original['protocol'], 'candidate_model': model, 'candidate_settings_sha256': p.sha(settings)}
    p.require(original['measurement_sources_sha256'] == p.sha(bundle['source_sha256']) and
              original['mapping_sha256'] == p.sha(saved.partial.dimensions.build_mapping(bundle)), 'Panel source changed')
    bank = {(x['family_id'], x['language']): x for x in original['planned']}
    p.require(all(bank.get((x['family_id'], x['language'])) == x for x in planned), 'Original case/version not in adopted panel')
    saved.comparison_conditions(protocol, protocol, settings, settings, bundle)
    return {'protocol': protocol, 'candidate_settings': settings,
            'measurement_sources_sha256': original['measurement_sources_sha256'],
            'mapping_sha256': original['mapping_sha256'], 'panel_sources_sha256': bundle['source_sha256']}


def coverage_record(run_id, model, planned, *, controller=None):
    pr = profile(model, planned)
    binding = policy.binding_template(run_id, planned, pr['protocol'],
                                      pr['measurement_sources_sha256'], pr['mapping_sha256'])
    return {'version': VERSION, 'fixture_only': True, 'run_id': run_id,
            'kind': 'saved_timing_controller' if controller else 'comparison_profile_only',
            'policy_binding': binding, 'profile': pr, 'controller': controller,
            'implementation_sha256': sources(), 'no_historical_activation': True}


def prepare_fixture(run_id, controller_identity):
    """Create new private files BEFORE claims; never overwrite an enrollment."""
    enrollment = timing.trusted_binding(controller_identity)
    root = private_root(enrollment['fixture_root'])
    record = timing.load_registration(controller_identity)
    p.require(not list(Path(record['storage']['directory']).iterdir()), 'Policy binding must precede every claim/dispatch')
    plan = record['plan']; imported = plan['import_snapshot']
    selected = {(x['cell']['family_id'], x['cell']['language']) for x in imported['candidates']}
    planned = [deepcopy(x) for x in imported['planned'] if (x['family_id'], x['language']) in selected]
    coverage = coverage_record(run_id, imported['protocol']['candidate_model'], planned, controller={
        'plan_sha256': p.sha(plan), 'storage_sha256': p.sha(record['storage']), 'unit_id': run_id,
        'timing_protocol': deepcopy(record['timing_protocol'])})
    path = root/'coverage-registration.json'; write_new(path, coverage)
    record = deepcopy(record); record['unit_id'] = run_id
    record['coverage_bridge'] = {'version': VERSION, 'run_id': run_id,
        'registration_file_sha256': p.digest(path), 'policy_binding_sha256': p.sha(coverage['policy_binding']),
        'implementation_sha256': sources()}
    ready = root/'coverage-controller-ready.json'
    write_new(ready, {'record': record, 'plan_file_sha256': enrollment['plan_sha256']})
    updated = {**deepcopy(enrollment), 'registration_sha256': p.sha(record), 'unit_id': run_id,
               'ready_path': str(ready), 'ready_sha256': p.digest(ready)}
    bridge = {'fixture_only': True, 'root': str(root), 'registration': pin(path),
              'controller_identity': p.sha(record), 'closure': None}
    return {'controller_enrollment': updated, 'bridge_enrollment': bridge, 'record': record}


def prepare_profile_fixture(root, run_id, model, planned):
    """Persist a comparison profile, never a controller claim or scored run."""
    root = private_root(root); path = root/'comparison-profile.json'
    write_new(path, coverage_record(run_id, model, planned))
    return {'fixture_only': True, 'root': str(root), 'registration': pin(path), 'controller_identity': None, 'closure': None}


def load_registration(run_id):
    enrollment = trusted(run_id); root = private_root(enrollment['root'])
    record = read_pin(enrollment['registration'], root)
    binding = record['policy_binding']; model = binding['protocol']['candidate_model']
    p.require(record == coverage_record(run_id, model, binding['original_plan'], controller=record['controller']),
              'Registered policy/settings/panel/source identity changed')
    if record['kind'] == 'saved_timing_controller':
        controller = timing.load_registration(enrollment['controller_identity'])
        link = controller['coverage_bridge']
        p.require(link == {'version': VERSION, 'run_id': run_id,
            'registration_file_sha256': enrollment['registration']['sha256'],
            'policy_binding_sha256': p.sha(binding), 'implementation_sha256': sources()}, 'Controller lacks exact pre-dispatch coverage binding')
        p.require(record['controller'] == {'plan_sha256': p.sha(controller['plan']),
            'storage_sha256': p.sha(controller['storage']), 'unit_id': controller['unit_id'],
            'timing_protocol': controller['timing_protocol']} and controller['unit_id'] == run_id and
            controller['plan']['import_snapshot']['protocol'] == binding['protocol'], 'Controller/run/protocol origin mismatch')
    else:
        p.require(enrollment['controller_identity'] is None and enrollment['closure'] is None, 'Profile-only fixture has no result origin')
    return record


def compatible(left_id, right_id):
    left, right = load_registration(left_id), load_registration(right_id)
    a, b = left['policy_binding'], right['policy_binding']
    for key in ('original_plan', 'original_plan_sha256', 'measurement_sources_sha256', 'mapping_sha256', 'policy_sha256', 'config'):
        p.require(a[key] == b[key], 'Original comparison scope/source/policy mismatch: '+key)
    return saved.comparison_conditions(a['protocol'], b['protocol'], left['profile']['candidate_settings'],
                                      right['profile']['candidate_settings'], saved.r.panel())


def score_records(registration, controller, terminal):
    plan = controller['plan']; imported = plan['import_snapshot']; model = imported['protocol']['candidate_model']
    outcomes, _, safety = grades.accepted_outcomes(plan, terminal)
    bundle = saved.r.panel(); cells, _ = saved.r.schedule(bundle, model)
    card = next(x for x in saved.r.scorecards(cells, outcomes, bundle, model) if x['judge'] == saved.refs.MODEL)
    scores = {(x['family_id'], x['language']): x for x in card['case_cells']}
    candidates = {(x['cell']['family_id'], x['cell']['language'], x['row']['stage']): x for x in imported['candidates']}
    rows = {x['position']: x for x in terminal['snapshot']['requests']}
    jobs = {(x['row']['cell_id'].split('__')[0], x['packet']['language'], x['row']['stage']): (pos, x)
            for pos, x in enumerate(plan['requests'])}
    binding = registration['policy_binding']; records = []
    for planned in binding['original_plan']:
        fid, lang = planned['family_id'], planned['language']; stages = {}; origins = {}
        for stage in policy.m.STAGES:
            pos, job = jobs[fid, lang, stage]; row = rows.get(pos); candidate = candidates.get((fid, lang, stage))
            state = row['state'] if row else 'unreached'
            mapped = {'not_sent': 'not_dispatched', 'reserved': 'unknown', 'dispatched': 'unknown', 'unreached': 'absent_record'}.get(state, state)
            stages[stage] = {'candidate': 'accepted' if candidate else 'absent_record', 'judge': mapped}
            origins[stage] = {'candidate_source_id': candidate['request_identity'] if candidate else None,
                'judge_request_id': job['prospective_request_id'], 'original_judge_state': state,
                'capture_sha256': row['capture']['raw_sha256'] if row and row['capture'] else None,
                'failure': deepcopy(row['failure']) if row else None}
        complete = all(x == 'accepted' for pair in stages.values() for x in pair.values())
        score = scores[fid, lang]['score'] if complete else None
        records.append({**deepcopy(planned), 'protocol': deepcopy(binding['protocol']), 'stages': stages,
            'score': deepcopy(score), 'origin_run_id': registration['run_id'], 'origin_binding_sha256': p.sha(binding),
            'origin_controller_registration_sha256': terminal['snapshot']['unit']['registration_sha256'],
            'stage_origins': origins})
    policy.m.inventory(binding['original_plan'], records, binding['protocol'])
    return {'records': records, 'stage_safety': safety, 'fixture_only': True, 'measured_model_scores': False}


def run_fixture(run_id):
    registration = load_registration(run_id); enrollment = trusted(run_id)
    p.require(registration['kind'] == 'saved_timing_controller' and enrollment['closure'] is None, 'No profile execution/resume')
    rt = timing.Runtime(enrollment['controller_identity']); original_fresh = rt.fresh
    def fresh(*, before_dispatch=True):
        original_fresh(before_dispatch=before_dispatch)
        p.require(load_registration(run_id) == registration, 'Persisted coverage guard changed')
    rt.fresh = fresh  # This private instance only; sealed runtime methods stay unchanged.
    writer = timing.Writer(rt)
    with writer.locked():
        rt.fresh(); rt.store.prepare(); claimed = writer.claim_locked()
        try:
            unit = timing.Unit.create(rt); reason = 'all_planned_completed'
            for pos, job in enumerate(rt.plan['requests']):
                try: row = timing.HTTPAttempt(unit).exchange(rt.identity, rt.uid, pos, 0, {'payload': job['payload']})
                except (ValueError, KeyError, TypeError, OSError): reason = 'boundary_or_transport_stop'; break
                if row['state'] != 'accepted': reason = 'rejected_or_unresolved'; break
            unit.close(reason); snapshot = unit.snapshot()
            with writer.transaction() as db:
                writer.audit(db); writer._transition(db, claimed, 'fixture_completed' if reason == 'all_planned_completed' else 'uncertain',
                    'callback_completed' if reason == 'all_planned_completed' else 'callback_uncertain'); writer.audit(db)
            terminal = {'version': VERSION, 'unit_id': rt.uid, 'test_only': True, 'terminal_reason': reason,
                'snapshot': snapshot, 'store_inodes': deepcopy(rt.store.inodes), 'no_resume': True, 'automatic_successor': False}
            root = private_root(enrollment['root']); path = root/'controller-terminal.json'; write_new(path, terminal)
            # Persist conversation scores once, then authenticate them by replay.
            scored = score_records(registration, rt.record, terminal); score_path = root/'conversation-scores.json'; write_new(score_path, scored)
            closure = {'version': VERSION, 'run_id': run_id, 'registration_sha256': enrollment['registration']['sha256'],
                'controller_registration_sha256': rt.identity, 'policy_binding_sha256': p.sha(registration['policy_binding']),
                'terminal': pin(path), 'scores': pin(score_path),
                'journal_sha256': {name: p.digest(rt.store.directory/name) for name in rt.store.inodes}}
            close_path = root/'coverage-result-origin.json'; write_new(close_path, closure); enrollment['closure'] = pin(close_path)
            return load_report(run_id)
        except BaseException:
            try:
                with writer.transaction() as db:
                    _, rows = writer.audit(db)
                    if rows[rt.uid]['state'] == 'claimed': writer._transition(db, rows[rt.uid], 'uncertain', 'callback_uncertain')
            except BaseException: pass
            raise ValueError('Bridge stopped; preserve private journal and consumed claim, no retry') from None
        finally: rt.active = False


def load_report(run_id):
    registration = load_registration(run_id); enrollment = trusted(run_id); root = private_root(enrollment['root'])
    p.require(registration['kind'] == 'saved_timing_controller' and enrollment['closure'] is not None, 'No authenticated controller result')
    closure = read_pin(enrollment['closure'], root); binding = registration['policy_binding']
    p.require(closure['version'] == VERSION and closure['run_id'] == run_id and
        closure['registration_sha256'] == enrollment['registration']['sha256'] and
        closure['controller_registration_sha256'] == enrollment['controller_identity'] and
        closure['policy_binding_sha256'] == p.sha(binding), 'Wrong result origin')
    terminal = read_pin(closure['terminal'], root); stored = read_pin(closure['scores'], root)
    controller = timing.load_registration(enrollment['controller_identity'])
    store = timing.old.Store(controller, replay_inodes=terminal['store_inodes'])
    p.require(closure['journal_sha256'] == {name: p.digest(store.directory/name) for name in store.inodes}, 'Closed journal bytes changed')
    with sqlite3.connect(store.path.as_uri()+'?mode=ro&immutable=1', uri=True) as db:
        db.row_factory = sqlite3.Row
        _, claims = timing.old.atomic.AdmissionWriter.audit(SimpleNamespace(store=store), db)
    p.require(len(claims) == 1 and claims[run_id]['state'] in ('fixture_completed', 'uncertain') and
              claims[run_id]['reserve'] == timing.OUTER, 'Original retained private claim required')
    rt = SimpleNamespace(record=controller, identity=enrollment['controller_identity'], uid=run_id, store=store,
        path=store.directory/'judge-execution.sqlite', plan=controller['plan'], inode=store.inodes['judge-execution.sqlite'],
        outer=timing.OUTER, outer_total=timing.BASE+timing.OUTER, deadline=datetime.fromisoformat(controller['authorization']['valid_until']))
    rt.storage_guard = lambda: timing.old.Runtime.storage_guard(rt)
    snapshot = timing.Unit(rt).snapshot()
    p.require(snapshot['unit']['closed'] is True and snapshot == terminal['snapshot'] and terminal['test_only'] is True
              and terminal['unit_id'] == run_id, 'Active/foreign/inconsistent result')
    p.require(stored == score_records(registration, controller, terminal), 'Stored score or stage origin differs from raw journal')
    units = policy.m.inventory(binding['original_plan'], stored['records'], binding['protocol'])
    counts = {state: sum(x['state'] == state for x in snapshot['requests']) for state in
              ('accepted', 'rejected', 'unknown', 'not_sent', 'reserved', 'dispatched')}
    counts['unreached'] = snapshot['planned']-len(snapshot['requests'])
    return {'version': VERSION, 'policy_version': policy.VERSION, 'policy_sha256': policy.POLICY_SHA256,
        'fixture_only': True, 'measured_model_scores': False, 'run_id': run_id, 'binding_sha256': p.sha(binding),
        'result_origin_sha256': enrollment['closure']['sha256'], 'controller_registration_sha256': enrollment['controller_identity'],
        'protocol': binding['protocol'], 'profile': registration['profile'], 'request_counts': counts,
        'stage_records': stored['records'], 'stage_safety': stored['stage_safety'],
        'actual_current_budget_claimed': False, **policy.aggregate(units, binding['config'])}


def compare(left_id, right_id):
    conditions = compatible(left_id, right_id)
    left, right = load_report(left_id), load_report(right_id)
    binding = load_registration(left_id)['policy_binding']
    common = {(a['family_id'], a['language']) for a, b in zip(left['units'], right['units']) if a['complete'] and b['complete']}
    def subset(report):
        units = deepcopy(report['units'])
        for unit in units:
            if (unit['family_id'], unit['language']) not in common:
                unit.update(complete=False, score=None, reasons=['not_in_common_complete_subset'])
        return policy.aggregate(units, binding['config'])
    a, b = subset(left), subset(right)
    return {'version': VERSION, 'fixture_only': True, 'measured_model_scores': False, 'comparison_conditions': conditions,
        'left_original': left, 'right_original': right, 'left_common': a, 'right_common': b,
        'planned': len(binding['original_plan']), 'common_complete': len(common),
        'left_unmatched_complete': left['complete']-len(common), 'right_unmatched_complete': right['complete']-len(common),
        'comparison_numeric_eligible': a['overall_eligible'] and b['overall_eligible'],
        'overall_difference': policy.difference(a['overall'], b['overall']),
        'category_differences': {cat: policy.difference(a['categories'][cat]['value'], b['categories'][cat]['value']) for cat in policy.m.CATEGORIES},
        'missing_is_not_zero': True, 'selection_is_not_delivery_failure': True, 'ranking': None}


def run_authorized(*args, **kwargs):
    raise PermissionError('Coverage bridge is offline only; no real enrollment, credentials or dispatch')
