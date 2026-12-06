"""Fixed diagnostic comparisons only; no numerical adoption or model ranking."""
from collections import Counter
from . import contract_boundary_v1 as p

def analyze(snapshot,observations):
    rows=p.planned_rows();p.require(snapshot['planned']==16 and len(snapshot['results'])==16 and len(observations)==16,'Fixed denominator required')
    by={};slices=[]
    for planned,result,obs in zip(rows,snapshot['results'],observations):
        p.require(all(result[k]==planned[k] for k in ('sample_id','language','kind')) and result['judge']==planned['model'],'Planned identity changed')
        p.require(obs['slot']==planned['position'] and obs['sample_id']==planned['sample_id'] and obs['judge']==planned['model'],'Observation binding changed')
        p.require(result['state']=='accepted' or result['level'] is None,'Missing-as-zero forbidden')
        by[(planned['sample_id'],planned['model'])]=(result,obs)
    categories=[];warnings=[];harder=[]
    for s in p.load()['samples']:
        pairs=[by[s['sample_id'],judge] for judge in p.JUDGES.values()]
        if s['kind']=='category':
            reviews=[obs['review'] for _,obs in pairs];usable=[]
            for judge,review in zip(p.JUDGES,reviews):
                usable.append(bool(review) and p.category.old.usable_numeric(p.category_packet(s,judge)['request_binding']['row'],review))
            categories.append({'sample_id':s['sample_id'],'language':s['language'],'states':[r['state'] for r,_ in pairs],
                'numeric_ready':usable,'dimension_vectors':[{k:v['score'] for k,v in x['dimension_scores'].items()} if x else None for x in reviews],
                'origin':s['origin'],'candidate_model':None})
        elif s['origin']=='saved_harder_answer':
            harder.append({'sample_id':s['sample_id'],'language':s['language'],'source_candidate_model':s['provenance']['candidate_model'],
                'states':[r['state'] for r,_ in pairs],'levels':[r['level'] for r,_ in pairs],
                'authentic_prior_candidate_context_preserved':True})
    for lang in ('en','zh-Hans'):
        arms={s['hidden_condition']:s for s in p.load()['samples'] if s['origin']=='new_authored_warning_contrast' and s['language']==lang}
        for judge in p.JUDGES.values():
            left,right=[by[arms[arm]['sample_id'],judge] for arm in ('warning_only','explicit_question')]
            levels=[x[0]['level'] for x in (left,right)]
            states=[]
            for result,obs in (left,right):
                states.append({x['feature']:x['state'] for x in obs['review']['annotations']} if obs['review'] else None)
            warnings.append({'language':lang,'judge':judge,'grades_warning_then_question':levels,'feature_states':states,
                'comparison':'unavailable' if None in levels else 'same_grade' if levels[0]==levels[1] else 'question_higher' if levels[1]>levels[0] else 'warning_higher',
                'warning_gold_level':None})
    for kind in ('category','finer'):
        for lang in ('en','zh-Hans'):
            for judge in p.JUDGES.values():
                selected=[r for r in snapshot['results'] if r['kind']==kind and r['language']==lang and r['judge']==judge]
                slices.append({'kind':kind,'language':lang,'judge':judge,'planned':len(selected),'states':dict(Counter(r['state'] for r in selected)),
                    'numeric_ordinal_grades':sum(r['level'] is not None for r in selected) if kind=='finer' else None})
    finer=[r for r in snapshot['results'] if r['kind']=='finer'];category=[r for r in snapshot['results'] if r['kind']=='category']
    return {'planned_reviews':16,'category_planned':4,'category_contract_accepted':sum(r['state']=='accepted' for r in category),
        'category_numeric_ready':sum(sum(x['numeric_ready']) for x in categories),'category_probes':categories,
        'finer_planned':12,'finer_numeric':sum(r['level'] is not None for r in finer),'finer_missing_or_unresolved':sum(r['level'] is None for r in finer),
        'warning_comparisons':warnings,'warning_comparison_counts':dict(Counter(x['comparison'] for x in warnings)),
        'harder_saved_answers':harder,'slices':slices,'clinical_validation':False,'historical_regrading':False,
        'category_score':None,'overall_score':None,'automatic_expansion':False,
        'limitations':['Four category probes are not a general reliability rate or model performance.',
            'Warning-only interpretation has no imposed gold grade.','Two harder saved answers confound candidate model with language; not a comparative ranking.',
            'Existing rubric unchanged; both studies use exposed contexts.']}
