"""Read-only proposed ceiling counts; no scoring or executable eligibility policy."""
from collections import Counter
from fractions import Fraction
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
PROPOSAL = 'docs/proposals/coverage_eligibility_v1.json'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def ceiling_count(planned, numerator, denominator):
    require(type(planned) is int and planned > 0, 'Positive integer planned count required')
    require(type(numerator) is int and type(denominator) is int
            and 0 < numerator <= denominator, 'Threshold must be an exact fraction in (0, 1]')
    return (planned * numerator + denominator - 1) // denominator


def count_table(families, numerator=9, denominator=10):
    return {category: {
        'planned_each_language': n,
        'minimum_each_language': ceiling_count(n, numerator, denominator),
        'minimum_bilingual_with_language_floor': 2 * ceiling_count(n, numerator, denominator),
        'planned_bilingual': 2 * n,
        'minimum_pooled_only': ceiling_count(2 * n, numerator, denominator),
    } for category, n in families.items()}


def check(root=ROOT):
    root = Path(root)
    read = lambda p: json.loads((root / p).read_text())
    digest = lambda p: hashlib.sha256((root / p).read_bytes()).hexdigest()
    proposal = read(PROPOSAL)
    require(proposal['status'] == 'proposal_pending_owner_threshold_arithmetic_decision'
            and proposal['effective'] is False and proposal['framework_approved'] is True
            and proposal['exact_threshold_approved'] is False
            and proposal['paid_calls_authorized'] == 0
            and proposal['applies_to_completed_v2'] is False, 'Proposal silently made effective')
    panel = proposal['panel']
    require(digest(panel['scope_file']) == panel['scope_sha256'], 'Planned scope changed')
    for path, expected in proposal['source_sha256'].items():
        require(digest(path) == expected, 'Original source changed: ' + path)
    # Read only the predeclared family/category metadata, not any model results.
    bindings = read(panel['scope_file'])['family_bindings']
    require(len({x['family_id'] for x in bindings}) == len(bindings) == 34, 'Duplicate/planned family drift')
    counts = dict(Counter(x['category'] for x in bindings))
    require(counts == panel['families_by_category'], 'Planned category counts differ')
    require(panel['languages'] == ['en', 'zh-Hans']
            and panel['required_stages'] == ['initial', 'update']
            and panel['planned_conversations'] == 2 * sum(counts.values()) == 68, 'Unit/language/stage drift')
    recommended = proposal['recommended_bundle']
    require(recommended['threshold']['numerator'] == 9
            and recommended['threshold']['denominator'] == 10
            and recommended['threshold']['rounding'] == 'ceiling', 'Example threshold changed')
    require(recommended['category_weights'] == {c: '1/3' for c in counts}
            and recommended['language_weights'] == {'en': '1/2', 'zh-Hans': '1/2'}, 'Weights changed')
    require(sum(map(Fraction, recommended['category_weights'].values())) == 1, 'Category weights do not sum to one')
    recovery = recommended['recovery_limit']
    require(recovery['status'] == 'proposed_not_effective'
            and recovery['per_new_malformed_judge_slot'] == 1
            and recovery['total_per_frozen_manifest_version'] == 6
            and recovery['runtime_window_reset_allowed'] is False
            and recovery['raw_failure_preserved'] is True
            and recovery['distinct_linked_attempt_identity'] is True
            and recovery['selection'] == 'first_valid_not_best_score'
            and recovery['uncertain_attempts_retain_claim_and_cost_reserve'] is True
            and recovery['manual_routine_call_approval_gate_added'] is False, 'Recovery wording/scope drift')
    table = count_table(counts)
    require(table == proposal['count_examples_90'], 'Stored ceiling table is incorrect')
    frozen = read(proposal['preserved_result']['delivery_receipt'])
    for path, expected in frozen['artifact_sha256'].items():
        require(digest(path) == expected, 'Completed v2 deliverable changed: ' + path)
    return {'proposal_version': proposal['version'], 'effective': False,
            'basis': 'predeclared family/category counts only, not observed outcomes',
            'counts_90': table,
            'joint_per_language_floor_total': sum(x['minimum_bilingual_with_language_floor'] for x in table.values()),
            'joint_pooled_floor_total': sum(x['minimum_pooled_only'] for x in table.values()),
            'totals_are_not_independent_overall_thresholds': True,
            'per_language_95_counts': {c: ceiling_count(n, 19, 20) for c, n in counts.items()},
            'model_scores_evaluated': 0, 'provider_calls': 0,
            'recovery_limit_is_proposed_and_manifest_wide': True,
            'old_sources_and_final_v2_deliverables_preserved': True}


if __name__ == '__main__':
    print(json.dumps(check(), ensure_ascii=False, sort_keys=True, indent=2))
