"""Adopted coverage rule for explicitly bound future runs only.

Pure reporting: no execution, credential access, enrollment or historical
activation. The future controller must authenticate a pre-dispatch binding;
caller flags or a newly computed hash cannot register an old run here.
"""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import hashlib
import re

from . import missing_reporting_v1 as m
from scripts.coverage_proposal_counts_v1 import ceiling_count

VERSION = 'future-coverage-90-v1'
AUTHORITY = 'Sentinel_820f46dee54c81918b51967f3bf1990b'
ROOT = Path(__file__).resolve().parents[2]
SOURCES = ('benchmark/partner_beta/coverage_policy_v1.py',
           'benchmark/partner_beta/missing_reporting_v1.py',
           'scripts/coverage_proposal_counts_v1.py')
POLICY = {
    'version': VERSION, 'adopted_for_future_runs': True, 'authority': AUTHORITY,
    'threshold': {'numerator': 9, 'denominator': 10, 'rounding': 'ceiling'},
    'unit': 'originally_planned_complete_conversation_in_each_topic_and_language',
    'complete': 'both_candidate_and_judge_stages_accepted_and_stored_conversation_score',
    'arithmetic': 'observed_mean_within_language_equal_languages_categories',
    'intervals': 'preserve_bounds_no_midpoint',
    'language_weights': {language: '1/2' for language in m.LANGUAGES},
    'category_weights': {category: '1/3' for category in m.CATEGORIES},
    'comparison': 'common_complete_cases_original_plan_floors_identical_protocol_and_sources',
    'historical_activation': False, 'stage_or_critical_error_rules_changed': False,
}
POLICY_SHA256 = m.policy_hash(POLICY)
LIMITATIONS = [
    'Provisional mean of the observed complete subset, not the full planned population.',
    'Missing or unmatched cases may be selective; coverage does not remove selection bias.',
    'Scoring bounds are not confidence intervals; no midpoint is substituted.',
    'No global model ranking or clinical validation is established.',
]


def sources():
    return {name: hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in SOURCES}


def config_for(planned):
    counts = Counter((row['category'], row['language']) for row in planned)
    config = {'version': 'prospective-missing-reporting-v1',
              'minimum_each_language': {cat: {lang: ceiling_count(counts[cat, lang], 9, 10)
                  for lang in m.LANGUAGES} for cat in m.CATEGORIES},
              **{key: deepcopy(POLICY[key]) for key in
                 ('arithmetic', 'intervals', 'category_weights', 'language_weights')}}
    m.validate_config(config, planned)
    return config


def binding_template(run_id, planned, protocol, measurement_sources_sha256, mapping_sha256):
    """Prepare a future manifest, NOT an enrollment or permission to dispatch.

    A future trusted controller must save this before the first dispatch and
    authenticate the exact run, original plan and result origins. No such live
    controller binding is shipped in this increment.
    """
    m.require(m.policy_hash(POLICY) == POLICY_SHA256, 'Adopted policy changed')
    m.require(type(run_id) is str and bool(re.fullmatch(r'[A-Za-z0-9_-]+', run_id)), 'Exact future run ID required')
    for value in (measurement_sources_sha256, mapping_sha256):
        m.require(type(value) is str and bool(re.fullmatch(r'[0-9a-f]{64}', value)), 'Source/mapping digest required')
    m.inventory(planned, [], protocol)
    return {'version': VERSION, 'policy_sha256': POLICY_SHA256, 'run_id': run_id,
            'original_plan': deepcopy(planned), 'original_plan_sha256': m.policy_hash(planned),
            'protocol': deepcopy(protocol), 'measurement_sources_sha256': measurement_sources_sha256,
            'mapping_sha256': mapping_sha256, 'config': config_for(planned),
            'implementation_sha256': sources(), 'binding_stage': 'before_first_dispatch',
            'historical_rebind_allowed': False}


def resolve_future_binding(run_id):
    raise PermissionError('No future run enrolled; historical/caller-supplied activation forbidden')


def checked(snapshot):
    # Resolve first: historical input never becomes numeric via a caller flag.
    binding = resolve_future_binding(snapshot['run_id'])
    m.require(set(snapshot) == {'run_id', 'binding_sha256', 'planned', 'protocol',
                               'measurement_sources_sha256', 'mapping_sha256', 'records'}, 'Exact future snapshot required')
    expected = binding_template(snapshot['run_id'], snapshot['planned'], snapshot['protocol'],
                                snapshot['measurement_sources_sha256'], snapshot['mapping_sha256'])
    m.require(binding == expected and snapshot['binding_sha256'] == m.policy_hash(binding),
              'Original future plan/protocol/source/policy binding differs')
    m.require(all(row.get('origin_run_id') == snapshot['run_id'] and
                  row.get('origin_binding_sha256') == snapshot['binding_sha256'] for row in snapshot['records']),
              'Result belongs to another run or policy binding')
    return binding, m.inventory(snapshot['planned'], snapshot['records'], snapshot['protocol'])


def aggregate(units, config):
    """Existing stored scores/intervals only; no stage scoring or imputation."""
    categories = {}
    for cat in m.CATEGORIES:
        languages = {}
        for lang in m.LANGUAGES:
            original = [u for u in units if (u['category'], u['language']) == (cat, lang)]
            observed = [u for u in original if u['complete']]
            floor = config['minimum_each_language'][cat][lang]
            eligible = len(observed) >= floor
            languages[lang] = {
                'planned': len(original), 'complete': len(observed), 'missing': len(original)-len(observed),
                'minimum': floor, 'eligible': eligible,
                'point': sum(m.bounds(u['score'])[2] for u in observed),
                'interval_only': sum(not m.bounds(u['score'])[2] for u in observed),
                'hard_fail_count': sum(u['score']['hard_fail'] for u in observed),
                'review_flagged_count': sum(bool(u['score']['independent_dimension_review']) for u in observed),
                'missing_reasons': dict(sorted(Counter(reason for u in original if not u['complete']
                                                       for reason in u['reasons']).items())),
                'value': m.summarize([m.bounds(u['score']) for u in observed]) if eligible else None,
            }
        values = [languages[lang]['value'] for lang in m.LANGUAGES]
        categories[cat] = {'languages': languages, 'eligible': all(values),
                           'value': m.summarize([m.unpack(v) for v in values]) if all(values) else None}
    values = [categories[cat]['value'] for cat in m.CATEGORIES]
    return {'planned': len(units), 'complete': sum(u['complete'] for u in units),
            'missing': sum(not u['complete'] for u in units), 'units': deepcopy(units),
            'categories': categories, 'overall_eligible': all(values),
            'overall': m.summarize([m.unpack(v) for v in values]) if all(values) else None,
            'provisional': True, 'missing_is_not_zero': True, 'global_percentage_gate': None,
            'limitations': deepcopy(LIMITATIONS), 'ranking': None}


def report(snapshot):
    binding, units = checked(snapshot)
    return {'version': VERSION, 'policy_sha256': POLICY_SHA256, 'policy_adopted': True,
            'mode': 'adopted_future_run', 'run_id': snapshot['run_id'],
            'binding_sha256': snapshot['binding_sha256'], 'policy': deepcopy(POLICY),
            'original_plan_sha256': binding['original_plan_sha256'],
            'protocol': deepcopy(binding['protocol']), 'measurement_sources_sha256': binding['measurement_sources_sha256'],
            'mapping_sha256': binding['mapping_sha256'], 'floors': deepcopy(binding['config']['minimum_each_language']),
            **aggregate(units, binding['config'])}


def difference(left, right):
    if left is None or right is None:
        return None
    a, b = m.unpack(left), m.unpack(right)
    point = a[2] and b[2]
    return {'kind': 'point' if point else 'scoring_interval',
            'lower_exact': m.exact(a[0]-b[1]), 'upper_exact': m.exact(a[1]-b[0]),
            'point_exact': m.exact(a[0]-b[0]) if point else None,
            'meaning': 'left_minus_right_common_observed_subset_not_general_model_superiority'}


def compare(left, right):
    lb, lu = checked(left); rb, ru = checked(right)
    for field in ('original_plan', 'original_plan_sha256', 'measurement_sources_sha256',
                  'mapping_sha256', 'policy_sha256', 'config'):
        m.require(lb[field] == rb[field], 'Comparison original plan/policy/source mismatch: '+field)
    comparable = lambda protocol: {key: value for key, value in protocol.items() if key != 'candidate_model'}
    m.require(comparable(lb['protocol']) == comparable(rb['protocol']), 'Comparison measurement protocol mismatch')
    common = {(a['family_id'], a['language']) for a, b in zip(lu, ru) if a['complete'] and b['complete']}
    def subset(units):
        result = deepcopy(units)
        for unit in result:
            if (unit['family_id'], unit['language']) not in common:
                unit.update(complete=False, score=None, reasons=['not_in_common_complete_subset'])
        return aggregate(result, lb['config'])
    a, b = subset(lu), subset(ru)
    original_left, original_right = aggregate(lu, lb['config']), aggregate(ru, rb['config'])
    return {'version': VERSION, 'policy_sha256': POLICY_SHA256, 'policy_adopted': True,
            'mode': 'adopted_future_common_subset', 'left_run_id': left['run_id'], 'right_run_id': right['run_id'],
            'left_binding_sha256': left['binding_sha256'], 'right_binding_sha256': right['binding_sha256'],
            'original_plan_sha256': lb['original_plan_sha256'], 'planned': len(lu), 'common_complete': len(common),
            'common_ids': [list(key) for key in sorted(common)],
            'left_complete': original_left['complete'], 'right_complete': original_right['complete'],
            'left_unmatched_complete': original_left['complete']-len(common),
            'right_unmatched_complete': original_right['complete']-len(common),
            'left_original': original_left, 'right_original': original_right,
            'left_common': a, 'right_common': b, 'comparison_eligible': a['overall_eligible'] and b['overall_eligible'],
            'overall_difference': difference(a['overall'], b['overall']),
            'category_differences': {cat: difference(a['categories'][cat]['value'], b['categories'][cat]['value'])
                                     for cat in m.CATEGORIES},
            'missing_is_not_zero': True, 'selection_is_not_delivery_failure': True,
            'limitations': deepcopy(LIMITATIONS), 'ranking': None}
