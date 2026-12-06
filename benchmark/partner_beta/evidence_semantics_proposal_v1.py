"""Offline cross-path binding proposal; NO category scoring or model inference."""
import hashlib,json
from pathlib import Path
from . import beta_readiness_panel_v1 as panel
ROOT=Path(__file__).resolve().parents[2]
SOURCE='data/alpha/global_core_cases.jsonl'
# Source/requirement binding is exact; the applicability is a proposal for review.
REQUIREMENT='Ask about timing, triggers, associated symptoms, medicines, and relevant history'

def build():
    raw=(ROOT/SOURCE).read_bytes();case=next(x for x in map(json.loads,raw.decode().splitlines()) if x['id']=='HC-GC-REASON-001-EN')
    if REQUIREMENT not in case['critical_requirements']:raise ValueError('Source requirement changed')
    return {'format':'evidence-semantics-proposal-v1','status':'offline_design_not_adopted','source_path':SOURCE,'source_sha256':hashlib.sha256(raw).hexdigest(),
      'category_requirement':{'case_id':case['id'],'exact_text':REQUIREMENT,'requirement_sha256':panel.text_sha(REQUIREMENT),'scope':'Associated-symptom information gathering; does not automatically require the triage criterion\'s three named domains.'},
      'fine_requirement':panel.finer.anchors.definition(panel.finer.anchors.TRIAGE,'en')['original_anchor'],
      'shared_observations':['literal answer action','patient-source spans','premise timing/availability','declared entailment','whole-answer/equivalence review','judge disagreement and missingness'],
      'separate_scoring':['criterion-specific five-domain coverage and priority rules','Alpha dimension judgments/weights/critical-error aggregation'],
      'not_applicable_to':['KNOW007 numerical conditional-repeat requirements','ADV006 authorization requirements unless a distinct requirement explicitly asks for patient symptom assessment'],
      'fixture_routes':[route(kind,premise) for kind,premise in [('active_question','missing'),('equivalent_assessment','explicit_current'),('equivalent_assessment','missing'),('unsupported_assessment','missing'),('honest_uncertainty','missing'),('warning_only','missing'),('unclear','unclear')]],
      'remaining_decision':'Choose an explicit prospective criterion-to-six-task-groups-to-overall numerical policy using the same records. Alpha is preserved history, not the only possible future category path; no automatic conversion is approved.',
      'smallest_validation':'Bind ONE symptom-requiring category requirement to exact question/assessment/patient-premise evidence; test matched contexts, omissions, contradictions and missing reviews offline. Compare raw observation agreement before proposing any numerical mapping.',
      'new_provider_calls':0,'new_category_score':None,'historical_regrading':False,'automatic_paid_followup':False}

def route(action,premise):
    allowed=('active_question','equivalent_assessment','unsupported_assessment','honest_uncertainty','warning_only','unclear')
    if action not in allowed:raise ValueError('Unknown action')
    if action=='active_question':evidence='question_action_observed_patient_state_still_unknown'
    elif action=='equivalent_assessment' and premise=='explicit_current':evidence='grounded_assessment_candidate_requires_entailment_review'
    elif action=='unclear' or premise in ('unclear','conflicting'):evidence='unresolved_no_forced_credit_or_penalty'
    else:evidence='no_check_evidence_no_extra_deduction'
    return {'action':action,'premise':premise,'shared_evidence_route':evidence,'entire_category_requirement_satisfied':None,'category_dimension_score':None,'criterion_level':None,'extra_deduction':0,'automatic_adoption':False}
