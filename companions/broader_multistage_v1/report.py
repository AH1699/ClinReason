"""Derived development observations with every planned missing position retained."""
from collections import Counter
from copy import deepcopy
from . import plan as design


def key(row):
    return tuple(row[k] for k in ('model','family','stage','language','criterion_id','judge'))


def analyze(plan,closeout):
    design.require(plan==design.build() and closeout['planned_criterion_judgments']==208 and
                   closeout['historical_scores_changed'] is False,'Closed fixed broader design')
    rows=deepcopy(plan['coverage']['rows'])
    by_key={key(r):r for r in rows};design.require(len(by_key)==208,'Distinct full denominator')
    for r in rows:r.update(state='missing_review',level=None,request_id=None,evidence_state=None,scoring_version=None)
    prior=design.read_pinned('work/actual-answer-remaining-v4/ANALYSIS.json')
    for pair in prior['pairs']:
        for judge,level in zip(plan['judges'],pair['levels_google_minimax']):
            ident=(pair['candidate_model'],pair['family'],'initial',pair['language'],pair['family']+'/initial/2',judge)
            r=by_key[ident];design.require(r['route']=='inherited_no_resend','Only inherited old target observations')
            r.update(state='numeric' if level is not None else 'missing_review',level=level,
                     scoring_version='actual-answer-pilot-v4',inherited_analysis_sha256=plan['inherited_analysis_sha256'])
    seen=set()
    for record in closeout['records']:
        slot=record['slot'];body=record['assessment']['review'];judge=slot['judge']
        for example,answer in record['host_map'].items():
            for criterion,x in body['examples'][example]['criteria'].items():
                ident=(answer['candidate_model'],answer['family'],answer['stage'],answer['language'],criterion,judge)
                r=by_key[ident];design.require(ident not in seen and r['route']=='new_review','Duplicate or inherited regrading')
                seen.add(ident)
                if r['mode']=='observation_only':
                    design.require(x['level'] is None and x['numeric_state']=='not_scored','No observation-only numeric conversion')
                    state='observation_only_reviewed'
                else:state='reviewed_null' if x['level'] is None else 'numeric'
                r.update(state=state,level=x['level'],request_id=record['request_id'],evidence_state=x['evidence_state'],
                         scoring_version=design.VERSION,rationale=x['rationale'],explanation_quality=x['explanation_quality'],
                         source_and_boundary_review=body['source_and_boundary_review'][criterion])
    def summary(selected):
        c=Counter(r['state'] for r in selected)
        return {'planned':len(selected),**{s:c[s] for s in ('numeric','reviewed_null','observation_only_reviewed','missing_review')},
                'levels':{str(i):sum(r['level']==i for r in selected if r['state']=='numeric') for i in range(5)},
                'score':None}
    pairs=[]
    for r in rows:
        if r['judge']!='google' or r['mode']!='five_level_development':continue
        other=by_key[key(r)[:-1]+('minimax',)]
        numeric=r['state']==other['state']=='numeric'
        gap=abs(r['level']-other['level']) if numeric else None
        pairs.append({k:r[k] for k in ('model','family','stage','language','criterion_id')}|{
            'levels_google_minimax':[r['level'],other['level']], 'paired_numeric':numeric,
            'gap':gap,'requires_disagreement_review':gap is not None and gap>=2,
            'development_pair_score_0_100':(r['level']+other['level'])*12.5 if gap is not None and gap<2 else None,
            'operational_adoption':False})
    result={'version':design.VERSION+'-analysis','plan_sha256':plan['plan_sha256'],'closeout_sha256':design.sha(closeout),
        'summary':summary(rows),'by_judge':{j:summary([r for r in rows if r['judge']==j]) for j in plan['judges']},
        'by_language':{l:summary([r for r in rows if r['language']==l]) for l in design.LANGUAGES},
        'by_group':{g:summary([r for r in rows if r['group']==g]) for g in plan['coverage']['by_group']},
        'rows':rows,'development_pairs':pairs,'uncovered_groups':plan['coverage']['uncovered_groups'],
        'category_scores':None,'overall_score':None,'historical_scores_changed':False,'clinical_validation':False,
        'catalogue_promotion':False,'joint_packet_dependence':True,'authored_controls_in_model_results':False,
        'test_only':closeout['test_only'],'candidate_model_provider_coverage':['google']}
    design.require(sum(result['summary'][s] for s in ('numeric','reviewed_null','observation_only_reviewed','missing_review'))==208,'No denominator changes')
    return result
