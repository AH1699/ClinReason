"""Agreed coverage arithmetic for untrusted LOCAL submission calculations.

Reuses the adopted policy's pure functions; never enrolls, authenticates or
rebinds a run. Frozen S36/S99 preview fields and all historical reports survive.
"""
from copy import deepcopy
from fractions import Fraction
import hashlib
import html
from pathlib import Path

from . import submission_preview as p
from . import coverage_policy_v1 as policy

ROOT = Path(__file__).resolve().parents[2]
RECEIPT = 'data/audit/coverage_policy_v1_verified.json'
SOURCES = {
    'benchmark/partner_beta/submission_preview.py': '72e536642616ff2a157cda30e1b9dc04beee865334127b81cdf1ddb96f83630e',
    'benchmark/partner_beta/coverage_policy_v1.py': '946fcce3386f98129f5496d385978d3283a03b581b230bf2fa6e8a9215d74f65',
    'benchmark/partner_beta/missing_reporting_v1.py': '15f3cc2e7f6dfefe90924de49a9d9fcdd58254821e1f90cba161b792baed7232',
    'scripts/coverage_proposal_counts_v1.py': '9539fa74732b4f801ddea2663499ad3b9c4e79286756b2cf294454b9f32f47b6',
    RECEIPT: '3f83eac65289a0b43eb2f1d98db3231debf2b4968b96c4379b5dd95473ddfab1',
}


def sources():
    for name, digest in SOURCES.items():
        p.require(hashlib.sha256((ROOT/name).read_bytes()).hexdigest() == digest, 'Frozen coverage source changed')
    receipt = p.decode((ROOT/RECEIPT).read_bytes())
    p.require(receipt['policy'] == policy.POLICY
              and policy.m.policy_hash(receipt['policy']) == policy.POLICY_SHA256, 'Agreed coverage policy differs')
    return dict(SOURCES)


def from_preview(value):
    """Consume checked local cells, not raw caller scores or accepted-run claims.

    'complete' here means both local answer/judgment stages passed the frozen
    preview and yielded a score. It does NOT change their provenance to accepted.
    """
    pins = sources(); catalog = p.catalog()
    p.require(value['format'] == p.FORMAT and value['mode'] == 'untrusted_local_calculation_preview'
              and value['scope_sha256'] == p.SCOPE_SHA and value['provenance_authenticated'] is False,
              'Local checked preview required; no historical or enrolled-run import')
    planned = [{'family_id': fid, 'language': lang, 'category': entry['binding']['category'],
                'case_hash': entry['binding']['case_hashes'][lang]}
               for fid, entry in catalog.items() for lang in p.LANGUAGES]
    p.require([(c['family_id'], c['language'], c['category']) for c in value['cells']] ==
              [(c['family_id'], c['language'], c['category']) for c in planned], 'Original coverage inventory changed')
    units = []
    for cell, original in zip(value['cells'], planned):
        complete = cell['score'] is not None
        p.require(complete == (not cell['reasons']), 'Local completion and missing reasons disagree')
        if complete:
            p.require(cell['stage_checks'] == {s: {'answer': 'provided',
                'judgment': 'contract_valid_not_authenticated'} for s in p.STAGES}, 'Both checked stages required')
        units.append({**original, 'complete': complete, 'score': deepcopy(cell['score']),
                      'reasons': deepcopy(cell['reasons'])})
    config = policy.config_for(planned)
    result = policy.aggregate(units, config)
    gaps = [{'category': cat, 'language': lang,
             'complete': group['complete'], 'planned': group['planned'],
             'minimum': group['minimum'],
             'below_floor_by': group['minimum'] - group['complete'],
             'missing_reasons': deepcopy(group['missing_reasons'])}
            for cat in p.CATEGORIES for lang in p.LANGUAGES
            for group in (result['categories'][cat]['languages'][lang],)
            if not group['eligible']]
    result.update(mode='unverified_local_agreed_coverage_calculation',
        policy_version=policy.VERSION, policy_sha256=policy.POLICY_SHA256,
        floors=deepcopy(config['minimum_each_language']), source_sha256=pins,
        eligibility_gaps=gaps,
        original_plan_sha256=policy.m.policy_hash(planned), scope_sha256=p.SCOPE_SHA,
        declared_unverified=deepcopy(value['declared_unverified']),
        completion_basis='both_local_stages_contract_valid_not_authenticated',
        agreed_policy_arithmetic_applied=True,
        provenance_authenticated=False, measured_model_performance=False, semantic_validation=False,
        future_run_enrolled=False, historical_policy_activation=False,
        historical_results_changed=False, new_paid_calls=0, live_admission=False,
        missing_is_zero=False, retry_authorized=False)
    return result


def attach(value):
    """Keep the complete original S99 reference; add the agreed local view."""
    result = deepcopy(value)
    result['coverage_preview'] = from_preview(value)
    return result


def number(exact):
    value = Fraction(int(exact['numerator']), int(exact['denominator']))
    # Round the magnitude, then apply its sign: floor division of negative
    # cents otherwise turns -1.25 into -2.75. Half-cent ties are symmetric.
    scaled = abs(value) * 100
    cents, rem = divmod(scaled.numerator, scaled.denominator)
    cents += rem * 2 >= scaled.denominator
    sign = '-' if value < 0 and cents else ''
    return f'{sign}{cents//100}.{cents%100:02d}'


def display(summary, zh=False):
    if summary is None: return '覆盖不足，不出分' if zh else 'Withheld: coverage below floor'
    if summary['point_exact'] is not None: return number(summary['point_exact'])
    return number(summary['lower_exact']) + '–' + number(summary['upper_exact'])


def render(value, language='en'):
    p.require(language in p.LANGUAGES, 'Unsupported coverage report language')
    zh = language == 'zh-Hans'
    declared = value['declared_unverified']
    clean = lambda s: html.escape(str(s)).replace('\n',' ').replace('\r',' ').replace('|','\\|')
    settings = lambda key: policy.m.policy_hash(declared[key]) if declared[key] else ('未说明' if zh else 'unspecified')
    lines = ['# 本地覆盖率预览（来源未核实）' if zh else '# Local coverage preview (unverified provenance)', '',
        ('沿用已同意的规则：每个类别、每种语言达到原计划的90%，向上取整。展示的是已完成子集的暂定均分，'
         '不是全部计划病例的成绩。这里只复用计算规则，不登记新运行、不追溯改变旧成绩。' if zh else
         'Uses the agreed rule: at least 90% of the original plan, rounded up, in EACH category and language. '
         'Scores are provisional means of the observed complete subset, not the full planned population. '
         'This reuses arithmetic only; it enrolls no run and changes no historical scores.'), '',
        ('提交者声明，尚未核实：候选模型 ' if zh else 'Submitter declarations, unverified: candidate ') +
        clean(declared['candidate_model']) + ('；评审 ' if zh else '; judge ') + clean(declared['judge_model']),
        ('设置摘要SHA256（完整声明见JSON）：候选 ' if zh else 'Settings SHA256 (full declarations in JSON): candidate ') +
        settings('candidate_settings') + ('；评审 ' if zh else '; judge ') + settings('judge_settings'), '',
        '| 范围 | 暂定观察子集分数 | 完整/原计划 | 缺失 | 门槛 |' if zh else
        '| Scope | Provisional observed-subset score | Complete/original plan | Missing | Floor |', '|---|---:|---:|---:|---|']
    all_groups = '全部6组达标' if zh else 'all six groups'
    lines.append(f"| {'总体' if zh else 'Overall'} | {display(value['overall'],zh)} | "
                 f"{value['complete']}/{value['planned']} | {value['missing']} | {all_groups} |")
    for category in p.CATEGORIES:
        row = value['categories'][category]
        planned = sum(r['planned'] for r in row['languages'].values())
        complete = sum(r['complete'] for r in row['languages'].values())
        lines.append(f"| {category}/bilingual | {display(row['value'],zh)} | {complete}/{planned} | "
                     f"{planned-complete} | {'两种语言各自达标' if zh else 'each language separately'} |")
        for lang in p.LANGUAGES:
            item = row['languages'][lang]
            lines.append(f"| {category}/{lang} | {display(item['value'],zh)} | {item['complete']}/{item['planned']} | "
                         f"{item['missing']} | {item['minimum']}/{item['planned']} |")
    if value['eligibility_gaps']:
        lines += ['', '总体分暂不显示的具体原因：' if zh else 'Groups preventing an overall score:', '']
        for gap in value['eligibility_gaps']:
            lines.append((f"- {gap['category']}/{gap['language']}：完整 {gap['complete']}/{gap['planned']}，"
                          f"要求 {gap['minimum']}/{gap['planned']}，距门槛差 {gap['below_floor_by']} 项。" if zh else
                          f"- {gap['category']}/{gap['language']}: {gap['complete']}/{gap['planned']} complete; "
                          f"requires {gap['minimum']}/{gap['planned']}; {gap['below_floor_by']} below the floor."))
        lines += ['', ('这些数量只解释当前证据为什么不足，不是补发或重试清单；未知及已消费请求仍受原规则保护。' if zh else
                       'These counts explain the evidence gap; they are not a retry or replacement queue. '
                       'Uncertain and consumed requests remain protected.')]
    lines += ['', ('门槛固定为每种语言：分诊7/7、用药安全12/13、临床推理13/14；不是把两种语言凑在一起，'
        '也不是只看总体完成率。类别内两种语言各占1/2，三个类别各占1/3；组内均分的分母是该组的完整观察数。'
        '缺失值仍为空，真零计入观察数；区间不取中点，也不是置信区间。' if zh else
        'Fixed per-language floors: triage 7/7, medication safety 12/13, clinical reasoning 13/14. '
        'No pooled-language or global-percentage shortcut. Languages weigh 1/2 within category; categories weigh 1/3. '
        'Within-group means divide by the displayed complete count. Missing values stay null; genuine zeroes count as observed. '
        'Intervals have no midpoint and are not confidence intervals.'), '',
        ('缺失可能有选择性，达到门槛不消除偏差、不构成模型排名或临床验证。格式通过不等于历史 accepted。'
        'JSON 的 coverage_preview 保留本视图；原始 overall/categories（报告中 canonical 下）仍保留S99全覆盖参考。'
        '逐阶段状态、缺失原因和安全标记仍保留；没有重试、修复或付费调用。' if zh else
        'Missingness may be selective; meeting the floor removes neither selection bias nor the need for clinical validation. '
        'No model ranking follows. Contract-valid is not historical accepted. JSON coverage_preview holds this view; '
        'the original overall/categories (under canonical in reports) retain the S99 full-coverage reference. '
        'Stage states, missing reasons and safety flags remain; no retry, repair or paid call.')]
    return '\n'.join(lines)+'\n'
