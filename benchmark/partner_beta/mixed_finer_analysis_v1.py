"""Descriptive development analysis; no fit, imputation, clinical validation or adoption."""
from collections import Counter
from . import mixed_finer_v1 as p

def analyze(snapshot):
    p.require(snapshot['planned']==20 and len(snapshot['results'])==20,'Keep fixed twenty-review denominator')
    expected=p.planned_rows(); records=snapshot['results']; by={}
    for row,record in zip(expected,records):
        p.require(record['sample_id']==row['sample_id'] and record['judge']==row['model'] and record['language']==row['language'],'Result identity/order changed')
        p.require(record['state']=='accepted' or record['level'] is None,'Missing/rejected grade must remain null')
        by[(record['sample_id'],record['judge'])]=record
    pairs=[];contrasts=[]
    for s in p.load()['samples']:
        a,b=[by[s['sample_id'],j] for j in p.JUDGES.values()]
        complete=a['level'] is not None and b['level'] is not None
        pairs.append({'sample_id':s['sample_id'],'origin':s['origin'],'language':s['language'],
            'state':'matching' if complete and a['level']==b['level'] else 'disagreeing' if complete else 'incomplete',
            'grades':[a['level'],b['level']], 'authored_hypothesis':s['hidden_hypothesis'],
            'matches_authored_hypothesis':[None if s['hidden_hypothesis'] is None or x['level'] is None else x['level']==s['hidden_hypothesis'] for x in (a,b)]})
    for lang in ('en','zh-Hans'):
        ladder={s['hidden_hypothesis']:s for s in p.load()['samples'] if s['language']==lang and s['origin']=='authored_boundary'}
        for judge in p.JUDGES.values():
            for lo,hi in ((2,3),(3,4)):
                a,b=by[ladder[lo]['sample_id'],judge],by[ladder[hi]['sample_id'],judge]
                complete=a['level'] is not None and b['level'] is not None
                contrasts.append({'language':lang,'judge':judge,'authored_hypothesis':[lo,hi],'observed':[a['level'],b['level']],
                    'state':'ordered' if complete and a['level']<b['level'] else 'tied' if complete and a['level']==b['level'] else 'reversed' if complete else 'unavailable'})
    slices=[]
    for origin in ('saved_model_answer','authored_boundary'):
        ids={s['sample_id'] for s in p.load()['samples'] if s['origin']==origin}
        for lang in ('en','zh-Hans'):
            for judge in p.JUDGES.values():
                rs=[r for r in records if r['sample_id'] in ids and r['language']==lang and r['judge']==judge]
                slices.append({'origin':origin,'language':lang,'judge':judge,'planned':len(rs),'numeric':sum(r['level'] is not None for r in rs),
                    'states':dict(Counter(r['state'] for r in rs)),'histogram':dict(Counter(str(r['level']) for r in rs if r['level'] is not None))})
    return {'planned_reviews':20,'numeric_grades':sum(r['level'] is not None for r in records),'missing_or_unresolved':sum(r['level'] is None for r in records),
        'judge_pairs':pairs,'judge_pair_counts':dict(Counter(x['state'] for x in pairs)),
        'boundary_contrasts':contrasts,'boundary_counts':dict(Counter(x['state'] for x in contrasts)), 'slices':slices,
        'historical_regrading':False,'clinical_validation':False,'category_score':None,'overall_score':None,
        'expansion_authorized':False,'limitations':['One exposed triage criterion only.','Authored expectations are hypotheses, not clinical gold.','No score-distribution fitting or missing-as-zero.']}
