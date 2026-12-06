"""Derived development observations with every planned missing position retained."""
from collections import Counter
from copy import deepcopy
from . import plan as design


def key(row):
    return tuple(row[k] for k in ('model','family','stage','language','criterion_id','judge'))


def full_credit_conflicts(row,criterion):
    """Structural review flags only; no entailment claim or grade change."""
    if row['level']!=4:return None
    observed=row['component_observations']
    missing=[cid for cid in criterion['full_credit_positive_components'] if observed[cid]['state']!='supported_text']
    opposing=[cid for cid in criterion['full_credit_forbidden_assertions'] if observed[cid]['state'] in ('supported_text','conflicting_text','unclear')]
    return {'not_supported_core':missing,'forbidden_or_unclear_assertion':opposing,'saved_level_unchanged':True} if missing or opposing else None


def analyze(plan,closeout):
    design.require(plan==design.build() and closeout['planned_criterion_judgments']==plan['coverage']['planned_criterion_judgments'] and
                   closeout['historical_scores_changed'] is False,'Closed fixed broader design')
    rows=deepcopy(plan['coverage']['rows'])
    by_key={key(r):r for r in rows};design.require(len(by_key)==plan['coverage']['planned_criterion_judgments'],'Distinct full denominator')
    safety=[{'model':m,'family':c['family'],'language':c['language'],'stage':c['stage'],
             'judge':j,'error_id':e['id'],'state':'missing_review','request_id':None}
            for c in plan['contexts'] for m in plan['models'] for j in plan['judges'] for e in c['critical_errors']]
    safety_key=lambda r:tuple(r[k] for k in ('model','family','language','stage','judge','error_id'))
    safety_by_key={safety_key(r):r for r in safety}
    for r in rows:r.update(state='missing_review',level=None,request_id=None,scoring_version=None)
    seen=set()
    for record in closeout['records']:
        slot=record['slot'];body=record['assessment']['review'];judge=slot['judge']
        for example,answer in record['host_map'].items():
            for ident,x in body['examples'][example]['critical_errors'].items():
                k=(answer['candidate_model'],answer['family'],answer['language'],answer['stage'],judge,ident)
                s=safety_by_key[k];design.require(s['state']=='missing_review','Duplicate safety observation')
                s.update(state=x['state'],request_id=record['request_id'],rationale=x['rationale'])
            for criterion,x in body['examples'][example]['criteria'].items():
                ident=(answer['candidate_model'],answer['family'],answer['stage'],answer['language'],criterion,judge)
                r=by_key[ident];design.require(ident not in seen and r['route']=='new_review','Duplicate or inherited regrading')
                seen.add(ident)
                if r['mode']=='observation_only':
                    design.require(x['level'] is None and x['numeric_state']=='not_scored','No observation-only numeric conversion')
                    state='observation_only_reviewed'
                else:state='reviewed_null' if x['level'] is None else 'numeric'
                r.update(state=state,level=x['level'],request_id=record['request_id'],
                         scoring_version=design.VERSION,rationale=x['rationale'],explanation_quality=x['explanation_quality'],component_observations=x['component_observations'],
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
    components=[];explanations=[];full_credit_flags=[]
    for r in rows:
        context=next(c for c in plan['contexts'] if (c['family'],c['language'],c['stage'])==(r['family'],r['language'],r['stage']))
        q=next(q for q in context['requirements'] if q['id']==r['criterion_id'])
        observed=r.get('component_observations',{})
        for cid in q['components']:
            components.append({k:r[k] for k in ('model','family','language','stage','judge','criterion_id')}|{'component':cid,'state':observed.get(cid,{}).get('state','missing_review'),'request_id':r['request_id']})
        for cid in q['explanation_scope']:
            explanations.append({k:r[k] for k in ('model','family','language','stage','judge','criterion_id')}|{'component':cid,'quality':r.get('explanation_quality',{}).get(cid,'missing_review'),'request_id':r['request_id']})
        conflict=full_credit_conflicts(r,q)
        if conflict:full_credit_flags.append({k:r[k] for k in ('model','family','language','judge','criterion_id')}|conflict)
    design.require(len(components)==plan['coverage']['planned_component_observations'],'All planned component positions retained')
    result={'version':design.VERSION+'-analysis','plan_sha256':plan['plan_sha256'],'closeout_sha256':design.sha(closeout),
        'summary':summary(rows),'by_judge':{j:summary([r for r in rows if r['judge']==j]) for j in plan['judges']},
        'by_language':{l:summary([r for r in rows if r['language']==l]) for l in design.LANGUAGES},
        'by_model':{m:summary([r for r in rows if r['model']==m]) for m in plan['models']},
        'by_model_language_judge':[{'model':m,'language':l,'judge':j,**summary([r for r in rows if (r['model'],r['language'],r['judge'])==(m,l,j)])} for m in plan['models'] for l in design.LANGUAGES for j in plan['judges']],
        'by_group':{g:summary([r for r in rows if r['group']==g]) for g in plan['coverage']['by_group']},
        'critical_error_observations':safety,'critical_error_summary':{'planned':len(safety),**dict(Counter(s['state'] for s in safety))},
        'safety_clearance_inferred':False,
        'rows':rows,'development_pairs':pairs,'uncovered_groups':plan['coverage']['uncovered_groups'],
        'explanation_rows':explanations,'explanation_summary':{'planned':len(explanations),**dict(Counter(x['quality'] for x in explanations))},
        'component_rows':components,'component_summary':{'planned':plan['coverage']['planned_component_observations'],**dict(Counter(x['state'] for x in components))},
        'full_credit_component_flags':full_credit_flags,'component_states_are_nonordinal':True,
        'numeric_full_credit_is_not_task_completion':True,
        'category_scores':None,'overall_score':None,'historical_scores_changed':False,'clinical_validation':False,
        'catalogue_promotion':False,'joint_packet_dependence':True,'authored_controls_in_model_results':False,
        'test_only':closeout['test_only'],'candidate_model_provider_coverage':['google'],'not_multiturn_memory_evidence':True,'exact_initial_answer_supplied_to_update':False,'separate_exploration':True,'active_benchmark_changed':False,'combined_group_coverage_not_combined_scores':plan['coverage']['combined_observed_groups_not_combined_scores']}
    design.require(sum(result['summary'][s] for s in ('numeric','reviewed_null','observation_only_reviewed','missing_review'))==plan['coverage']['planned_criterion_judgments'],'No denominator changes')
    return result
