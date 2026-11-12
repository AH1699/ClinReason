"""Prospective coverage mechanics, isolated from frozen scoring and live dispatch.

Coverage inventories are always available. Numeric aggregation is an explicitly
labelled fixture preview, or requires a trusted adopted configuration binding.
The adoption registry is deliberately empty. No policy is adopted by this module.
"""
from collections import Counter
from copy import deepcopy
from fractions import Fraction
import hashlib
import json

CATEGORIES = ('triage', 'medication_safety', 'clinical_reasoning')
LANGUAGES = ('en', 'zh-Hans')
STAGES = ('initial', 'update')
STATES = {'accepted', 'rejected', 'unknown', 'not_dispatched', 'dependency_blocked', 'absent_record'}
PROTOCOL_FIELDS = {'version', 'candidate_model', 'judge', 'judge_settings_sha256', 'candidate_settings_sha256', 'scorer_sha256'}
ADOPTED_POLICIES = {}  # Future reviewed binding: policy hash -> exact prospective run IDs.


def require(ok, message):
    if not ok:
        raise ValueError(message)


def policy_hash(config):
    return hashlib.sha256(json.dumps(config, sort_keys=True, separators=(',', ':'),
                                    allow_nan=False).encode()).hexdigest()


def validate_config(config, planned):
    require(set(config) == {'version', 'minimum_each_language', 'arithmetic', 'intervals',
                           'category_weights', 'language_weights'}, 'Explicit complete policy required')
    require(config['version'] == 'prospective-missing-reporting-v1', 'Wrong mechanics version')
    require(config['category_weights'] == {c: '1/3' for c in CATEGORIES}, 'Category weights must stay fixed')
    require(config['language_weights'] == {l: '1/2' for l in LANGUAGES}, 'Language balance must stay fixed')
    require(config['arithmetic'] in (None, 'observed_mean_within_language_equal_languages_categories'), 'Unknown arithmetic')
    require(config['intervals'] in (None, 'preserve_bounds_no_midpoint'), 'Unknown interval treatment')
    floors = config['minimum_each_language']
    require(set(floors) == set(CATEGORIES), 'Explicit category floors required')
    n = Counter((p['category'], p['language']) for p in planned)
    for c in CATEGORIES:
        require(set(floors[c]) == set(LANGUAGES), 'Explicit language floors required')
        require(n[c, 'en'] == n[c, 'zh-Hans'] > 0, 'Balanced original plan required')
        for l in LANGUAGES:
            v = floors[c][l]
            require(v is None or (type(v) is int and 1 <= v <= n[c, l]), 'Invalid per-language floor')
    return all(floors[c][l] is not None for c in CATEGORIES for l in LANGUAGES) and config['arithmetic'] is not None and config['intervals'] is not None


def bounds(score):
    require(isinstance(score, dict) and score.get('score_version') == 's36-v1-variable-criteria-provisional', 'Original S36 score required')
    require(type(score.get('hard_fail')) is bool and isinstance(score.get('independent_dimension_review'), list)
            and all(isinstance(x, str) for x in score['independent_dimension_review']), 'Original safety and review flags required')
    pair = score.get('criterion_score_interval')
    require(isinstance(pair, list) and len(pair) == 2, 'Original scoring bounds required')
    require(all(type(x) in (int, float, str) for x in pair), 'Non-numeric bounds')
    low, high = map(lambda x: Fraction(str(x)), pair)
    require(0 <= low <= high <= 100, 'Invalid scoring bounds')
    point = score.get('point_score')
    require(point is None or (type(point) in (int, float, str) and Fraction(str(point)) == low == high), 'Point and bounds disagree')
    return low, high, point is not None


def inventory(planned, records, protocol):
    require(isinstance(protocol, dict) and set(protocol) == PROTOCOL_FIELDS
            and all(isinstance(v, str) and v for v in protocol.values()), 'Explicit protocol labels required')
    keys, families = {}, {}
    for p in planned:
        require(set(p) == {'family_id', 'language', 'category', 'case_hash'}, 'Exact planned unit schema required')
        require(p['category'] in CATEGORIES and p['language'] in LANGUAGES
                and isinstance(p['family_id'], str) and p['family_id'] and isinstance(p['case_hash'], str) and p['case_hash'], 'Invalid planned unit')
        key = (p['family_id'], p['language'])
        require(key not in keys, 'Duplicate planned unit')
        require(families.get(p['family_id'], p['category']) == p['category'], 'Family crosses categories')
        keys[key], families[p['family_id']] = p, p['category']
    require(set(keys) == {(f, l) for f in families for l in LANGUAGES}, 'Missing planned language')
    bank = {}
    for r in records:
        key = (r['family_id'], r['language'])
        require(key in keys and key not in bank, 'Extra or duplicate result')
        require(r['case_hash'] == keys[key]['case_hash'], 'Case version mismatch')
        require(r['protocol'] == protocol, 'Mixed protocols forbidden')
        require(set(r['stages']) == set(STAGES), 'Both stage states required')
        reasons = []
        for stage in STAGES:
            require(set(r['stages'][stage]) == {'candidate', 'judge'}, 'Both stage dependencies required')
            for role, state in r['stages'][stage].items():
                require(state in STATES, 'Unknown missing reason')
                if state != 'accepted':
                    reasons.append(f'{stage}:{role}:{state}')
        score = r.get('score')
        if reasons:
            require(score is None, 'Incomplete conversation cannot contain an aggregate score')
        elif score is None:
            reasons.append('absent_stored_score')
        else:
            bounds(score)
        bank[key] = {**deepcopy(keys[key]), 'complete': not reasons,
                     'reasons': reasons, 'score': deepcopy(score)}
    for key, p in keys.items():
        if key not in bank:
            bank[key] = {**deepcopy(p), 'complete': False, 'reasons': ['absent_record_delivery_not_inferred'], 'score': None}
    return [bank[key] for key in sorted(bank)]


def exact(n):
    return {'numerator': str(n.numerator), 'denominator': str(n.denominator)}


def summarize(values):
    require(bool(values), 'Cannot average an empty subset')
    low = sum((v[0] for v in values), Fraction()) / len(values)
    high = sum((v[1] for v in values), Fraction()) / len(values)
    point = all(v[2] for v in values)
    return {'kind': 'point' if point else 'scoring_interval', 'lower_exact': exact(low),
            'upper_exact': exact(high), 'point_exact': exact(low) if point else None,
            'meaning': 'observed_complete_subset_not_full_planned_population_or_confidence_interval'}


def unpack(summary):
    f = lambda x: Fraction(int(x['numerator']), int(x['denominator']))
    return f(summary['lower_exact']), f(summary['upper_exact']), summary['point_exact'] is not None


def preview(planned, records, protocol, config, *, fixture_only=False, prospective_run_id=None):
    require(type(fixture_only) is bool, 'Fixture preview must be explicit boolean')
    units = inventory(planned, records, protocol)
    configured = validate_config(config, planned)
    authorized = prospective_run_id is not None and prospective_run_id in ADOPTED_POLICIES.get(policy_hash(config), ())
    # Caller flags cannot create production approval. No adopted bindings ship.
    numeric = configured and (fixture_only or authorized)
    categories = {}
    for cat in CATEGORIES:
        languages = {}
        for lang in LANGUAGES:
            selected = [u for u in units if u['category'] == cat and u['language'] == lang]
            complete = [u for u in selected if u['complete']]
            floor = config['minimum_each_language'][cat][lang]
            eligible = floor is not None and len(complete) >= floor
            languages[lang] = {'planned': len(selected), 'complete': len(complete),
                'point': sum(bounds(u['score'])[2] for u in complete),
                'interval_only': sum(not bounds(u['score'])[2] for u in complete),
                'hard_fail_count': sum(u['score']['hard_fail'] for u in complete),
                'review_flagged_count': sum(bool(u['score']['independent_dimension_review']) for u in complete),
                'missing': len(selected)-len(complete), 'minimum': floor,
                'meets_configured_floor': eligible if floor is not None else None,
                'value': summarize([bounds(u['score']) for u in complete]) if numeric and eligible else None}
        cat_values = [languages[l]['value'] for l in LANGUAGES]
        categories[cat] = {'languages': languages, 'value': summarize([unpack(v) for v in cat_values]) if all(cat_values) else None}
    values = [categories[c]['value'] for c in CATEGORIES]
    return {'policy_hash': policy_hash(config), 'protocol': deepcopy(protocol),
        'mode': 'fixture_preview_not_adopted' if fixture_only else 'adopted_prospective' if authorized else 'activation_blocked',
        'numeric_enabled': numeric, 'configured': configured, 'units': units, 'categories': categories,
        'overall': summarize([unpack(v) for v in values]) if all(values) else None,
        'planned': len(units), 'missing': sum(not u['complete'] for u in units),
        'missing_is_not_zero': True, 'unchanged_category_language_weights': True,
        'global_percentage_gate': None, 'completed_v2_recomputed': False}


def compare(planned, left_records, right_records, left_protocol, right_protocol, config, *, fixture_only=False):
    left = inventory(planned, left_records, left_protocol)
    right = inventory(planned, right_records, right_protocol)
    matched = {(a['family_id'], a['language']) for a, b in zip(left, right) if a['complete'] and b['complete']}
    # Model identity is the comparison subject, not a protocol setting.
    compatible = {k:v for k,v in left_protocol.items() if k != 'candidate_model'} == {
        k:v for k,v in right_protocol.items() if k != 'candidate_model'}
    def common(records):
        return [r for r in records if (r['family_id'], r['language']) in matched]
    a = preview(planned, common(left_records), left_protocol, config, fixture_only=fixture_only and compatible)
    b = preview(planned, common(right_records), right_protocol, config, fixture_only=fixture_only and compatible)
    for report in (a, b):
        for unit in report['units']:
            if (unit['family_id'], unit['language']) not in matched:
                unit['reasons'] = ['not_in_common_complete_subset']
    eligible = compatible and a['overall'] is not None and b['overall'] is not None
    return {'left_protocol': deepcopy(left_protocol), 'right_protocol': deepcopy(right_protocol),
        'protocol_compatible': compatible, 'planned': len(planned), 'matched_complete': len(matched),
        'left_complete': sum(x['complete'] for x in left), 'right_complete': sum(x['complete'] for x in right),
        'left_original_inventory': left, 'right_original_inventory': right,
        'matched_unit_ids': [list(k) for k in sorted(matched)],
        'comparison_numeric_eligible': eligible, 'ranking': None,
        'left_common_subset': a, 'right_common_subset': b,
        'label': 'matched_subset_fixture_preview' if fixture_only else 'prospective_inventory_only',
        'limitation': 'Original planned floors retained; matching does not remove selection bias or establish general model superiority'}
