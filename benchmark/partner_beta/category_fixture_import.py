"""Offline import example using existing authored contrasts; no live results."""
from copy import deepcopy
from . import category_workflow as workflow, category_compatibility as compatibility
from . import broader_preparation

def build(contrasts=None):
    # Reuse the existing checked public contrast projection and source binding.
    if contrasts is None:contrasts=broader_preparation.export_documents()['CATEGORY_AUTHORED_CONTRASTS.json']
    package=workflow.load_package();documents=workflow.export_documents(package)
    compatible={r['binding']['prepared_case_id'] for r in compatibility.build()['rows'] if r['structurally_compatible']}
    examples={v['binding']['prepared_case_id']:v for family in contrasts['families'] for v in family['variants']}
    answers,reviews=documents['answers.json'],documents['reviews.json']
    for doc in (answers,reviews):
        doc['origin']='authored_fixture'
        doc['source_note']='Existing authored contrast text, imported for software demonstration only. No model sampling, semantic review or numeric adoption.'
    for candidate,profile in zip(answers['candidates'],('intended_coverage','intended_single_omission')):
        candidate['settings']={'authored_fixture_profile':profile,'not_a_model':True}
    profiles={r['id']:r for r in answers['candidates']}
    variants={v['binding']['prepared_case_id']:v for v in package['variants']}
    for row in answers['answers']:
        cid=row['binding']['prepared_case_id'];candidate=profiles[row['candidate_id']]
        row['candidate_profile_sha256']=workflow.digest(candidate)
        if cid not in compatible:
            row['missing_reason']='communication_metadata_unresolved_example_not_imported';continue
        source=examples[cid];identity={k:v for k,v in source['binding'].items() if k not in ('payload_packet_index','observation_template_index','prospective_case_artifact')}
        workflow.require(identity==variants[cid]['binding'],'Contrast prepared binding differs')
        chosen=[a for a in source['answers'] if a['profile']==candidate['settings']['authored_fixture_profile']]
        workflow.require(len(chosen)==1 and chosen[0]['origin']=='authored_fixture','Exact authored profile required')
        answer=chosen[0]
        workflow.require(workflow.adapter.digest(answer['text'])==answer['text_sha256'],'Authored answer text changed')
        row.update(answer={'text':answer['text'],'sha256':answer['text_sha256'],'complete':True},missing_reason=None)
    for row in reviews['reviews']:
        row['candidate_profile_sha256']=workflow.digest(profiles[row['candidate_id']])
        row['missing_reason']='no_semantic_review_performed'
    report=workflow.validate_documents(package,answers,reviews)
    workflow.require(report['summary']['answer_counts']=={'missing_answer':8,'complete_answer':16},'Fixture coverage drift')
    workflow.require(report['summary']['review_counts']=={'missing_review':48},'Fixtures must have no observed reviews')
    return {'format':'category-authored-import-example-v1','origin':'authored_fixture','documents':deepcopy(documents),
        'report':report,'real_model_answers':0,'real_judge_reviews':0,'provider_calls':0,'numeric_contract_adopted':False,
        'historical_scores_changed':False,'source_package_changed':False}

def summary(value=None):
    value=build() if value is None else value
    return {k:value[k] for k in ('format','origin','real_model_answers','real_judge_reviews','provider_calls','numeric_contract_adopted','historical_scores_changed','source_package_changed')} | {
        'authored_answers_imported':16,'unfilled_answer_slots':8,'unfilled_review_slots':48,
        'explanation':'Sixteen existing authored answers round-trip through the maintained import contract for eight compatible variants. Communication variants retain eight empty slots. No actual model or judge coverage is added; no scores are assigned.'}
