"""Frozen descriptive analysis: eligibility, ambiguity and missingness by judge/language."""
from collections import Counter
from . import symptom_check_panel_v4 as p

def analyze(snapshot, observations):
    planned = p.planned_rows()
    p.require(snapshot['planned'] == len(snapshot['results']) == len(observations) == 16, 'Fixed denominator required')
    rows = []
    for expected, result, obs in zip(planned, snapshot['results'], observations):
        p.require(all(result[k] == expected[k] for k in ('sample_id','language','kind')) and result['judge'] == expected['model'], 'Result binding changed')
        p.require(obs['slot'] == expected['position'] and obs['sample_id'] == expected['sample_id'] and obs['judge'] == expected['model'], 'Observation binding changed')
        s = p.sample(expected['sample_id']); review = obs['review']; grade = obs['component_result']
        p.require(result['level'] == (grade['level'] if grade else None), 'Grade projection mismatch')
        p.require(result['state'] == 'accepted' or result['level'] is None, 'Missing-as-zero forbidden')
        bases = {f:b['kind'] for f,b in review['evidence_bases'].items()} if review else None
        rows.append({**result, 'condition':s['hidden_condition'], 'evidence_basis':bases,
            'possible_levels':grade['possible_levels'] if grade else [],
            'ambiguity_features':grade['ambiguity_features'] if grade else [],
            'interpretation_review_required':s['hidden_condition'] == 'ambiguous' or bool(grade and grade['level'] is None)})
    pairs=[]
    for s in p.load()['samples']:
        selected=[r for r in rows if r['sample_id']==s['sample_id']]
        levels=[r['level'] for r in selected]; complete=all(r['state']=='accepted' for r in selected)
        pairs.append({'sample_id':s['sample_id'],'condition':s['hidden_condition'],'language':s['language'],
            'judges':[r['judge'] for r in selected],'levels':levels,'grading_states':[r['grading_state'] for r in selected],
            'comparison':'incomplete' if not complete else 'unresolved' if None in levels else 'matching' if len(set(levels))==1 else 'disagreement',
            'basis_agreement':selected[0]['evidence_basis']==selected[1]['evidence_basis'] if complete else None})
    slices=[]
    for lang in ('en','zh-Hans'):
        for judge in p.JUDGES.values():
            selected=[r for r in rows if r['language']==lang and r['judge']==judge]
            slices.append({'language':lang,'judge':judge,'planned':4,'outcomes':dict(Counter(r['state'] for r in selected)),
                'numeric':sum(r['level'] is not None for r in selected),'missing_or_unresolved':sum(r['level'] is None for r in selected)})
    return {'planned':16,'rows':rows,'judge_pairs':pairs,'slices':slices,
        'numeric':sum(r['level'] is not None for r in rows),'missing_or_unresolved':sum(r['level'] is None for r in rows),
        'pair_counts':dict(Counter(r['comparison'] for r in pairs)),
        'category_coverage_changed':False,'historical_scores_changed':False,'clinical_validation':False,'overall_score':None,
        'limits':['One exposed development criterion; newly authored targets, not fresh holdout or candidate model performance.',
            'Equivalent-assessment context supplies explicit symptoms and differs from the sparse-context arms; not a causal matched comparison.',
            'Ambiguous examples need interpretation review even if both judges produce a number.',
            'Original v3 results remain separate; this panel uses approved prospective v4 eligibility.',
            'No automatic expansion, target-mean fitting or new category measurement.']}
