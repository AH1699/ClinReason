"""Authenticated saved Gemini answers and prospective v2 comparison, offline only.

This is not a transport, enrollment or journal writer. Historical scores never
become new-contract judgments. The older fixture adapter and matcher are intact.
"""
from contextlib import ExitStack, contextmanager
from copy import deepcopy
import hashlib
from unittest.mock import patch

from . import partial_outcomes_v1 as partial
from .partner_liability_binding_v1 import DiskEvidence
from scripts import coverage_history_s97a as history

r = partial.r
refs = partial.refs
require = r.require
VERSION = 'saved-answer-import-v1-offline'
SELF = 'benchmark/partner_beta/saved_answer_import_v1.py'
PRIOR = 'data/audit/failure_phase_v1_verified.json'
PRIOR_SHA = '9df2c0a14112939868267fb71941d43c8212acc84bde64612f6472ca21cb9e32'
SOURCES = 'config/saved_answer_import_v1_sources.json'
SOURCES_SHA = '00a7f4d3a74dc88440005cb5b586ea3c460640e3cf5674b93592adfd2284dec4'
MODEL = 'gemini-3.5-flash-lite'
MODELS = {MODEL: 'gemini', 'MiniMax-M3': 'minimax', 'MiniMax-M3.1-Flash': 'minimax'}
HISTORY = 'data/audit/s97a_history_addendum.json'
S99 = 'data/audit/s99_reporting_compatibility_v1.json'
CONDITIONS = 's99-model-specific-candidates-exact-v2-judge-v1'
PRODUCTION_ENABLED = False


@contextmanager
def offline_only():
    def forbidden(*args, **kwargs):
        raise AssertionError('Saved-answer import forbids network, credentials, ledgers and activation')
    with ExitStack() as guards:
        for target in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection',
                       'benchmark.local_settings.read_setting', 'sqlite3.connect',
                       'benchmark.partner_beta.finer_production_v2.run_authorized'):
            guards.enter_context(patch(target, side_effect=forbidden))
        yield


def preservation():
    require(r.digest(r.ROOT/PRIOR) == PRIOR_SHA, 'Prior receipt changed')
    prior = r.read(r.ROOT/PRIOR)
    pins = {**prior['protected_sha256'], **prior['artifact_sha256'], PRIOR: PRIOR_SHA}
    for path, sha in pins.items():
        require(r.digest(r.ROOT/path) == sha, 'Preserved history changed: '+path)
    ledgers = {p: r.digest(r.ROOT/p) for p in DiskEvidence().ledgers()}
    require(ledgers == prior['actual_ledger_inventory_sha256'], 'Actual ledger inventory changed')
    return {'protected_sha256': pins, 'actual_ledger_inventory_sha256': ledgers,
            'budget': deepcopy(prior['budget']), 'canonical': deepcopy(prior['canonical_unchanged'])}


def source_binding():
    require(r.digest(r.ROOT/SOURCES) == SOURCES_SHA, 'Import source binding changed')
    source = r.read(r.ROOT/SOURCES)
    require(source['candidate_model'] == MODEL and len(source['pairs']) == 6, 'Exact import scope required')
    for path, sha in source['file_sha256'].items():
        require(r.digest(r.ROOT/path) == sha, 'Import source bytes changed: '+path)
    return source


def _read_event(source, event):
    prefix = source['source_run']+'/events/'+event+'/'
    files = {p[len(prefix):]: (r.ROOT/p).read_bytes()
             for p in source['file_sha256'] if p.startswith(prefix)}
    require(len(files) == 10, 'Exact saved event files required')
    return files


def _json(raw):
    return partial.adapter.strict_json(raw, 2097152)


def _hash(raw):
    return hashlib.sha256(raw).hexdigest()


def candidate_settings(ctx):
    """Keep each real wire shape. No model relabeling or cross-provider equality."""
    require(ctx['model'] in MODELS and ctx['provider'] == MODELS[ctx['model']], 'Unsupported real candidate identity')
    payload = ctx['payload']
    require(payload['model'] == ctx['model'], 'Candidate model/payload mismatch')
    if ctx['provider'] == 'gemini':
        require('input' in payload and 'messages' not in payload, 'Gemini needs Interactions')
        return {'provider': 'gemini', 'wire': 'interactions',
                'generation': {k: deepcopy(v) for k, v in payload.items()
                               if k not in ('model', 'input', 'system_instruction')},
                'instruction_sha256': r.sha(payload['system_instruction'])}
    require('messages' in payload and 'input' not in payload, 'MiniMax needs chat completions')
    return partial.settings(ctx, 'candidate')


def expected_candidate_settings(bundle, model):
    require(model in MODELS, 'No fixture model or unknown identity in measured route')
    cells, rows = r.schedule(bundle, model)
    b = deepcopy(bundle); b['models'][model] = {'provider': MODELS[model]}
    ctx = r.wire.context(r.ROOT, b, cells, rows[0], {})
    return candidate_settings(ctx)


def _verify_event(files, trace, expected_context, expected_row):
    """Pure lower seam; callers authenticate file inventory before using it."""
    reservation = _json(files['reservation.json']); result = _json(files['result.json'])
    require(_hash(files['reservation.json']) == trace['reservation_sha256'] and
            _hash(files['result.json']) == trace['settlement_sha256'], 'Historical trace binding changed')
    require(reservation['simulation_only'] is False and reservation['job_attempt'] == 1 and
            reservation['row'] == expected_row, 'Wrong/fixture candidate reservation or dependency')
    require(result['outcome'] == {'status': 'accepted', 'category': 'accepted'} and
            trace['outcome'] == result['outcome'], 'Unknown/rejected requests cannot supply saved answers')
    require(set(result['capture_hashes']) == {p[len('transport/'):] for p in files if p.startswith('transport/')},
            'Missing/extra capture binding')
    for name, sha in result['capture_hashes'].items():
        require(_hash(files['transport/'+name]) == sha, 'Capture file changed')
    payload_bytes = files['payload.json']; payload = _json(payload_bytes)
    require(payload_bytes == files['transport/0001.payload.json'], 'Transport bytes differ')
    require(_hash(payload_bytes) == reservation['payload_sha256'] == trace['payload_file_sha256'],
            'Reservation binds file bytes, not canonical JSON')
    require(payload == expected_context['payload'] and
            history.sha(expected_context) == reservation['context_sha256'] == trace['context_sha256'],
            'Historical initial/update request context changed')
    require(history.sha(history.prior.settings_profile(payload)) == trace['settings_sha256'] and
            trace['historical_request_binding'] == 'verified' and trace['candidate_text_raw_verified'] is True,
            'Historical settings/visible-text authentication missing')
    capture = _json(files['transport/0001.capture.json'])
    attempt = _json(files['transport/0001.attempt.json']); run = _json(files['transport/run.json'])
    raw_bytes = files['transport/0001.raw.bin']; accepted = _json(files['transport/0001.accepted.json'])
    require(capture['body_eof'] is True and capture['status'] == 200 and capture['mode'] == 'live'
            and capture['fixture_only'] is False and capture['delivery'] == 'response_received', 'Complete real HTTP200 required')
    require(capture['bytes_saved'] == len(raw_bytes) and capture['body_sha256'] == _hash(raw_bytes)
            == accepted['raw_sha256'] == trace['raw_reply_sha256'], 'Raw capture bytes/hash mismatch')
    require(attempt['fixture_only'] is False and attempt['provider'] == 'gemini' and attempt['model'] == MODEL
            and attempt['sequence'] == 1 and attempt['payload_sha256'] == _hash(payload_bytes), 'Transport identity changed')
    require(run['mode'] == 'live' and run['costs_are_simulated'] is False and run['max_attempts'] == 1
            and run['resume_allowed'] is False and run['automatic_retries'] == attempt['automatic_retries'] == 0
            and run['protocol_sha256'] == attempt['protocol_sha256'], 'Historical transport contract changed')
    raw = _json(raw_bytes)
    answer = r.wire.workflow.decode_candidate(raw, 'gemini', MODEL)
    require(answer == accepted['result'] and history.sha(answer) == trace['accepted_result_sha256']
            and _hash(files['transport/0001.accepted.json']) == trace['accepted_file_sha256'], 'Visible answer differs from raw source')
    return {'context': deepcopy(expected_context), 'result': answer,
            'request_identity': trace['event']+'#'+str(reservation['cumulative_sequence']),
            'historical_state': 'accepted_consumed', 'resend_permitted': False,
            'candidate_settings': candidate_settings(expected_context),
            'source': {'event': trace['event'], 'job_id': expected_row['id'], 'stage': expected_row['stage'],
                       'reserved_payload_file_sha256': _hash(payload_bytes),
                       'payload_canonical_sha256': history.sha(payload),
                       'context_sha256': history.sha(expected_context),
                       'raw_sha256': _hash(raw_bytes), 'raw_bytes': len(raw_bytes), 'http_status': 200, 'body_eof': True,
                       'accepted_answer_sha256': history.sha(answer), 'trace': deepcopy(trace),
                       'file_sha256': {trace['event']+'/'+p: _hash(b) for p, b in files.items()}}}


def _protocol(bundle, model, candidate, judges):
    profile = candidate_settings(candidate)
    require(profile == expected_candidate_settings(bundle, model), 'Model-specific adopted settings mismatch')
    return {'version': refs.VERSION, 'candidate_model': model, 'judge': refs.MODEL,
            'candidate_settings_sha256': r.sha(profile),
            'judge_settings_sha256': r.sha({s: partial.settings(judges[s], 'judge') for s in r.STAGES}),
            'scorer_sha256': r.sha({p: r.digest(r.ROOT/p) for p in
                ('benchmark/scoring_s36.py', 'scripts/beta_report_s99.py', 'benchmark/partner_beta/runner.py')})}


def comparison_conditions(left, right, left_settings, right_settings, bundle):
    """New explicit model-specific rule, not a weakened version of the old matcher."""
    require(set(left) == set(right) == partial.missing.PROTOCOL_FIELDS, 'Exact protocol fields required')
    require(left['version'] == right['version'] == refs.VERSION and left['judge'] == right['judge'] == refs.MODEL,
            'Exact v2 judge contract required')
    for key in ('judge_settings_sha256', 'scorer_sha256'):
        require(left[key] == right[key], 'Measurement settings differ: '+key)
    for protocol, settings in ((left, left_settings), (right, right_settings)):
        require(settings == expected_candidate_settings(bundle, protocol['candidate_model']) and
                r.sha(settings) == protocol['candidate_settings_sha256'], 'Candidate settings do not match its real model')
    return {'version': CONDITIONS, 'source': r.reporting.CONTRACT,
            'source_sha256': r.digest(r.ROOT/r.reporting.CONTRACT),
            'model_specific_candidate_settings_compatible': True,
            'candidate_settings_identical': left['candidate_settings_sha256'] == right['candidate_settings_sha256'],
            'exact_judge_settings_and_scorer': True, 'old_matcher_unchanged': True,
            'design_compatibility_only': True, 'numeric_comparison_eligible': False}


def check_unconsumed(prospective_ids, recorded_states):
    """Offline precondition test only, not an atomic claim or dispatch permission."""
    require(len(prospective_ids) == len(set(prospective_ids)), 'Duplicate prospective request')
    require(not set(prospective_ids) & set(recorded_states), 'Consumed/uncertain identity cannot be reused')
    return {'no_overlap': True, 'atomic_claim_verified': False, 'dispatch_permitted': False}


def load_saved():
    before = preservation(); source = source_binding(); bundle = r.panel()
    addendum = r.read(r.ROOT/HISTORY)
    traces = {t['event']: t for t in addendum['histories']['S83']['request_traces']}
    report = r.read(r.ROOT/history.prior.OLD_REPORT)
    historical = history.make_context_reader(r.ROOT, 'S83', report)
    source_report = r.read(r.ROOT/source['source_run']/'report.json')
    require(source_report['terminal'] is not None and source_report['in_flight'] is False
            and source_report['simulation_only'] is False and source_report['mode'] == 'live', 'Closed real source required')
    b = deepcopy(bundle); b['models'][MODEL] = {'provider': 'gemini'}
    cells, scheduled = r.schedule(b, MODEL)
    materials = []; requests = []; seen = set(); row_by_id = {x['id']: x for x in scheduled}
    for fid, language, first, update in source['pairs']:
        cid = '__'.join((fid, language, MODEL)); answers = {}; dependency_sources = []
        require(cid in cells, 'Case outside adopted panel')
        history_row = next(x for x in addendum['histories']['S83']['records'] if x['cell_id'] == cid)
        for stage, event in zip(r.STAGES, (first, update)):
            path = source['source_run']+'/events/'+event
            trace = traces[path]; row = row_by_id[f'candidate__{cid}__{stage}']
            old_row = {k: deepcopy(v) for k, v in row.items() if k != 'model'}
            require(history_row['candidate_stages'][stage]['accepted'] is True and
                    history_row['candidate_stages'][stage]['attempted_events'] == [path] and
                    trace['job_id'] == row['id'] and trace['cell_id'] == cid and trace['stage'] == stage
                    and trace['kind'] == 'candidate', 'Wrong/duplicate historical membership')
            original_ctx = historical.context(old_row)
            target_ctx = r.wire.context(r.ROOT, b, cells, row, answers)
            require(original_ctx == target_ctx, 'Historical context is incompatible with adopted candidate conditions')
            material = _verify_event(_read_event(source, event), trace, original_ctx, old_row)
            require(material['request_identity'] not in seen, 'Duplicate consumed source identity')
            seen.add(material['request_identity']); material.update(row=deepcopy(row), cell=deepcopy(cells[cid]),
                dependency_source_identities=deepcopy(dependency_sources))
            require(material['candidate_settings'] == expected_candidate_settings(b, MODEL), 'Per-stage candidate settings drift')
            materials.append(material); answers[stage] = material['result']['text']
            dependency_sources.append(material['request_identity'])
            historical.contexts[row['id']] = original_ctx
            historical.outcomes[row['id']] = {'status': 'accepted', 'category': 'accepted'}
            cell = historical.cells[cid]
            historical.answers[row['id']] = {'answer': material['result'], 'binding': {
                'cell_id': cid, 'stage': stage, **cell['candidate'],
                'case_content_hash': history.prior.standalone.variant_hash(historical.catalog[fid]['family'], language),
                'answer_sha256': history.sha(material['result']), 'payload_sha256': history.sha(original_ctx['payload'])}}
            judge_row = row_by_id[f'judge_first__{cid}__{stage}__{refs.MODEL}']
            packet = r.wire.candidate_packet(b, cells[cid], stage, answers)
            ctx = {'provider': 'gemini', 'model': refs.MODEL, 'packet': packet, 'payload': refs.payload(r.ROOT, packet)}
            require(len(r.wire.guard._json_bytes(ctx['payload'])) <= 65536, 'New judge payload exceeds existing byte guard')
            identity = r.sha({'version': VERSION, 'candidate_sources': dependency_sources,
                              'payload_sha256': r.sha(ctx['payload']), 'contract': refs.VERSION})
            requests.append({'prospective_id': 'new-v2-judge__'+identity, 'row': judge_row,
                'candidate_source_identities': deepcopy(dependency_sources), 'context': ctx,
                'payload_sha256': r.sha(ctx['payload']), 'packet_sha256': r.sha(packet),
                'state': 'prospective_not_dispatched', 'measured_judgment': None, 'dispatch_authorized': False})
    require(len(materials) == len(seen) == len(requests) == 12, 'Exact twelve saved answers/new requests required')
    check_unconsumed([x['prospective_id'] for x in requests], seen)
    first = materials[0]; judge_contexts = {x['row']['stage']: x['context'] for x in requests[:2]}
    protocol = _protocol(b, MODEL, first['context'], judge_contexts)
    for request in requests:
        stage = request['row']['stage']
        require(partial.settings(request['context'], 'judge') == partial.settings(judge_contexts[stage], 'judge'),
                'Exact per-stage judge settings required')
    planned = [{'family_id': c['family_id'], 'language': c['language'], 'category': b['catalog'][c['family_id']]['category'],
                'case_hash': r.sha({'family': b['catalog'][c['family_id']]['family'], 'anchors': b['catalog'][c['family_id']]['anchors'],
                    'language': c['language'], 'source': b['catalog'][c['family_id']]['source_binding']})} for c in cells.values()]
    result = {'version': VERSION, 'fixture_only': False, 'evidence_mode': 'real_saved_candidates_prospective_v2_judgments',
        'source_binding_sha256': SOURCES_SHA, 'implementation_sha256': r.digest(r.ROOT/SELF),
        'protocol': protocol, 'candidate_settings': first['candidate_settings'], 'planned': planned,
        'mapping_sha256': r.sha(partial.dimensions.build_mapping(b)),
        'measurement_sources_sha256': r.sha(b['source_sha256']), 'candidates': materials, 'prospective_judges': requests,
        'budget': before['budget'], 'new_calls': 0, 'new_reservations': 0, 'production_enabled': False}
    require(preservation() == before and source_binding() == source, 'Source/history changed while importing')
    return result


def _report(snapshot, baseline):
    bundle = r.panel()
    require(snapshot['fixture_only'] is False and baseline['fixture_only'] is False, 'No fixtures in measured comparison')
    for key in ('planned', 'measurement_sources_sha256', 'mapping_sha256'):
        require(snapshot[key] == baseline[key], 'Panel/source/mapping differs: '+key)
    compatibility = comparison_conditions(baseline['protocol'], snapshot['protocol'],
        expected_candidate_settings(bundle, baseline['protocol']['candidate_model']), snapshot['candidate_settings'], bundle)
    s99 = r.read(r.ROOT/S99); selected = []; keys = set()
    for material in snapshot['candidates']:
        cell = material['cell']; key = (cell['family_id'], cell['language'])
        if key in keys: continue
        keys.add(key)
        old = next(x for x in s99['cells'] if (x['family_id'], x['language'], x['candidate_model'], x['judge']) == (*key, MODEL, refs.MODEL))
        require(old['eligible'] is True and old['selected_source'] == 'S83', 'Saved S99 selection changed')
        other = next(x for x in baseline['comparison_records'] if (x['family_id'], x['language']) == key)
        require(other['case_hash'] == next(x['case_hash'] for x in snapshot['planned'] if (x['family_id'], x['language']) == key), 'Slice case mismatch')
        selected.append({'family_id': key[0], 'language': key[1], 'category': old['category'],
            'historical_s99': {'score': deepcopy(old['score']), 'protocol': 'historical_S65_not_primary_v2',
                'source': S99, 'source_pointer': '/cells/'+str(s99['cells'].index(old)),
                'original_score_pointer': old['selected_source_pointer'], 'eligible_only_under_original_S99': True},
            'baseline_primary_v2_score': deepcopy(other['score']),
            'imported_primary_v2_score': None, 'new_primary_v2_judgments': 0,
            'comparison_difference': None, 'comparison_status': 'awaiting_new_v2_judgments'})
    mapping = partial.dimensions.build_mapping(bundle)
    selected_criteria = sum((x['family_id'], lang) in keys for x in mapping['criteria'] for lang in ('en', 'zh-Hans'))
    return {'version': VERSION, 'fixture_only': False, 'snapshot_sha256': r.sha(snapshot),
        'source_binding_sha256': SOURCES_SHA, 'protocol': snapshot['protocol'], 'comparison_conditions': compatibility,
        'full_denominators': {'families': 34, 'conversations': 68, 'criterion_language_units': 446},
        'descriptive_slice': {'families': 3, 'conversations': 6, 'candidate_answers': 12,
            'criterion_language_units': selected_criteria, 'new_v2_judgments': 0, 'prospective_v2_requests': 12,
            'common_complete_v2_conversations': 0, 'scope_is_not_new_full_denominator': True},
        'canonical_baseline': {'model': baseline['protocol']['candidate_model'],
            'headline': deepcopy(baseline['canonical_scorecard']['headline']),
            'categories': deepcopy(baseline['canonical_scorecard']['categories']), 'complete_conversations': 68},
        'slice_records': selected, 'source_records': [deepcopy(x['source']) for x in snapshot['candidates']],
        'prospective_requests': [{k: deepcopy(v) for k, v in x.items() if k != 'context'} for x in snapshot['prospective_judges']],
        'imported_full_panel_v2': {'candidate_answers_missing': 124, 'judge_stages_missing': 136,
            'conversations_missing_scores': 68, 'criterion_language_judgments_missing': 446,
            'overall_score': None, 'category_scores': None, 'missing_is_not_zero': True},
        'coverage_policy_adopted': False, 'ranking': None, 'numeric_comparison_eligible': False,
        'budget': snapshot['budget'], 'new_calls': 0, 'new_cost_usd': '0.000000', 'new_reservations_usd': '0.000000',
        'later_unit_plan_only': {'maximum_new_judges': 12, 'proposed_envelope_usd': '2.000000',
            'admitted': False, 'reserved': False, 'completion_guaranteed': False,
            'hypothetical_remaining_after_full_envelope_usd': '12.076742'},
        'remaining_execution_gap': ['Bind the exact imported-source and v2 payload/decoder versions into a separately verified sequential controller.',
            'Check fresh prices, conservative per-request exposure, available budget and durable cross-unit consumed/unknown identities before any admission.',
            'No production enrollment or atomic real claim exists here; the planned twelve judgments have not been dispatched.',
            'Even twelve successful judgments cover only six conversations, not a second complete 68-conversation model.'],
        'closed_sources_consumed_no_resend': True, 'historical_grades_reused_as_v2': False,
        'old_matcher_changed': False, 'exposed_status_preserved': True, 'clinical_signoff': False}


def report(snapshot):
    with offline_only():
        require(snapshot == load_saved(), 'Measured import must exactly authenticate against saved sources')
        return _report(snapshot, partial.report(partial.load_saved()))


def build():
    with offline_only():
        snapshot = load_saved()
        return _report(snapshot, partial.report(partial.load_saved()))


def run_authorized(*args, **kwargs):
    raise PermissionError('Offline saved-answer import only; no execution, enrollment or paid authority')
