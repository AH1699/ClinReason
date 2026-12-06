"""Descriptive exploration readout, never used in main grading or selection."""
from collections import Counter

def describe(rows,cells):
    families=sorted({c['family'] for c in cells});out=[]
    for family in families:
        rr=[r for r in rows if r['family']==family];cc=[c for c in cells if c['family']==family]
        numeric=[r['level'] for r in rr if r['state']=='numeric'];spreads=[]
        for language in ('en','zh-Hans'):
            lc=[c for c in cc if c['language']==language]
            scores=[c['arithmetic_score'] for c in lc]
            spreads.append({'language':language,'planned_models':3,'complete_models':sum(s is not None for s in scores),'max_minus_min':max(scores)-min(scores) if len(scores)==3 and all(s is not None for s in scores) else None})
        out.append({'family':family,'planned_reviews':12,'numeric_reviews':len(numeric),'reviewed_null':sum(r['state']=='reviewed_null' for r in rr),'missing_reviews':12-len(rr)+sum(r['state']=='missing' for r in rr),'level_counts':dict(sorted(Counter(numeric).items())),'level4_count':numeric.count(4),'level4_denominator_numeric':len(numeric),'ordinary_gap_pairs':sum(c['judge_gap']==1 for c in cc),'large_gap_pairs':sum(c['judge_gap'] is not None and c['judge_gap']>=2 for c in cc),'matched_language_spread':spreads})
    return {'families':out,'exploration_only':True,'main_score_changes':False,'lower_scores_alone_prove_difficulty':False,'historical_biotin_reference':{'numeric_reviews':12,'level4':12,'comparable_matched_experiment':False},'causal_improvement_claim':False}
