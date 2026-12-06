"""Public read-only outcome report: saved v2 evidence or isolated offline fixtures.

No provider client, credentials, ledger writer, tuning or policy activation.
The complete scorer, missingness mechanics and proposed mapping remain unchanged.
"""
from collections import Counter
from copy import deepcopy
import json

from . import runner as r, adapter, gemini_primary_refs_v2 as refs
from . import missing_reporting_v1 as missing, full_panel_dimensions_v1 as dimensions
from .prospective_reporting_v1 import unselected_policy
from scripts import full_panel_dimensions_v1 as saved_mapping
from scripts.partner_beta_evidence import tree_hash

VERSION = 'partial-outcomes-v1-offline'
BASE_MODEL = 'MiniMax-M3.1-Flash'
STATES = ('accepted', 'rejected', 'unknown', 'not_dispatched', 'dependency_blocked')
require = missing.require


def schedule(bundle, model):
    cells, rows = r.schedule(bundle, model)
    return cells, [x for x in rows if x['kind'] == 'candidate' or x['model'] == refs.MODEL]


def context(bundle, cells, row, answers):
    # Fixture model names label subjects only; their mechanical wire settings are
    # explicitly identical. This does not claim any real model supports them.
    b = dict(bundle)
    b['models'] = dict(bundle['models'])
    b['models'][row['model']] = {'provider': 'minimax' if row['kind'] == 'candidate' else 'gemini'}
    if row['kind'] == 'candidate':
        base = dict(row, model=BASE_MODEL)
        b['models'][BASE_MODEL] = {'provider': 'minimax'}
        ctx = r.wire.context(r.ROOT, b, cells, base, answers)
        ctx['model'] = ctx['payload']['model'] = row['model']
    else:
        ctx = r.wire.context(r.ROOT, b, cells, row, answers)
        ctx['payload'] = refs.payload(r.ROOT, ctx['packet'])
    return ctx


def settings(ctx, role):
    p = ctx['payload']
    if role == 'candidate':
        return {'provider': ctx['provider'], 'wire': 'chat_completions',
                'generation': {k: deepcopy(v) for k, v in p.items() if k not in ('model', 'messages')},
                'instruction_sha256': r.sha([x for x in p['messages'] if x['role'] == 'system'])}
    return {'provider': ctx['provider'], 'wire': 'interactions', 'contract': refs.VERSION,
            'generation': {k: deepcopy(v) for k, v in p.items()
                           if k not in ('model', 'input', 'system_instruction', 'response_format')},
            # Actual prose includes the exact stage's criterion count. Bind its
            # immutable generator here; report() also compares every full payload.
            'instruction_sha256': r.sha({path: r.digest(r.ROOT/path) for path in
                ('scripts/evidence_refs_s65.py', 'benchmark/scoring_s36.py',
                 'config/scoring_s36_common_judge.txt')}),
            'schema_generator_sha256': r.digest(r.ROOT/'benchmark/partner_beta/gemini_primary_refs_v2.py')}


def identities(bundle, model):
    cells, rows = schedule(bundle, model)
    first = rows[0]
    cand = context(bundle, cells, first, {})
    judge_rows = {x['stage']: x for x in rows if x['cell_id'] == first['cell_id'] and x['kind'] == 'judge_first'}
    profiles = {'candidate': settings(cand, 'candidate'), 'judge': {
        stage: settings(context(bundle, cells, judge_rows[stage],
            {'initial': 'Offline identity fixture.', 'update': 'Offline updated identity fixture.'}), 'judge')
        for stage in r.STAGES}}
    protocol = {'version': refs.VERSION, 'candidate_model': model, 'judge': refs.MODEL,
        'candidate_settings_sha256': r.sha(profiles['candidate']),
        'judge_settings_sha256': r.sha(profiles['judge']),
        'scorer_sha256': r.sha({p: r.digest(r.ROOT/p) for p in
            ('benchmark/scoring_s36.py', 'scripts/beta_report_s99.py', 'benchmark/partner_beta/runner.py')})}
    planned = []
    for cell in cells.values():
        entry = bundle['catalog'][cell['family_id']]
        planned.append({'family_id': cell['family_id'], 'language': cell['language'],
            'category': entry['category'], 'case_hash': r.sha({'family': entry['family'],
                'anchors': entry['anchors'], 'language': cell['language'], 'source': entry['source_binding']})})
    return cells, rows, profiles, protocol, planned


def _base(bundle, model, fixture):
    cells, rows, profiles, protocol, planned = identities(bundle, model)
    mapping = dimensions.build_mapping(bundle)
    return {'version': VERSION, 'fixture_only': fixture,
        'evidence_mode': 'isolated_mechanical_fixture' if fixture else 'closed_saved_v2',
        'cells': cells, 'rows': rows, 'profiles': profiles, 'protocol': protocol,
        'planned': planned, 'mapping_sha256': r.sha(mapping),
        'measurement_sources': deepcopy(bundle['source_sha256']), 'records': []}


def _record(base, row, state, material=None, provenance=None, reason=None):
    cell = base['cells'][row['cell_id']]
    planned = next(x for x in base['planned'] if x['family_id'] == cell['family_id'] and x['language'] == cell['language'])
    return {'row': deepcopy(row), 'state': state, 'protocol_sha256': r.sha(base['protocol']),
            'case_sha256': planned['case_hash'], 'material': material,
            'provenance': provenance, 'reason': reason}


def _bytes(path):
    return (r.ROOT/path).read_bytes()


def _ref(path):
    return {'path': path, 'sha256': r.digest(r.ROOT/path)}


def _material(folder, request_name='request.json', outcome=None):
    request_path = folder+'/'+request_name
    request = r.read(r.ROOT/request_path)
    tp = folder+'/transport/'
    raw = _bytes(tp+'raw.bin')
    capture = r.read(r.ROOT/(tp+'capture.json'))
    sent = r.read(r.ROOT/(tp+'request.json'))
    raw_sha = r.digest(r.ROOT/(tp+'raw.bin'))
    require(capture['complete_body'] is True and capture['http_status'] == 200
            and capture['simulation_only'] is False and sent['simulation_only'] is False,
            'Accepted outcome needs a complete real HTTP200 capture')
    require(capture['raw_sha256'] == raw_sha and capture['response_bytes'] == len(raw)
            and sent['payload'] == request['context']['payload']
            and sent['request_id'] == capture['request_id'], 'Capture/request identity drift')
    expected_endpoint = ('https://generativelanguage.googleapis.com/v1beta/interactions'
        if request['context']['provider'] == 'gemini' else 'https://api.minimax.io/v1/chat/completions')
    require(sent['endpoint'] == expected_endpoint, 'Provider endpoint drift')
    row = request['row']; ctx = request['context']
    parsed = adapter.strict_json(raw, 2097152)
    result = (refs.decode(parsed, ctx['packet']) if row['kind'] == 'judge_first'
              else r.wire.workflow.decode_candidate(parsed, ctx['provider'], ctx['model']))
    refs_saved = [_ref(request_path), _ref(tp+'request.json'), _ref(tp+'capture.json'), _ref(tp+'raw.bin')]
    if outcome is not None:
        require(outcome['status'] == 'accepted' and outcome['job_id'] == row['id']
                and outcome['result'] == result and outcome['raw_sha256'] == raw_sha
                and outcome.get('attempt_id', outcome['logical_id']) == sent['request_id']
                and request['logical_id'] == outcome['logical_id'], 'Stored outcome does not replay')
        refs_saved.append(_ref(folder+'/outcome.json'))
    return {'context': ctx, 'result': result, 'raw': parsed,
            'request_identity': sent['request_id'], 'source_refs': refs_saved}


def load_saved():
    """Read only the closed, hash-pinned complete baseline; never open a ledger."""
    original = saved_mapping.saved_inputs()
    directory = saved_mapping.DIRECTORY
    m = r.read(r.ROOT/directory/'manifest.json')
    for p, h in m['source_sha256'].items():
        require(r.digest(r.ROOT/p) == h, 'Frozen source drift: '+p)
    require(r.sha(m['saved_candidates']) == m['saved_candidate_inventory_sha256'], 'Inherited answer drift')
    bundle = r.panel(); base = _base(bundle, BASE_MODEL, False)
    require(base['cells'] == m['cells'], 'Measured cell inventory drift')
    origins = {}
    # The first candidate has a separately closed capture, not a fabricated job.
    first = 'work/partner-beta-v1/reference-002-initial-operational-001'
    bind = r.read(r.ROOT/first/'binding.json')
    origins[bind['row']['id']] = (first, 'binding.json', None)
    for p in m['source_sha256']:
        if p.endswith('/outcome.json'):
            o = r.read(r.ROOT/p)
            if o.get('job_id') in m['saved_candidates']:
                require(o['job_id'] not in origins, 'Duplicate inherited answer')
                origins[o['job_id']] = (p.rsplit('/', 1)[0], 'request.json', o)
    require(set(origins) == set(m['saved_candidates']), 'Missing inherited evidence')
    for path in sorted((r.ROOT/directory/'jobs').glob('*/outcome.json')):
        o = r.read(path)
        if o['status'] != 'accepted':
            continue  # Preserved explicitly below, never converted into grades.
        require(o['job_id'] not in origins, 'Duplicate accepted logical request')
        origins[o['job_id']] = (str(path.parent.relative_to(r.ROOT)), 'request.json', o)
    require(set(origins) == {x['id'] for x in base['rows']}, 'Complete measured request inventory changed')
    stage_provenance = {(x['family_id'], x['language'], x['stage']): x['provenance'] for x in original['stage_safety']}
    for row in base['rows']:
        folder, name, o = origins[row['id']]
        material = _material(folder, name, o)
        if row['id'] in m['saved_candidates']:
            require(material['result'] == m['saved_candidates'][row['id']]['result'], 'Inherited result drift')
        cell = base['cells'][row['cell_id']]
        prov = stage_provenance.get((cell['family_id'], cell['language'], row['stage'])) if row['kind'] == 'judge_first' else {'source_refs': material['source_refs']}
        base['records'].append(_record(base, row, 'accepted', material, prov))
    base['source_receipt_sha256'] = saved_mapping.RECEIPT_SHA
    base['closed_tree'] = original['closed_tree']
    base['rejected_attempts_preserved'] = original['rejected_attempts_preserved']
    require({'files': tree_hash(r.ROOT/directory)[0], 'sha256': tree_hash(r.ROOT/directory)[1]} == base['closed_tree'], 'Measured tree changed while reading')
    return base


def fixture(*, states=None, model='fixture-candidate-A', unclear=False):
    """Mechanical wire evidence, not model performance or edited measured grades."""
    bundle = r.panel(); base = _base(bundle, model, True)
    states = {} if states is None else dict(states)
    require(set(states) <= {x['id'] for x in base['rows']}, 'Unknown fixture job')
    bank = {}; answers = {}
    for row in base['rows']:
        blocked = any(bank[d]['state'] != 'accepted' for d in row['dependencies'])
        state = states.get(row['id'], 'dependency_blocked' if blocked else 'accepted')
        material = None; provenance = {'fixture_job': row['id']}
        if state == 'accepted':
            require(not blocked, 'Fixture cannot accept a blocked dependency')
            a = {s: answers[row['cell_id'], s] for s in r.STAGES if (row['cell_id'], s) in answers}
            ctx = context(bundle, base['cells'], row, a)
            if row['kind'] == 'candidate':
                text = 'Offline mechanical candidate response. Not a clinical answer or measured model output.'
                raw = {'model': model, 'choices': [{'finish_reason': 'stop', 'message': {'role': 'assistant', 'content': text}}]}
                result = r.wire.workflow.decode_candidate(raw, 'minimax', model)
                answers[row['cell_id'], row['stage']] = text
            else:
                value = refs.fixture(ctx['packet'])
                if unclear:
                    value['criterion_assessments'][0].update(status='unclear', response_evidence_ref=None)
                raw = {'model': refs.MODEL, 'status': 'completed', 'steps': [{'type': 'model_output', 'content': [{'type': 'text', 'text': json.dumps(value)}]}]}
                result = refs.decode(raw, ctx['packet'])
            material = {'context': ctx, 'result': result, 'raw': raw,
                        'request_identity': r.sha({'fixture': model, 'job': row['id']}), 'source_refs': []}
        record = _record(base, row, state, material, provenance, None if state == 'accepted' else 'explicit_offline_fixture_'+state)
        base['records'].append(record); bank[row['id']] = record
    return base


def report(snapshot):
    """Validate immutable identities/evidence, then reuse unchanged reporting paths."""
    s = deepcopy(snapshot); fixture_only = s.get('fixture_only')
    require(type(fixture_only) is bool and s.get('version') == VERSION, 'Exact offline snapshot required')
    if not fixture_only:
        require(s == load_saved(), 'Measured snapshot must exactly match the sealed saved evidence')
    require(s['evidence_mode'] == ('isolated_mechanical_fixture' if fixture_only else 'closed_saved_v2'), 'Evidence mode mismatch')
    bundle = r.panel(); expected = _base(bundle, s['protocol']['candidate_model'], fixture_only)
    mapping = dimensions.build_mapping(bundle)
    for key in ('cells', 'rows', 'profiles', 'protocol', 'planned', 'mapping_sha256', 'measurement_sources'):
        require(s[key] == expected[key], 'Identity/source/settings drift: '+key)
    require(len(s['records']) == 272, 'All 272 planned request outcomes required')
    bank = {}; outcomes = {}; answers = {}; request_ids = set(); criteria = []; safety = []
    for row, rec in zip(s['rows'], s['records']):
        require(rec['row'] == row and row['id'] not in bank, 'Duplicate, reordered or foreign request')
        cell = s['cells'][row['cell_id']]; role = 'candidate' if row['kind'] == 'candidate' else 'judge'
        template = _record(s, row, rec['state'])
        require(rec['protocol_sha256'] == template['protocol_sha256'] and rec['case_sha256'] == template['case_sha256'], 'Mixed protocol/case record')
        state = rec['state']; require(state in STATES, 'Unknown request state')
        blocked = any(bank[x]['state'] != 'accepted' for x in row['dependencies'])
        require(not blocked or state == 'dependency_blocked', 'Impossible dependency outcome')
        require(state != 'dependency_blocked' or blocked, 'Unsupported dependency skip')
        if state == 'accepted':
            material = rec['material']; require(isinstance(material, dict), 'Accepted result needs saved evidence')
            rid = material['request_identity']; require(isinstance(rid, str) and rid and rid not in request_ids, 'Duplicate physical request identity')
            request_ids.add(rid)
            a = {st: answers[row['cell_id'], st] for st in r.STAGES if (row['cell_id'], st) in answers}
            ctx = context(bundle, s['cells'], row, a)
            require(material['context'] == ctx, 'Exact prompt/answer/judge packet binding failed')
            profile = s['profiles'][role] if role == 'candidate' else s['profiles']['judge'][row['stage']]
            require(settings(ctx, role) == profile, 'Per-request settings drift')
            raw = material['raw']
            result = refs.decode(raw, ctx['packet']) if role == 'judge' else r.wire.workflow.decode_candidate(raw, ctx['provider'], ctx['model'])
            require(result == material['result'], 'Saved response/result mismatch')
            outcomes[row['id']] = {'status': 'accepted', 'result': result}
            if role == 'candidate':
                answers[row['cell_id'], row['stage']] = result['text']
            else:
                r.scorer.validate(result, ctx['packet'])
                for i, assessment in enumerate(result['criterion_assessments']):
                    criteria.append({'criterion_id': f"{cell['family_id']}/{row['stage']}/{assessment['requirement_index']}",
                        'language': cell['language'], 'state': 'valid', 'status': assessment['status'],
                        'provenance': dict(rec['provenance'], pointer=f'/result/criterion_assessments/{i}', assessment_sha256=r.sha(assessment))})
                safety.append({'family_id': cell['family_id'], 'language': cell['language'], 'stage': row['stage'],
                    'state': 'observed_not_clinical_safety_certification', 'critical_errors': deepcopy(result['critical_errors']),
                    'independent_observations': deepcopy(result.get('dimension_observations', [])), 'provenance': rec['provenance']})
        else:
            require(rec['material'] is None and isinstance(rec['reason'], str) and rec['reason'], 'Nonaccepted state cannot carry a grade or lose its reason')
            if role == 'judge':
                for cr in mapping['criteria']:
                    if cr['family_id'] == cell['family_id'] and cr['stage'] == row['stage']:
                        criteria.append({'criterion_id': cr['criterion_id'], 'language': cell['language'], 'state': state, 'status': None, 'provenance': rec['provenance']})
                safety.append({'family_id': cell['family_id'], 'language': cell['language'], 'stage': row['stage'],
                    'state': 'unassessed_'+state, 'critical_errors': None, 'independent_observations': None, 'provenance': rec['provenance']})
        bank[row['id']] = rec
    card = next(x for x in r.scorecards(s['cells'], outcomes, bundle, s['protocol']['candidate_model']) if x['judge'] == refs.MODEL)
    cell_scores = {(x['family_id'], x['language']): x['score'] for x in card['case_cells']}
    records = []
    for cid, cell in s['cells'].items():
        plan = next(x for x in s['planned'] if x['family_id'] == cell['family_id'] and x['language'] == cell['language'])
        stages = {st: {'candidate': bank[f'candidate__{cid}__{st}']['state'],
                       'judge': bank[f'judge_first__{cid}__{st}__{refs.MODEL}']['state']} for st in r.STAGES}
        records.append({**plan, 'protocol': s['protocol'], 'stages': stages, 'score': cell_scores[cell['family_id'], cell['language']]})
    inventory = missing.inventory(s['planned'], records, s['protocol'])
    preview = missing.preview(s['planned'], records, s['protocol'], unselected_policy(), fixture_only=fixture_only)
    diagnostic = dimensions.diagnostic(mapping, criteria, fixture_only=fixture_only)
    slices = {}
    for cat in ('all',)+missing.CATEGORIES:
        for lang in ('all',)+missing.LANGUAGES:
            for st in r.STAGES:
                selected = [x for x in s['records'] if x['row']['stage'] == st
                    and (lang == 'all' or s['cells'][x['row']['cell_id']]['language'] == lang)
                    and (cat == 'all' or bundle['catalog'][s['cells'][x['row']['cell_id']]['family_id']]['category'] == cat)]
                slices[f'{cat}/{lang}/{st}'] = {role: {'planned': sum(x['row']['kind'] == kind for x in selected),
                    'states': dict(Counter(x['state'] for x in selected if x['row']['kind'] == kind))}
                    for role, kind in (('candidate', 'candidate'), ('judge', 'judge_first'))}
    return {'version': VERSION, 'fixture_only': fixture_only, 'measured_model_scores': not fixture_only,
        'snapshot_sha256': r.sha(s), 'protocol': s['protocol'], 'planned': s['planned'],
        'measurement_sources_sha256': r.sha(s['measurement_sources']), 'mapping_sha256': s['mapping_sha256'],
        'canonical_scorecard': card, 'missing_inventory': inventory, 'partial_policy_preview': preview,
        'mapping_diagnostic': diagnostic, 'stage_safety': safety, 'request_coverage': slices,
        'request_outcomes': [{k: deepcopy(v) for k, v in x.items() if k != 'material'} for x in s['records']],
        'comparison_records': records, 'criterion_records': criteria,
        'rejected_attempts_preserved': s.get('rejected_attempts_preserved', []),
        'planned_conversations': 68, 'planned_criterion_language_units': 446,
        'complete_conversations': sum(x['complete'] for x in inventory),
        'scoring_policy_changed': False, 'partial_policy_selected': False,
        'missing_is_not_zero': True, 'ranking': None, 'new_provider_calls': 0,
        'limitations': ['Fixture results are not model performance.', 'No adopted dimension score or partial-score threshold.',
            'Canonical replay applies existing arithmetic to saved judgments; it does not rejudge or tune.',
            'Missing safety evidence is unassessed, never safe. Exposed confirmation remains exposed.']}
