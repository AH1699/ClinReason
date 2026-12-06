"""Owner-adopted prospective arithmetic over source-bound criterion records.

Pure offline scorer: no Alpha conversion, old-result rewriting, model calls,
clinical validation, or authority to dispatch a new review. A future collector
must separately prove full vector capture, identity and budget safeguards.
"""
from copy import deepcopy
from pathlib import Path
import hashlib,json
from . import unified_reconciliation_v1 as arithmetic
from .unified_scoring_design_v1 import require,key

ROOT=Path(__file__).resolve().parents[2]
POLICY_PATH='config/unified_beta_scoring_v1.json'
POLICY_SHA='7d2f052bf076242028830ea96000ce65129b5f8b6316eb1f6a102aa36cb054aa'
PROTOCOL='unified-criterion-judgment-v1'


def sha(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def text_sha(value):return hashlib.sha256(value.encode()).hexdigest()


def policy():
    raw=(ROOT/POLICY_PATH).read_bytes()
    require(hashlib.sha256(raw).hexdigest()==POLICY_SHA,'Adopted policy source changed')
    return json.loads(raw)


def bind_plan(plan):
    """Bind prepared material, not a dispatch permission or clinical signoff."""
    result=deepcopy(plan);result.pop('plan_sha256',None);result['plan_sha256']=sha(result);return result


def score(plan,judgments,sources):
    p=policy()
    require(plan==bind_plan(plan),'Frozen plan content changed')
    require(plan['status']=='frozen_for_prospective_scoring' and plan['numerical_policy_adopted'] is True and
            plan['policy_sha256']==POLICY_SHA and plan['protocol_version']==PROTOCOL,'Wrong prospective policy/protocol')
    require(len(plan['judges'])==2 and len(set(plan['judges']))==2,'Adopted paired-judge design')
    require(plan['evidence_kind'] in ('authored_software_fixture','prospective_model_reviews'),'Explicit evidence kind')
    bank={key(r):r for r in plan['criteria']};request_bindings={};safety_bindings={};stage_errors={};expected_safety=set();observed_safety=set()
    for r in plan['criteria']:
        require(r['audience']=='patient','Professional scoring is not activated by numerical policy adoption')
        answer=sources['answers'][r['answer_sha256']];context=sources['contexts'][r['context_sha256']]
        anchor=sources['anchors'][r['anchor_sha256']]
        require(text_sha(answer)==r['answer_sha256'] and text_sha(context)==r['context_sha256'] and sha(anchor)==r['anchor_sha256'],'Answer/context/anchor source mismatch')
        require(anchor['criterion_id']==r['criterion_id'] and anchor['version']==r['criterion_version'], 'Anchor identity differs')
        if anchor['boundary_mode']=='unresolved':
            require(anchor.get('levels')=={} and type(anchor.get('unresolved_reason')) is str and
                    anchor['unresolved_reason'].strip() and r['applicable'] is True,
                    'Unresolved requirements retain their planned denominator and have no numeric levels')
        else:
            require(anchor['boundary_mode']=='five_levels' and set(anchor['levels'])==set(map(str,range(5))) and
                    all(type(v) is str and v.strip() for v in anchor['levels'].values()),'No silent binary/coarse-to-five-level conversion')
        require(type(r['critical_error_ids']) is list and len(set(r['critical_error_ids']))==len(r['critical_error_ids']),'Predeclared error IDs')
        sk=(r['case_id'],r['language'],r['stage_id']);errors=set(r['critical_error_ids'])
        require(sk not in stage_errors or stage_errors[sk]==errors,'All criteria in a review use the same predeclared safety inventory')
        stage_errors[sk]=errors
        if errors:expected_safety.update((*sk,judge) for judge in plan['judges'])
        require(r['applicable'] or bool(r.get('inapplicability_reason','').strip()),'Fixed N/A needs a reason')
    checked=[]
    for original in judgments:
        j=deepcopy(original);r=bank[key(j)]
        require(sources['anchors'][r['anchor_sha256']]['boundary_mode']=='five_levels',
                'No judge record or numeric grade for an unresolved anchor; leave the planned observation missing')
        require(j['plan_sha256']==plan['plan_sha256'] and j['anchor_sha256']==r['anchor_sha256'] and
                j['context_sha256']==r['context_sha256'] and j['evidence_kind']==plan['evidence_kind'],'Review source/protocol mismatch')
        require(j['judge_model']==plan['judge_models'][j['judge']] and bool(j['request_id']),'Actual judge and request identity required')
        request_scope=(r['case_id'],r['language'],r['stage_id'],r['answer_sha256'],j['judge'],j['judge_model'],j['settings_sha256'])
        require(j['request_id'] not in request_bindings or request_bindings[j['request_id']]==request_scope,'One request cannot cover different answers or judges')
        request_bindings[j['request_id']]=request_scope
        require(type(j['rationale']) is str and j['rationale'].strip(),'Missing/omitted and N/A assessments need explicit rationales')
        for evidence in j['evidence']:
            start,end,quote=evidence['start'],evidence['end'],evidence['quote']
            require(type(start) is int and type(end) is int and 0<=start<end<=len(sources['answers'][r['answer_sha256']]) and
                    sources['answers'][r['answer_sha256']][start:end]==quote,'Evidence must quote the exact answer')
        errors=j['critical_errors'];require(set(errors)==set(r['critical_error_ids']) and
                all(v in ('absent','present','unclear') for v in errors.values()),'No invented or silently missing critical errors')
        for ident,state in errors.items():
            sk=(j['request_id'],ident)
            require(sk not in safety_bindings or safety_bindings[sk]==state,'Same review has inconsistent safety states')
            safety_bindings[sk]=state
        derived='present' if 'present' in errors.values() else 'unresolved' if 'unclear' in errors.values() else 'none'
        require(j['safety_state']==derived,'Safety eligibility cannot disagree with predeclared observations')
        if errors and j['state']=='accepted':observed_safety.add((r['case_id'],r['language'],r['stage_id'],j['judge']))
        checked.append(j)
    result=arithmetic._calculate({'plan':plan,'judgments':checked},p)
    result.update(policy_sha256=POLICY_SHA,plan_sha256=plan['plan_sha256'],evidence_kind=plan['evidence_kind'],
                  measured_model_performance=False if plan['evidence_kind']=='authored_software_fixture' else None,
                  clinical_validation=False,source_hashes_are_not_provider_authentication=True,
                  historical_conversion=False,distinct_review_requests=len(request_bindings))
    result['missing_safety_reviews']=[list(k) for k in sorted(expected_safety-observed_safety)]
    result['unreviewable_criteria']=[{'key':list(key(r)), 'reason':sources['anchors'][r['anchor_sha256']]['unresolved_reason']}
        for r in plan['criteria'] if sources['anchors'][r['anchor_sha256']]['boundary_mode']=='unresolved']
    if result['missing_safety_reviews']:result['eligible_overall']=None
    return result


def example():
    """Complete adopted-contract fixture, never a model benchmark result."""
    fixture=arithmetic.example()['fixture'];plan=fixture['plan']
    plan.update(status='frozen_for_prospective_scoring',numerical_policy_adopted=True,
        protocol_version=PROTOCOL,policy_sha256=POLICY_SHA,evidence_kind='authored_software_fixture',
        judge_models={j:j+'-model' for j in plan['judges']})
    sources={'answers':{},'contexts':{},'anchors':{}}
    for r in plan['criteria']:
        answer='Authored demonstration answer '+r['case_id'];context='Authored demonstration context '+r['case_id']
        anchor={'criterion_id':r['criterion_id'],'version':r['criterion_version'],'boundary_mode':'five_levels',
                'levels':{str(i):'Software fixture only: '+str(i)+' observable components' for i in range(5)}}
        r.update(answer_sha256=text_sha(answer),context_sha256=text_sha(context),anchor_sha256=sha(anchor),audience='patient',critical_error_ids=['fixture-critical-error'])
        sources['answers'][r['answer_sha256']]=answer;sources['contexts'][r['context_sha256']]=context;sources['anchors'][r['anchor_sha256']]=anchor
    plan=bind_plan(plan);judgments=[]
    for r in plan['criteria']:
        for judge in plan['judges']:
            judgments.append({**deepcopy(r),'judgment_id':'adopted-fixture-'+str(len(judgments)),
                'request_id':'fixture-request-'+r['case_id']+'-'+judge,'judge':judge,'judge_model':plan['judge_models'][judge],
                'candidate_id':plan['candidate_id'],'protocol_version':PROTOCOL,'plan_sha256':plan['plan_sha256'],
                'evidence_kind':'authored_software_fixture','settings_sha256':plan['judge_settings_sha256'][judge],
                'state':'accepted','level':3,'safety_state':'none','critical_errors':{'fixture-critical-error':'absent'},
                'rationale':'Authored software fixture; three components stipulated, not measured.','evidence':[]})
    return {'plan':plan,'judgments':judgments,'sources':sources,'result':score(plan,judgments,sources)}
