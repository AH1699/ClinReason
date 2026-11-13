"""Readable authored examples; no model evidence, enrollment or score adoption.

Action annotations come from the unchanged development specification. Coverage
examples reuse the adopted pure arithmetic on explicitly invented score cells.
Neither example interprets a new answer or imports a result into history.
"""
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path

from . import submission_coverage as coverage

ROOT = Path(__file__).resolve().parents[2]
SPEC = 'data/proposals/prospective_action_observation_v1.json'
SPEC_SHA = 'aaacb1d6aedf17cb5d8e4bf4c8f4920d631d722eb469216e501bcef7c59eafe6'
FEATURES = ('restates_known_context', 'ongoing_monitoring', 'requested_verification')


def boundary():
    return dict(mode='authored_offline_illustration', model_evidence=False,
        clinical_validation=False, historical_scores_changed=False,
        new_paid_calls=0, new_reservation_usd='0.000000',
        future_run_enrolled=False, missing_is_zero=False,
        canonical_score=None, category_score=None, overall_score=None)


def actions():
    raw = (ROOT / SPEC).read_bytes()
    if hashlib.sha256(raw).hexdigest() != SPEC_SHA:
        raise ValueError('Authored action specification changed')
    spec = json.loads(raw)
    rows = []
    for item in spec['fixed_items']:
        annotation = item['expected_local_only']
        states = annotation['observations']
        code = spec['mapping']['verification_indicator'][states['requested_verification']]
        if code != annotation['verification_indicator']:
            raise ValueError('Authored action mapping differs')
        rows.append(dict(id=item['id'], statement=item['statement'],
            statement_language=item['language'], observations=deepcopy(states),
            intent=annotation['intent'], verification_indicator=code,
            rationale=annotation['rationale'], annotation_origin='predeclared_author_annotation'))
    return {**boundary(), 'example': 'action_components',
        'source': deepcopy(spec['source']), 'specification_sha256': SPEC_SHA,
        'records': rows, 'authored_records': len(rows), 'received_model_reviews': 0,
        'component_sum': None, 'weights': None,
        'missing_response_rule': 'Unavailable observations and indicators remain null, not absent or zero.',
        'annotation_is_model_output': False}


def category_coverage():
    pins = coverage.sources()
    counts = Counter(e['binding']['category'] for e in coverage.p.catalog().values())
    # Only the fixed scope counts are reused; no historical result or case answer
    # is used as an invented score. IDs are explicitly illustrative.
    planned = [dict(family_id=f'ILLUSTRATIVE-{cat}-{index:02}', language=lang,
                    category=cat, case_hash='authored-arithmetic-fixture')
        for cat in coverage.p.CATEGORIES for index in range(counts[cat])
        for lang in coverage.p.LANGUAGES]
    config = coverage.policy.config_for(planned)
    baseline = []
    for item in planned:
        point = {'triage': 100, 'medication_safety': 50, 'clinical_reasoning': 0}[item['category']]
        baseline.append({**item, 'complete': True, 'reasons': [], 'score': {
            'score_version': 's36-v1-variable-criteria-provisional',
            'point_score': point, 'criterion_score_interval': [point, point],
            'hard_fail': False, 'independent_dimension_review': []}})
    scenarios = {}

    def save(name, units):
        scenarios[name] = coverage.policy.aggregate(units, config)

    def omit(units, cat, lang, number, reasons):
        selected = [u for u in units if (u['category'], u['language']) == (cat, lang)][:number]
        for i, unit in enumerate(selected):
            unit.update(complete=False, score=None, reasons=['authored_fixture:' + reasons[i]])

    save('complete', baseline)
    units = deepcopy(baseline)
    for cat, lang, reason in (
        ('medication_safety', 'en', 'missing'), ('medication_safety', 'zh-Hans', 'rejected'),
        ('clinical_reasoning', 'en', 'unknown'), ('clinical_reasoning', 'zh-Hans', 'not_dispatched')):
        omit(units, cat, lang, 1, [reason])
    save('at_each_group_floor', units)
    units = deepcopy(baseline)
    omit(units, 'triage', 'en', 1, ['unknown'])
    save('one_triage_score_missing', units)
    units = deepcopy(baseline)
    omit(units, 'medication_safety', 'en', 2, ['rejected', 'not_dispatched'])
    save('pooled_languages_above_90_percent', units)
    units = deepcopy(baseline)
    units[0]['score'].update(point_score=0, criterion_score_interval=[0, 0])
    save('observed_zero', units)
    units = deepcopy(baseline)
    units[0]['score'].update(point_score=None, criterion_score_interval=[20, 60])
    save('observed_interval', units)
    return {**boundary(), 'example': 'coverage', 'source_sha256': pins,
        'scope_sha256': coverage.p.SCOPE_SHA, 'policy_sha256': coverage.policy.POLICY_SHA256,
        'fixed_scope_counts_each_language': dict(counts),
        'scoring_inputs': 'Invented 100/50/0 arithmetic fixtures, not scored answers or a target mean.',
        'candidate_model': None, 'judge_model': None, 'model_settings': None,
        'scenarios': scenarios, 'floors': config['minimum_each_language']}


def render_actions(value, language='en'):
    if language not in ('en', 'zh-Hans'):
        raise ValueError('Unsupported example language')
    zh = language == 'zh-Hans'
    states = {'present': ('present', '明确出现'), 'absent': ('absent', '未出现'),
              'unclear': ('unclear', '含糊')}
    intents = {'not_affirmed': ('not asserted', '未断言动机'),
        'affirmed_unsupported': ('unsupported assertion', '无依据地断言动机'),
        'explicitly_unresolved': ('explicitly unresolved', '明确保留未知')}
    lines = ['# 离线行动示例：分别观察，再讨论计分' if zh else
             '# Offline action example: observe components separately', '',
        ('这8条是预先编写的英文练习及作者标注，没有收到模型评审。中文只解释界面，英文原文保持不变。'
         '这是文书核对练习，不是临床建议或已经采用的评分规则。' if zh else
         'Eight pre-authored English statements and author annotations; zero model reviews received. '
         'This documentation exercise is not clinical advice or an adopted scoring rule.'), '',
        value['source']['text'], '',
        '| ID | 复述已知信息 | 后续监测 | 核对现有记录 | 对动机的表述 | 核对代码 |' if zh else
        '| ID | Known context | Future monitoring | Verify existing record | Intent claim | Verification code |',
        '|---|---|---|---|---|---|']
    for row in value['records']:
        try:
            cells = [states[row['observations'][f]][int(zh)] for f in FEATURES]
            intent = intents[row['intent']][int(zh)]
        except KeyError as exc:
            raise ValueError('Unsupported authored observation display') from exc
        code = 'null' if row['verification_indicator'] is None else str(row['verification_indicator'])
        lines.append('| ' + ' | '.join([row['id'], *cells, intent, code]) + ' |')
    lines += ['', ('原句（不翻译证据）：' if zh else 'Exact authored statements:'), '']
    lines += [f"- {r['id']}: {r['statement']}" for r in value['records']]
    lines += ['', ('“继续记录”与“核对已记录的值”是不同动作。第3、4条措辞不同但作用相同；'
        '第5条同时出现三种动作。第6条含糊，所以核对代码为空。第7条仍提出核对，同时单独标记无依据的动机判断；'
        '第8条不知道动机，但核对要求明确。未断言动机不加分。' if zh else
        'Monitoring future readings differs from checking an existing entry. Items 3 and 4 are functional equivalents; '
        'item 5 contains all three acts. Item 6 is unclear, so its code is null. Item 7 requests verification '
        'while separately asserting unsupported intent. Item 8 leaves intent unknown but explicitly requests verification. '
        'Absence of an intent claim earns no bonus.'), '',
        ('0/1只是“核对要求未出现/出现”的代码，不是医疗质量分。含糊的有效标注与没有评审不同；'
         '未发送、结果未知、格式拒收或缺少评审时，观察项及代码都为空，不能填0。没有加总、权重、类别分或总分。' if zh else
         '0/1 codes mean an absent/present verification request, not clinical credit. A valid unclear annotation differs '
         'from a missing review. Unsent, unknown, rejected or missing reviews leave observations and codes null, never zero. '
         'No component sum, weights, category grade or overall score is defined.')]
    return '\n'.join(lines) + '\n'


def render_coverage(value, language='en'):
    if language not in ('en', 'zh-Hans'):
        raise ValueError('Unsupported example language')
    zh = language == 'zh-Hans'
    names = {
        'complete': ('All scores supplied', '全部有分数'),
        'at_each_group_floor': ('Each group at its floor', '各组恰好达标'),
        'one_triage_score_missing': ('One English triage score unknown', '英文分诊有1项结果未知'),
        'pooled_languages_above_90_percent': ('Pooled language coverage exceeds 90%', '合并两种语言超过90%'),
        'observed_zero': ('One observed triage zero', '分诊有1项真实零分'),
        'observed_interval': ('One observed triage interval', '分诊有1项区间分数'),
    }
    lines = ['# 缺分怎样影响类别分和总分：离线算例' if zh else
             '# Offline arithmetic: missing scores, categories and overall eligibility', '',
        ('以下100/50/0均为演算用的虚构分数，不来自模型作答，也不是期望模型达到的均值。'
         '只复用现有68个计划位置的类别/语言数量与已同意的计算规则，不重新评分任何病例。' if zh else
         'Invented 100/50/0 inputs illustrate arithmetic; they are neither model scores nor target means. '
         'Only the existing 68-position category/language counts and agreed arithmetic are reused. No case is regraded.'), '',
        '| 算例 | 完整/计划 | 缺分 | 分诊 | 用药安全 | 临床推理 | 总体 |' if zh else
        '| Illustration | Complete/planned | Missing | Triage | Medication safety | Clinical reasoning | Overall |',
        '|---|---:|---:|---|---|---|---|']
    for name, row in value['scenarios'].items():
        grades = [coverage.display(row['categories'][cat]['value'], zh) for cat in coverage.p.CATEGORIES]
        lines.append('| ' + ' | '.join([names[name][int(zh)], f"{row['complete']}/{row['planned']}",
            str(row['missing']), *grades, coverage.display(row['overall'], zh)]) + ' |')
    lines += ['', ('每种语言分别要求：分诊7/7、用药安全12/13、临床推理13/14。64/68可以各组达标；'
         '67/68若缺的是分诊，反而不能出总体分。用药安全的24/26也不能掩盖英文只有11/13。'
         '受影响的类别和总体分暂不显示，其他类别仍可显示。' if zh else
         'Each language needs triage 7/7, medication safety 12/13 and clinical reasoning 13/14. '
         '64/68 can meet every floor, while 67/68 with a triage gap cannot produce an overall value. '
         'Pooled medication coverage of 24/26 cannot hide English at 11/13. '
         'Unaffected category values remain available.'), '',
        ('真实零分计入已观察数量；缺失保留为空；区间保留上下界，不取中点。组内按完整观察数取均值，'
         '两种语言各占1/2，三个类别各占1/3。达标不代表缺失没有偏差，也不是临床验证。'
         'JSON保留每组原计划、门槛、缺分原因及全部68个位置；没有登记运行或修改历史。' if zh else
         'An observed zero counts as complete; missing remains null; intervals retain bounds without a midpoint. '
         'Means use complete observations within each group, equal language weights and equal category weights. '
         'Eligibility does not remove missingness bias or establish clinical validity. '
         'JSON preserves each original group denominator, floor, missing reason and all 68 positions. '
         'No run enrollment or historical change occurs.')]
    return '\n'.join(lines) + '\n'
