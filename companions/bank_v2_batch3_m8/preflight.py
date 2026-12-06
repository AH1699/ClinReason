"""Future free admission; no check or network fetch occurs on import/preparation."""
import re
import subprocess
import time
from .common import *
from .native import validate_plan, allocations
from . import releases
from companions.bank_v2_batch2_r3.preflight import (observe_prices, validate_post_fetch, check_prices,
    check_credentials, observe_router_credit)
from .credit import price_freshness, observe_and_save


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
    require(prep['state']=='PREPARED_NOT_AUTHORIZED' and prep['phase']==PHASE,'Prospective Batch 3 preparation')
    for rel,h in prep['source_pins'].items():require(file_hash(local(root,rel))==h,'Prepared source drift:'+rel)
    plan=read(directory/'PLAN.json');bindings=read(directory/'EXECUTION_BINDINGS.json');required=validate_plan(plan)
    require(plan['owner_amendment_sha256']==file_hash(directory/'OWNER_INSTRUCTION.json'),'Prospective owner amendment')
    require(digest(plan)==prep['plan_sha256'] and digest(bindings)==prep['bindings_sha256'],'Exact plan/bindings')
    require(required==prep['confirmed_minimum_micro'],'Whole batch provider holds')
    require(plan['credit_amendment_sha256']==file_hash(directory/'OWNER_CREDIT_AMENDMENT.json'),'Bound advisory amendment')
    require(file_hash(directory/'RULES.json')==plan['rules_sha256'] and file_hash(directory/'UNIT_MEMBERSHIP.json')==plan['unit_membership_sha256'],'Rules and unit mapping')
    units=read(directory/'UNIT_MEMBERSHIP.json')['units']
    for row in read(BASE/'INPUTS.json')['families']:
        require(file_hash(local(root,row['copy']))==file_hash(local(root,row['source']))==row['source_sha256'],'Frozen family bytes')
        require(digest(bindings['families'][row['family']])==digest(read(local(root,row['copy']))),'Family compilation binding')
    for s in plan['slots']:require(s['family_id'] in units[str(s['unit'])],'Pinned unit assignment')
    for row in read(BASE/'CANDIDATE_REQUESTS.json'):
        require(file_hash(local(root,row['path']))==row['file_sha256'] and digest(read(local(root,row['path'])))==bindings['candidate_request_digests'][row['slot_id']],'Pinned candidate request')
    require(read(directory/'SEED_STATE.json')['history']==[] and not plan['named_recoveries'],'No historical send exceptions')
    return prep,plan,bindings


def check_frozen_bindings(prep,plan,bindings,root,directory):
    seal=read(directory/'SEAL.json');activation=read(directory/'CAP_ACTIVATION.json')
    require(seal['state']=='FROZEN' and seal['execution_preparation_sha256']==file_hash(directory/'EXECUTION_PREPARATION.json') and seal['source_pins']==prep['source_pins'],'Exact Batch 3 seal')
    receipt=releases.reconcile(root,BASE/'RELEASE_PROPOSAL.json')
    require(receipt['state']=='APPLIED' and receipt['amount_micro']==RELEASE and receipt['retained_donor_protection_micro']==DONOR_RETAINED,'Exact reviewed release')
    require(seal['release_receipt_sha256']==activation['release_receipt_sha256']==digest(receipt) and seal['donor_closed_book_sha256']==DONOR_SHA,'Seal/release/donor bindings')
    require(activation['cap_micro']==seal['cap_micro']==CAP and activation['retained_after_release_micro']==RETAINED and activation['paid_calls_authorized'] is False,'Owner cap only, no go')
    require(activation['owner_instruction_sha256']==file_hash(directory/'OWNER_INSTRUCTION.json'),'Cap owner evidence')
    require(file_hash(local(root,activation['previous_activation_path']))==activation['previous_activation_sha256'],'Previous cap preserved')
    require(seal['cap_activation_sha256']==file_hash(directory/'CAP_ACTIVATION.json'),'New cap activation bound')
    re=read(directory/'REQUOTED.json');require(re['state']=='PASS' and re['quotes_and_bounds_verified']==1512 and re['provider_holds_micro']==prep['confirmed_minimum_micro'],'Fresh frozen quote receipt')
    require(seal['requote_sha256']==file_hash(directory/'REQUOTED.json'),'Seal fresh prices binding')
    require(seal['credit_amendment_sha256']==re['owner_credit_amendment_sha256']==plan['credit_amendment_sha256']==file_hash(directory/'OWNER_CREDIT_AMENDMENT.json'),'Seal advisory policy authority')
    return {'state':'PASS','seal_sha256':file_hash(directory/'SEAL.json'),'release_receipt_sha256':digest(receipt),
        'cap_activation_sha256':file_hash(directory/'CAP_ACTIVATION.json'),'requote_sha256':file_hash(directory/'REQUOTED.json'),
        'credit_amendment_sha256':file_hash(directory/'OWNER_CREDIT_AMENDMENT.json'),'cap_micro':CAP,'retained_after_release_micro':RETAINED}


def authorize(go,prep,plan,bindings,root,directory,now):
    require(go.get('owner_go') is True and go.get('phase')==PHASE and go.get('contract_version')=='source-evidence-flat-output-v1','New Batch 3 go only')
    require(go.get('owner_evidence') and type(go.get('go_message_at')) in (int,float) and 0<=now-go['go_message_at']<=21600,'Actual go within six hours')
    require(go.get('execution_preparation_sha256')==file_hash(directory/'EXECUTION_PREPARATION.json') and go.get('plan_sha256')==digest(plan) and go.get('donor_closed_book_sha256')==DONOR_SHA,'Exact preparation and released donor')
    require(go.get('rules_sha256')==plan['rules_sha256'] and go.get('unit_membership_sha256')==plan['unit_membership_sha256'],'Rules and units')
    require(go.get('owner_balance_confirmation') is True and go.get('no_competing_spend') is True and go.get('confirmed_minimum_micro')=={p:prep['confirmed_minimum_micro'][p] for p in ('google','minimax')},'Incremental minima and no competing spend')
    require(go.get('batch3_recovery_confirmed') is True and go.get('owner_amendment_sha256')==plan['owner_amendment_sha256'],'Batch 3 recovery amendment explicitly acknowledged')
    require(go.get('credit_amendment_sha256')==plan['credit_amendment_sha256'],'OpenRouter advisory owner amendment binding')
    require(go.get('cap_micro')==CAP and go.get('maximum_new_hold_micro')==plan['maximum_hold_micro'] and go.get('retained_after_release_micro')==RETAINED,'Cap/full hold/retained protection')
    e=go.get('claude_evidence',{});require(go.get('claude_check') is True and e.get('path') and file_hash(local(root,e['path']))==e.get('sha256'),'Future Claude seal check evidence')
    frozen=check_frozen_bindings(prep,plan,bindings,root,directory)
    require(all(go.get(k)==v for k,v in frozen.items() if k!='state'),'Go binds seal, release and cap')
    saved=read(directory/'OFFLINE_SEAL_CHECK.json')
    require(all(saved.get(k)==v for k,v in frozen.items()) and saved['preparation_sha256']==file_hash(directory/'EXECUTION_PREPARATION.json'),'Saved real-file seal check')
    return {'native_admitted':True,'cap_micro':CAP,'historical_aggregate_micro':RETAINED,'maximum_new_hold_micro':plan['maximum_hold_micro'],
        'plan_sha256':digest(plan),'bindings_sha256':digest(bindings),'go_sha256':digest(go),**frozen,
        'owner_observations':{p:{'provider':p,'remaining_micro':n,'observed_at':go['go_message_at'],'observer':'owner','source':go['owner_evidence']} for p,n in prep['confirmed_minimum_micro'].items() if p in ('google','minimax')},'no_competing_spend':True}


def power_check(path,run=subprocess.run):
    power=run(['/usr/bin/pmset','-g','batt'],capture_output=True,text=True)
    lid=run(['/usr/sbin/ioreg','-r','-k','AppleClamshellState','-d','4'],capture_output=True,text=True)
    matches=re.findall(r'"AppleClamshellState"\s*=\s*(Yes|No|true|false)',lid.stdout)
    opened=bool(matches) and all(v in ('No','false') for v in matches)
    receipt={'observed_at':time.time(),'pmset_returncode':power.returncode,'pmset_stdout':power.stdout,'lid_returncode':lid.returncode,'lid_open':opened,'AC_power':power.returncode==0 and 'AC Power' in power.stdout,'network_calls':0}
    save(path,receipt);require(receipt['AC_power'] and lid.returncode==0 and opened,'AC power and open lid required before consumption');return receipt


def run_preflight(root,directory,go_path,evidence,observe=observe_prices,credit=observe_router_credit,credentials=check_credentials,memory=memory_check,power=power_check):
    prep,plan,bindings=verify_preparation(root,directory);go=read(go_path)
    authorize(go,prep,plan,bindings,root,directory,time.time())
    power_receipt=power(evidence/'POWER.json')
    memory_receipt=memory(evidence/'MEMORY_PRESSURE.json')
    credentials(root);fresh,profiles=observe(evidence/'prices');check_prices(fresh,profiles,bindings,time.time())
    price_freshness(fresh,time.time())
    balance,credit_check=observe_and_save(credit,evidence/'OPENROUTER_OBSERVATION.json',prep['confirmed_minimum_micro']['openrouter'])
    verify_preparation(root,directory);require(read(go_path)==go,'Go unchanged during free checks')
    admission=authorize(go,prep,plan,bindings,root,directory,time.time());check_prices(fresh,profiles,bindings,time.time())
    admission.update(fresh_prices=fresh,openrouter_observation=balance,openrouter_credit_check=credit_check,credit_warnings=credit_check['warnings'],memory_observation=memory_receipt,power_observation=power_receipt)
    save(evidence/'PREFLIGHT_PASSED.json',{'go_sha256':digest(go),'admission':admission,'paid_calls':0,'go_consumed':False,'execution_created':False})
    return plan,bindings,go,admission


def boundary(runtime,directory,root=ROOT,observe=observe_prices,credit=observe_router_credit,package=WORK,resume_pause_sha256=None,recovery_phase_check=False):
    state=runtime.snapshot();prep,plan,bindings=verify_preparation(root,package)
    require(digest(plan)==state['meta']['plan_hash'] and digest(bindings)==state['meta']['admission']['bindings_sha256'],'Source before boundary')
    fresh,profiles=observe(directory/'prices');check_prices(fresh,profiles,bindings,time.time())
    check_credentials(root);price_freshness(fresh,time.time());a=allocations(state)
    balance,credit_check=observe_and_save(credit,directory/'OPENROUTER_OBSERVATION.json',a['openrouter']['current_account_minimum_micro'])
    evidence={'plan_sha256':state['meta']['plan_hash'],'fresh_prices':fresh,'openrouter':balance,'openrouter_credit_check':credit_check,'credit_warnings':credit_check['warnings'],'allocations':a,'at':time.time(),'resume_pause_sha256':resume_pause_sha256,'recovery_phase_check':recovery_phase_check}
    save(directory/'BOUNDARY.json',evidence);runtime.record_boundary(evidence);return evidence
