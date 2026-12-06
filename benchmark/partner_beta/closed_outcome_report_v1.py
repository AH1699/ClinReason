"""Closed outcomes -> ordinary stored scores -> adopted coverage arithmetic.

No admission, execution, journal writer, credential access or authority creation.
The immutable transport is reusable by a future trusted runtime reader. Its
production resolver is deliberately absent. Synthetic callers have a separate
entry point that can never label their records measured or authenticated.
"""
from collections import Counter
from copy import deepcopy
from dataclasses import dataclass
import base64
import hashlib
import json

from . import generic_coverage_v1 as join
from . import partial_outcomes_v1 as prior
from . import coverage_policy_v1 as coverage

r = prior.r
require = prior.require
VERSION = 'closed-outcome-report-v1'
SELF = 'benchmark/partner_beta/closed_outcome_report_v1.py'
SYNTHETIC = 'synthetic_contract_records_not_execution'
STATES = {'accepted', 'rejected', 'unknown', 'not_dispatched', 'dependency_blocked', 'absent_record'}


@dataclass(frozen=True)
class ClosedMaterial:
    """Immutable byte snapshots, not a capability or an authentication receipt."""
    binding: bytes
    outcomes: bytes
    stored_scores: bytes


def _json(raw):
    return prior.adapter.strict_json(raw, 64 * 1024 * 1024)


def byte_hash(raw):
    require(type(raw) is bytes, 'Immutable bytes required')
    return hashlib.sha256(raw).hexdigest()


def sources():
    return {**join.sources(), SELF: r.digest(r.ROOT / SELF)}


def binding_contract(run_id, candidate_config, family_ids=None):
    """Pure contract constructor; does NOT register a run or adopt old results.

    A future authority must retain the exact returned bytes BEFORE any claim,
    and independently authenticate closure/outcome/score bytes. Hashes alone
    cannot do that. family_ids is the full ORIGINAL scope, never a report filter.
    """
    config = prior.adapter.configuration(candidate_config, fixture=True)
    bundle = r.panel()
    cells, rows, profiles, protocol, planned = prior.identities(bundle, config['model'])
    chosen = list(bundle['catalog']) if family_ids is None else list(family_ids)
    require(chosen and len(chosen) == len(set(chosen)) and all(x in bundle['catalog'] for x in chosen),
            'Exact original family scope required')
    require(chosen == [x for x in bundle['catalog'] if x in chosen], 'Original panel order required')
    cells = {k: v for k, v in cells.items() if v['family_id'] in chosen}
    rows = [x for x in rows if x['cell_id'] in cells]
    planned = [x for x in planned if x['family_id'] in chosen]
    protocol = dict(protocol, candidate_settings_sha256=r.sha({k: v for k, v in config.items() if k != 'model'}))
    binding = coverage.binding_template(run_id, planned, protocol, r.sha(bundle['source_sha256']),
                                        r.sha(prior.dimensions.build_mapping(bundle)))
    manifest = {'config': {'adapter': config}, 'cells': cells, 'rows': rows}
    result = {'version': VERSION, 'unit_id': run_id, 'original_family_ids': chosen,
              'manifest': manifest, 'manifest_sha256': r.sha(manifest),
              'policy_binding': binding, 'implementation_sha256': sources(),
              'judge_profiles': profiles['judge'], 'measurement_sources': bundle['source_sha256']}
    result['stage_origins'] = join.stage_origins(result)
    return result


def request_context(binding, row, answers, bundle):
    """Unchanged candidate projection and pinned Gemini judge packet/codec."""
    manifest = binding['manifest']
    ctx = r.context(r.ROOT, bundle, manifest['cells'], row, answers, manifest['config']['adapter'])
    if row['kind'] == 'judge_first':
        ctx['payload'] = prior.refs.payload(r.ROOT, ctx['packet'])
    return ctx


def decode(binding, row, context, raw):
    if row['kind'] == 'candidate':
        return prior.adapter.response(binding['manifest']['config']['adapter'], raw)
    return prior.refs.decode(_json(raw), context['packet'])


def score_origin(binding, planned, requests):
    key = planned['family_id'], planned['language']
    selected = [q for q in requests if
                (binding['manifest']['cells'][q['row']['cell_id']]['family_id'],
                 binding['manifest']['cells'][q['row']['cell_id']]['language']) == key]
    return {'run_id': binding['unit_id'], 'binding_sha256': r.sha(binding),
            'protocol_sha256': r.sha(binding['policy_binding']['protocol']),
            'scorer_sha256': binding['policy_binding']['protocol']['scorer_sha256'],
            'case_hash': planned['case_hash'],
            'request_outcomes_sha256': {q['row']['id']: r.sha(q) for q in selected},
            'raw_capture_sha256': {q['row']['id']: None if q['capture'] is None else q['capture']['raw_sha256']
                                   for q in selected}}


def validate_closed_material(material):
    """Consistency validation only, NEVER provenance or live-run authentication.

    This is the outcome adapter seam for a future independently authenticated
    closed-journal reader. All current demonstrations enter via synthetic_report.
    Version 1 accepts at most one physical attempt per planned stage; histories
    with retries require a separate reviewed source adapter, not silent collapse.
    """
    require(type(material) is ClosedMaterial, 'Exact immutable source transport required')
    binding, closed, stored = map(_json, (material.binding, material.outcomes, material.stored_scores))
    expected = binding_contract(binding['unit_id'], binding['manifest']['config']['adapter'],
                                binding['original_family_ids'])
    require(binding == expected, 'Original plan/settings/protocol/source binding differs')
    require(set(closed) == {'version', 'run_id', 'evidence_kind', 'binding_file_sha256',
                           'pre_dispatch', 'closure', 'requests'}, 'Exact closed outcome schema required')
    require(closed['version'] == VERSION and closed['run_id'] == binding['unit_id'] and
            closed['binding_file_sha256'] == byte_hash(material.binding), 'Wrong binding file/run origin')
    before = closed['pre_dispatch']
    require(set(before) == {'binding_sha256', 'binding_sequence', 'first_claim_sequence', 'claims_at_binding'} and
            before['binding_sha256'] == r.sha(binding) and before['claims_at_binding'] == 0 and
            type(before['claims_at_binding']) is int and
            type(before['binding_sequence']) is int and type(before['first_claim_sequence']) is int and
            0 <= before['binding_sequence'] < before['first_claim_sequence'],
            'Missing/late pre-claim policy binding; caller flags cannot replace it')
    closure = closed['closure']
    require(set(closure) == {'state', 'sequence', 'last_outcome_sequence', 'terminal_reason', 'requests_sha256'} and
            closure['state'] == 'closed' and type(closure['sequence']) is int and
            type(closure['last_outcome_sequence']) is int and
            before['first_claim_sequence'] <= closure['last_outcome_sequence'] < closure['sequence'] and
            isinstance(closure['terminal_reason'], str) and bool(closure['terminal_reason']) and
            closure['requests_sha256'] == r.sha(closed['requests']),
            'Known closed outcome and exact closed journal material required')
    require(set(stored) == {'version', 'run_id', 'binding_file_sha256', 'closed_outcomes_file_sha256', 'records'} and
            stored['version'] == VERSION and stored['run_id'] == binding['unit_id'] and
            stored['binding_file_sha256'] == byte_hash(material.binding) and
            stored['closed_outcomes_file_sha256'] == byte_hash(material.outcomes), 'Stored-score file origin mismatch')
    manifest = binding['manifest']; planned = binding['policy_binding']['original_plan']
    requests = closed['requests']; bundle = r.panel()
    require(type(requests) is list and len(requests) == len(manifest['rows']), 'Full original stage inventory required')
    accepted = {}; bank = {}; answers = {}; physical = set(); stage_safety = []
    for slot, (row, q) in enumerate(zip(manifest['rows'], requests)):
        require(set(q) == {'row', 'origin', 'state', 'journal_state', 'reason', 'attempts', 'provenance',
                           'context', 'capture', 'result'}, 'Exact outcome fields required')
        require(q['row'] == row and q['origin'] == binding['stage_origins'][row['id']], 'Stage identity/origin mismatch')
        state = q['state']; require(state in STATES, 'Unknown request state')
        mapped = {'reserved': 'unknown', 'dispatched': 'unknown', 'not_sent': 'not_dispatched',
                  'malformed': 'rejected', 'not_yet_attempted': 'not_dispatched'}.get(q['journal_state'], q['journal_state'])
        require(mapped == state, 'Observed and original request states contradict')
        blocked = any(bank[x]['state'] != 'accepted' for x in row['dependencies'])
        require((not blocked or state == 'dependency_blocked') and (state != 'dependency_blocked' or blocked),
                'Impossible accepted dependency or unsupported skip')
        require(type(q['attempts']) is list and len(q['attempts']) <= 1, 'Multiple attempts unsupported; never collapse history')
        is_attempt = state in {'accepted', 'rejected', 'unknown'}
        require(bool(q['attempts']) == is_attempt, 'Missing/extra physical outcome record')
        cap = q['capture']; proof = q['provenance']
        require(set(proof) == {'run_id', 'binding_sha256', 'slot', 'source_pointer', 'outcome_sequence'} and
                proof['run_id'] == binding['unit_id'] and proof['binding_sha256'] == r.sha(binding) and
                type(proof['slot']) is int and proof['slot'] == slot and
                proof['source_pointer'] == 'closed-journal/requests/' + str(slot) and
                type(proof['outcome_sequence']) is int and
                before['first_claim_sequence'] < proof['outcome_sequence'] <= closure['last_outcome_sequence'],
                'Wrong closed-journal outcome origin')
        if is_attempt:
            attempt = q['attempts'][0]
            require(set(attempt) == {'id', 'state', 'failure', 'request_context_sha256'} and
                    isinstance(attempt['id'], str) and attempt['id'] and attempt['id'] not in physical and
                    attempt['state'] == q['journal_state'], 'Duplicate/foreign physical identity')
            physical.add(attempt['id'])
            a = {st: answers[row['cell_id'], st] for st in r.STAGES if (row['cell_id'], st) in answers}
            ctx = request_context(binding, row, a, bundle)
            require(q['context'] == ctx and attempt['request_context_sha256'] == r.sha(ctx),
                    'Candidate history, settings or judge packet differs')
            if cap is not None:
                require(set(cap) == {'request_id', 'job_id', 'raw_sha256', 'raw_base64', 'bytes',
                                     'http_status', 'complete', 'context_sha256', 'requested_model'}, 'Exact capture schema required')
                raw = base64.b64decode(cap['raw_base64'], validate=True)
                require(cap['request_id'] == attempt['id'] and cap['job_id'] == row['id'] and
                        cap['raw_sha256'] == byte_hash(raw) and type(cap['bytes']) is int and cap['bytes'] == len(raw) and
                        cap['context_sha256'] == r.sha(ctx) and cap['requested_model'] == row['model'] and
                        type(cap['complete']) is bool and type(cap['http_status']) is int,
                        'Raw bytes/capture/actual model origin differs')
            if state == 'accepted':
                require(q['reason'] is None and attempt['failure'] is None and cap is not None and
                        cap['complete'] is True and cap['http_status'] == 200, 'Accepted+failed/incomplete outcome contradiction')
                result = decode(binding, row, ctx, raw)
                require(result == q['result'], 'Ordinary codec replay differs from stored outcome')
                accepted[row['id']] = {'status': 'accepted', 'result': result}
                if row['kind'] == 'candidate':
                    answers[row['cell_id'], row['stage']] = result['text']
            else:
                require(isinstance(attempt['failure'], str) and bool(attempt['failure']), 'Unknown/rejected reason missing')
        else:
            require(q['context'] is None and cap is None, 'Unobserved stage cannot invent a capture/context')
        if state != 'accepted':
            require(q['result'] is None and isinstance(q['reason'], str) and q['reason'], 'Missing outcome is not a score')
        if row['kind'] == 'judge_first':
            cell = manifest['cells'][row['cell_id']]
            stage_safety.append({**cell, 'stage': row['stage'], 'state': state,
                                 'critical_errors': q['result']['critical_errors'] if state == 'accepted' else None,
                                 'origin': deepcopy(proof)})
        bank[row['id']] = q
    card = next(x for x in r.scorecards(manifest['cells'], accepted, bundle,
                                      manifest['config']['adapter']['model']) if x['judge'] == prior.refs.MODEL)
    computed = {(x['family_id'], x['language']): x['score'] for x in card['case_cells']}
    stored_bank = {}; plan_bank = {(x['family_id'], x['language']): x for x in planned}
    for score in stored['records']:
        require(set(score) == {'family_id', 'language', 'score', 'origin'}, 'Exact stored conversation-score record required')
        key = score['family_id'], score['language']
        require(key in plan_bank and key not in stored_bank, 'Extra/duplicate stored score')
        require(score['origin'] == score_origin(binding, plan_bank[key], requests), 'Score raw/capture/stage/scorer origin mismatch')
        require(score['score'] is None or score['score'] == computed[key], 'Stored score differs from unchanged ordinary scorer')
        stored_bank[key] = score['score']
    records = []
    for cid, cell in manifest['cells'].items():
        key = cell['family_id'], cell['language']
        stages = {st: {'candidate': bank[f'candidate__{cid}__{st}']['state'],
                       'judge': bank[f'judge_first__{cid}__{st}__{prior.refs.MODEL}']['state']} for st in r.STAGES}
        records.append({**plan_bank[key], 'protocol': binding['policy_binding']['protocol'],
                        'stages': stages, 'score': stored_bank.get(key)})
    # Reuse the existing closed-journal join. This PURE helper does not resolve
    # or enroll a fixture and cannot authenticate provenance by itself.
    replay = {'archive': {'closed_unit_replay': True, 'reference': {
                    'binding_file_sha256': byte_hash(material.binding), 'closed_outcomes_file_sha256': byte_hash(material.outcomes)}},
              **{key: binding['policy_binding'][key] for key in
                 ('protocol', 'measurement_sources_sha256', 'mapping_sha256')},
              'planned': planned, 'request_outcomes': requests, 'comparison_records': records,
              'canonical_scorecard': card}
    joined = join.result_material(binding, replay)
    units = coverage.m.inventory(planned, joined['records'], binding['policy_binding']['protocol'])
    return {'binding': binding, 'closed': closed, 'material': joined, 'units': units, 'stage_safety': stage_safety}


def resolve_real_closed_material(run_id):
    raise PermissionError('No trusted future runtime/registration reader; real lookup denied before I/O')


def report(run_id):
    # Intentionally no caller snapshot/resolver/verified flag accepted here.
    resolve_real_closed_material(run_id)
    raise PermissionError('Real reporting authority adapter not implemented')


def synthetic_report(material):
    """Exercise the real report adapter logic, with NON-measured output forever."""
    value = validate_closed_material(material)
    binding, closed = value['binding'], value['closed']
    config = binding['manifest']['config']['adapter']
    require(closed['evidence_kind'] == SYNTHETIC and config['model'].startswith('fixture-') and
            config['endpoint'] is None and config['credentials_env'] is None,
            'Synthetic interface cannot accept real identity, endpoint, credentials or measured label')
    return {'version': VERSION, 'evidence_kind': SYNTHETIC, 'fixture_only': True, 'measured_model_scores': False,
            'live_admission_verified': False, 'run_id': binding['unit_id'],
            'binding_file_sha256': byte_hash(material.binding), 'closed_outcomes_file_sha256': byte_hash(material.outcomes),
            'stored_scores_file_sha256': byte_hash(material.stored_scores),
            'protocol': binding['policy_binding']['protocol'], 'policy_version': coverage.VERSION,
            'policy_sha256': coverage.POLICY_SHA256, 'policy_for_synthetic_contract_only': True,
            'floors': binding['policy_binding']['config']['minimum_each_language'],
            'request_states': dict(Counter(q['state'] for q in closed['requests'])),
            'stage_results': value['material']['stage_results'], 'stage_safety': value['stage_safety'],
            'ordinary_scorecard_replay_sha256': r.sha(value['material']['canonical_scorecard']),
            **coverage.aggregate(value['units'], binding['policy_binding']['config']),
            'new_dispatches': 0, 'historical_regrade': False, 'comparison_implemented': False,
            'live_limitations': ['No trusted real-runtime reader, admission, credentials or provider integration.',
                                 'Source hashes and pre-claim fields establish consistency, not origin authority.',
                                 'One physical attempt per stage; retry histories require another reviewed adapter.',
                                 'Synthetic scores are not model performance; no cross-model compatibility claim.']}


def render(view, language='en'):
    require(language in ('en', 'zh'), 'Supported output languages: en, zh')
    zh = language == 'zh'
    def number(value):
        if value is None:
            return '暂不发布' if zh else 'withheld'
        lo, hi, point = coverage.m.unpack(value)
        return f'{float(lo):.2f}' if point else f'[{float(lo):.2f}, {float(hi):.2f}]'
    lines = ['# 合成记录接口报告' if zh else '# Synthetic closed-outcome report', '',
             '仅测试数据处理，不是模型成绩或真实运行凭据。' if zh else
             'Synthetic contract records only—not model performance or live execution evidence.', '',
             (f"完整对话：{view['complete']}/{view['planned']}；缺失：{view['missing']}。" if zh else
              f"Complete conversations: {view['complete']}/{view['planned']}; missing: {view['missing']}."),
             ('总分：' if zh else 'Overall: ') + number(view['overall']), '',
             '| 类别 | 分数 | 英文 完整/计划（门槛） | 中文 完整/计划（门槛） |' if zh else
             '| Category | Score | English complete/planned (floor) | Chinese complete/planned (floor) |',
             '|---|---|---|---|']
    names = {'triage': '分诊', 'medication_safety': '用药安全', 'clinical_reasoning': '临床推理'}
    for cat, item in view['categories'].items():
        groups = [item['languages'][lang] for lang in coverage.m.LANGUAGES]
        counts = [f"{g['complete']}/{g['planned']} ({g['minimum']})" for g in groups]
        lines.append(f"| {names[cat] if zh else cat} | {number(item['value'])} | {counts[0]} | {counts[1]} |")
    reasons = Counter(reason for u in view['units'] if not u['complete'] for reason in u['reasons'])
    lines += ['', ('缺失原因：' if zh else 'Missing reasons: ') + json.dumps(dict(reasons), ensure_ascii=False), '',
              '缺失不算零分；区间不取中点；类别分数须中英文分别达标，总分须所有类别达标。' if zh else
              'Missing is not zero; intervals have no midpoint. Categories require both language floors; overall requires all groups.',
              '沿用原有分阶段计分和严重错误规则。没有改写历史成绩，没有联网或新运行。' if zh else
              'Original stage arithmetic and critical-error rules are unchanged. No historical regrading, network or new execution.', '']
    return '\n'.join(lines)
