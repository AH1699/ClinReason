from . import plan

def build(closeout):
    by = {r['slot']['id']: r for r in closeout['records']}
    rows = []
    for slot in plan.build()['review_slots']:
        record = by.get(slot['id'])
        item = next(x for x in plan.material()['answers'] if x['id'] == slot['selection_id'])
        alias = item['packets'][slot['judge']]['target_observation']
        obs = None
        if record:
            obs = next(o for f in record['assessment']['functions'].values() for o in f['observations'] if o['id'] == alias)
        outcome = next((x for x in closeout['review_outcomes'] if x['slot_id'] == slot['id']), None)
        rows.append({'slot': slot, 'request_id': record['request_id'] if record else None,
                     'review_state': 'numeric' if record and record['assessment']['level'] is not None else 'reviewed_null' if record else 'missing',
                     'level': record['assessment']['level'] if record else None,
                     'target_observation': obs, 'hypothesis': item['host_only_hypothesis'],
                     'hypothesis_is_gold': False, 'outcome': outcome})
    return {'rows': rows, 'planned_reviews': 24, 'numeric': sum(r['review_state'] == 'numeric' for r in rows),
            'reviewed_null': sum(r['review_state'] == 'reviewed_null' for r in rows),
            'missing': sum(r['review_state'] == 'missing' for r in rows),
            'semantic_gate_passed': False, 'reason': 'Requires substantive inspection of all twelve saved answers; no automatic semantic pass',
            'historical_scores_changed': False, 'official_category_or_overall_scores': None}

def render(report, closeout):
    return ('# Twenty-four-review evidence diagnostic\n\n'
            f"Numeric {report['numeric']}/24; reviewed null {report['reviewed_null']}; missing {report['missing']}.\n\n"
            'Read target observations, complete rationales and original passages before interpreting the check. '
            'Host hypotheses are not gold; this is no historical regrade or clinical validation. '
            'The broader panel remains gated on substantive inspection.\n\n'
            f"Retained exposure ${closeout['fresh_retained_micro']/1e6:.2f}; available ${closeout['fresh_available_micro']/1e6:.2f}. Actual charges unknown.\n")
