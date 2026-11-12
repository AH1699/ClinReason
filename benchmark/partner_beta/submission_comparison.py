"""Two unverified local submissions; no enrollment, historical import or I/O writes.

Reuse the frozen preview and agreed coverage math. Differences require identical
observed cases and matching explicit declarations; caller provenance is never
upgraded to provider-authenticated evidence.
"""
from copy import deepcopy
import html

from . import submission_coverage as coverage, submission_report as reports

p = coverage.p
FORMAT = 'clinreason-local-submission-comparison-v1'
UNSPECIFIED = {'', 'not_specified', 'not_supplied', 'not specified', 'not supplied',
               'unspecified', 'unknown', 'default', 'provider_default'}


def explicit(value):
    if value is None: return False
    if isinstance(value, str): return value.strip().lower() not in UNSPECIFIED
    if isinstance(value, dict): return bool(value) and all(explicit(v) for v in value.values())
    if isinstance(value, list): return all(explicit(v) for v in value)
    return True  # Explicit JSON numbers and booleans; [] may mean no tools.


def declaration_issues(left, right):
    issues = []
    for side, declared in [('left', left), ('right', right)]:
        for key in ('candidate_model', 'judge_model'):
            if declared[key].strip().lower() in UNSPECIFIED:
                issues.append(side + ':' + key + ':unspecified')
        for key in ('candidate_settings', 'judge_settings'):
            if not explicit(declared[key]):
                issues.append(side + ':' + key + ':unspecified')
    for key in ('judge_model', 'candidate_settings', 'judge_settings'):
        # JSON identity avoids Python treating True and 1 as equal declarations.
        if reports.encoded(left[key]) != reports.encoded(right[key]):
            issues.append(key + ':mismatch')
    return issues


def selected(view, category=None, language=None):
    cells = [c for c in view['cells'] if (category is None or c['category'] == category)
             and (language is None or c['language'] == language)]
    local = view['coverage_preview']
    if category is None:
        value = local['overall']; reference = view['overall']
    else:
        group = local['categories'][category]
        value = group['value'] if language is None else group['languages'][language]['value']
        reference = view['categories'][category]['bilingual' if language is None else language]
    identities = {(c['family_id'], c['language']) for c in cells if c['score'] is not None}
    return {'value': deepcopy(value), 'full_coverage_reference': deepcopy(reference),
            'planned': len(cells), 'complete': len(identities), 'missing': len(cells)-len(identities),
            'hard_fail_count': sum(bool(c['score'] and c['score']['hard_fail']) for c in cells),
            'review_flagged_count': sum(bool(c['score'] and c['score']['independent_dimension_review']) for c in cells)}, identities


def analyze(left_input, right_input):
    for value in (left_input, right_input):
        reports.no_credentials(value)
        reports.encoded(value)  # Finite JSON only, including settings.
    # These checks enforce the exact case/anchor/source generation, stages,
    # visible answer context and judgment evidence. Bad stage contracts retain
    # the existing missing-score treatment; scope/schema mismatches are refused.
    left = coverage.attach(p.analyze(left_input))
    right = coverage.attach(p.analyze(right_input))
    for key in ('scope_sha256', 'scorer_version', 'reporting_reference_sha256'):
        p.require(left[key] == right[key], 'Local comparison source mismatch: ' + key)
    for key in ('original_plan_sha256', 'policy_sha256', 'source_sha256'):
        p.require(left['coverage_preview'][key] == right['coverage_preview'][key],
                  'Local comparison policy/plan mismatch: ' + key)
    issues = declaration_issues(left['declared_unverified'], right['declared_unverified'])
    scopes = [(None, None)] + [(cat, lang) for cat in p.CATEGORIES for lang in (None, *p.LANGUAGES)]
    rows = []
    for cat, lang in scopes:
        a, ai = selected(left, cat, lang); b, bi = selected(right, cat, lang)
        reasons = list(issues)
        if a['value'] is None: reasons.append('left:coverage_below_floor')
        if b['value'] is None: reasons.append('right:coverage_below_floor')
        if ai != bi: reasons.append('observed_case_sets_differ')
        rows.append({'category': cat, 'language': lang, 'left': a, 'right': b,
            'common_complete': len(ai & bi), 'left_only_complete': len(ai-bi),
            'right_only_complete': len(bi-ai), 'both_missing': a['planned']-len(ai | bi),
            'same_observed_cases': ai == bi, 'withholding_reasons': reasons,
            'difference': coverage.policy.difference(a['value'], b['value']) if not reasons else None})
    cells = []
    for a, b in zip(left['cells'], right['cells']):
        key = ('family_id', 'language', 'category')
        p.require(all(a[k] == b[k] for k in key), 'Local comparison cell order/identity mismatch')
        cells.append({**{k: a[k] for k in key}, 'left': deepcopy(a), 'right': deepcopy(b),
                      'both_complete': a['score'] is not None and b['score'] is not None})
    return {'format': FORMAT, 'mode': 'unverified_local_comparison',
        'inputs': {'left_content_sha256': reports.sha(left_input), 'right_content_sha256': reports.sha(right_input)},
        'scope_sha256': p.SCOPE_SHA, 'scorer_sources_sha256': dict(p.SOURCES),
        'left': left, 'right': right, 'rows': rows, 'cells': cells,
        'eligibility': {'declarations_match': not issues, 'declaration_issues': issues,
            'overall_difference_available': rows[0]['difference'] is not None,
            'settings_check': 'exact_nonempty_declarations_only_omitted_defaults_not_inferred',
            'same_provider_or_same_model_bias_controlled': False,
            'supplied_provenance_authenticated': False, 'controlled_model_comparison': False},
        'planned_conversations_each': len(cells), 'common_scope_verified': True,
        'common_subset_reaggregation': False, 'missing_is_zero': False,
        'finer_observations_included': False, 'ranking': None, 'clinical_validation': False,
        'historical_results_changed': False, 'provider_authenticated_results': False,
        'new_paid_calls': 0, 'live_admission': False, 'retry_authorized': False}


def read(left_path, right_path):
    a, ah = reports.read(left_path); b, bh = reports.read(right_path)
    result = analyze(a, b)
    result['inputs'].update(left_file_sha256=ah, right_file_sha256=bh)
    return result


def render(value, language='en'):
    p.require(language in p.LANGUAGES, 'Unsupported comparison language')
    zh = language == 'zh-Hans'
    clean = lambda s: html.escape(str(s)).replace('\n', ' ').replace('\r', ' ').replace('|', '\\|').replace('`', '\\`')
    lines = ['# 两份本地提交比较' if zh else '# Two local submissions', '',
        ('这是提交者提供材料的计算预览，来源、设置完整性及评审正确性均未认证。固定34病例族、68个双阶段对话；'
         '沿用每种语言7/7、12/13、13/14的覆盖门槛。没有合并旧运行或细粒度等级。' if zh else
         'Calculation preview of supplied material; provenance, settings completeness and judge correctness are unverified. '
         'Fixed 34-family/68-conversation scope with per-language floors 7/7, 12/13 and 13/14. Historical runs and finer grades stay separate.'), '']
    for side, label in [('left', '左侧' if zh else 'Left'), ('right', '右侧' if zh else 'Right')]:
        declared = value[side]['declared_unverified']
        lines.append(f"{label}: {clean(declared['candidate_model'])}; judge={clean(declared['judge_model'])}; "
                     f"candidate settings SHA256={reports.sha(declared['candidate_settings'])}; "
                     f"judge settings SHA256={reports.sha(declared['judge_settings'])}")
    lines += ['', ('只比较明确声明且完全相同的设置及评审；未填的服务商默认值不推断。即使两侧各自覆盖达标，'
        '实际有分病例不一致时仍不显示差值，不另选共同子集重算。差值为左减右，不能当成排名。' if zh else
        'Differences require matching explicit settings/judge declarations; omitted provider defaults are not inferred. '
        'Even if both sides meet coverage, different observed case sets withhold the difference; no common-subset reaggregation. '
        'Differences are left minus right, not a ranking.'), '',
        '| 范围 | 左值 | 左完整/计划 | 右值 | 右完整/计划 | 差值 | 未显示原因 |' if zh else
        '| Scope | Left value | Left complete/planned | Right value | Right complete/planned | Difference | Withholding reasons |',
        '|---|---:|---:|---:|---:|---:|---|']
    for row in value['rows']:
        name = (row['category'] or ('总体' if zh else 'overall')) + ('/'+(row['language'] or 'bilingual') if row['category'] else '')
        a, b = row['left'], row['right']
        difference = coverage.display(row['difference'], zh) if row['difference'] is not None else '—'
        lines.append(f"| {name} | {coverage.display(a['value'],zh)} | {a['complete']}/{a['planned']} | "
                     f"{coverage.display(b['value'],zh)} | {b['complete']}/{b['planned']} | {difference} | "
                     f"{'; '.join(row['withholding_reasons']) or '—'} |")
    row = value['rows'][0]
    lines += ['', (f"覆盖配对：双方完整{row['common_complete']}/68，仅左{row['left_only_complete']}，仅右{row['right_only_complete']}，双方缺分{row['both_missing']}。" if zh else
        f"Coverage pairing: both complete {row['common_complete']}/68; left only {row['left_only_complete']}, right only {row['right_only_complete']}, both missing {row['both_missing']}."),
        (f"安全标记（只数已有评分）：左 hard fail={row['left']['hard_fail_count']}、独立维度待复核={row['left']['review_flagged_count']}；右 hard fail={row['right']['hard_fail_count']}、待复核={row['right']['review_flagged_count']}。" if zh else
         f"Safety flags on scored cells: left hard failures={row['left']['hard_fail_count']}, review flagged={row['left']['review_flagged_count']}; right hard failures={row['right']['hard_fail_count']}, review flagged={row['right']['review_flagged_count']}."), '',
        ('缺分明细（固定顺序前八条，完整清单见JSON）：' if zh else 'Missing-score details (first eight in fixed order; full inventory in JSON):')]
    missing = [c for c in value['cells'] if not c['both_complete']]
    for cell in missing[:8]:
        lines.append(f"- {cell['family_id']}/{cell['language']}: left="+
                     ('; '.join(cell['left']['reasons']) or 'complete')+'; right='+
                     ('; '.join(cell['right']['reasons']) or 'complete'))
    if not missing: lines.append('两侧均无缺分。' if zh else 'Neither side has a missing score.')
    lines += ['', ('分数仍是已观察子集的暂定结果。区间保留评分歧义，不取中点，不是置信区间；真零不当缺分。'
        'JSON保留两侧原完整覆盖参考、当前覆盖预览、逐阶段状态、缺失原因和安全标记。格式校验不证明调用来源或临床能力，'
        '也不证明更新阶段实际看到了哪些历史消息。没有付费调用、回填、重试或模型优越性结论。' if zh else
        'Values remain provisional observed-subset results. Intervals retain scoring ambiguity, without midpoint or confidence claims; genuine zero is not missing. '
        'JSON keeps both full-coverage references, current coverage previews, stage states, missing reasons and safety flags. '
        'Contract validation authenticates neither provider origin nor clinical competence, and cannot prove the context actually sent at update. '
        'No paid calls, backfill, retries or superiority claims.')]
    return '\n'.join(lines)+'\n'
