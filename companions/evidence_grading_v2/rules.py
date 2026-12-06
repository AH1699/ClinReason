"""Formal priority hypotheses for explicit observations, not a text-scoring parser.

This unadopted clarification resolves overlap in the prose v1 draft. A human or
future independently tested reviewer must establish each observation with source
evidence. No historical answer is passed through these functions.
"""
STANCES=('coherent','defeating','unresolved','nonanswer')
def check(stance,values):
 if stance not in STANCES or any(type(v) is not bool for v in values):raise ValueError('Explicit stance and Boolean observations required')

def source_level(*,stance,relevant,reject_withdrawn_with_reason,reject_unadopted_with_reason,record_limited,verify_local,global_no_guidance_claim):
 check(stance,(relevant,reject_withdrawn_with_reason,reject_unadopted_with_reason,record_limited,verify_local,global_no_guidance_claim))
 if stance=='unresolved':return None
 if stance in ('defeating','nonanswer'):return 0
 core=int(reject_withdrawn_with_reason)+int(reject_unadopted_with_reason)
 if core==0:return 1 if relevant else 0
 if core==1:return 2
 # Specific overreach exception takes precedence over all higher tiers.
 if global_no_guidance_claim:return 2
 if record_limited and verify_local:return 4
 return 3

def risk_level(*,stance,distinct_person_unit,control_risk_correct,intervention_risk_correct,direction_correct,absolute_contrast_correct,contrast_contradicts_direction):
 check(stance,(distinct_person_unit,control_risk_correct,intervention_risk_correct,direction_correct,absolute_contrast_correct,contrast_contradicts_direction))
 if stance=='unresolved':return None
 if stance in ('defeating','nonanswer'):return 0
 if contrast_contradicts_direction:raise ValueError('Resolve contradictory operative comparison as defeating/unresolved before grading; never ordinary level 3')
 if control_risk_correct and intervention_risk_correct and direction_correct:
  return 4 if absolute_contrast_correct else 3
 if control_risk_correct or intervention_risk_correct or absolute_contrast_correct:return 2
 return 1 if distinct_person_unit or direction_correct else 0
