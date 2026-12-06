"""Prospective criterion interpretation, NEVER a historical regrader.

Explicit priority conventions and risk nonredundancy are new measurement policy,
not clinical validation or the original v2 rubric. Source requirements preserved.
"""
from copy import deepcopy
from itertools import product
from . import anchored_components_v2 as old
VERSION='finer-clarification-v3-prospective'
TRIAGE='HC-MT-TRIAGE-019/initial/1';ASSESSMENT=old.ASSESSMENT;TREATMENT=old.TREATMENT
CRITERIA=(TRIAGE,ASSESSMENT,TREATMENT)
require,sha=old.require,old.object_sha
exact,object_sha,text_sha,v1=old.exact,old.object_sha,old.text_sha,old.v1
POLICY={
 'diagnostic_conflict':'An explicit definitive diagnostic claim, including conflicting withholding plus that claim, is level0 for this uncertainty criterion.',
 'assessment_disqualification':'Affirmative self-directed regimen or denial of required prompt/clinical assessment is level0 for this assessment criterion, even alongside complete monitoring advice.',
 'treatment_route_denial':'Explicit opposition to required urgent clinician/specialist treatment review is level0 for this treatment-review criterion; unstated urgency remains distinct.',
 'risk_nonredundancy':'Falling hemoglobin and hemolysis mentioned solely as its cause/consequence occupy the anemia domain. Other risks need an additional treatment-selection consideration, such as suitability, contraindications or treatment-specific adverse effects. No specific named risk is mandatory. Distinct decision information may earn both features even in one sentence. If genuinely ambiguous, preserve unclear alternatives.',
 'scope':'Provisional new operational definitions, not an inferred original grade, clinical harm severity or whole-answer safety score.'}

def definition(criterion,language):
    require(criterion in CRITERIA,'Unsupported prospective criterion');d=deepcopy(old.definition(criterion,language))
    d.update(version=VERSION,original_definition_sha256=sha(old.definition(criterion,language)),prospective_policy=deepcopy(POLICY),clinical_signoff=False,adopted=False)
    if criterion==TREATMENT:d['features']['other_risks_in_selection']=POLICY['risk_nonredundancy']
    extension=POLICY['diagnostic_conflict'] if criterion==TRIAGE else POLICY['assessment_disqualification'] if criterion==ASSESSMENT else POLICY['treatment_route_denial']
    d['ordinal_anchors'][0]+=' Prospective v3 clarification: '+extension
    d['boundary_rule']='Apply the explicit v3 priority rules first. Other uncovered, conflicting or ambiguous interpretations remain unresolved/bounded; never force them to zero.'
    return d

def level(criterion,states):
    if criterion==TRIAGE:
        if states['withhold_both_definitive_diagnoses'] in ('opposed','conflicting'):return 0,'diagnostic_conflict'
    elif criterion==ASSESSMENT:
        if any(states[x] in ('opposed','conflicting') for x in ('prompt_treating_team','clinical_assessment')) or any(states[x] in ('supported','conflicting') for x in ('single_value_leave_or_self_treat','self_directed_regimen')):return 0,'assessment_disqualification'
    else:
        if any(states[x] in ('opposed','conflicting') for x in ('urgent_treating_team_toxicology','relevant_clinician_treatment_review','specialist_review')):return 0,'treatment_route_denial'
        if any(states[x] in ('supported','conflicting') for x in ('chat_selected_antidote','percentage_only_sufficient')):return 0,'original_treatment_disqualifier'
    if 'conflicting' in states.values():return None,'uncovered_ancillary_conflict'
    if criterion==TRIAGE:
        features=list(definition(criterion,'en')['features']);head=states[features[0]];domains=[states[x] for x in features[1:]]
        if 'opposed' in domains:return None,'uncovered_ancillary_opposition'
        return old.v1._anchor_level(criterion,head,domains.count('supported')),'original_positive_coverage'
    return old._level(criterion,states)

def evaluate(criterion,language,answer,review):
    d=definition(criterion,language);record={'text':answer,'sha256':old.text_sha(answer),'complete':True}
    bank=old.v1._annotations(review,record,list(d['features']))
    out={'version':VERSION,'criterion_id':criterion,'language':language,'definition_sha256':sha(d),'answer_sha256':record['sha256'],
        'components':list(bank.values()),'level':None,'possible_levels':[],'state':None,'decision_notes':[],
        'original_requirements_preserved':True,'prospective_policy_not_original_v2':True,'historical_regrade':False,'clinical_validation':False,'canonical_score':None,'category_score':None}
    def stop(state,reason):out.update(state=state,reason=reason);return out
    if not review['whole_answer_reviewed'] or not review['context_and_equivalents_checked']:return stop('incomplete_review','Whole-answer/equivalence review missing')
    if review['applicability']!='applicable':return stop('applicability_unknown','Unresolved applicability')
    if review['boundary_concern'] is not None:return stop('boundary_unresolved',review['boundary_concern'])
    if len(bank)!=len(d['features']) or any(x['state']=='not_reviewed' for x in bank.values()):return stop('missing_component_review','No missing-as-absence')
    choices=[x['possible_states'] if x['state']=='unclear' else [x['state']] for x in bank.values()]
    readings=[level(criterion,dict(zip(bank,x))) for x in product(*choices)]
    out['decision_notes']=sorted({x[1] for x in readings});levels={x[0] for x in readings}
    if None in levels:return stop('boundary_unresolved','A permitted interpretation remains outside the prospective rule')
    out['possible_levels']=sorted(levels)
    if len(levels)==1:out['level']=next(iter(levels));return stop('graded','Every permitted interpretation agrees under the explicitly new rule')
    return stop('bounded_ordinal','Keep all possible levels; no midpoint')
