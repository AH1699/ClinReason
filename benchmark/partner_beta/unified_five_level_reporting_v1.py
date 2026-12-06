"""Portable descriptive readout of one closed development panel, no regrading."""
from collections import Counter
from pathlib import Path
import hashlib
import json
from . import unified_five_level_panel_v1 as material
from .unified_scoring_v1 import sha
from .unified_scoring_design_v1 import require

ROOT = Path(__file__).resolve().parents[2]
SOURCE = 'data/projections/unified_five_level_native_v1.json'
SOURCE_SHA = 'd9d208169e63ff396b579ad2515638ad2ad8f26c323ee7a082dbe3d60f3191f0'


def contrast(left, right):
    if left is None or right is None: return 'unavailable'
    return 'ordered' if left < right else 'tied' if left == right else 'reversed'


def analyze(closeout):
    copy = dict(closeout); digest = copy.pop('result_sha256')
    require(sha(copy) == digest and closeout['source_and_ledger_equality_verified'], 'Verified saved closeout required')
    require(closeout['planned_requests'] == 24 and len(closeout['groups']) == 3, 'Fixed panel denominator')
    fixed = material.build(); samples = material.load()['samples']; observations = []; slices = []; pairs = []; contrasts = []
    bank = {}; safety = {}; reviewable_ids = set(); expected = {}
    for source, group in zip(fixed['plans'], closeout['groups']):
        control = source['control_id']; result = group['collector']; rows = result['records']
        require(result['planned_criterion_observations'] == 28, 'Preserve seven requirements in both languages and judges')
        for r in rows:
            k = (control, r['language'], r['criterion_id'], r['judge'])
            require(k not in bank, 'Duplicate observation'); bank[k] = r
            safety[(control, r['language'], r['stage_id'], r['judge'])] = r['safety_state']
        for criterion in source['plan']['criteria']:
            anchor = source['sources']['anchors'][criterion['anchor_sha256']]
            if anchor['boundary_mode'] == 'unresolved': continue
            lang = criterion['language']; cid = criterion['criterion_id']; reviewable_ids.add(cid)
            sample = next(s for s in samples if s['control_id'] == control and s['language'] == lang)
            hypothesis = sample['development_expectations'][criterion['stage_id'] + '/' + cid.rsplit('/', 1)[1]]
            expected[control, lang, cid] = hypothesis
            levels = {}
            for judge in source['plan']['judges']:
                row = bank.get((control, lang, cid, judge)); level = row['level'] if row and row['state'] == 'accepted' else None
                levels[judge] = level
                observations.append({'control': control, 'language': lang, 'criterion': cid, 'judge': judge,
                    'judge_model': source['plan']['judge_models'][judge], 'settings_sha256': source['plan']['judge_settings_sha256'][judge],
                    'expected_development_hypothesis_not_gold': hypothesis, 'observed_level': level,
                    'state': row['state'] if row else 'no_saved_receipt',
                    'request_id': row['request_id'] if row else None,
                    'rationale': row['rationale'] if row else None, 'evidence': row['evidence'] if row else []})
            gap = None if None in levels.values() else abs(levels['google'] - levels['minimax'])
            pairs.append({'control': control, 'language': lang, 'criterion': cid, 'levels': levels, 'gap': gap,
                          'state': 'incomplete' if gap is None else 'withheld_gap_at_least_two' if gap >= 2 else 'matching' if gap == 0 else 'one_level_difference'})
    require(len(observations) == 36 and len(pairs) == 18, 'Reviewable denominators changed')
    for judge in ('google', 'minimax'):
        for lang in ('en', 'zh-Hans'):
            selected = [r for r in observations if r['judge'] == judge and r['language'] == lang]
            numeric = [r for r in selected if r['observed_level'] is not None]
            slices.append({'judge': judge, 'model': selected[0]['judge_model'], 'language': lang,
                'planned_requests': 6, 'planned_observations': 21, 'reviewable_observations': 9,
                'unreviewable_observations': 12, 'numeric_observations': len(numeric),
                'missing_reviewable_observations': 9-len(numeric),
                'level_counts': dict(Counter(str(r['observed_level']) for r in numeric)),
                'hypothesis_matches_not_accuracy': sum(r['observed_level'] == r['expected_development_hypothesis_not_gold'] for r in numeric)})
            for cid in sorted(reviewable_ids):
                for left, right in (('control-a', 'control-b'), ('control-b', 'control-c')):
                    def value(control):
                        r = next(r for r in selected if r['control'] == control and r['criterion'] == cid)
                        return r['observed_level']
                    l, r = value(left), value(right)
                    contrasts.append({'judge': judge, 'language': lang, 'criterion': cid,
                        'intended_boundary': f'{expected[left,lang,cid]}–{expected[right,lang,cid]}',
                        'observed_left': l, 'observed_right': r, 'state': contrast(l, r)})
    language_pairs = []
    for control in ('control-a', 'control-b', 'control-c'):
        for judge in ('google', 'minimax'):
            for cid in sorted(reviewable_ids):
                vals = {lang: next(r['observed_level'] for r in observations if (r['control'],r['judge'],r['criterion'],r['language']) == (control,judge,cid,lang)) for lang in ('en','zh-Hans')}
                language_pairs.append({'control':control,'judge':judge,'criterion':cid,'levels':vals,
                    'state':'incomplete' if None in vals.values() else 'same' if len(set(vals.values())) == 1 else 'different'})
    numeric = sum(r['observed_level'] is not None for r in observations)
    require(numeric == sum(g['collector']['numeric_criterion_observations'] for g in closeout['groups']), 'Observation totals disagree')
    return {'planned_requests':24, 'request_outcomes':closeout['outcomes'], 'review_outcomes':closeout['review_outcomes'],
        'planned_observations':84, 'reviewable_observations':36, 'unreviewable_observations':48,
        'numeric_observations':numeric, 'missing_reviewable_observations':36-numeric, 'total_missing_observations':84-numeric,
        'slices':slices, 'observations':observations, 'judge_pairs':pairs, 'judge_pair_counts':dict(Counter(p['state'] for p in pairs)),
        'planned_original_judge_pairs':42, 'unreviewable_judge_pairs':24,
        'boundary_contrasts':contrasts, 'boundary_counts':dict(Counter(r['state'] for r in contrasts)),
        'language_pairs':language_pairs, 'language_pair_counts':dict(Counter(p['state'] for p in language_pairs)),
        'safety_stage_judge_reviews_observed':len(safety), 'planned_safety_stage_judge_reviews':24,
        'safety_state_counts':dict(Counter(safety.values())),
        'category_scores':[g['collector']['result']['six_groups'] for g in closeout['groups']],
        'raw_overall_scores':[g['collector']['result']['raw_overall'] for g in closeout['groups']],
        'eligible_overall_scores':[g['collector']['result']['eligible_overall'] for g in closeout['groups']],
        'budget':{'fresh_cap_micro':100000000,'new_retained_micro':closeout['new_retained_micro'],
            'fresh_available_micro':closeout['fresh_available_micro'], 'known_conservative_estimate_micro':closeout['known_conservative_estimate_micro'],
            'prior_retained_micro':67420000,'older_separate_liabilities_usd':'81.253258','actual_charges_unknown':True},
        'historical_scores_changed':False,'clinical_validation':False,'candidate_model_performance':False,
        'development_hypotheses_are_not_gold':True,'mixed_resolution_adopted':False,'missing_as_zero':False}


def build():
    raw = (ROOT / SOURCE).read_bytes()
    require(hashlib.sha256(raw).hexdigest() == SOURCE_SHA, 'Closed projection changed')
    value = json.loads(raw)
    require(value['closeout']['test_only'] is False and value['analysis'] == analyze(value['closeout']), 'Projection differs from saved closeout')
    return value


def render(value, language='en'):
    a = value['analysis']; b = a['budget']; zh = language == 'zh-Hans'
    if zh:
        return (f"## 统一五档开发试验已结项\n\n24次计划评审的执行结果：{a['request_outcomes']}。"
                f"84个原计划观察中，{a['numeric_observations']}个有数值，{a['total_missing_observations']}个缺失；其中48个由于评分描述未解决，始终保留空值。"
                f"18组可评审的双评比较：{a['judge_pair_counts']}；24组预先设计的等级边界比较：{a['boundary_counts']}。\n\n"
                f"新额度保留${b['new_retained_micro']/1e6:.2f}、可用${b['fresh_available_micro']/1e6:.2f}；保守用量估计${b['known_conservative_estimate_micro']/1e6:.6f}已包含在预留内，真实账单未知。"
                "这是对同一已曝光病例的人工构造答案进行开发性评审，不是临床验证或候选模型排名。分类与总分仍留空；三档、二元扩展尚未采用，旧成绩不变。\n\n")
    return (f"## Unified five-level development panel closed\n\nOutcomes versus 24 planned reviews: {a['request_outcomes']}. "
            f"{a['numeric_observations']}/84 planned criterion observations are numeric; {a['total_missing_observations']} remain missing, including all 48 unreviewable observations. "
            f"The 18 reviewable judge pairs: {a['judge_pair_counts']}. The 24 preplanned boundary contrasts: {a['boundary_counts']}.\n\n"
            f"Fresh allowance: ${b['new_retained_micro']/1e6:.2f} retained / ${b['fresh_available_micro']/1e6:.2f} available; the ${b['known_conservative_estimate_micro']/1e6:.6f} conservative usage estimate is inside the retained hold, not an invoice. "
            "These are model reviews of authored controls on one exposed family, not clinical validation or candidate-model rankings. Category/overall remain missing; the mixed-resolution proposal is pending and historical scores stay unchanged.\n\n")
