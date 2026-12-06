"""Additive Unit 15 readout; the original sealed report remains unchanged."""
from . import plan
from companions.broader_wave_reporting_v1 import report as shared

def build(c):
    original = plan.read(plan.ORIGIN / 'CLOSEOUT.json')
    allowed = {s['id'] for s in plan.build()['review_slots']}
    old_ids = {r['slot']['id'] for r in original['records']}
    new_ids = [r['slot']['id'] for r in c['records']]
    assert len(new_ids) == len(set(new_ids)) and not old_ids.intersection(new_ids)
    assert set(new_ids) <= allowed
    assert c['accepted_answers'] == original['accepted_answers']
    combined = {**c, 'records': original['records'] + c['records']}
    result = shared.build(combined, plan.original_plan(), plan.bank())
    result['additive_provenance'] = {
        'original_closeout': str((plan.ORIGIN/'CLOSEOUT.json').relative_to(plan.ROOT)),
        'original_closeout_sha256': plan.preparation.digest(plan.ORIGIN/'CLOSEOUT.json'),
        'original_numeric_or_null_records': len(original['records']),
        'new_numeric_or_null_records': len(c['records']),
        'new_planned_calls': 29, 'combined_planned_reviews': 56,
        'new_candidate_calls': 0, 'original_report_unchanged': True,
        'unknown50_eight_deferred_and_any_completed_duplicate_reviews_remain_missing': True,
    }
    return result

def render(r,c):
    text = shared.render(r,c)
    return ('# Unit 15 additive proven-unsent review closeout\n\n'
            'This combines the original18 valid reviews with the new29-slot scope. '
            'The denominator remains 56 planned reviews across the original28planned answers (24present). '
            'Original UNKNOWN50 and eight deferred reviews remain missing; exact completed/accounted duplicate reviews remain unsent and missing without grade reuse. '
            'Costs below cover only the new recovery calls; retained holds include all units.\n\n'
            + text)
