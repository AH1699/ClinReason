"""Descriptive matched-case differences and missingness bounds, never regrading.

Only the pinned broad-study first-score snapshot is used. Bounds describe the
finite planned cohort if missing scores could be anywhere in [0, 100]. They
are not filled scores, confidence intervals, new category scores or rankings.
"""
from collections import Counter, defaultdict
from copy import deepcopy
from decimal import Decimal, localcontext, ROUND_HALF_UP, ROUND_FLOOR, ROUND_CEILING
from fractions import Fraction
import hashlib
from itertools import combinations
import json
from pathlib import Path

from . import evidence_report as report, item_diagnostics as diagnostic

ROOT = Path(__file__).resolve().parents[2]
LANGUAGES = ('en', 'zh-Hans')


def require(value, message):
    if not value:
        raise ValueError(message)


def point(value):
    require(type(value) in (int, float) and 0 <= value <= 100, 'Invalid original point')
    return Fraction(str(value))


def number(value, rounding=ROUND_HALF_UP):
    if value is None:
        return None
    with localcontext() as context:
        context.prec = 80
        display = (Decimal(value.numerator) / Decimal(value.denominator)).quantize(Decimal('.01'), rounding=rounding)
    return {'numerator': value.numerator, 'denominator': value.denominator,
            'display': format(abs(display) if display == 0 else display, '.2f')}


def sign(value):
    return None if value is None else (value > 0) - (value < 0)


def paired_difference(left, right):
    """Maps of planned family -> original point or None; no row is imputed."""
    require(type(left) is dict and type(right) is dict and bool(left) and left.keys() == right.keys(),
            'Identical nonempty planned family sets required')
    a = {k: None if v is None else point(v) for k, v in left.items()}
    b = {k: None if v is None else point(v) for k, v in right.items()}
    both = [k for k in a if a[k] is not None and b[k] is not None]
    av, bv = [x for x in a.values() if x is not None], [x for x in b.values() if x is not None]
    available = sum(av) / len(av) - sum(bv) / len(bv) if av and bv else None
    common = sum(a[k] - b[k] for k in both) / len(both) if both else None
    lower = upper = Fraction(0)
    cells = []
    for family in sorted(a):
        # These endpoints are hypothetical extremes, not replacement records.
        alo, ahi = (Fraction(0), Fraction(100)) if a[family] is None else (a[family], a[family])
        blo, bhi = (Fraction(0), Fraction(100)) if b[family] is None else (b[family], b[family])
        lo, hi = alo - bhi, ahi - blo
        lower += lo; upper += hi
        cells.append({'family_id': family, 'original_left': left[family], 'original_right': right[family],
            'both_usable': family in both, 'difference_bounds': [number(lo), number(hi)]})
    lower /= len(a); upper /= len(a)
    direction = ('positive' if lower > 0 else 'negative' if upper < 0 else
                 'exact_tie' if lower == upper == 0 else 'not_determined')
    return {'planned_families': len(a), 'common_usable': len(both), 'left_usable': len(av), 'right_usable': len(bv),
        'families_with_missing_score': len(a) - len(both),
        'available_case_difference': number(available), 'common_case_difference': number(common),
        'available_vs_common_sign_changed': None if available is None or common is None else sign(available) != sign(common),
        'available_vs_common_direction_reversed': None if available is None or common is None else sign(available) * sign(common) < 0,
        'full_planned_difference_bounds': {'lower': number(lower, ROUND_FLOOR), 'upper': number(upper, ROUND_CEILING),
            'width': number(upper - lower), 'direction': direction, 'denominator': len(a),
            'interpretation': 'Finite-cohort worst-case sensitivity, NOT a confidence interval or filled score.'},
        'cells': cells}


def analyze(source):
    require(source['policy']['equal_family_weights'] is True
            and source['policy']['numeric_mean'] == 'sum of original usable point scores / usable families; not planned denominator'
            and source['policy']['model_overall_aggregation'] is None
            and source['B_arm_included'] is False and source['controls_or_repeats_included'] is False,
            'Only the unchanged equal-family first-score policy is supported')
    report.category_rows(source)  # Retain the original coverage/panel checks.
    groups = defaultdict(dict); pointers = {}; splits = {}
    for index, cell in enumerate(source['cells']):
        row = cell['canonical']; family = row['family_id']
        raw = json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
        require(hashlib.sha256(raw).hexdigest() == cell['canonical_sha256'], 'Original canonical record changed')
        require(family in source['family_catalog'] and source['family_catalog'][family]['category'] == cell['category'],
                'Family/category binding differs')
        require(row['cell_id'] == '__'.join((family, row['language'], row['candidate_model'])), 'Original cell identity differs')
        key = cell['category'], row['language'], row['judge'], row['candidate_model']
        require(family not in groups[key], 'Duplicate candidate/family first-score row')
        require(cell['availability'] in ('usable_point', 'missing'), 'Unsupported saved availability; do not invent a point')
        if cell['availability'] == 'usable_point':
            require(row['stage_status'] == {'initial': 'accepted', 'update': 'accepted'}
                and row['score']['score_version'] == source['source']['scoring_version'], 'Invalid usable score provenance')
            point(row['score']['point_score'])
            value = row['score']['point_score']
        else:
            require(row['score'] is None and bool(cell['missing_reasons']), 'Missing score cannot carry a replacement point')
            value = None
        groups[key][family] = value
        pointers[key, family] = {'source_pointer': cell['source_pointer'], 'portable_pointer': f'/cells/{index}',
            'canonical_sha256': cell['canonical_sha256'], 'availability': cell['availability'],
            'stage_status': deepcopy(row['stage_status']), 'missing_reasons': deepcopy(cell['missing_reasons'])}
        require(family not in splits or splits[family] == row['split'], 'Historical split differs')
        splits[family] = row['split']
    expected = {(cat, lang, judge, model) for cat in report.CATEGORIES for lang in LANGUAGES
                for judge in report.JUDGES for model in report.MODELS}
    require(set(groups) == expected, 'Incomplete planned comparison panel')
    slices = {}
    for index, row in enumerate(source['language_slices']):
        key = row['category'], row['language'], row['judge'], row['candidate_model']
        families = {f for f, value in source['family_catalog'].items() if value['category'] == row['category']}
        require(groups[key].keys() == families == set(row['planned_family_ids']), 'Planned families changed; never shrink denominator')
        total = sum((point(x) for x in groups[key].values() if x is not None), Fraction(0))
        require(total == Fraction(row['point_sum']), 'Saved point sum differs')
        mean = number(total / row['usable_denominator']) if row['usable_denominator'] else None
        require((mean['display'] if mean else None) == row['available_case_mean_display'], 'Saved mean differs')
        slices[key] = {'source_pointer': f'/language_slices/{index}', 'saved': deepcopy(row)}
    records = []
    for category in report.CATEGORIES:
        for language in LANGUAGES:
            for judge in report.JUDGES:
                for left, right in combinations(report.MODELS, 2):
                    ka, kb = (category, language, judge, left), (category, language, judge, right)
                    result = paired_difference(groups[ka], groups[kb])
                    for cell in result['cells']:
                        f = cell['family_id']
                        cell.update(historical_split=splits[f], left_source=pointers[ka, f], right_source=pointers[kb, f])
                    records.append({'category': category, 'language': language, 'judge': judge,
                        'left_model': left, 'right_model': right, 'difference_order': 'left minus right',
                        'original_slices': {'left': slices[ka], 'right': slices[kb]}, **result})
    strata = []
    for category in report.CATEGORIES:
        for language in LANGUAGES:
            for judge in report.JUDGES:
                rows = [r for r in records if (r['category'], r['language'], r['judge']) == (category, language, judge)]
                strata.append({'category': category, 'language': language, 'judge': judge, **counts(rows)})
    return {'format': 'saved-category-comparison-sensitivity', 'source': diagnostic.SOURCE,
        'source_sha256': diagnostic.SOURCE_SHA, 'source_protocol': deepcopy(source['source']),
        'summary': counts(records), 'strata': strata, 'comparisons': records,
        'bounds_policy': {'missing_range': [0, 100], 'equal_family_weights': True,
            'denominator': 'all originally planned families within this category/language/judge',
            'display_rounding': 'bounds outward to 2 decimals; differences half-up; exact fractions retained',
            'missingness_independence_assumed': False, 'missing_at_random_assumed': False},
        'judge_or_language_pooled': False, 'candidate_settings_matched': False,
        'historical_scores_changed': False, 'missing_scores_filled': False,
        'new_overall_score': None, 'new_category_scores': None, 'ranking': None,
        'clinical_validation': False, 'new_paid_calls': 0,
        'limitations': [
            'Descriptive differences of stored scores, not clinical or causal model superiority. Candidate settings may differ.',
            'Bounds address missing outcomes only: they do not quantify sampling, judge error or semantic-boundary uncertainty.',
            'The 120 comparisons reuse the same 320 cells; counts are not independent trials or statistical confidence.',
            'Common-case subsets are descriptive and may be selective. They never replace original available-case category means.',
            'Historical split labels remain exposed. No new holdout, selection, regrading, missing-score recovery or overall aggregation.',
            'Contextual certainty, shared qualifiers and specialist equivalence remain unresolved.']}


def counts(rows):
    return {'comparisons': len(rows),
        'complete_pairs': sum(r['families_with_missing_score'] == 0 for r in rows),
        'pairs_with_missing_scores': sum(r['families_with_missing_score'] > 0 for r in rows),
        'missing_pairs_direction_not_determined': sum(r['families_with_missing_score'] > 0
            and r['full_planned_difference_bounds']['direction'] == 'not_determined' for r in rows),
        'available_vs_common_sign_changed': sum(r['available_vs_common_sign_changed'] is True for r in rows),
        'available_vs_common_direction_reversed': sum(r['available_vs_common_direction_reversed'] is True for r in rows),
        'direction_counts': dict(Counter(r['full_planned_difference_bounds']['direction'] for r in rows))}


def build():
    raw = (ROOT / diagnostic.SOURCE).read_bytes()
    require(hashlib.sha256(raw).hexdigest() == diagnostic.SOURCE_SHA, 'Saved comparison source changed')
    return analyze(json.loads(raw))


def render(value, language='en'):
    require(language in LANGUAGES, 'Unsupported comparison language')
    zh = language == 'zh-Hans'; s = value['summary']
    names = dict(zip(report.CATEGORIES, ('分诊', '用药安全', '临床推理'))) if zh else dict(zip(report.CATEGORIES, report.CATEGORIES))
    lines = ['# 分类比较：缺分会改变什么？' if zh else '# Category comparisons: sensitivity to missing scores', '',
        (f"共有 {s['comparisons']} 组同类别、同语言、同评审的模型配对；{s['complete_pairs']} 组覆盖完整，"
         f"{s['pairs_with_missing_scores']} 组存在缺分。其中 {s['missing_pairs_direction_not_determined']} 组无法在允许缺失分数取 0–100 的情况下确定差值正负。" if zh else
         f"{s['comparisons']} model pairs within category/language/judge: {s['complete_pairs']} complete, "
         f"{s['pairs_with_missing_scores']} with missing scores. For {s['missing_pairs_direction_not_determined']} of those incomplete pairs, "
         'the sign is not determined when missing outcomes may lie anywhere in 0–100.'), '',
        (f"改为只比较双方都有分数的病例后，{s['available_vs_common_sign_changed']} 组差值符号变化"
         f"（其中 {s['available_vs_common_direction_reversed']} 组正负方向相反）。这不是改旧成绩，而是揭示比较样本不一致的影响。" if zh else
         f"Restricting to common usable cases changes the sign for {s['available_vs_common_sign_changed']} pairs "
         f"({s['available_vs_common_direction_reversed']} strict reversals). These subset comparisons do not replace original means."), '',
        '| 类别 | 语言 | 评审 | 配对 | 有缺分 | 缺分下方向未定 |' if zh else
        '| Category | Language | Judge | Pairs | With missing | Sign undetermined under missingness |',
        '|---|---|---|---:|---:|---:|']
    for row in value['strata']:
        lines.append(f"| {names[row['category']]} | {row['language']} | {row['judge']} | {row['comparisons']} | "
                     f"{row['pairs_with_missing_scores']} | {row['missing_pairs_direction_not_determined']} |")
    lines += ['', ('边界是原计划样本的极端情况分析，不是置信区间，也没有把缺分填成零。'
        '模型设置并不完全相同，不能据此排名或宣布临床能力高低。重复使用同一批记录的 120 组配对不是独立试验。'
        '用 --json 看逐病例原值、来源、共同样本差值和完整计划分母的上下界。' if zh else
        'Bounds are finite-cohort worst cases, not confidence intervals or zero-imputed scores. '
        'Candidate settings differ: no ranking or clinical-superiority claim. The 120 overlapping pairs are not independent trials. '
        'Use --json for original per-case values/sources, common-case differences and full-planned-denominator bounds.'), '']
    return '\n'.join(lines)
