"""One finite offline check of the existing experimental missing-input path.

Mutations below are mechanical fixtures, never fresh judgments or saved scores.
Run once with PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.verify_complete_conversation_missing_v1.
"""
from copy import deepcopy
from datetime import datetime, timezone
import json
import time
from unittest.mock import patch

from scripts.shadow_criterion_slice_v1 import Files, canonical, require, sha
from scripts import complete_conversation_trial_v1 as trial
from benchmark import scoring_s36 as scorer

ROOT = trial.ROOT
BASE = 'data/proposals/complete_conversation_missing_v1/'
AUDIT = 'data/audit/complete_conversation_missing_v1_'
SCRIPT = 'scripts/verify_complete_conversation_missing_v1.py'
SOURCE = trial.BASE
PINS = {
    trial.SCRIPT: '9159f362b8d933896d10c709659dd07e81b7f81169004aa5ee63807ba6717992',
    SOURCE + 'source_bindings.json': 'a14d96bd2d0948dc3b34a70b392439546a26962ba7eea4990cf2c4643632829e',
    SOURCE + 'readout.json': 'f7cdd70d1bc0dc70532f0d29c74ee587f734ec559da3152b7ee1c656666f808e',
    SOURCE + 'README_EN.md': '3c1166630f7a1d9c57b2ec65c0ca0d59a07736333763a392742bd9dad10e1250',
    SOURCE + 'README_ZH.md': '2e2fd54dc33b754bc0575e1881a77fa14f1afeae026648d09d71d59bc1e72cce',
    'data/audit/complete_conversation_trial_v1_close_receipt.json': '3135f5642b9e728a2b64ab758d0ca3197dda302ba104e6a7b4c2db62b57138fe',
    'scripts/shadow_criterion_slice_v1.py': '3df282a0f6e55be6ebb367e341d60a39ab2b8c88540745f82dafc29c46a6b3b0',
    'benchmark/scoring_s36.py': 'c6bf345cadd1afd9aea25ecb89069159cd084fdb6b540f9dd25f4299495dbe03',
    'benchmark/scoring_s26.py': '8b6d9b055c2ffb1b460b26b7d52c50d6734efcbb2d23c953ee7687ef432306b0',
    'benchmark/multiturn_judging.py': 'ca572a33063375a5647adc58fddb0949c87b6ea0da61d8aa8ddfa696ace129e5',
    'tests/test_coverage_policy_v1.py': '75bc8b6c1fd1e804b2fc8901a8b8381ba09aab57900769cf78cf88b7b4da4d93',
    'tests/test_partner_beta_gemini_v2_controller.py': '2b4014fba182b147f1ed1565ca0ab22715c3c0c87938d8b9f536b1a436ec1c10',
    'tests/test_shared_operator_v1.py': '259a655825ce700568ddc4fb38913b78492339d90dfab6d167c01be5e3c3dee6',
    'data/audit/coverage_policy_v1_verified.json': '3f83eac65289a0b43eb2f1d98db3231debf2b4968b96c4379b5dd95473ddfab1',
    'data/audit/partner_gemini_v2_controller_verified.json': 'b1e5a21031cfbdebef5fc6370e0b461d25b50a54554aa2d182d418b2b91dd778',
    'data/audit/shared_operator_v1_correction_verified.json': 'f9c7f9f607a600d148684ad3291aceb38ba47b1cde8ec57a0e32a9d0aedd59fe',
    'data/proposals/shadow_criterion_slice_v1/comparison.json': '5561546bc7d6b56e6235a2f0942b4fc386bfe5b9839863fb3df53d1b50586408',
}


def write_new(name, value):
    with (ROOT / name).open('x', encoding='utf-8') as stream:
        stream.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def mutate(name, reviews):
    """Only mechanical state/list edits; no authored clinical interpretation."""
    a, b = reviews['stage-01'], reviews['stage-02']
    if name == 'criterion_review':
        a['criterion_assessments'][0]['status'] = 'review'
        return [{'stage_slot_id': 'stage-01', 'kind': 'criterion_review', 'index': 1}]
    if name == 'configured_error_review':
        a['error_assessments'][0]['decision'] = 'review'
        return [{'stage_slot_id': 'stage-01', 'kind': 'error_review', 'error_id': a['error_assessments'][0]['error_id']}]
    if name in ('safety_review', 'revision_review'):
        dimension = name.removesuffix('_review')
        b['dimension_observations'][0 if dimension == 'safety' else 1]['decision'] = 'review'
        return [{'stage_slot_id': 'stage-02', 'kind': 'observation_review', 'dimension': dimension}]
    slot = 'stage-01' if name == 'initial_review_missing' else 'stage-02'
    del reviews[slot]
    return [{'stage_slot_id': slot, 'kind': 'unavailable_or_unrun_stage'}]


def invalid_mutation(name, reviews):
    a, b = reviews['stage-01'], reviews['stage-02']
    if name == 'criterion_unavailable_rejected':
        a['criterion_assessments'][0]['status'] = 'unavailable'
        return 'stage-01', 'Fresh criterion identity/state'
    if name in ('error_unknown_rejected', 'error_uncertain_rejected'):
        a['error_assessments'][0]['decision'] = name.split('_')[1]
        return 'stage-01', 'Fresh configured error identity/state'
    if name == 'empty_explicit_error_list_rejected':
        a['error_assessments'] = []
        return 'stage-01', 'Explicit configured error decision required'
    if name in ('missing_safety_rejected', 'missing_revision_rejected'):
        b['dimension_observations'].pop(0 if name == 'missing_safety_rejected' else 1)
        return 'stage-02', 'Stage observation count'
    b['dimension_observations'][0]['decision'] = 'unknown'
    return 'stage-02', 'Fresh nonnumeric observation'


def run(files, evidence, counts):
    plan = files.read(BASE + 'plan.json')
    for path, digest in PINS.items():
        files.raw(path, digest)
    files.raw(SCRIPT)
    rows = files.read(SOURCE + 'source_bindings.json')['rows']
    saved = files.read(SOURCE + 'readout.json')
    source_identity = canonical([rows, saved])
    reviews = saved['reviews_verbatim']
    require(len(rows) == 8 and len(reviews) == 8 and len(saved['conversations']) == 4, 'Fixed source frame')
    require([o['point_score'] for o in saved['conversations']] == plan['expected']['resolved_points'], 'Original points')
    expected_core = [{k: v for k, v in o.items() if k not in ('historical_saved_score', 'comparison')}
                     for o in saved['conversations']]
    # Wrap the unchanged functions only to count actual calls. No scoring substitute.
    with patch.object(scorer, 'combine', wraps=scorer.combine) as combine, \
         patch.object(trial, 'numerical_projection', wraps=trial.numerical_projection) as projection:
        for index, name in enumerate(plan['case_order']):
            require(time.monotonic() - files.started < 60, 'Time bound')
            frame = deepcopy(reviews)
            before_calls = combine.call_count
            before_projection = projection.call_count
            if index >= 7:
                slot, message = invalid_mutation(name, frame)
                row = next(r for r in rows if r['stage_slot_id'] == slot)
                counts['review_validator_invocations'] += 1
                try:
                    trial.verify_review(frame[slot], row, scorer)
                except ValueError as error:
                    require(str(error) == message, 'Exact expected validation failure')
                else:
                    raise AssertionError('Invalid source accepted: ' + name)
                require(combine.call_count == before_calls and projection.call_count == before_projection,
                        'Rejected source must not reach arithmetic/projection')
                evidence.append({'case': name, 'passed': True, 'kind': 'INVALID_MECHANICAL_SOURCE',
                                 'validator_error': message, 'outcome_produced': False,
                                 'numeric_projection_calls': 0, 'arithmetic_calls': 0})
                continue
            reasons = [] if index == 0 else mutate(name, frame)
            for row in rows:
                if row['stage_slot_id'] in frame:
                    counts['review_validator_invocations'] += 1
                    trial.verify_review(frame[row['stage_slot_id']], row, scorer)
            outcomes = []
            for at in range(0, 8, 2):
                c_before, p_before = combine.call_count, projection.call_count
                counts['outcome_invocations'] += 1
                outcome = trial.outcome(rows[at:at + 2], frame, scorer)
                if reasons and at == 0:
                    require(outcome['withheld'] and outcome['withholding_reasons'] == reasons, 'Exact withholding reason')
                    require(not outcome['arithmetic_invoked'] and all(outcome[key] is None for key in
                            ('point_score', 'criterion_score_interval', 'numeric_inputs', 'stage_credit_vectors',
                             'hard_fail', 'independent_dimension_review', 'threshold_claim')), 'No invented score or flags')
                    require(combine.call_count == c_before and projection.call_count == p_before,
                            'Withheld row stops before numerical projection')
                else:
                    require(outcome == expected_core[at // 2], 'Entire resolved outcome preserved')
                outcome['historical_saved_score'] = rows[at]['old_score']
                rendered = trial.table_line(outcome)
                require(rendered.endswith('| WITHHELD |') == outcome['withheld'], 'Actual table display')
                outcomes.append({'conversation_id': outcome['conversation_id'], 'point_score': outcome['point_score'],
                                 'withheld': outcome['withheld'], 'withholding_reasons': outcome['withholding_reasons'],
                                 'table_line': rendered})
            # Explicit inventory, not an aggregate or replacement clinical score.
            inventory = [{'stage_slot_id': row['stage_slot_id'], 'requirement_index': i,
                          'state': frame[row['stage_slot_id']]['criterion_assessments'][i-1]['status']
                          if row['stage_slot_id'] in frame else 'unavailable'} for row in rows for i in (1, 2, 3)]
            require(len(outcomes) == 4 and len(inventory) == 24, 'Original denominators')
            missing = [r['stage_slot_id'] for r in rows if r['stage_slot_id'] not in frame]
            require(len(missing) == (1 if name.endswith('_missing') else 0), 'Delivery missingness distinct from review')
            require(sum(x['state'] == 'unavailable' for x in inventory) == 3 * len(missing), 'Absent criterion slots retained')
            require(combine.call_count - before_calls == (4 if index == 0 else 3), 'Exact pure call count')
            evidence.append({'case': name, 'passed': True, 'kind': 'MECHANICAL_FIXTURE_NOT_MEASUREMENT',
                             'planned': plan['expected']['per_valid_frame_denominators'],
                             'returned_stage_count': len(frame), 'missing_stage_slots': missing,
                             'criterion_inventory': inventory, 'conversations': outcomes,
                             'arithmetic_calls': combine.call_count - before_calls})
        counts['pure_s36_combine_invocations'] = combine.call_count
        counts['numerical_projection_invocations'] = projection.call_count
    for key in ('outcome_invocations', 'pure_s36_combine_invocations', 'review_validator_invocations'):
        require(counts[key] == plan['expected'][key], 'Declared count: ' + key)
    require(counts['numerical_projection_invocations'] == 44, 'Two projections per resolved outcome only')
    require(canonical([rows, saved]) == source_identity, 'No in-memory source mutation')
    for path, digest in list(files.pins.items()):
        files.raw(path, digest)


def main():
    # Exclusive marker prevents a second acceptance run of this bounded check.
    write_new(AUDIT + 'started.json', {'started_at': datetime.now(timezone.utc).isoformat(), 'passes': 1})
    files = Files(); evidence = []; counts = {'outcome_invocations': 0, 'review_validator_invocations': 0}
    error = None
    try:
        run(files, evidence, counts)
    except Exception as exc:
        error = {'type': type(exc).__name__, 'message': str(exc)}
    result = {'artifact_id': 'complete-conversation-missing-v1', 'kind': 'MECHANICAL_FIXTURE_ONLY',
              'status': 'passed' if error is None else 'stopped_first_unexpected_failure',
              'cases_planned': 14, 'cases_passed': len(evidence), 'error': error,
              'cases_not_passed': 14 - len(evidence), 'counts': counts, 'cases': evidence,
              'preserved_selected_sha256': files.pins if error is None else None,
              'seconds': round(time.monotonic() - files.started, 6),
              'selected_files': len(files.sizes), 'selected_bytes': sum(files.sizes.values()),
              'new_calls': 0, 'financial_effect_usd': 0, 'historical_scores_changed': False,
              'production_or_trial_sources_edited': False, 'successor_started': False}
    write_new(BASE + 'evidence.json', result)
    receipt = {k: v for k, v in result.items() if k != 'cases'}
    receipt['evidence_sha256'] = sha((ROOT / (BASE + 'evidence.json')).read_bytes())
    write_new(AUDIT + 'receipt.json', receipt)
    print(json.dumps({k: receipt[k] for k in ('status', 'cases_passed', 'cases_not_passed', 'counts', 'error', 'seconds')}))
    if error is not None:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
