"""Combined Unit4 descriptive coverage; original sealed report unchanged."""
from . import plan
from companions.broader_wave_reporting_v1 import report as shared


def build(c):
    old = plan.read(plan.ORIGIN / 'CLOSEOUT.json')
    assert all(c['accepted_answers'].get(k) == v for k, v in old['accepted_answers'].items())
    allowed_answers = set(old['accepted_answers']) | {s['id'] for s in plan.build()['candidate_slots']}
    assert set(c['accepted_answers']) <= allowed_answers
    allowed = {s['id'] for s in plan.build()['review_slots']}
    ids = [r['slot']['id'] for r in c['records']]
    assert len(ids) == len(set(ids)) and set(ids) <= allowed
    assert not {r['slot']['id'] for r in old['records']} & set(ids)
    result = shared.build({**c, 'records': old['records'] + c['records']}, plan.original_plan(), plan.bank())
    result['additive_provenance'] = {
        'original_closeout': str((plan.ORIGIN / 'CLOSEOUT.json').relative_to(plan.ROOT)),
        'original_closeout_sha256': plan.preparation.digest(plan.ORIGIN / 'CLOSEOUT.json'),
        'new_planned_calls': 58, 'new_candidate_calls': 6, 'new_planned_reviews': 52,
        'combined_planned_answers': 28, 'combined_planned_reviews': 56,
        'original_report_unchanged': True, 'both_unknown_answers_and_four_reviews_remain_missing': True}
    return result


def render(r, c):
    return ('# Unit4 additive proven-unsent closeout\n\n'
            'Original20answers are retained; only6never-dispatched candidates and52eligible '
            'reviews are in this new scope. Both priorUNKNOWNanswers and their four reviews remain '
            'missing. Denominators remain28answers/56reviews. Costs below cover only '
            'new continuation calls; all old holds remain.\n\n' + shared.render(r, c))
