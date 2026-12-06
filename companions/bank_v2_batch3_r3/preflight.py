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
    prep=read(Path(directory)/'EXECUTION_PREPARATION.json')
    require(prep['phase']==PHASE and prep['state']=='PREPARED_NOT_AUTHORIZED','Offline R3 preparation')
    for p,h in prep['source_pins'].items():require(file_hash(local(root,p))==h,'Source drift: '+p)
    plan=read(Path(directory)/'PLAN.json');bindings=read(Path(directory)/'EXECUTION_BINDINGS.json')
    require(digest(plan)==prep['plan_sha256'] and digest(bindings)==prep['bindings_sha256'],'Exact plan/bindings')
    require(validate_plan(plan)==prep['confirmed_minimum_micro'],'Whole continuation bounds')
    units=read(Path(directory)/'UNIT_MEMBERSHIP.json')['units']
    for row in read(BASE/'INPUTS.json')['families']:
        require(file_hash(local(root,row['copy']))==file_hash(local(root,row['source']))==row['source_sha256'],'Frozen family bytes')
        require(digest(bindings['families'][row['family']])==digest(read(local(root,row['copy']))),'Family compilation binding')
    for spec in plan['slots']:require(spec['family_id'] in units[str(spec['unit'])],'Pinned unit assignment')
    for row in read(BASE/'CANDIDATE_REQUESTS.json'):
        require(file_hash(local(root,row['path']))==row['file_sha256'] and digest(read(local(root,row['path'])))==bindings['candidate_request_digests'][row['slot_id']],'Pinned candidate request')
    return prep,plan,bindings


def check_frozen_bindings(prep,plan,bindings,root,directory):
    seal=read(Path(directory)/'SEAL.json');activation=read(Path(directory)/'CAP_ACTIVATION.json')
    receipt=releases.reconcile(root,Path(directory)/'RELEASE_PROPOSAL.json')
    require(seal['state']=='FROZEN' and seal['execution_preparation_sha256']==file_hash(Path(directory)/'EXECUTION_PREPARATION.json') and seal['source_pins']==prep['source_pins'],'Future exact seal required')
    require(receipt['state']=='APPLIED' and receipt['amount_micro']==RELEASE and receipt['retained_donor_protection_micro']==DONOR_RETAINED,'Future reconciled release required')
    require(seal['release_receipt_sha256']==digest(receipt) and seal['donor_closed_book_sha256']==DONOR_SHA,'Seal/release/donor binding')
    require(activation==read(PRIOR/'CAP_ACTIVATION.json') and activation['cap_micro']==CAP and seal['cap_micro']==CAP,'Existing unchanged cap only')
    require(seal['cap_activation_sha256']==file_hash(Path(directory)/'CAP_ACTIVATION.json'),'Cap binding')
    re=read(Path(directory)/'REQUOTED.json')
    require(re['state']=='PASS' and re['quotes_and_bounds_verified']==1512 and re['provider_holds_micro']==validate_plan(plan),'Future unchanged quote and whole-continuation hold')
    require(seal['requote_sha256']==file_hash(Path(directory)/'REQUOTED.json'),'Fresh re-quote binding')
    require(plan['credit_amendment_sha256']==file_hash(Path(directory)/'OWNER_CREDIT_AMENDMENT.json'),'Unchanged advisory credit amendment')
    require(file_hash(Path(directory)/'RULES.json')==file_hash(PRIOR/'RULES.json')==plan['rules_sha256'] and file_hash(Path(directory)/'UNIT_MEMBERSHIP.json')==file_hash(PRIOR/'UNIT_MEMBERSHIP.json')==plan['unit_membership_sha256'],'Frozen base rules and units; owner amendment separately bound')
    return {'state':'PASS','seal_sha256':file_hash(Path(directory)/'SEAL.json'),'release_receipt_sha256':digest(receipt),'cap_activation_sha256':file_hash(Path(directory)/'CAP_ACTIVATION.json'),'requote_sha256':file_hash(Path(directory)/'REQUOTED.json'),'credit_amendment_sha256':plan['credit_amendment_sha256'],'cap_micro':CAP,'retained_after_release_micro':RETAINED}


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


def boundary(runtime,directory,root=ROOT,observe=observe_prices,credit=observe_router_credit,package=WORK,resume_pause_sha256=None,recovery_phase_check=False,ling_phase_check=False):
    state=runtime.snapshot();prep,plan,bindings=verify_preparation(root,package)
    require(digest(plan)==state['meta']['plan_hash'] and digest(bindings)==state['meta']['admission']['bindings_sha256'],'Source before boundary')
    fresh,profiles=observe(directory/'prices');check_prices(fresh,profiles,bindings,time.time())
    check_credentials(root);price_freshness(fresh,time.time());a=allocations(state)
    balance,credit_check=observe_and_save(credit,directory/'OPENROUTER_OBSERVATION.json',a['openrouter']['current_account_minimum_micro'])
    evidence={'plan_sha256':state['meta']['plan_hash'],'fresh_prices':fresh,'openrouter':balance,'openrouter_credit_check':credit_check,'credit_warnings':credit_check['warnings'],'allocations':a,'at':time.time(),'resume_pause_sha256':resume_pause_sha256,'recovery_phase_check':recovery_phase_check,'ling_phase_check':ling_phase_check}
    save(directory/'BOUNDARY.json',evidence);runtime.record_boundary(evidence);return evidence
