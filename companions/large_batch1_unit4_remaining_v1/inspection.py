"""Bind 28 authored combined-answer findings after all actual captures are read."""
import json
import time
from . import plan

W = plan.WORK
read, sha = plan.read, plan.preparation.digest


def main():
    authored, table, closed = (read(W / name) for name in (
        'OPERATOR_FINDINGS.json', 'INSPECTION_TABLE.json', 'CLOSEOUT.json'))
    prior = read(plan.ORIGIN / 'INSPECTION.json')
    assert authored['operator_confirmed_full_inspection']
    assert len(authored['findings']) == 28 and len(table['rows']) == 52
    assert all(isinstance(x, str) and len(x) > 30 for x in authored['findings'])
    inherited = read(plan.ORIGIN / 'CLOSEOUT.json')['accepted_answers']
    assert all(closed['accepted_answers'].get(k) == v for k, v in inherited.items())
    assert prior['all_actual_answers_reviews_rationales_invalids_inspected']
    assert prior['all_candidate_raw_envelopes_routing_usage_inspected']
    original = plan.original_plan()
    rows = []
    for pos, slot in enumerate(original['candidate_slots']):
        actual_work = plan.ORIGINAL if pos <= 20 else (plan.ORIGIN if pos == 21 else W)
        actual_pos = pos if pos <= 20 else (0 if pos == 21 else plan.ROOT_POSITIONS.index(pos))
        cp = actual_work / 'run' / f'capture-{actual_pos:02d}.json'
        reviews = [r for r in table['rows'] if r['slot']['answer_slots'] == [slot['id']]]
        assert len(reviews) == (0 if pos in (20,21) else 2)
        review_sources = []
        for row in reviews:
            rp = W / 'run' / f"request-{row['position']:02d}.json"
            cap = W / 'run' / f"capture-{row['position']:02d}.json"
            assert row.get('request_sha256') == (sha(rp) if rp.exists() else None)
            assert row.get('capture_sha256') == (sha(cap) if cap.exists() else None)
            review_sources.append({'position': row['position'],
                'origin_position': plan.POSITIONS[row['position']],
                'request_sha256': row.get('request_sha256'),
                'capture_sha256': row.get('capture_sha256')})
        answer = closed['accepted_answers'].get(slot['id'])
        rows.append({'original_candidate_position': pos, 'candidate_slot': slot['id'],
            'answer_sha256': answer['answer_sha256'] if answer else None,
            'candidate_capture_path': str(cp.relative_to(plan.ROOT)) if cp.exists() else None,
            'candidate_capture_sha256': sha(cp) if cp.exists() else None,
            'review_sources': review_sources, 'finding': authored['findings'][pos]})
    result = {'closeout_sha256': sha(W / 'CLOSEOUT.json'),
        'verification_sha256': sha(W / 'VERIFICATION.json'), 'report_sha256': sha(W / 'REPORT.json'),
        'inspected_at': time.time(), 'all_actual_answers_reviews_rationales_invalids_inspected': True,
        'all_exact_bilingual_rubrics_inspected': True,
        'all_candidate_raw_envelopes_routing_usage_inspected': True,
        'inherited_answer_inspection_sha256': sha(plan.ORIGIN / 'INSPECTION.json'),
        'planned_new_candidates': 6, 'planned_new_reviews': 52,
        'combined_planned_answers': 28, 'combined_planned_reviews': 56,
        'individual_findings': rows, 'residual_issues': authored['residual_issues'],
        'continuation_permitted': authored['continuation_permitted'],
        'semantic_accuracy_certification': False, 'historical_scores_changed': False,
        'new_grader_loop_authorized': False, 'operator_findings_sha256': sha(W / 'OPERATOR_FINDINGS.json')}
    with (W / 'INSPECTION.json').open('x') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print('Bound28 combined findings; both protected UNKNOWNanswers remain missing', flush=True)


if __name__ == '__main__':
    main()
