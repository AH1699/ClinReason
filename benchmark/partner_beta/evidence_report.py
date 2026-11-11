"""Portable beta handoff over saved scores; no grading, provider or ledger code."""
from collections import Counter, defaultdict
from copy import deepcopy
import hashlib
import json
from pathlib import Path

from scripts import beta_saved_scores_v1 as saved_scores
from benchmark.partner_beta import criterion_trace, item_diagnostics

ROOT = Path(__file__).resolve().parents[2]
JUDGES = ('gemini-3.8-flash', 'MiniMax-M3')
CATEGORIES = ('triage', 'medication_safety', 'clinical_reasoning')
MODELS = ('gemini-3.5-flash-lite', 'gemini-3.8-flash', 'gemini-4-argon', 'MiniMax-M3.1-Flash', 'MiniMax-M3')


def paired_judgments(cells):
    """Compare unchanged labels on the same saved cell; do not adjudicate."""
    paired = defaultdict(dict)
    positions = {}
    for index, cell in enumerate(cells):
        row = cell['canonical']
        if row['judge'] not in JUDGES or row['judge'] in paired[row['cell_id']]:
            raise ValueError('Unexpected or duplicate first judge')
        paired[row['cell_id']][row['judge']] = cell
        positions[row['cell_id'],row['judge']] = index
    result = []
    for cid, pair in sorted(paired.items()):
        if set(pair) != set(JUDGES):
            raise ValueError('Missing planned judge row')
        left, right = (pair[j] for j in JUDGES)
        a, b = left['canonical'], right['canonical']
        if (any(a[k] != b[k] for k in ('candidate_model', 'family_id', 'language', 'split'))
                or left['category'] != right['category']):
            raise ValueError('Incompatible pair identity')
        available = all(pair[j]['availability'] == 'usable_point' for j in JUDGES)
        item = {'cell_id': cid, 'family_id': a['family_id'], 'category': left['category'],
            'candidate_model': a['candidate_model'], 'language': a['language'], 'historical_split': a['split'],
            'same_model_judge': a['candidate_model'] if a['candidate_model'] in JUDGES else None,
            'source_pointers': {j: pair[j]['source_pointer'] for j in JUDGES},
            'portable_source_pointers': {j: '/cells/'+str(positions[cid,j])+'/canonical' for j in JUDGES},
            'availability': {j: pair[j]['availability'] for j in JUDGES},
            'missing_reasons': {j: deepcopy(pair[j]['missing_reasons']) for j in JUDGES},
            'original_points': {j: pair[j]['canonical']['score']['point_score']
                if pair[j]['availability'] == 'usable_point' else None for j in JUDGES},
            'both_usable': available, 'totals_equal': None, 'criteria_equal': None,
            'criterion_differences': None, 'adjudicated_label': None}
        if available:
            if a['score']['score_version'] != b['score']['score_version']:
                raise ValueError('Mixed score versions')
            vectors = []
            for row in (a, b):
                triples = row['vector']['criteria']
                vector = {(stage, index): state for stage, index, state in triples}
                if len(vector) != len(triples):
                    raise ValueError('Duplicate criterion')
                vectors.append(vector)
            x, y = vectors
            if x.keys() != y.keys():
                raise ValueError('Different criterion denominators')
            differences = [{'stage': stage, 'criterion': index,
                'original_labels': {JUDGES[0]: x[stage, index], JUDGES[1]: y[stage, index]}}
                for stage, index in sorted(x) if x[stage, index] != y[stage, index]]
            item.update(totals_equal=a['score']['point_score'] == b['score']['point_score'],
                        criteria_equal=not differences, criterion_differences=differences)
        result.append(item)
    strata = defaultdict(Counter)
    for row in result:
        key = row['category'], row['language'], row['candidate_model'], row['historical_split']
        counts = strata[key]
        counts['planned'] += 1
        counts['both_usable' if row['both_usable'] else 'unavailable'] += 1
        if row['both_usable']:
            counts['different_totals'] += row['totals_equal'] is False
            counts['different_criteria'] += row['criteria_equal'] is False
            counts['equal_total_different_criteria'] += row['totals_equal'] and not row['criteria_equal']
    total = Counter()
    for counts in strata.values():
        total.update(counts)
    return {'judges': list(JUDGES), 'counts': dict(total), 'records': result,
        'comparison_unit': 'same_saved_two_stage_conversation_first_scores',
        'strata': [{'category': cat, 'language': lang, 'candidate_model': model, 'historical_split': split,
                    'counts': dict(counts)} for (cat, lang, model, split), counts in sorted(strata.items())],
        'reliability_estimate': None, 'winner': None, 'adjudicated': False,
        'interpretation': 'Counts over saved paired cells, not independent observations or a judge-accuracy estimate.'}


def category_rows(source):
    result, seen = [], set()
    for index, row in enumerate(source['language_slices']):
        key = tuple(row[k] for k in ('category', 'candidate_model', 'judge', 'language'))
        if key in seen:
            raise ValueError('Duplicate category slice')
        seen.add(key)
        selected = [c for c in source['cells'] if
                    (c['category'], c['canonical']['candidate_model'], c['canonical']['judge'],
                     c['canonical']['language']) == key]
        if (len(selected) != row['planned_families']
                or sum(c['availability'] == 'usable_point' for c in selected) != row['usable_denominator']
                or row['usable_denominator'] + row['interval_only_scores'] + row['missing_scores'] != len(selected)):
            raise ValueError('Category coverage differs from planned cells')
        result.append({'saved': deepcopy(row), 'source_pointer': '/language_slices/' + str(index),
            'display_kind': 'complete_saved_slice_mean' if row['usable_denominator'] == row['planned_families']
                            else 'partial_available_case_mean',
            'is_overall_score': False, 'clinical_validation': False})
    expected = {(cat, model, judge, lang) for cat in CATEGORIES for model in MODELS
                for judge in JUDGES for lang in ('en', 'zh-Hans')}
    if seen != expected:
        raise ValueError('Broad category panel differs')
    return result


def build():
    raw = (ROOT / item_diagnostics.SOURCE).read_bytes()
    if hashlib.sha256(raw).hexdigest() != item_diagnostics.SOURCE_SHA:
        raise ValueError('Saved broad-study source changed')
    source = json.loads(raw)
    diagnostics = item_diagnostics.analyze(source)
    trace = criterion_trace.build()
    paired = paired_judgments(source['cells'])
    paired['source_pointer_document'] = source['source']['path']
    paired['source_pointer_document_sha256'] = source['source']['sha256']
    paired['portable_source_pointer_document'] = item_diagnostics.SOURCE
    return {'format': 'offline-beta-evidence-report', 'historical_cohort': saved_scores.build(),
        'broad_study': {'source': item_diagnostics.SOURCE, 'source_sha256': item_diagnostics.SOURCE_SHA,
            'protocol': source['source'], 'saved_aggregation_policy': source['policy'],
            'category_means': category_rows(source), 'overall_score': None,
            'overall_withholding_reason': 'Frozen broad-study policy defines no cross-category overall score.',
            'coverage': {k: diagnostics[k] for k in ('planned', 'usable', 'missing', 'stage_coverage', 'category_coverage')},
            'paired_judge_observations': paired, 'holds': source['holds']},
        'elicitation_boundary': {'source': trace['source'], 'source_sha256': trace['source_sha256'],
            'disagreements': trace['same_answer_disagreements'], 'adjudicated_label': None,
            'missing_conversation_scores': trace['missing_conversation_scores'],
            'accepted_initial_judgments': trace['accepted_initial_judgments'],
            'complete_conversations': trace['complete_conversations']},
        'cohorts_merged': False, 'scores_recomputed': False, 'new_category_aggregation': False,
        'historical_scores_changed': False, 'missing_is_zero': False, 'new_paid_calls': 0,
        'partner_live_integration_performed': False, 'clinical_validation': False, 'ranking': None,
        'settings': trace['historical_runtime_policy'],
        'limitations': [
            'The historical cards and broad-study means use different samples and aggregation policies; never merge them.',
            'Available-case means can be selective when scores are missing. They are not fixed-denominator category scores.',
            'Do not infer candidate superiority from side-by-side numbers with differing settings or missingness.',
            'Judges share providers/models with candidates and are not independent clinical adjudicators.',
            'Exposed confirmation stays exposed; this report does not establish a new holdout.',
            'No frozen scorer, cutoff, weights, accepted/rejected status or financial controls are changed.']}


def render(value, language='en'):
    if language not in ('en', 'zh-Hans'):
        raise ValueError('Unsupported report language')
    zh = language == 'zh-Hans'
    names = dict(zip(CATEGORIES, ('分诊', '用药安全', '临床推理'))) if zh else dict(zip(CATEGORIES, CATEGORIES))
    broad = value['broad_study']
    lines = ['# ClinReason 离线 Beta：已有证据怎么读' if zh else '# ClinReason offline beta: saved scoring evidence', '',
        ('仅作研发与合作方演示；未完成临床验证或合作方接口联调。这里没有重新打分，也没有新调用。' if zh else
         'Development and partner demonstration only. Not clinically validated; live partner integration not performed. No regrading or new calls.'), '',
        '## 1. 旧的固定覆盖率分数卡' if zh else '## 1. Historical fixed-coverage score cards', '',
        ('这批共九个病例族、两种语言。总分与分类分数直接沿用原记录；条件不同，不能用来排名。' if zh else
         'This cohort has nine families in two languages. Original overall/category scores are retained; different conditions preclude ranking.'), '',
        saved_scores.render(value['historical_cohort'], language).replace('# 已保存的 Beta 分数\n', '').replace('# Saved beta scores\n', ''),
        '## 2. 五模型广测：已保存的分类均值' if zh else '## 2. Five-model broad study: saved category means', '',
        ('这不是上面那批样本。原方案按可用病例计算均值；不完整行标“部分”，缺失不算零。两位评审分别展示，不合并；不按高低排序。广测没有定义总分。' if zh else
         'Different cohort from section 1. The frozen policy averages available cases; incomplete rows say “partial,” with missing scores never zero-filled. Judges remain separate; rows are not score-ranked. No broad-study overall score is defined.'), '',
        ('每格为“已保存均值 · 可用/计划”；部分均值不能补进旧分数卡，也不能代表全覆盖成绩。' if zh else
         'Each cell is “saved mean · usable/planned.” A partial mean cannot fill an older withheld score or represent complete coverage.'), '']
    indexed = {tuple(r['saved'][k] for k in ('category', 'candidate_model', 'judge', 'language')): r for r in broad['category_means']}
    for category in CATEGORIES:
        for lang in ('en', 'zh-Hans'):
            lines += [f'### {names[category]} · {lang}', '',
                '| 候选模型 | Gemini 3.8 Flash 评审 | MiniMax M3 评审 |' if zh else
                '| Candidate | Gemini 3.8 Flash judge | MiniMax M3 judge |', '|---|---:|---:|']
            for model in MODELS:
                cells = []
                for judge in JUDGES:
                    item = indexed[category, model, judge, lang]; row = item['saved']
                    number = row['available_case_mean_display'] or ('无分数' if zh else 'unavailable')
                    label = ('（部分）' if zh else ' (partial)') if item['display_kind'] == 'partial_available_case_mean' else ''
                    cells.append(f"{number} · {row['usable_denominator']}/{row['planned_families']}{label}")
                lines.append('| ' + ' | '.join([model] + cells) + ' |')
            lines.append('')
    coverage = broad['coverage']; pairs = broad['paired_judge_observations']; counts = pairs['counts']
    stages = coverage['stage_coverage']; statuses = stages['status_counts']
    lines += ['## 3. 缺失与评审分歧' if zh else '## 3. Missingness and judge differences', '',
        (f"完整对话 {coverage['usable']}/{coverage['planned']}；缺失 {coverage['missing']}。阶段评审 {statuses['accepted']}/{stages['planned']} 可用，{statuses['rejected']} 条拒收、{statuses['excluded']} 条排除；{stages['accepted_without_full_score']} 条可用阶段属于不完整对话，不能据此补总分。" if zh else
         f"Complete conversations: {coverage['usable']}/{coverage['planned']}; {coverage['missing']} missing. Stage judgments: {statuses['accepted']}/{stages['planned']} accepted, {statuses['rejected']} rejected and {statuses['excluded']} excluded. {stages['accepted_without_full_score']} accepted stages belong to incomplete conversations; they do not complete an overall score."), '',
        (f"同一保存对话的双评审配对：{counts['both_usable']}/{counts['planned']} 可比较，{counts['unavailable']} 对不可比较。可比较的配对中，{counts['different_totals']} 对总分不同，{counts['different_criteria']} 对具体要求的标签不同。这是记录计数，不是评审准确率或可靠性估计。" if zh else
         f"Same-saved-conversation judge pairs: {counts['both_usable']}/{counts['planned']} comparable, {counts['unavailable']} unavailable. Among comparable pairs, {counts['different_totals']} have different totals and {counts['different_criteria']} have different criterion labels. These are record counts, not judge accuracy or reliability estimates."), '']
    for pair in pairs['records']:
        if pair['totals_equal'] and pair['criteria_equal'] is False:
            lines += [(f"同分不代表同意：`{pair['cell_id']}`，两位均给 {pair['original_points'][JUDGES[0]]}。原标签如下，尚未仲裁：" if zh else
                f"Equal totals can hide disagreement: `{pair['cell_id']}` receives {pair['original_points'][JUDGES[0]]} from both judges. Original labels remain unadjudicated:"), '',
                '| 阶段/要求 | Gemini | MiniMax |' if zh else '| Stage/criterion | Gemini | MiniMax |', '|---|---|---|']
            for diff in pair['criterion_differences']:
                lines.append(f"| {diff['stage']}/{diff['criterion']} | {diff['original_labels'][JUDGES[0]]} | {diff['original_labels'][JUDGES[1]]} |")
            lines.append('')
    lines += [('另一个边界是 TRIAGE-020 初始阶段要求 2：同一中文追问被判为 partial/met。虽然初始评审可用，该对话的后续评审被拒收，所以总分仍缺失。运行 `python3.11 -m scripts.beta trace --language zh-Hans` 看原文与理由；不默认采纳任一评审。' if zh else
        'TRIAGE-020 initial criterion 2 remains partial/met on the same Chinese checklist. That initial judgment is usable, but its rejected update still leaves the full score missing. Run `python3.11 -m scripts.beta trace` for exact wording and rationales. Neither judge is silently adopted.'), '',
        '## 4. 使用边界与来源' if zh else '## 4. Limits and sources', '',
        ('模型设置不同，评审与候选模型可能来自同一公司甚至同一型号；不能把这两位当成独立临床专家。病例类别也不是新增的评分维度。分歧保留给后续专家审阅，已经暴露的验证样本不重新包装成盲测。' if zh else
         'Candidate settings differ and some judging is same-provider or same-model. Judges are not independent clinical experts. Case categories are not new rubric dimensions. Preserve disagreements for later expert review; exposed confirmation is not a fresh holdout.'), '',
        f"- Historical: `{value['historical_cohort']['source']}` · SHA256 `{value['historical_cohort']['source_sha256']}`",
        f"- Broad: `{broad['source']}` · SHA256 `{broad['source_sha256']}`",
        f"- Trace: `{value['elicitation_boundary']['source']}` · SHA256 `{value['elicitation_boundary']['source_sha256']}`", '',
        ('JSON 包含逐项来源指针、计划/缺失计数、原始分类均值、分层配对记录与限制说明。本报告不查询实时预算；预算快照请看 `python3.11 -m scripts.beta`。' if zh else
         'JSON includes source pointers, planned/missing counts, original category means, stratified pairs and limitations. This report does not check current finances; use `python3.11 -m scripts.beta` for the closed budget snapshot.'), '',
        ('这是从选定历史快照生成的可移交报表，不是完整原始日志包；逐项来源可在随项目保存的 S95 快照中查找。' if zh else
         'This is a portable report from selected historical snapshots, not a complete raw-journal archive. Cell-level pointers also resolve within the included S95 snapshot.'), '']
    return '\n'.join(lines)


def export(value, destination):
    """Write a new local report directory only; never overwrite prior artifacts."""
    path = Path(destination)
    path.mkdir(parents=True, exist_ok=False)
    files = {'report.json': json.dumps(value, ensure_ascii=False, indent=2) + '\n',
             'REPORT_EN.md': render(value), 'REPORT_ZH.md': render(value, 'zh-Hans')}
    for name, content in files.items():
        with (path / name).open('x', encoding='utf-8') as stream:
            stream.write(content)
    return {name: hashlib.sha256((path / name).read_bytes()).hexdigest() for name in files}
