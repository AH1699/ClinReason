"""Future free admission; no check or network fetch occurs on import/preparation."""
import re
import subprocess
import time
from .common import *
from .native import validate_plan, allocations
from . import releases
from companions.bank_v2_batch2_r3.preflight import (observe_prices, validate_post_fetch, check_prices,
    check_credentials, observe_router_credit, credit_guard)


def memory_check(path,run=subprocess.run):
    result=run(['/usr/bin/memory_pressure'],capture_output=True,text=True)
    match=re.search(r'System-wide memory free percentage:\s*(\d+)%',result.stdout)
    receipt={'observed_at':time.time(),'returncode':result.returncode,'stdout':result.stdout,
             'stderr':result.stderr,'free_percent':int(match.group(1)) if match else None,'required_percent':30,'network_calls':0}
    save(path,receipt)
    require(result.returncode==0 and match and int(match.group(1))>=30,'Free memory below 30% or observation unavailable; no go consumption')
    return receipt


def verify_preparation(root,directory):
    directory=Path(directory);prep=read(directory/'EXECUTION_PREPARATION.json')
    require(prep['state']=='PREPARED_NOT_AUTHORIZED' and prep['phase']==PHASE,'Unsealed continuation preparation')
    for rel,h in prep['source_pins'].items():require(file_hash(local(root,rel))==h,'Prepared source drift:'+rel)
    plan=read(directory/'PLAN.json');bindings=read(directory/'EXECUTION_BINDINGS.json');required=validate_plan(plan)
    require(plan['owner_amendment_sha256']==file_hash(directory/'OWNER_INSTRUCTION.json'),'Exact prospective owner amendment')
    require(digest(plan)==prep['plan_sha256'] and digest(bindings)==prep['bindings_sha256'],'Exact plan/bindings')
    require(required==prep['confirmed_minimum_micro'],'Whole continuation minima')
    require(file_hash(directory/'RULES.json')==plan['rules_sha256'] and file_hash(directory/'UNIT_MEMBERSHIP.json')==plan['unit_membership_sha256'],'Unchanged rules and unit mapping')
    scope=read(directory/'SCOPE.json')['slots'];require({s['slot_id'] for s in scope}==set(plan['sendable_slot_ids']),'All and only approved sendable slots')
    for s in scope:
        require(file_hash(local(root,s['pinned_candidate_request_path']))==s['pinned_candidate_request_sha256'],'Candidate source drift')
        if 'candidate_copy' in s:require(file_hash(local(root,s['candidate_copy']))==s['pinned_candidate_request_sha256'],'Byte-identical candidate copy')
        if 'prepared_review_path' in s:require(file_hash(local(root,s['prepared_review_path']))==s['prepared_review_file_sha256'],'Exact prepared saved-answer review')
    return prep,plan,bindings


def check_frozen_bindings(prep,plan,bindings,root,directory):
    seal=read(directory/'SEAL.json')
    require(seal['state']=='FROZEN' and seal['execution_preparation_sha256']==file_hash(directory/'EXECUTION_PREPARATION.json') and seal['source_pins']==prep['source_pins'],'Future exact reviewed r5 seal')
    receipt=releases.reconcile(root,directory/'RELEASE_PROPOSAL.json')
    require(receipt['state']=='APPLIED' and receipt['amount_micro']==RELEASE,'Separate owner-authorized release must reconcile before admission')
    require(seal['release_receipt_sha256']==digest(receipt) and seal['donor_closed_book_sha256']==DONOR_SHA and seal['cap_micro']==CAP,'Seal/receipt/donor/cap bindings')
    # The active cap already exists; no new cap activation is introduced.
    activation=read(CAP_SOURCE/'CAP_ACTIVATION.json')
    require(activation['cap_micro']==CAP and seal['existing_cap_activation_sha256']==file_hash(CAP_SOURCE/'CAP_ACTIVATION.json'),'Unchanged existing cap')
    return {'seal_sha256':file_hash(directory/'SEAL.json'),'release_receipt_sha256':digest(receipt),
            'existing_cap_activation_sha256':file_hash(CAP_SOURCE/'CAP_ACTIVATION.json')}


def authorize(go,prep,plan,bindings,root,directory,now):
    require(go.get('owner_go') is True and go.get('phase')==PHASE and go.get('contract_version')=='source-evidence-flat-output-v1','Separate continuation go; no old go reuse')
    require(go.get('owner_evidence') and type(go.get('go_message_at')) in (int,float) and 0<=now-go['go_message_at']<=21600,'Actual go within six hours')
    require(go.get('execution_preparation_sha256')==file_hash(directory/'EXECUTION_PREPARATION.json') and go.get('plan_sha256')==digest(plan) and go.get('donor_closed_book_sha256')==DONOR_SHA,'Exact continuation source')
    require(go.get('rules_sha256')==plan['rules_sha256'] and go.get('unit_membership_sha256')==plan['unit_membership_sha256'],'Unchanged rules and pinned units')
    require(go.get('scope_sha256')==file_hash(directory/'SCOPE.json') and go.get('seed_state_sha256')==file_hash(directory/'SEED_STATE.json'),'Exact never-sent scope and carried state')
    require(go.get('owner_balance_confirmation') is True and go.get('no_competing_spend') is True and go.get('confirmed_minimum_micro')==prep['confirmed_minimum_micro'],'Incremental minima and no competing spend')
    require(go.get('cap_micro')==CAP and go.get('maximum_new_hold_micro')==plan['maximum_hold_micro'] and go.get('retained_after_release_micro')==RETAINED,'Unchanged cap/full hold/retained protection')
    e=go.get('claude_evidence',{});require(go.get('claude_check') is True and e.get('path') and file_hash(local(root,e['path']))==e.get('sha256'),'Future Claude seal approval')
    frozen=check_frozen_bindings(prep,plan,bindings,root,directory)
    require(all(go.get(k)==v for k,v in frozen.items()),'Go binds future seal, receipt, existing cap')
    saved=read(directory/'OFFLINE_SEAL_CHECK.json')
    require(all(saved.get(k)==v for k,v in frozen.items()) and saved['preparation_sha256']==file_hash(directory/'EXECUTION_PREPARATION.json'),'Future offline seal check')
    return {'native_admitted':True,'cap_micro':CAP,'historical_aggregate_micro':RETAINED,'maximum_new_hold_micro':plan['maximum_hold_micro'],
            'plan_sha256':digest(plan),'bindings_sha256':digest(bindings),'go_sha256':digest(go),**frozen,
            'owner_observations':{p:{'provider':p,'remaining_micro':n,'observed_at':go['go_message_at'],'observer':'owner','source':go['owner_evidence']} for p,n in prep['confirmed_minimum_micro'].items()},'no_competing_spend':True}


def run_preflight(root,directory,go_path,evidence,observe=observe_prices,credit=observe_router_credit,credentials=check_credentials,memory=memory_check):
    prep,plan,bindings=verify_preparation(root,directory);go=read(go_path)
    authorize(go,prep,plan,bindings,root,directory,time.time())
    memory_receipt=memory(evidence/'MEMORY_PRESSURE.json')
    credentials(root);fresh,profiles=observe(evidence/'prices');check_prices(fresh,profiles,bindings,time.time())
    balance=credit();credit_guard(fresh,balance,prep['confirmed_minimum_micro']['openrouter'],time.time())
    verify_preparation(root,directory);require(read(go_path)==go,'Go unchanged during free checks')
    admission=authorize(go,prep,plan,bindings,root,directory,time.time());check_prices(fresh,profiles,bindings,time.time())
    admission.update(fresh_prices=fresh,openrouter_observation=balance,memory_observation=memory_receipt)
    save(evidence/'PREFLIGHT_PASSED.json',{'go_sha256':digest(go),'admission':admission,'paid_calls':0,'go_consumed':False,'execution_created':False})
    return plan,bindings,go,admission


def boundary(runtime,directory,root=ROOT,observe=observe_prices,credit=observe_router_credit,package=WORK,resume_pause_sha256=None,recovery_phase_check=False):
    state=runtime.snapshot();prep,plan,bindings=verify_preparation(root,package)
    require(digest(plan)==state['meta']['plan_hash'] and digest(bindings)==state['meta']['admission']['bindings_sha256'],'Source before boundary')
    fresh,profiles=observe(directory/'prices');check_prices(fresh,profiles,bindings,time.time())
    balance=credit();save(directory/'OPENROUTER_OBSERVATION.json',balance);a=allocations(state)
    credit_guard(fresh,balance,a['openrouter']['current_account_minimum_micro'],time.time())
    evidence={'plan_sha256':state['meta']['plan_hash'],'fresh_prices':fresh,'openrouter':balance,'allocations':a,'at':time.time(),'resume_pause_sha256':resume_pause_sha256,'recovery_phase_check':recovery_phase_check}
    save(directory/'BOUNDARY.json',evidence);runtime.record_boundary(evidence);return evidence
