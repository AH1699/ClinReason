"""Compact display projection of an already-built saved model report.

No scorer, file reader, provider or ledger. Keep cohort, language and judge
boundaries explicit; retain nulls and original rounded display strings.
"""
from copy import deepcopy
from collections import Counter
from decimal import Decimal, InvalidOperation

FORMAT = 'clinreason-saved-score-display-v1'
CATEGORIES = ('triage', 'medication_safety', 'clinical_reasoning')
LANGUAGES = ('en', 'zh-Hans')
JUDGES = ('gemini-3.8-flash', 'MiniMax-M3')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def category(row, model, pointer):
    saved = row['saved']
    require(saved['candidate_model'] == model and saved['category'] in CATEGORIES and
            saved['language'] in LANGUAGES and saved['judge'] in JUDGES,
            'Category identity differs from its model/stratum')
    planned, usable, missing, intervals = (saved[k] for k in
        ('planned_families', 'usable_denominator', 'missing_scores', 'interval_only_scores'))
    require(all(type(v) is int and v >= 0 for v in (planned, usable, missing, intervals)) and
            planned > 0 and usable + missing + intervals == planned and
            type(saved['complete_scores']) is int and usable == saved['complete_scores'],
            'Invalid planned/usable/missing denominator')
    expected_kind = ('complete_saved_slice_mean' if usable == planned else
                     'partial_available_case_mean' if usable else 'no_usable_point_mean')
    require(row['display_kind'] == expected_kind, 'Display kind contradicts coverage')
    require(len(saved['planned_family_ids']) == len(set(saved['planned_family_ids'])) == planned and
            len(saved['usable_family_ids']) == len(set(saved['usable_family_ids'])) == usable and
            set(saved['usable_family_ids']) <= set(saved['planned_family_ids']), 'Family coverage differs')
    display = saved['available_case_mean_display']
    require((display is None) == (usable == 0), 'Missing mean must stay null; usable means must be supplied')
    if display is not None:
        try:
            number = Decimal(display) if type(display) is str else Decimal('NaN')
        except InvalidOperation:
            number = Decimal('NaN')
        require(number.is_finite() and 0 <= number <= 100, 'Invalid saved mean display')
    return {
        'category': saved['category'], 'language': saved['language'], 'judge': saved['judge'],
        'saved_mean_display': display, 'display_kind': row['display_kind'],
        'coverage': {'planned': planned, 'usable': usable, 'missing': missing, 'interval_only': intervals,
                     'state': 'complete' if usable == planned else 'partial' if usable else 'no_usable_scores'},
        'planned_family_ids': deepcopy(saved['planned_family_ids']),
        'usable_family_ids': deepcopy(saved['usable_family_ids']),
        'source_pointer': pointer, 'original_category_pointer': row['source_pointer'],
        'is_overall_score': False,
    }


def project(value):
    require(value['format'] == 'saved-model-evidence-report-v1' and
            value['historical_scores_changed'] is False and value['missing_scores_filled'] is False,
            'Only the unchanged saved model report is supported')
    models = []; seen = set(); missing_count = planned_count = usable_count = 0
    required = {(c, l, j) for c in CATEGORIES for l in LANGUAGES for j in JUDGES}
    for index, profile in enumerate(value['model_profiles']):
        model = profile['model']; pointer = f'/model_profiles/{index}'
        require(type(model) is str and model and model not in seen, 'Duplicate/invalid model')
        seen.add(model)
        rows = [category(row, model, pointer + f'/category_scores/{i}')
                for i, row in enumerate(profile['category_scores'])]
        require(len(rows) == 12 and {(r['category'], r['language'], r['judge']) for r in rows} == required,
                'Missing or duplicate category/language/judge group')
        missing = profile['missing_conversations']
        for row in missing:
            require(row['model'] == model and row['point'] is None and row['missing_reasons'],
                    'Missing score must keep its null, identity and reasons')
        ids = {(r['family_id'], r['language'], r['judge']) for r in missing}
        require(len(ids) == len(missing), 'Duplicate missing score')
        for row in rows:
            observed = [r for r in missing if
                (r['category'], r['language'], r['judge']) == (row['category'], row['language'], row['judge'])]
            require(len(observed) == row['coverage']['missing'], 'Missing-score inventory differs from category')
            require(all(r['family_id'] in row['planned_family_ids'] and
                        r['family_id'] not in row['usable_family_ids'] for r in observed),
                    'Missing family is outside the planned slice or already usable')
            # A dashboard can explain this specific cell without joining a
            # model-wide list. Reasons may overlap; count each once per family.
            require(all(type(reason) is dict and type(reason.get('status')) is str and
                        reason['status'] for r in observed for reason in r['missing_reasons']),
                    'Missing reason needs its saved status code')
            reasons = Counter(status for r in observed for status in
                              {reason['status'] for reason in r['missing_reasons']})
            row['missing_details'] = [{k: deepcopy(r[k]) for k in
                ('family_id', 'point', 'stage_status', 'missing_reasons', 'source_pointer')}
                for r in observed]
            row['missing_reason_counts'] = dict(sorted(reasons.items()))
        models.append({'model': model, 'overall_by_cohort': deepcopy(profile['overall_eligibility']),
                       'categories': rows, 'missing_scores': [
                           {k: deepcopy(r[k]) for k in ('family_id', 'language', 'judge', 'category',
                             'point', 'stage_status', 'missing_reasons', 'source_pointer')} for r in missing],
                       'source_pointer': pointer})
        planned_count += sum(r['coverage']['planned'] for r in rows)
        usable_count += sum(r['coverage']['usable'] for r in rows)
        missing_count += len(missing)
    coverage = value['broad_study']['coverage']
    require((planned_count, usable_count, missing_count) ==
            (coverage['planned'], coverage['usable'], coverage['missing']), 'Broad coverage totals differ')
    return {'format': FORMAT, 'source_report_format': value['format'],
        'source_artifact': 'report.json', 'models': models,
        'broad_coverage': {'planned': planned_count, 'usable': usable_count, 'missing': missing_count},
        'settings': deepcopy(value['settings']),
        'source_identity': {'broad': {k: deepcopy(value['broad_study'][k]) for k in ('source', 'source_sha256', 'protocol')},
                            'definitions_sha256': deepcopy(value['definition_sources_sha256'])},
        'comparison_artifact': 'report.json#/paired_model_comparisons',
        'policy': {'historical_scores_changed': False, 'new_aggregation': False, 'missing_is_zero': False,
            'missing_reason_counts_may_overlap': True,
            'languages_pooled': False, 'judges_pooled': False, 'cohorts_merged': False,
            'score_display_preserves_original_rounding': True, 'ranking': None,
            'clinical_validation': False, 'new_paid_calls': 0,
            'meaning': 'Display contract only. Partial means describe the available subset; undefined or withheld overall scores remain null. Existing comparisons retain their own coverage and settings limits.'}}
