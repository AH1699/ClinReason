"""Display accepted v2 evidence, never score, remap, decode or execute requests.

Standard-library-only companion. The existing v2 report remains the authority
for arithmetic. The saved full-panel mapping is diagnostic and NOT adopted.
"""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import unicodedata

ROOT = Path(__file__).resolve().parents[2]
MEASURED = 'reports/score_gap_v2/measured.json'
MAPPING = 'data/proposals/full_panel_dimensions_v1.json'
ROOTS = {
    'reports/score_gap_v2/verification.json': '2bdb844322ae2e8aa2af0f1841f02b71f234f60835c43bf17214a734119d0164',
    'reports/beta_entry_v1/verification.json': '79efbf3431ce7f9f0f3e4b815c5d6b253b04a20da3a68b56c4cb669c603ba85a',
    'data/audit/full_panel_tracks_v1_verified.json': '5d3e0f1577ef27eb163a43178239c97661ff45a6aed0028d3ed0f52814d4e198',
}
VERSION = 'score-gap-v2-stored-evidence-appendix-v1'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pointer(value, path):
    for token in path.split('/')[1:]:
        token = token.replace('~1', '/').replace('~0', '~')
        value = value[int(token)] if isinstance(value, list) else value[token]
    return value


def content_sha(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(',', ':')).encode()).hexdigest()


class Sources:
    """Small fixed-digest reader; no discovery, runtime import or account state."""
    def __init__(self):
        self.pins = {}; self.cache = {}; self.used = {}; self.resolved = []

    def bind(self, path, digest):
        p = Path(path)
        require(not p.is_absolute() and '..' not in p.parts and
                not any(x.startswith('.') for x in p.parts), 'Unsafe source path: ' + path)
        require(path not in self.pins or self.pins[path] == digest, 'Conflicting pin: ' + path)
        self.pins[path] = digest

    def read(self, path, digest=None):
        if digest is not None:
            self.bind(path, digest)
        require(path in self.pins, 'Missing source authority: ' + path)
        if path not in self.cache:
            p = ROOT / path
            require(not p.is_symlink(), 'Symlink source not accepted: ' + path)
            before = p.stat()
            require(before.st_size <= 33554432, 'Source size limit')
            raw = p.read_bytes(); after = p.stat()
            identity = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns)
            require(identity(before) == identity(after), 'Source changed during read: ' + path)
            require(hashlib.sha256(raw).hexdigest() == self.pins[path], 'Modified source: ' + path)
            self.cache[path] = json.loads(raw); self.used[path] = self.pins[path]
        return self.cache[path]

    def proof(self, path, at=''):
        self.read(path)
        return {'path': path, 'sha256': self.pins[path], 'pointer': at}

    def resolve(self, proof):
        self.resolved.append((proof['path'], proof['pointer']))
        return pointer(self.read(proof['path'], proof['sha256']), proof['pointer'])


def sources():
    s = Sources()
    for name, digest in ROOTS.items():
        receipt = s.read(name, digest)
        for field in ('source_sha256', 'preserved_sha256', 'source_code_sha256', 'stopped_artifact_sha256'):
            for p, h in receipt.get(field, {}).items():
                s.bind(p, h)
        prefix = str(Path(name).parent) + '/' if name.startswith('reports/') else ''
        for p, h in receipt['artifact_sha256'].items():
            s.bind(prefix + p, h)
    # Independently inherited mapping pins, not self-authentication of new bytes.
    anchor = s.read('data/audit/provider_installation_v6_verified.json')
    for p in ('data/audit/full_panel_tracks_v1_verified.json', MAPPING):
        require(anchor['inherited_protected_sha256'][p] == s.pins[p], 'Mapping authority mismatch')
    return s


def plain(value):
    """Same textual normalization as the saved quote contract, no paraphrase."""
    value = unicodedata.normalize('NFKC', value)
    value = re.sub(r'(?m)^\s*[-*]\s+', ' ', value)
    value = value.replace('*', '').replace('_', '').replace('`', '')
    return re.sub(r'\s+', ' ', value).strip()


def quote_binding(quote, answer):
    require(isinstance(quote, str) and isinstance(answer, str) and answer.strip(), 'Missing answer/evidence')
    if not quote:
        return {'state': 'no_stored_excerpt', 'offset': None,
                'limit': 'No quotation was stored. Consult the complete answer; no omission inferred here.'}
    if quote in answer:
        return {'state': 'literal_substring', 'offset': answer.index(quote), 'limit': 'Excerpt is not the whole answer.'}
    require(plain(quote) and plain(quote) in plain(answer), 'Stored excerpt does not bind to complete answer')
    return {'state': 'original_contract_normalized_substring', 'offset': None,
            'limit': 'NFKC, Markdown emphasis/bullet and whitespace normalization only; not a semantic paraphrase.'}


def designation(mapping, criterion):
    matches = [(i, r) for i, r in enumerate(mapping['criteria']) if r['criterion_id'] == criterion['criterion_id']]
    require(len(matches) == 1, 'Missing or ambiguous original construct designation: ' + criterion['criterion_id'])
    index, row = matches[0]
    require(row['requirements'][criterion['language']] == criterion['requirement'] and
            row['anchor'] == criterion['anchors'], 'Mapping requirement/anchor identity differs')
    components = row['descriptive_components']
    require((row['mapping_state'] == 'primary' and len(components) == 1 and row['primary_dimension'] == components[0]) or
            (row['mapping_state'] == 'mixed' and len(components) > 1 and row['primary_dimension'] is None),
            'Invalid original construct designation')
    require(row['rationale'].strip(), 'Missing original mapping rationale')
    return index, deepcopy(row)


def assessment(value, criterion, status, answer):
    require(value['stage_id'] == criterion['stage'] and value['requirement_index'] == criterion['requirement_index'],
            'Assessment identity differs')
    require(value['status'] == status, 'Stored status differs')
    require(isinstance(value.get('rationale'), str) and value['rationale'].strip(), 'Missing stored judge rationale')
    return {'stored_assessment': deepcopy(value), 'rationale_label': "STORED JUDGE'S ASSESSMENT",
            'independent_clinical_truth': False, 'quote_binding': quote_binding(value['response_evidence'], answer)}


def validate_packet(packet, criterion, row, candidate_model):
    fid, lang, stage = (criterion[k] for k in ('family_id', 'language', 'stage'))
    require(row['cell_id'] == f'{fid}__{lang}__{candidate_model}' and row['stage'] == stage and
            row['kind'] == 'judge_first' and row['model'] == 'gemini-3.8-flash', 'Judge row identity differs')
    require(packet['language'] == lang and packet['scoring_stage'] == stage and
            packet['case_id'] == fid + '-' + lang.upper(), 'Packet identity differs')
    index = 1 if stage == 'initial' else 3
    transcript = packet['transcript']
    require(len(transcript) == index + 1 and [x['role'] for x in transcript] == ['user', 'assistant'] * ((index + 1)//2),
            'Incomplete or misidentified transcript')
    anchor = packet['criterion_anchors'][criterion['requirement_index'] - 1]
    require({k: anchor[k] for k in criterion['anchors']} == criterion['anchors'] and
            anchor['requirement'] == criterion['requirement'] and anchor['stage_id'] == stage and
            anchor['requirement_index'] == criterion['requirement_index'], 'Packet anchor differs')
    return index


def accepted_stage(s, row, stage, role):
    """Bind accepted stage before accessing its assessment; never enter rejection."""
    if role == 'baseline':
        evidence = row['baseline_evidence']
        outcome = s.read(evidence['path'], evidence['sha256'])
        request = s.read(evidence['request_path'], evidence['request_sha256'])
        require(outcome['status'] == 'accepted' and outcome['failure_category'] is None, 'Baseline stage not accepted')
        require(outcome['job_id'] == request['row']['id'], 'Baseline outcome identity differs')
        packet = request['context']['packet']
        index = validate_packet(packet, row, request['row'], 'MiniMax-M3.1-Flash')
        value = s.resolve(evidence)
        require(content_sha(value) == evidence['assessment_sha256'] and
                content_sha(packet) == evidence['packet_sha256'], 'Baseline content binding differs')
        packet_proof = s.proof(evidence['request_path'], '/context/packet')
        accepted_import = None
    else:
        record = s.resolve(stage['candidate_record'])
        require(record['state'] == 'accepted' and record['failure'] is None, 'Gemini stage not accepted; body unavailable')
        packet_proof = stage['rubric_packet']
        packet = s.resolve(packet_proof)
        job_at = packet_proof['pointer'].removesuffix('/packet')
        job = s.resolve(s.proof(packet_proof['path'], job_at))
        require(record['id'] == job['prospective_request_id'] and record['payload_sha256'] == job['payload_sha256'],
                'Gemini request identity differs')
        index = validate_packet(packet, row, job['row'], 'gemini-3.5-flash-lite')
        plan_at = job_at.split('/requests/')[0]
        candidates_at = plan_at + '/import_snapshot/candidates'
        candidates = s.resolve(s.proof(packet_proof['path'], candidates_at))
        dep = f"candidate__{row['family_id']}__{row['language']}__gemini-3.5-flash-lite__{row['stage']}"
        selected = [(i, c) for i, c in enumerate(candidates) if c['row']['id'] == dep]
        require(dep in job['row']['dependencies'] and len(selected) == 1, 'Missing accepted answer identity')
        ci, candidate = selected[0]
        require(candidate['historical_state'] == 'accepted_consumed' and candidate['resend_permitted'] is False and
                candidate['result']['text'] == packet['transcript'][index]['content'] and
                content_sha(candidate['result']) == candidate['source']['accepted_answer_sha256'], 'Accepted answer binding differs')
        accepted_import = s.proof(packet_proof['path'], candidates_at + f'/{ci}')
        evidence = row['gemini_evidence']
        require(evidence['path'] == stage['candidate_record']['path'] and
                evidence['pointer'] == stage['candidate_record']['pointer'] + f"/value/criterion_assessments/{row['requirement_index'] - 1}",
                'Assessment source does not match accepted stage')
        value = s.resolve(evidence)
    full_answer = packet['transcript'][index]['content']
    detail = assessment(value, row, row['baseline_status' if role == 'baseline' else 'gemini_status'], full_answer)
    detail['source'] = deepcopy(evidence)
    detail['source']['rationale_pointer'] = evidence['pointer'] + '/rationale'
    detail['source']['excerpt_pointer'] = evidence['pointer'] + '/response_evidence'
    result = s.resolve(stage['baseline_record']) if role == 'baseline' else record['value']
    safety = {'critical_errors': deepcopy(result['critical_errors']),
              'dimension_observations': deepcopy(result.get('dimension_observations', []))}
    require(safety['critical_errors'] == stage[role + '_critical_errors'] and
            safety['dimension_observations'] == stage[role + '_observations'], 'Original safety record differs')
    detail['stage_safety'] = safety
    answer = {'family_id': row['family_id'], 'language': row['language'], 'stage': row['stage'], 'role': role,
              'model': 'MiniMax-M3.1-Flash' if role == 'baseline' else 'gemini-3.5-flash-lite',
              'text': full_answer, 'text_sha256': hashlib.sha256(full_answer.encode()).hexdigest(),
              'transcript': deepcopy(packet['transcript']), 'packet_source': deepcopy(packet_proof),
              'complete_answer_source': s.proof(packet_proof['path'], packet_proof['pointer'] + f'/transcript/{index}/content'),
              'accepted_import': accepted_import, 'accepted_source_authority': 'Previously verified saved v2 source; not a new provider verification'}
    return detail, answer


def build(s):
    saved = s.read(MEASURED); mapping = s.read(MAPPING)
    require(mapping['status'] == 'proposed_diagnostic_not_adopted' and mapping['mapping_adopted'] is False and
            mapping['secondary_tags_add_numeric_credit'] is False, 'Original diagnostic mapping status differs')
    changed = [(i, row) for i, row in enumerate(saved['criteria']) if row['different'] is True]
    require(len(changed) == 17 and len(saved['criteria']) == 108 and len(saved['cases']) == 18, 'Frozen report scope differs')
    details = []; answers = {}; gaps = []
    for ci, row in changed:
        key = tuple(row[k] for k in ('family_id', 'language', 'stage'))
        stages = [r for r in saved['stages'] if tuple(r[k] for k in ('family_id', 'language', 'stage')) == key]
        require(len(stages) == 1 and stages[0]['state'] == 'accepted', 'Missing or unaccepted stage')
        stage = stages[0]
        mi, mapped = designation(mapping, row)
        case_index, case = next((i, c) for i, c in enumerate(saved['cases'])
                                if (c['family_id'], c['language']) == key[:2])
        record = {'criterion': deepcopy(row), 'saved_report_source': s.proof(MEASURED, f'/criteria/{ci}'),
                  'original_construct': mapped, 'construct_source': s.proof(MAPPING, f'/criteria/{mi}'),
                  'construct_adopted': False, 'component_credit': None,
                  'case_context': {k: deepcopy(case[k]) for k in ('baseline_score', 'new_score', 'raw_criterion_delta',
                      'canonical_case_delta', 'rounding_residual', 'numeric_attribution_available')},
                  'case_source': s.proof(MEASURED, f'/cases/{case_index}')}
        for role in ('baseline', 'gemini'):
            detail, answer = accepted_stage(s, row, stage, role)
            answer_key = '|'.join(key + (role,))
            if answer_key not in answers:
                answer['id'] = f'answer-{len(answers)+1:03d}'
                answers[answer_key] = answer
            else:
                require({k: v for k, v in answers[answer_key].items() if k != 'id'} == answer, 'Conflicting full answer')
            detail['answer_id'] = answers[answer_key]['id']
            if detail['quote_binding']['state'] == 'no_stored_excerpt':
                gaps.append({'criterion_id': row['criterion_id'], 'language': row['language'], 'role': role,
                             'gap': 'No stored excerpt; full accepted answer supplied. This does not prove an omission.'})
            record[role] = detail
        details.append(record)
    require(len(answers) == 28, 'Expected exactly fourteen stage pairs')
    return {'version': VERSION, 'source_report': s.proof(MEASURED), 'counts': deepcopy(saved['counts']),
            'models': deepcopy(saved['models']), 'measurement': deepcopy(saved['measurement']),
            'criteria': deepcopy(saved['criteria']), 'aggregations': deepcopy(saved['aggregations']),
            'accepted_comparison': deepcopy(saved['accepted_comparison']),
            'cases': [{k: deepcopy(v) for k, v in c.items() if k != 'reconstruction'} for c in saved['cases']],
            'arithmetic_policy': deepcopy(saved['arithmetic_policy']), 'details': details, 'answers': list(answers.values()),
            'source_gaps': gaps, 'material_source_uncertainty': False,
            'construct_mapping': {'source': s.proof(MAPPING), 'status': mapping['status'], 'adopted': False,
                                  'single_primary_positions': 11, 'mixed_positions': 6, 'new_component_scores': None},
            'restrictions': {k: deepcopy(saved[k]) for k in ('missing_is_zero', 'interval_midpoint_used', 'ranking',
                'same_provider_bias_measured', 'clinical_validation', 'bilingual_signoff', 'confirmation_remains_exposed',
                'component_contrasts_used_for_scoring', 'historical_scores_changed', 'original_policy_preserved')},
            'recorded_budget': deepcopy(saved['budget']), 'budget_fresh_or_spending_authority': False,
            'new_calls': 0, 'new_cost_usd': '0.000000', 'new_reservations_usd': '0.000000', 'holds_released': False,
            'independent_omission_review': False, 'rejected_body_decoded': False, 'new_grades': False}


def block(value):
    return '\n'.join('> ' + line for line in value.split('\n'))


def link(proof, label='Source'):
    return f"[{label}]({ROOT / proof['path']}) · JSON pointer `{proof['pointer'] or '/'}` · SHA-256 `{proof['sha256']}`"


def fraction(value):
    if value is None:
        return 'unavailable / 不可用'
    return str(value['numerator']) + '/' + str(value['denominator'])


def render(value, language):
    zh = language == 'zh'
    lines = ['# ' + ('评分差异证据附录：先看原判据，再看完整回答' if zh else 'Score differences: stored reasons and complete-answer evidence'), '',
        ('本附录不重新打分。它把已有报告中的17处差异，逐一接回原判据、评审原话和完整回答。'
         '“评审说缺少某项”只代表该次评审的判断；短摘录不能证明整段回答遗漏了什么。'
         '请结合完整上下文审阅，不能把下列内容当作独立临床结论。' if zh else
         'This appendix does not rescore. It connects all 17 saved differences to original requirements, stored judge assessments and complete answers. '
         'A judge’s claim of omission is not independently established here. Never infer omission from a short excerpt; review the complete context.'), '',
        ('保留全部18组对话、108个判据语言位置：105项有已接纳的Gemini评审，88项状态相同，17项不同，3项缺失。'
         'TRIAGE-018中文update因原时间门限被拒收，正文不解码、不补判、不补零。Gemini总体、分诊及完整68组的汇总仍不发布。' if zh else
         'All 18 conversations and 108 criterion-language positions remain: 105 accepted Gemini positions, 88 same, 17 different, three missing. '
         'The Chinese TRIAGE-018 update remains timing-rejected: no body decoding, regrading or zero fill. Gemini overall, triage and full-68 headline remain withheld.'), '',
        ('11项沿用单一主构念标记，6项沿用混合标记。这是此前提出但未采用的诊断性分类，不是已经校准的维度分数。'
         '混合判据仍只有一个原始等级，不拆分、不额外分配分值。' if zh else
         '11 positions retain a single-primary designation and six retain mixed designations. These are preexisting proposed diagnostic constructs, not adopted dimension scores. '
         'Mixed criteria retain one unsplit grade, with no component credit allocation.'), '',
        ('两个候选模型的生成设置不同；numeric_comparison_eligible=false，仅满足设计层面的可比条件，不能据此排名。'
         '同供应商评审偏差可能存在、尚未测量；临床与双语审核未完成，确认集已暴露。原始证据保持原文，不作临床性改写或翻译。' if zh else
         'Candidate settings differ: numeric_comparison_eligible=false, design compatibility only, no ranking. Same-provider judge bias is possible and unmeasured. '
         'Clinical/bilingual sign-off is incomplete; confirmation is already exposed. Source evidence is reproduced in its original language, not clinically rewritten or translated.'), '',
        link(value['source_report'], '原报告 / Accepted v2 report'), '',
        '[完整回答及上下文 / Complete answers and context](COMPLETE_ANSWERS.md) · [JSON](appendix.json) · [Verification](verification.json)', '',
        ('本次调用、费用、新预留均为0，未释放任何占用。预算仅引用既有记录：39.923258美元估计及预留，10.076742美元余额，同一50美元上限；'
         '记录时间2026-11-10T03:28:26.806922+00:00。这不是最新账单、账户查询或新的支出许可。' if zh else
         'New calls, cost and reservations: zero; no holds released. Recorded budget only: $39.923258 estimated/reserved, $10.076742 remaining of the same $50, '
         'observed at 2026-11-10T03:28:26.806922+00:00. Not fresh accounting, an invoice or new spending authority.'), '']
    for n, detail in enumerate(value['details'], 1):
        row = detail['criterion']; mapped = detail['original_construct']
        lines += [f"## {n}. {row['criterion_id']} · {row['language']}", '',
            ('原判据' if zh else 'Original requirement') + ':', '', block(row['requirement']), '',
            ('原锚点（原文）' if zh else 'Original anchors (verbatim)') + ':', '',
            block(json.dumps(row['anchors'], ensure_ascii=False, indent=2)), '',
            link(row['rubric_evidence'], '判据锚点 / Rubric'), '',
            ('沿用构念' if zh else 'Existing construct') + f": {mapped['mapping_state']} · {', '.join(mapped['descriptive_components'])}; " +
            ('仅为拟议诊断分类，未采用，混合项不拆分。' if zh else 'proposed diagnostic only, not adopted; mixed grades remain unsplit.'), '',
            block(mapped['rationale']), '', link(detail['construct_source'], '分类来源 / Mapping'), '',
            ('原记录算术贡献' if zh else 'Original recorded arithmetic contribution') +
            f": Gemini − MiniMax = {fraction(row['credit_delta']['point'])}; " +
            ('该判据最大权重' if zh else 'criterion weighted maximum') + f" = {fraction(row['weighted_maximum'])}. " +
            ('不是新维度分数，也不代表独立的临床贡献。' if zh else 'Not a new dimension score or independent clinical contribution.'), '',
            ('对话级原始舍入记录' if zh else 'Original conversation-level rounding context') + ': ' +
            json.dumps({k: detail['case_context'][k] for k in ('raw_criterion_delta', 'canonical_case_delta', 'rounding_residual')}, ensure_ascii=False), '',
            link(detail['saved_report_source'], '原算术 / Saved arithmetic'), '', link(detail['case_source'], '完整对话分数 / Saved case score'), '']
        for role in ('baseline', 'gemini'):
            judge = detail[role]; assessment_ = judge['stored_assessment']
            lines += [f"### {value['models']['baseline' if role == 'baseline' else 'candidate']} · {assessment_['status']}", '',
                "STORED JUDGE'S ASSESSMENT" + (' — 评审原话，并非独立临床结论' if zh else ' — not independent clinical truth'), '',
                block(assessment_['rationale']), '', ('评审保存的摘录' if zh else 'Stored judge excerpt') + ':', '',
                block(assessment_['response_evidence']) if assessment_['response_evidence'] else
                ('未保存摘录；请查看完整回答。这里不推断任何遗漏。' if zh else 'No excerpt was stored; consult the complete answer. No omission is inferred here.'), '',
                ('文字绑定方式' if zh else 'Text binding') + ': `' + judge['quote_binding']['state'] + '`.', '',
                f"[完整回答与上下文 / Complete answer and context](COMPLETE_ANSWERS.md#{judge['answer_id']}) · " +
                f"JSON answer ID `{judge['answer_id']}`", '', link(judge['source'], '原评审 / Stored assessment'), '',
                ('安全记录（也是评审记录，不代表安全已证实）' if zh else 'Saved safety flags (judge records, not proof of safety)') + ':', '',
                block(json.dumps(judge['stage_safety'], ensure_ascii=False, indent=2)), '',
                ('原对话分数标志' if zh else 'Original case score flags') + ': ' +
                json.dumps(detail['case_context']['baseline_score' if role == 'baseline' else 'new_score'], ensure_ascii=False), '']
    lines += ['## ' + ('证据缺口与阅读边界' if zh else 'Evidence gaps and limits'), '',
              ('没有缺失的判据、原始构念或评审理由绑定。部分评审可能未保存摘录，详见下列清单；完整回答均提供。'
               '即使摘录绑定成功，也只是文字出处成立，不证明评审判断正确。' if zh else
               'No missing requirement, original construct or rationale binding. Any absent stored excerpts are listed below; complete answers are provided. '
               'A successful excerpt binding establishes textual provenance, not that the judge is correct.'), '',
              block(json.dumps(value['source_gaps'], ensure_ascii=False, indent=2)), '']
    return '\n'.join(lines)


def render_answers(value):
    lines = ['# Complete accepted answers and context / 已接纳回答全文与上下文', '',
             'Synthetic benchmark material, not clinical advice. All text is verbatim; no new clinical review or omission inference. '
             '以下为合成测试材料，非诊疗建议。保留原文，不推断遗漏，不重新打分。', '',
             '[English appendix](APPENDIX_EN.md) · [中文附录](APPENDIX_ZH.md) · [JSON](appendix.json)', '']
    for answer in value['answers']:
        lines += [f"## {answer['id']}", '',
                  f"{answer['family_id']} · {answer['language']} · {answer['stage']} · {answer['model']}", '',
                  link(answer['complete_answer_source'], 'Complete current-stage answer / 本阶段回答全文来源'), '',
                  f"UTF-8 answer SHA-256 `{answer['text_sha256']}`", '',
                  link(answer['packet_source'], 'Complete saved packet / 完整评审上下文'), '']
        if answer['accepted_import']:
            lines += [link(answer['accepted_import'], 'Accepted saved answer import / 已接纳回答绑定'), '']
        for i, turn in enumerate(answer['transcript']):
            lines += [f"### Turn {i + 1} · {turn['role']}", '', block(turn['content']), '']
    return '\n'.join(lines)
