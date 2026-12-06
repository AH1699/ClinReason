"""Read-only same-protocol comparison through the public partial-outcome route.

Candidate identity is the subject; all measurement identities must match.
No adopted partial aggregation, dimension score, ranking or significance claim.
"""
from copy import deepcopy
from . import partial_outcomes_v1 as p

VERSION = 'matched-comparison-v1-offline'


def _compare_reports(left, right):
    """Internal seam: callers must use compare() to authenticate both snapshots."""
    p.require(left['version'] == right['version'] == p.VERSION, 'Same public report version required')
    p.require(left['fixture_only'] == right['fixture_only'], 'Measured and fixture populations cannot be compared')
    for key in ('planned', 'measurement_sources_sha256', 'mapping_sha256'):
        p.require(left[key] == right[key], 'Comparison source/case/mapping mismatch: '+key)
    a = {k: v for k, v in left['protocol'].items() if k != 'candidate_model'}
    b = {k: v for k, v in right['protocol'].items() if k != 'candidate_model'}
    p.require(a == b, 'Exact judge, settings, protocol and scorer match required')
    result = p.missing.compare(left['planned'], left['comparison_records'], right['comparison_records'],
        left['protocol'], right['protocol'], p.unselected_policy(), fixture_only=left['fixture_only'])
    p.require(result['protocol_compatible'], 'Protocol compatibility changed')
    common = {tuple(x) for x in result['matched_unit_ids']}
    mapping = p.dimensions.build_mapping()

    def subset(view):
        records = []
        for row in view['criterion_records']:
            fid = row['criterion_id'].split('/')[0]
            if (fid, row['language']) in common:
                p.require(row['state'] == 'valid', 'Complete common conversation lacks a criterion')
                records.append(deepcopy(row))
            else:
                # Comparison selection is not a delivery failure. Original
                # request/missing states remain in the adjacent full report.
                records.append({'criterion_id': row['criterion_id'], 'language': row['language'],
                    'state': 'missing', 'status': None,
                    'provenance': {'comparison_exclusion': 'not_in_common_complete_subset',
                                   'original_judgment_state': row['state']}})
        diagnostic = p.dimensions.diagnostic(mapping, records, fixture_only=view['fixture_only'])
        return {'mapping_diagnostic': diagnostic,
            'stage_safety': [deepcopy(x) for x in view['stage_safety'] if (x['family_id'], x['language']) in common],
            'original_safety_and_missingness_retained': True,
            'exclusion_is_not_delivery_failure': True}

    slices = {}
    for category in ('all',)+p.missing.CATEGORIES:
        for language in ('all',)+p.missing.LANGUAGES:
            planned = [x for x in left['planned'] if (category == 'all' or x['category'] == category)
                       and (language == 'all' or x['language'] == language)]
            keys = {(x['family_id'], x['language']) for x in planned}
            lc = {(x['family_id'], x['language']) for x in left['missing_inventory'] if x['complete']}
            rc = {(x['family_id'], x['language']) for x in right['missing_inventory'] if x['complete']}
            slices[category+'/'+language] = {'original_planned': len(keys), 'left_complete': len(keys & lc),
                'right_complete': len(keys & rc), 'common_complete': len(keys & common),
                'excluded_from_common': len(keys-common)}
    same_subject = left['protocol']['candidate_model'] == right['protocol']['candidate_model']
    return {'version': VERSION, 'fixture_only': left['fixture_only'],
        'mode': 'same_subject_consistency_check' if same_subject else
                'mechanical_fixture_comparison_not_model_performance' if left['fixture_only'] else 'same_protocol_measured_inventory',
        'same_subject': same_subject, 'left_snapshot_sha256': left['snapshot_sha256'],
        'right_snapshot_sha256': right['snapshot_sha256'],
        'protocol_comparison': result, 'coverage': slices,
        'left_original': left, 'right_original': right,
        'left_common': subset(left), 'right_common': subset(right),
        'mapping_sha256': left['mapping_sha256'], 'planned_conversations': 68,
        'planned_criterion_language_units': 446,
        'comparison_numeric_eligible': False, 'overall_difference': None, 'dimension_differences': None,
        'ranking': None, 'policy_adopted': False, 'new_provider_calls': 0,
        'limitations': ['Common cases may be selected by failure patterns, not randomly missing.',
            'Retain original denominators alongside the common subset; missing values are never zero.',
            'Raw mapped credit is diagnostic, not an adopted dimension score or a model ranking.',
            'No uncertainty midpoint, statistical confidence interval, fresh holdout or superiority claim.',
            'The authenticated measured adapter currently supports one saved model; fixtures do not supply a second.']}


def compare(left_snapshot, right_snapshot):
    """Authenticate both complete/partial inputs through exactly the same route."""
    return _compare_reports(p.report(left_snapshot), p.report(right_snapshot))


def saved_status():
    """Expose the real comparison gap without inventing another measured model."""
    view = p.report(p.load_saved())
    return {'version': VERSION, 'mode': 'no_second_same_protocol_measured_model',
        'available_model': view['protocol']['candidate_model'], 'available_judge': view['protocol']['judge'],
        'snapshot_sha256': view['snapshot_sha256'], 'complete_conversations': view['complete_conversations'],
        'planned_conversations': 68, 'planned_criterion_language_units': 446,
        'canonical_headline': view['canonical_scorecard']['headline'],
        'ranking': None, 'comparison_numeric_eligible': False, 'new_provider_calls': 0,
        'next_input': 'A separately verified same-protocol candidate run; fixture or old-protocol scores cannot substitute.'}
