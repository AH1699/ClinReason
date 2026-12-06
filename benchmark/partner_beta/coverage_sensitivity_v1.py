"""Public, count-only policy preview over authenticated reports and named fixtures.

This is decision support, not policy selection. No numeric prospective aggregate,
ranking, imputation, runtime, credentials, transport or admission is available.
"""
from collections import Counter
from copy import deepcopy
from pathlib import Path

from . import partial_outcomes_v1 as p, matched_comparison_v1 as comparison
from . import archived_operator_report_v1 as archive
from scripts.coverage_proposal_counts_v1 import ceiling_count

VERSION = 'coverage-sensitivity-v1-offline'
POLICIES = ('unselected', 'complete_coverage', 'per_language_90')
FAMILY_COUNTS = {'triage': 7, 'medication_safety': 13, 'clinical_reasoning': 14}


def config_for(name, planned):
    p.require(name in POLICIES, 'Only the two discussed illustrative alternatives and unselected default are supported')
    p.require(p.missing.ADOPTED_POLICIES == {}, 'Preview requires the unchanged empty adoption registry')
    counts = Counter((x['category'], x['language']) for x in planned)
    p.require(counts == Counter({(c, l): n for c, n in FAMILY_COUNTS.items() for l in p.missing.LANGUAGES}),
              'Exact original 68-conversation plan required')
    config = p.unselected_policy()
    if name != 'unselected':
        numerator, denominator = (1, 1) if name == 'complete_coverage' else (9, 10)
        config['minimum_each_language'] = {c: {l: ceiling_count(counts[c, l], numerator, denominator)
            for l in p.missing.LANGUAGES} for c in p.missing.CATEGORIES}
        config['arithmetic'] = 'observed_mean_within_language_equal_languages_categories'
        config['intervals'] = 'preserve_bounds_no_midpoint'
    p.missing.validate_config(config, planned)
    return config


def _unit_inventory(units):
    return [{k: deepcopy(x[k]) for k in ('family_id', 'language', 'category', 'case_hash', 'complete', 'reasons')} | {
        'original_score_kind': None if not x['complete'] else 'point' if p.missing.bounds(x['score'])[2] else 'interval_only'} for x in units]


def _original(view):
    """Keep original evidence state next to hypothetical counts, never rewrite it."""
    units = p.missing.inventory(view['planned'], view['comparison_records'], view['protocol'])
    p.require(units == view['missing_inventory'], 'Authenticated report inventory differs')
    return {'snapshot_sha256': view['snapshot_sha256'], 'fixture_only': view['fixture_only'],
        'measured_model_scores': view['measured_model_scores'], 'protocol': deepcopy(view['protocol']),
        'measurement_sources_sha256': view['measurement_sources_sha256'], 'mapping_sha256': view['mapping_sha256'],
        'planned_conversations': 68, 'planned_criterion_language_units': 446,
        'complete_conversations': view['complete_conversations'], 'missing_inventory': _unit_inventory(units),
        'request_state_inventory': deepcopy(view['request_coverage']),
        'criterion_state_counts': dict(sorted(Counter(x['state'] for x in view['criterion_records']).items())),
        'criterion_inventory_sha256': p.r.sha(view['criterion_records']),
        'unassessed_stage_count': sum(x['state'].startswith('unassessed_') for x in view['stage_safety']),
        'uncertain_requests': [{'job_id': x['row']['id'], 'state': x['state'],
            'journal_state': x.get('journal_state'), 'reason': x['reason'],
            'attempts': deepcopy(x.get('attempts', [])), 'safe_to_resend': False}
            for x in view['request_outcomes'] if x['state'] == 'unknown'],
        'canonical_reference_unchanged': {'headline': deepcopy(view['canonical_scorecard']['headline']),
            'categories': deepcopy(view['canonical_scorecard']['categories'])},
        'archive': deepcopy(view.get('archive')), 'raw_dimension_diagnostic': {
            'sha256': p.r.sha(view['mapping_diagnostic']), 'adopted': False,
            'access': 'Use the existing partial_outcomes_v1 or archived_operator_report_v1 detailed report; not reauthored here.'}}


def _counts(preview, config):
    # Always generated through missing.preview with fixture_only=False and no run
    # binding: even mechanical scenarios cannot unlock numeric scores here.
    p.require(not preview['numeric_enabled'] and preview['overall'] is None, 'Numerical policy activation is forbidden')
    categories = {};strata_meet = []
    for c in p.missing.CATEGORIES:
        langs = deepcopy(preview['categories'][c]['languages'])
        p.require(all(x['value'] is None for x in langs.values()), 'Prospective category values must be null')
        flags = [langs[l]['meets_configured_floor'] for l in p.missing.LANGUAGES]
        meets = None if any(x is None for x in flags) else all(flags)
        strata_meet.append(meets)
        n = sum(x['planned'] for x in langs.values());observed = sum(x['complete'] for x in langs.values())
        categories[c] = {'languages': langs, 'planned': n, 'observed_complete': observed,
            'all_language_floors_met': meets, 'prospective_category_score': None,
            'pooled_90_caution_only': {'floor': ceiling_count(n, 9, 10),
                'meets_pooled_count': observed >= ceiling_count(n, 9, 10),
                'per_language_90_all_met': all(langs[l]['complete'] >= ceiling_count(langs[l]['planned'], 9, 10)
                    for l in p.missing.LANGUAGES),
                'pooled_only_is_not_a_selected_policy': True}}
    return {'config': deepcopy(config), 'config_complete_but_not_adopted': preview['configured'],
        'planned_conversations': 68, 'planned_criterion_language_units': 446,
        'observed_complete': preview['planned']-preview['missing'], 'missing_conversations': preview['missing'],
        'categories': categories,
        'all_strata_count_requirements_met': None if any(x is None for x in strata_meet) else all(strata_meet),
        'prospective_overall': None, 'formal_dimension_scores': None, 'operational_score_eligible': False,
        'numeric_enabled': False, 'global_percentage_gate': None, 'missing_is_not_zero': True,
        'interval_treatment': 'Preserve original interval and point counts; no midpoint, interval exclusion or new aggregate.',
        'category_weights': deepcopy(config['category_weights']), 'language_weights': deepcopy(config['language_weights'])}


def _preview(view, policy='unselected', *, excluded=(), scenario_id=None):
    original = _original(view);planned = view['planned'];records = view['comparison_records']
    excluded = set(excluded);all_keys = {(x['family_id'], x['language']) for x in planned}
    p.require(excluded <= all_keys, 'Unknown scenario identity')
    p.require(not excluded or (view['fixture_only'] is True and scenario_id is not None),
              'Never mask measured evidence or infer a failed run from exclusions')
    p.require(scenario_id is None or view['fixture_only'] is True, 'Scenarios require explicit mechanical fixtures')
    selected = [r for r in records if (r['family_id'], r['language']) not in excluded]
    config = config_for(policy, planned)
    value = p.missing.preview(planned, selected, view['protocol'], config, fixture_only=False)
    inventory = _unit_inventory(value['units'])
    for unit in inventory:
        if (unit['family_id'], unit['language']) in excluded:
            unit['reasons'] = ['simulated_coverage_exclusion_not_delivery_failure']
    return {'version': VERSION, 'policy': policy, 'policy_adopted': False,
        'mode': 'mechanical_coverage_scenario' if scenario_id is not None else
                'authenticated_archive_fixture' if view['fixture_only'] else 'authenticated_measured_reference',
        'original_source': original, 'scenario_id': scenario_id,
        'scenario_excluded_ids': [list(x) for x in sorted(excluded)],
        'scenario_exclusions_imply_delivery': False, 'decision_inventory': inventory,
        'count_preview': _counts(value, config), 'new_provider_calls': 0, 'ranking': None}


def preview_saved(policy='unselected'):
    return _preview(p.report(p.load_saved()), policy)


def preview_snapshot(snapshot, policy='unselected'):
    """Authenticate the input; callers cannot pass a self-declared report."""
    return _preview(p.report(snapshot), policy)


def preview_archive(reference_path, reference_sha256, policy='unselected'):
    path = Path(reference_path).absolute()
    p.require(p.r.digest(path) == reference_sha256, 'Exact archive reference hash required')
    return _preview(archive.report_archive(p.r.read(path)), policy)


def _pair(left, right, *, left_excluded=(), right_excluded=(), scenario=False):
    # Reuse the existing authenticated-report compatibility seam. It also
    # rejects measured/fixture mixing and source/mapping/case identity drift.
    compatible = comparison._compare_reports(left, right)
    p.require(compatible['protocol_comparison']['protocol_compatible'], 'Incompatible comparison')
    p.require(not scenario or (left['fixture_only'] and right['fixture_only']), 'No measured masking')
    p.require(scenario or not (left_excluded or right_excluded), 'Exclusions require explicit scenario')
    left_excluded = set(left_excluded);right_excluded = set(right_excluded)
    keys = {(x['family_id'], x['language']) for x in left['planned']}
    p.require(left_excluded <= keys and right_excluded <= keys, 'Unknown comparison scenario identity')
    lr = [r for r in left['comparison_records'] if (r['family_id'], r['language']) not in left_excluded]
    rr = [r for r in right['comparison_records'] if (r['family_id'], r['language']) not in right_excluded]
    alternatives = {}
    for policy in POLICIES:
        config = config_for(policy, left['planned'])
        result = p.missing.compare(left['planned'], lr, rr, left['protocol'], right['protocol'], config, fixture_only=False)
        alternatives[policy] = {'left_common_counts': _counts(result['left_common_subset'], config),
            'right_common_counts': _counts(result['right_common_subset'], config),
            'left_observed_complete': result['left_complete'], 'right_observed_complete': result['right_complete'],
            'common_complete': result['matched_complete'], 'matched_ids': result['matched_unit_ids'],
            'common_inventory': _unit_inventory(result['left_common_subset']['units']),
            'comparison_numeric_eligible': False, 'overall_difference': None, 'ranking': None}
    return {'mode': 'mechanical_asymmetric_overlap' if scenario else compatible['mode'],
        'original_left': _original(left), 'original_right': _original(right),
        'left_scenario_excluded_ids': [list(x) for x in sorted(left_excluded)],
        'right_scenario_excluded_ids': [list(x) for x in sorted(right_excluded)],
        'selection_is_not_delivery_failure': True, 'policy_adopted': False,
        'alternatives': alternatives, 'planned_conversations': 68, 'planned_criterion_language_units': 446,
        'comparison_numeric_eligible': False, 'overall_difference': None, 'formal_dimension_differences': None,
        'ranking': None, 'new_provider_calls': 0}


def compare_snapshots(left_snapshot, right_snapshot):
    return _pair(p.report(left_snapshot), p.report(right_snapshot))


def _scenario_specs(planned):
    """Predeclared identity-only selection; no score or outcome is consulted."""
    strata = {(c, l): sorted((x['family_id'], x['language']) for x in planned
        if x['category'] == c and x['language'] == l) for c in p.missing.CATEGORIES for l in p.missing.LANGUAGES}
    specs = [('all_complete', [])]
    specs += [('missing_one__'+c+'__'+l, strata[c, l][:1]) for c in p.missing.CATEGORIES for l in p.missing.LANGUAGES]
    specs += [('missing_two__'+c+'__'+l, strata[c, l][:2]) for c in ('medication_safety', 'clinical_reasoning') for l in p.missing.LANGUAGES]
    specs += [('empty', sorted((x['family_id'], x['language']) for x in planned))]
    return specs


def _alternatives(view, **kwargs):
    results = [_preview(view, policy, **kwargs) for policy in POLICIES]
    return {'original_source': results[0]['original_source'], 'mode': results[0]['mode'],
        'scenario_id': results[0]['scenario_id'], 'scenario_excluded_ids': results[0]['scenario_excluded_ids'],
        'decision_inventory': results[0]['decision_inventory'],
        'alternatives': {x['policy']: x['count_preview'] for x in results},
        'policy_adopted': False, 'scenario_exclusions_imply_delivery': False}


def fixture_scenarios():
    """Twelve count boundaries + one interval fixture + one overlap example."""
    base = p.report(p.fixture(model='coverage-mechanical-fixture-A'))
    original = _original(base);cases = []
    for name, excluded in _scenario_specs(base['planned']):
        case = _alternatives(base, excluded=excluded, scenario_id=name)
        # One separate source inventory is shared, not copied or modified per
        # hypothetical exclusion. This fixture is never a measured snapshot.
        case.pop('original_source');cases.append(case)
    intervals = p.report(p.fixture(model='coverage-mechanical-interval-fixture', unclear=True))
    interval_case = _alternatives(intervals, scenario_id='interval_only_full')
    right = p.report(p.fixture(model='coverage-mechanical-fixture-B'))
    ids = sorted((x['family_id'], x['language']) for x in base['planned']
        if x['category'] == 'medication_safety' and x['language'] == 'en')
    overlap = _pair(base, right, left_excluded=ids[:1], right_excluded=ids[1:2], scenario=True)
    return {'source_fixture': original, 'selection_rule': 'category/language then lexically sorted family/language identity; never scores',
        'scenarios': cases, 'interval_scenario': interval_case, 'asymmetric_overlap': overlap,
        'simulated_exclusions_are_not_actual_dispatch_states': True, 'numerical_aggregate_demonstration': None}
