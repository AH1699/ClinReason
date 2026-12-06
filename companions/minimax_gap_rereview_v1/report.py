"""New sensitivity observations beside original grades; never replacement scores."""
import json
from . import plan


def build(closeout):
    selection = json.loads((plan.WORK / 'SELECTION.json').read_bytes())
    rows = []
    for selected, slot in zip(selection, plan.build()['review_slots']):
        record = next((r for r in closeout['records'] if r['slot']['id'] == slot['id']), None)
        level = record['assessment']['level'] if record else None
        gap = None if level is None else abs(selected['argon_level'] - level)
        rows.append({**selected, 'new_minimax_level': level, 'new_gap_from_argon': gap,
                     'new_review_state': 'missing' if record is None else 'reviewed_null' if level is None else 'numeric',
                     'material_gap_persists': None if gap is None else gap >= 2,
                     'exact_agreement': None if gap is None else gap == 0,
                     'new_request_id': record['request_id'] if record else None,
                     'new_rationale': record['assessment']['review']['rationale'] if record else None})
    return {'version': 'minimax-gap-rereview-v1-report', 'rows': rows,
            'planned': 3, 'numeric': sum(r['new_review_state'] == 'numeric' for r in rows),
            'material_gaps_persisting': sum(r['material_gap_persists'] is True for r in rows),
            'inconclusive': sum(r['material_gap_persists'] is None for r in rows),
            'historical_grades_changed': False, 'historical_aggregates_changed': False,
            'answer_generation_calls': 0, 'clinical_validation': False,
            'interpretation': 'Selected large-gap diagnostic with one new review per answer; context/protocol and sampling vary. Convergence does not establish correctness or isolate a causal protocol effect.'}


def render(report, closeout):
    lines = ['# MiniMax M3 single-answer re-reviews', '',
             '| Saved answer | Argon original | MiniMax original | MiniMax single-answer | New gap | Material gap persists? |',
             '|---|---:|---:|---:|---:|---|']
    for r in report['rows']:
        level = r['new_minimax_level'] if r['new_minimax_level'] is not None else r['new_review_state']
        lines.append(f"| {r['family']} / {r['model']} / {r['language']} | {r['argon_level']} | {r['old_minimax_level']} | {level} | {r['new_gap_from_argon']} | {r['material_gap_persists']} |")
    lines += ['', 'Levels are 0–4. A gap of at least two remains material; a one-level difference is still a difference. Missing/null cannot establish convergence.', '', report['interpretation'], '',
              f"Outcomes: {closeout['request_outcomes']} of3. Conservative cost estimate ${closeout['new_known_conservative_estimate_micro']/1e6:.6f}; token-price estimate ${closeout['new_token_price_estimate_usd']}. Fresh retained ${closeout['fresh_retained_micro']/1e6:.2f}, available ${closeout['fresh_available_micro']/1e6:.2f}. Prior holds remain; actual charges unknown. No historical grade or aggregate changed; no answers regenerated.", '']
    for r in report['rows']:
        lines += [f"## {r['family']} / {r['model']}", '', r['new_rationale'] or 'No accepted numeric review available.', '']
    return '\n'.join(lines)
