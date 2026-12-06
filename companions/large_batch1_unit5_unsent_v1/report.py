"""Combined Unit5 descriptive coverage; original sealed report unchanged."""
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
        'new_planned_calls': 69, 'new_candidate_calls': 23, 'new_planned_reviews': 46,
        'combined_planned_answers': 28, 'combined_planned_reviews': 56,
        'original_report_unchanged': True, 'unknown0_and_dependent_reviews_remain_missing': True}
    return result


def render(r, c):
    return ('# Unit5 additive proven-unsent closeout\n\n'
            'No original answers exist; only23never-dispatched candidates and46eligible '
            'reviews are in this new scope. OriginalUNKNOWN0 and its two reviews remain '
            'missing; four DeepSeek candidates/eight reviews remain deferred. Denominators remain28answers/56reviews. Costs below cover only '
            'new continuation calls; all old holds remain.\n\n' + shared.render(r, c))
