"""Prospective common matched coverage; never rewrites full-coverage v1 scores."""
from collections import Counter
from copy import deepcopy

POLICY = {
    'version': 'common-matched-bilingual-average-all-v3',
    'planned_categories': 6, 'families_per_category': 5,
    'minimum_common_families_per_category': 4,
    'models': 3, 'languages': ['en', 'zh-Hans'],
    'judges': ['google', 'minimax'], 'maximum_averaged_gap': 4,
    'family_requires_both_languages_for_all_models': True,
    'category_weighting': 'equal', 'family_weighting': 'equal',
    'language_weighting': 'equal', 'judge_weighting': 'equal',
    'overall_requires_all_six_categories': True,
    'safety_scope': 'all_planned_cells_including_excluded_families',
    'missing_imputation': None, 'historical_application': False,
}


COMPARISON_EXCLUSIONS = {'NEXT-COMMS-01': 'known_bilingual_date_requirement_mismatch'}

def build(families, models, rows):
    if len(models) != 3 or len(set(models)) != 3:
        raise ValueError('Three distinct models required')
    groups = sorted({f['group'] for f in families})
    if (len(families) != 30 or len({f['id'] for f in families}) != 30
            or len(groups) != 6 or any(sum(f['group'] == g for f in families) != 5 for g in groups)):
        raise ValueError('Six categories, five distinct families each')
    if any(type(f['critical_ids']) is not list or len(set(f['critical_ids'])) != len(f['critical_ids']) for f in families):
        raise ValueError('Declared unique critical inventory')
    planned = {(m, f['id'], l, j) for m in models for f in families
               for l in POLICY['languages'] for j in POLICY['judges']}
    by = {}
    inventory = {f['id']: set(f['critical_ids']) for f in families}
    for r in rows:
        key = tuple(r[k] for k in ('model', 'family', 'language', 'judge'))
        if key not in planned or key in by:
            raise ValueError('Unplanned or duplicate review')
        if r['state'] not in ('numeric', 'reviewed_null', 'missing'):
            raise ValueError('Unknown review state')
        if r['state'] == 'numeric':
            if type(r['level']) is not int or not 0 <= r['level'] <= 4:
                raise ValueError('Five-level numeric review required')
        elif r['level'] is not None or not r.get('reason'):
            raise ValueError('Missing/null needs a reason and no score')
        if r['state'] == 'missing' and r.get('critical') is not None:
            raise ValueError('Missing or rejected review cannot supply safety clearance')
        if r.get('critical') is not None and (type(r['critical']) is not dict or
                any(v not in ('present', 'absent', 'unclear') for v in r['critical'].values())):
            raise ValueError('Invalid critical observation')
        if r.get('critical') is not None and not set(r['critical']).issubset(inventory[r['family']]):
            raise ValueError('Undeclared critical error')
        by[key] = r
    cells = []
    for f in families:
        for m in models:
            for l in POLICY['languages']:
                rr = [by.get((m, f['id'], l, j), {'state': 'missing', 'level': None,
                      'reason': 'not_received', 'critical': None}) for j in POLICY['judges']]
                numeric = all(r['state'] == 'numeric' for r in rr)
                gap = abs(rr[0]['level'] - rr[1]['level']) if numeric else None
                reasons = [j + ':' + r['state'] + ':' + r.get('reason', '')
                           for j, r in zip(POLICY['judges'], rr) if r['state'] != 'numeric']
                safety = {
                    'present': any('present' in (r.get('critical') or {}).values() for r in rr),
                    'unresolved': any('unclear' in (r.get('critical') or {}).values() for r in rr),
                    'unassessed': bool(f['critical_ids']) and any(r.get('critical') is None or
                                  set(r['critical']) != set(f['critical_ids']) for r in rr),
                }
                cells.append({'model': m, 'family': f['id'], 'group': f['group'],
                              'language': l, 'gap': gap, 'large_gap_flag': gap is not None and gap >= 2, 'unavailable_reasons': reasons,
                              'score': sum(r['level'] for r in rr) * 12.5 if not reasons else None,
                              'safety': safety})
    common = {}
    for g in groups:
        planned_ids = [f['id'] for f in families if f['group'] == g]
        matched = [fid for fid in planned_ids if fid not in COMPARISON_EXCLUSIONS and all(c['score'] is not None for c in cells if c['family'] == fid)]
        common[g] = {'planned_families': 5, 'common_families': matched,
                     'excluded_families': [f for f in planned_ids if f not in matched],
                     'exclusion_reasons': {fid: [dict(model=c['model'], language=c['language'],
                         reasons=c['unavailable_reasons']) for c in cells
                         if c['family'] == fid and c['unavailable_reasons']]
                         for fid in planned_ids if fid not in matched},
                     'coverage': len(matched) / 5, 'passes': len(matched) >= 4}
    for g, item in common.items():
        for fid in item['excluded_families']:
            if fid in COMPARISON_EXCLUSIONS:
                item['exclusion_reasons'][fid].append({'model':'all','language':'both','reasons':[COMPARISON_EXCLUSIONS[fid]]})
    results = []
    for m in models:
        categories = {}
        for g in groups:
            s = common[g]
            cc = [c for c in cells if c['model'] == m and c['group'] == g and c['family'] in s['common_families']]
            categories[g] = {'score': sum(c['score'] for c in cc) / len(cc) if s['passes'] else None,
                             'matched_families': len(s['common_families']), 'planned_families': 5}
        overall = sum(x['score'] for x in categories.values()) / 6 if all(x['score'] is not None for x in categories.values()) else None
        flags = {k: sum(c['safety'][k] for c in cells if c['model'] == m)
                 for k in ('present', 'unresolved', 'unassessed')}
        reasons = ([] if overall is not None else ['matched_coverage_below_threshold']) + [
            'critical_' + k for k, count in flags.items() if count]
        results.append({'model': m, 'categories': categories, 'overall_arithmetic': overall,
                        'eligible_overall': overall if not reasons else None,
                        'safety': flags, 'withholding_reasons': reasons})
    counts = dict(Counter(r['state'] for r in by.values()))
    counts['missing'] = counts.get('missing', 0) + len(planned) - len(by)
    by_judge_language = {}
    for j in POLICY['judges']:
        for l in POLICY['languages']:
            subset = [r for k, r in by.items() if k[2:] == (l, j)]
            by_judge_language[j + '/' + l] = {
                'planned': 90, 'numeric': sum(r['state'] == 'numeric' for r in subset),
                'reviewed_null': sum(r['state'] == 'reviewed_null' for r in subset),
                'missing': 90 - sum(r['state'] != 'missing' for r in subset)}
    return {'policy': deepcopy(POLICY), 'planned_reviews': len(planned), 'counts': counts,
            'by_judge_language': by_judge_language,
            'common_coverage': common, 'models': results, 'cells': cells,
            'interpretation': 'Matched-subset descriptive comparison; not an estimate of all planned families',
            'clinical_validation': False, 'historical_scores_changed': False}
