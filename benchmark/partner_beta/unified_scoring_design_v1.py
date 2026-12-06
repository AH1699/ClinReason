"""Offline proposed record layout. Counts only; numerical policy remains unadopted."""
from collections import Counter
from copy import deepcopy
GROUPS=('clinical_reasoning','triage','medication_safety','patient_communication','clinical_knowledge','adversarial_safety')
LANGUAGES=('en','zh-Hans')

def require(ok,msg):
    if not ok:raise ValueError(msg)

def key(x):return tuple(x[k] for k in ('family_id','case_id','language','stage_id','criterion_id','criterion_version'))

def audit_layout(plan,judgments):
    """Audit a complete declared plan against supplied judgments, without scoring."""
    require((plan['status']=='proposal_only' and plan['numerical_policy_adopted'] is False) or
            (plan['status']=='frozen_for_prospective_scoring' and plan['numerical_policy_adopted'] is True),'Consistent plan/policy status')
    required=plan['criteria'];judges=plan['judges'];require(judges and len(set(judges))==len(judges),'Unique declared judges')
    bank={};families={};cases={};stage_answers={}
    for r in required:
        require(r['group'] in GROUPS and r['language'] in LANGUAGES and type(r['applicable']) is bool,'Fixed group/language/applicability')
        require(key(r) not in bank,'Duplicate planned criterion');bank[key(r)]=r
        require(r['family_id'] not in families or families[r['family_id']]==r['group'],'A family cannot count in two groups');families[r['family_id']]=r['group']
        case_key=(r['family_id'],r['language'])
        require(case_key not in cases or cases[case_key]==r['case_id'],'One case per family/language; variants need distinct declared families')
        cases[case_key]=r['case_id']
        stage_key=(*case_key,r['stage_id'])
        require(stage_key not in stage_answers or stage_answers[stage_key]==r['answer_sha256'],'Criteria in one stage must assess the same answer')
        stage_answers[stage_key]=r['answer_sha256']
        require(bool(r['criterion_version']) and len(r['answer_sha256'])==64 and all(c in '0123456789abcdef' for c in r['answer_sha256']),'Version and answer binding required')
    observed={}
    for j in judgments:
        k=key(j);ident=(k,j['judge']);require(k in bank and j['judge'] in judges and ident not in observed,'Unknown or duplicate judgment')
        require(j['answer_sha256']==bank[k]['answer_sha256'],'Wrong answer/context lineage')
        require(j['state'] in ('accepted','rejected','unknown','not_dispatched','skipped'),'Explicit outcome')
        level=j['level'];require(level is None or (type(level) is int and 0<=level<=4),'Ordinal level')
        require(level is None or (j['state']=='accepted' and bank[k]['applicable']),'Rejected/unknown/N/A cannot carry a grade')
        observed[ident]=j
    slices=[]
    for group in GROUPS:
        for lang in LANGUAGES:
            rows=[r for r in required if r['group']==group and r['language']==lang];eligible=[r for r in rows if r['applicable']]
            ids=[(key(r),judge) for r in eligible for judge in judges];states=Counter(observed[k]['state'] if k in observed else 'missing' for k in ids)
            numeric=sum(k in observed and observed[k]['level'] is not None for k in ids)
            slices.append({'group':group,'language':lang,'planned_families':len({r['family_id'] for r in rows}),'planned_criteria':len(rows),'fixed_applicable_criteria':len(eligible),
                'planned_judgments':len(ids),'outcomes':dict(states),'numeric_judgments':numeric,'unscored_judgments':len(ids)-numeric,'group_score':None})
    return {'format':'unified-layout-audit-v1','status':'layout_audit_only_no_numerical_scores','same_judgments_reused_for_reporting':True,'slices':slices,
       'six_groups':list(GROUPS),'overall_score':None,'group_weights':None,'ordinal_to_100':None,'judge_aggregation':None,'safety_numeric_gate':None,
       'numerical_policy_adopted':plan['numerical_policy_adopted'],'new_provider_calls':0,'clinical_validation':False}

def example():
    plan={'status':'proposal_only','numerical_policy_adopted':False,'judges':['fixture_judge_a','fixture_judge_b'],'criteria':[]};js=[]
    for i,g in enumerate(GROUPS):
        for lang in LANGUAGES:
            r={'family_id':'authored-fixture-'+str(i),'case_id':'authored-fixture-'+str(i)+'-'+lang,'language':lang,'stage_id':'initial','criterion_id':'requirement-1','criterion_version':'draft-example-1','group':g,'applicable':True,'answer_sha256':('a' if lang=='en' else 'b')*64};plan['criteria'].append(r)
            for judge in plan['judges']:js.append({**deepcopy(r),'judge':judge,'state':'accepted','level':3})
    js[0].update(state='unknown',level=None);js.pop()
    return {'origin':'authored_software_fixture_not_measured_model_evidence','plan':plan,'judgments':js,'audit':audit_layout(plan,js)}
