"""Record an exact adopted design scope; next reporting contract stays a proposal."""
import argparse
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path

from scripts import coverage_results_s97 as base
from scripts import coverage_history_s97a as history

ROOT=base.ROOT
AUTHORITY="data/audit/s98_scope_authority_v1.json"
PROPOSAL="data/audit/s98_next_contract_proposal_v1.json"
DECISION="data/audit/s98_beta_scope_decision_v1.json"
READINESS="data/audit/s98_beta_readiness_v1.json"
MANIFEST_HASH="087249a783ee5f8fe0c60b74b83382e1c242f6f3cf91c448f3662fb05c0dafc5"
read,digest,require,sha=base.read,base.digest,base.require,base.sha


def pointer(value,path):
    for part in path.strip('/').split('/'):
        value=value[int(part)] if isinstance(value,list) else value[part]
    return value


def preserve(root):
    baseline=base.proposal.preserve(root)
    paths={}
    for receipt_path in ['data/audit/s96_beta_verification.json',history.RECEIPT,'data/audit/s97a_history_verification.json']:
        receipt=read(root/receipt_path)
        paths[receipt_path]=digest(root/receipt_path)
        paths.update(receipt['artifact_sha256'])
    for p,h in paths.items():require(digest(root/p)==h,'Historical artifact changed: '+p)
    addendum=read(root/history.OUTPUT)
    for p,h in addendum['verified_named_journal_trees'].items():
        require(base.tree_hash(root,root/p)==h,'Older named journal changed')
    return {'historical_artifact_sha256':paths,'snapshot_unchanged':baseline,
            'older_journal_trees':deepcopy(addendum['verified_named_journal_trees'])}


def validate_authority(authority):
    require(authority['design_scope_adopted'] is True,'Scope not adopted')
    require(authority['adopted_manifest']==base.S96 and authority['adopted_manifest_sha256']==MANIFEST_HASH,'Wrong manifest')
    require(authority['owner_message_id']=='Sentinel_ca69d6eacdb48191a3cd1fbef742035b'
            and authority['owner_reply_verbatim']=='yes ok with the broader set'
            and authority['direct_reply_to_assistant_message'] is True,'Owner evidence changed')
    require(set(authority['not_authorized'])=={'weighting','model_overall_arithmetic','rankings','future_settings',
            'saved_evidence_reuse_rules','evaluation_admission','paid_calls','gap_filling','new_constructs','publication','clinical_validity'},'Authority expanded')


def generate(root=ROOT):
    root=Path(root)
    with base.reporting_only():
        before=preserve(root)
        authority=read(root/AUTHORITY);validate_authority(authority)
        require(digest(root/base.S96)==MANIFEST_HASH,'Adopted manifest bytes changed')
        manifest=read(root/base.S96);spec=read(root/base.proposal.SPEC)
        proposal=read(root/PROPOSAL)
        require(proposal['status']=='recommendation_only_not_adopted' and proposal['authority']==
                {'adopt_contract':False,'implement':False,'admit_evaluation':False,'paid_calls':0,'publish':False},'Next bundle adopted or expanded')
        require(digest(root/base.proposal.SPEC)==proposal['measurement']['aggregation_source_file_sha256'],'Weight proposal source changed')
        for p,h in manifest['source_sha256'].items():require(digest(root/p)==h,'Scope source changed: '+p)
        bindings=[]
        for i,entry in enumerate(manifest['family_ledger']):
            if not entry['selected_proposal_only']:continue
            case=pointer(read(root/entry['case_path']),entry['case_pointer'])
            anchor=pointer(read(root/entry['anchors_path']),entry['anchor_pointer'])
            provenance=pointer(read(root/entry['provenance_path']),entry['provenance_pointer'])
            require(case['family_id']==entry['family_id']==anchor['family_id']==provenance['family_id'],'Family pointer mismatch')
            require(entry['case_hashes']=={l:base.standalone.variant_hash(case,l) for l in entry['languages']},'Variant drift')
            bindings.append({'family_id':entry['family_id'],'category':entry['category'],
                'historical_manifest_pointer':'/family_ledger/'+str(i),'historical_manifest_record_sha256':sha(entry),
                'case_path':entry['case_path'],'case_pointer':entry['case_pointer'],'case_file_sha256':manifest['source_sha256'][entry['case_path']],
                'case_hashes':deepcopy(entry['case_hashes']),
                'anchor_path':entry['anchors_path'],'anchor_pointer':entry['anchor_pointer'],
                'anchor_file_sha256':manifest['source_sha256'][entry['anchors_path']],'family_anchor_sha256':sha(anchor),
                'provenance_path':entry['provenance_path'],'provenance_pointer':entry['provenance_pointer'],
                'provenance_file_sha256':manifest['source_sha256'][entry['provenance_path']],
                'provenance_record_sha256':sha(provenance),
                'limitations':{k:deepcopy(entry[k]) for k in ('exposure','historical_s85_catalog_split','registration',
                    'source_support_granularity','open_anchor_review_question','jurisdiction_note','source_refs',
                    'source_reuse_statement','redistribution_cleared','clinical_validation','related_families','related_mechanism_groups')},
                'evaluation_admitted':False})
        ids=[b['family_id'] for b in bindings]
        require(ids==manifest['proposed_family_ids'] and len(ids)==len(set(ids))==34,'Scope selection changed')
        categories=dict(Counter(b['category'] for b in bindings))
        require(categories=={'triage':7,'medication_safety':13,'clinical_reasoning':14},'Categories changed')
        decision={'version':'s98-exact-beta-design-scope-v1','status':'design_scope_adopted_only',
            'authority':authority,'source_manifest':base.S96,'source_manifest_sha256':MANIFEST_HASH,
            'adopted_family_ids':ids,'adopted_family_count':34,'language_variants':68,'languages':['en','zh-Hans'],
            'stages':['initial','update'],'category_family_counts':categories,'family_bindings':bindings,
            'excluded_catalog_ids_unchanged':deepcopy(manifest['excluded_family_ids']),
            'original_S96_selection_flag_meaning':'Preserved historical proposal flag; current adoption is recorded only here',
            'new_registered_families':0,'new_evaluation_admissions':0,'clinical_validity':False,
            'other_design_choices_adopted':False,'paid_allowance':0,'publication_authority':False,
            'scope_binding_sha256':sha(bindings)}
        addendum=read(root/history.OUTPUT);historical=read(root/base.LIST)
        conditions=read(root/'config/broad_test_s85_plan_v1.json')['runtime_policy']
        readiness={'version':'s98-current-beta-readiness-v1','status':'scope_adopted_measurement_execution_unapproved',
            'design_scope':{'adopted':True,'decision_artifact':DECISION,'decision_sha256':sha(decision),'families':34,'variants':68,'category_family_counts':categories},
            'current_34_family_overall':{'value':None,'status':'unavailable','resolved_reason':'Design scope is now adopted',
                'remaining_reasons':['Aggregation weights/missingness/headline contract not approved or implemented',
                    'Future request/settings and saved-evidence reuse conditions not approved',
                    'No evidence admitted under a future reporting contract; gaps and incompatible versions remain'],
                'scope_does_not_imply':'Evaluation admission, clinical validation or publication clearance; deferred clinical review is not made a new prerequisite for internal descriptive reporting'},
            'currently_feasible':{'historical_results':base.LIST,'english_list':base.DOCS['EN'],'chinese_list':base.DOCS['ZH'],
                'historical_scope':deepcopy(historical['historical_scope']),
                'category_results_unchanged':True,'new_beta_results_claimed':False},
            'evidence_diagnostic_only':{'reference_grid_not_paid_schedule':680,
                'original_disposition':deepcopy(addendum['v1_frame_states_unchanged']),
                'resolved_history_partition':deepcopy(addendum['decision_partition']['after']),
                'future_reusable_score_count':None,'certified_future_beta_scores':0,
                'not_a_required_call_count':True,'no_new_audit':True},
            'next_bundled_recommendation':{'proposal':proposal,'aggregation_rule_reference':deepcopy(spec['aggregation_proposal']),
                'historical_roster_reference_only':{k:deepcopy(spec['scorecard_contract'][k]) for k in ('candidate_roster_reference_only','judge_roster_reference_only')},
                'historical_request_policy_reference_only':deepcopy(conditions),
                'no_runtime_adoption_from_reference':True},
            'holds_exposure_and_source_limits':{'holds':deepcopy(historical['source_limits_and_holds']),
                'confirmation_exposure':deepcopy(historical['confirmation_exposure']),
                'preserved_reporting_separations':deepcopy(historical['preserved'])},
            'spending_unchanged':deepcopy(historical['spending']),
            'source_sha256':{p:digest(root/p) for p in [AUTHORITY,PROPOSAL,base.S96,base.proposal.SPEC,base.LIST,history.OUTPUT,
                'config/broad_test_s85_plan_v1.json','scripts/prospective_package_s85.py']},
            'preservation':before,'model_overall_arithmetic':False,'rankings':None,'paid_calls':0,
            'next_implementation_authorized':False,'automatic_successor':False}
        require(before==preserve(root),'Historical state changed while recording')
        return decision,readiness


def outputs(root=ROOT):
    decision,readiness=generate(root)
    return {DECISION:base.proposal.encoded(decision),READINESS:base.proposal.encoded(readiness)}


def main():
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group()
    g.add_argument('--save',action='store_true');g.add_argument('--check',action='store_true')
    args=p.parse_args();data=outputs()
    if args.save:
        require(all(not (ROOT/path).exists() for path in data),'Refusing to overwrite scope artifacts')
        for path,text in data.items():
            with (ROOT/path).open('x',encoding='utf-8') as stream:stream.write(text)
    if args.check:require(all((ROOT/path).read_text()==text for path,text in data.items()),'Scope exports differ')
    print(json.dumps({'scope_adopted':True,'families':34,'variants':68,'overall':None,'bundle_approved':False,
                      'paid_calls':0,'exports_match':args.check}))


if __name__=='__main__':main()
