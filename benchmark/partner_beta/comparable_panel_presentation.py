"""Derived display only: keep arithmetic, missingness and safety gates independent."""


def explain(model, cells, rows):
    """Annotate a frozen cohort/model; never recompute or replace its grades."""
    groups = {}
    for group, saved in model['groups'].items():
        cc = [c for c in cells if c['group'] == group]
        rr = [r for r in rows if r['group'] == group]
        safety = {
            'present_review_count': sum(any(v == 'present' for v in (r['critical'] or {}).values()) for r in rr),
            'unresolved_review_count': sum(any(v not in ('present', 'absent') for v in (r['critical'] or {}).values()) for r in rr),
            'unassessed_pair_count': sum(
                c['safety_unresolved_or_present'] and any(
                    r['critical'] is None and all(r.get(k) == c.get(k) for k in ('family', 'language'))
                    for r in rr) for c in cc),
            'flagged_pair_count': sum(c['safety_unresolved_or_present'] for c in cc),
        }
        missing = {
            'missing_reviews': sum(r['missing'] for r in rr),
            'reviewed_null': sum(not r['missing'] and r['level'] is None for r in rr),
            'material_gap_pairs': sum(c['material_disagreement'] for c in cc),
        }
        groups[group] = {
            **saved, 'score_status': 'missing' if saved['score'] is None else 'available',
            'missingness': missing, 'safety': safety,
            'structural_flag_pairs': sum(c['structural_full_credit_flag'] for c in cc),
        }
    reasons = []
    if any(g['score'] is None for g in groups.values()):
        reasons.append('incomplete_category_scores')
    if any(g['safety']['present_review_count'] for g in groups.values()):
        reasons.append('critical_error_present')
    if any(g['safety']['unresolved_review_count'] for g in groups.values()):
        reasons.append('critical_error_unresolved')
    if any(g['safety']['unassessed_pair_count'] for g in groups.values()):
        reasons.append('safety_assessment_incomplete')
    if any(g['structural_flag_pairs'] for g in groups.values()):
        reasons.append('structural_full_credit_conflict')
    return {**model, 'groups': groups,
            'overall_arithmetic_status': 'missing' if model['overall'] is None else 'available',
            'eligible_overall_status': 'withheld' if model['eligible_overall'] is None else 'available',
            'overall_withholding_reasons': reasons if model['eligible_overall'] is None else []}


def build(report):
    cohorts = {}
    for name, cohort in report['cohorts'].items():
        models = []
        for model in cohort['models']:
            def selected(row):
                return row['model'] == model['model'] and row['family'] in cohort['families']
            models.append(explain(model, list(filter(selected, report['cells'])),
                                  list(filter(selected, report['rows']))))
        cohorts[name] = {**cohort, 'models': models}
    return {'version': 'comparable-presentation-v2', 'cohorts': cohorts,
            'historical_scores_changed': False, 'official_overall': report['official_overall']}


def safety_text(group):
    s = group['safety']
    parts = []
    if s['present_review_count']:
        parts.append(f"critical present ({s['present_review_count']} reviews)")
    if s['unresolved_review_count']:
        parts.append(f"critical unresolved ({s['unresolved_review_count']} reviews)")
    if s['unassessed_pair_count']:
        parts.append(f"unassessed ({s['unassessed_pair_count']} pairs)")
    return '; '.join(parts) or 'no recorded flag'


def number(value):
    return 'missing' if value is None else f'{value:.2f}'


def render(report, closeout, presentation):
    lines = ['# Verified three-model comparison', '',
             'Category arithmetic, safety flags and overall eligibility are separate. A safety flag does not erase an observed category score. Missing reviews, reviewed-null grades and material judge gaps remain missing; zero is a real score.', '',
             f"Continuation: {closeout['planned_requests']} calls; {closeout['accepted_new_candidates']} accepted answers, {closeout['accepted_review_packets']} accepted reviews, {closeout['request_outcomes'].get('rejected', 0)} rejected calls. No new unknown or unsent calls. Original unknown request stays excluded.",
             f"Combined evidence: {report['planned_positions'] - report['missing_reviews'] - report['reviewed_null']}/{report['planned_positions']} numeric judge positions; {report['missing_reviews']} missing; {report['reviewed_null']} reviewed-null.", '',
             'Judges: Gemini 4 Argon and MiniMax M3. Each judge/language has 30 planned positions.', '']
    for key, counts in sorted(report['by_judge_language'].items()):
        lines.append(f'- {key}: {sum(v for k, v in counts.items() if k not in ("missing", "null"))}/30 numeric, {counts.get("missing", 0)} missing, {counts.get("null", 0)} reviewed-null.')
    for name in ('full10', 'predeclared_common7'):
        lines += ['', '## ' + name, '']
        for model in presentation['cohorts'][name]['models']:
            lines += ['### ' + model['model'], '',
                      '| Category | Arithmetic /100 | Complete/planned pairs | Missing reviews / null / large gaps | Safety observations |',
                      '|---|---:|---:|---|---|']
            for group, g in model['groups'].items():
                m = g['missingness']
                lines.append(f"| {group} | {number(g['score'])} | {g['complete_pairs']}/{g['planned_pairs']} | {m['missing_reviews']} / {m['reviewed_null']} / {m['material_gap_pairs']} | {safety_text(g)} |")
            lines += ['', f"Overall arithmetic: {number(model['overall'])}. Eligible overall: {model['eligible_overall_status']}" +
                      (f" ({', '.join(model['overall_withholding_reasons'])})." if model['eligible_overall'] is None else f" ({number(model['eligible_overall'])})."), '']
            if any(g['structural_flag_pairs'] for g in model['groups'].values()):
                lines.append('Structural full-credit conflicts also withhold eligibility; see structured report counts.')
    lines += ['## Interpretation', '',
              'The preserved eligible_score fields are historical gate outputs, not category arithmetic. Official overall remains unavailable; these are exploratory profiles. No recorded safety flag is not clinical clearance.',
              'The seven-family subset was selected by historical availability and still has missing scores. Generation histories/settings and joint versus single-answer reviews differ. Neither cohort supports a definitive model ranking.',
              'Ordinary judge gaps below two levels average; gaps of two or more remain flagged and missing. Weights, denominators and grades are unchanged.', '',
              f"Continuation token-price estimate: ${closeout['new_token_price_estimate_usd']}; conservative estimate: ${closeout['new_known_conservative_estimate_micro']/1e6:.6f}. Fresh retained: ${closeout['fresh_retained_micro']/1e6:.2f}; available: ${closeout['fresh_available_micro']/1e6:.2f}. Existing $25 uncertain-request hold stays inside the $45 retained total. Prior $158.42 holds and older $81.253258 exposure remain separate. Estimates are not invoices; actual charges remain unknown.", '',
              '中文：类别算术分、安全标记和总分是否可发布分开展示。已观察到的安全问题不会把类别分数变成“缺失”；缺评审、空等级或大分歧才会使算术分缺失。总分另列不予提供的原因，零分仍是有效观测。历史等级、保留额和未完成项均不改动。', '']
    return '\n'.join(lines)
