"""Write a source-pinned preparation; never a seal, go, release or launch."""
from .common import *
from .native import validate_plan
import os

def finalize():
    require(not (WORK/'SEAL.json').exists(),'Never refresh a sealed preparation')
    old=WORK/'EXECUTION_PREPARATION.json'
    if old.exists():
        require(file_hash(old)=='336c52f6f6c35ff1e112c16e63e287765b1066276e6e05909e8894b854e0241a','Only the reviewed unsealed preparation may be refreshed')
        require(file_hash(WORK/'preparation-history/before-credit-amendment/EXECUTION_PREPARATION.json')==file_hash(old),'Prior preparation preserved')
        require(read(WORK/'REQUOTED.json')['state']=='PASS','Authorized second re-quote passed')
    pins=dict(read(BASE/'RUNTIME_LINEAGE.json')['source_pins'])
    for rel,h in read(BASE/'PACKAGE_HASHES.json')['sha256'].items():pins[str((BASE/rel).relative_to(ROOT))]=h
    for rel,h in pins.items():require(file_hash(local(ROOT,rel))==h,'Preserved source drift:'+rel)
    paths=list((ROOT/'companions/bank_v2_batch3_m8').glob('*.py'))
    paths+=[p for p in WORK.rglob('*') if p.is_file() and '__pycache__' not in str(p) and p.name not in ('EXECUTION_PREPARATION.json','SEAL.json','OFFLINE_SEAL_CHECK.json','GO_BINDINGS_NOT_AUTHORITY.json','HANDOFF.md','PACKAGE_HASHES.json')]
    paths+=[BASE/'CREDIT_ADVISORY_AMENDMENT.md',ROOT/'docs/BANK_V2_M8_SEAL_ATTEMPT1_CHECK.md',ROOT/'docs/BANK_V2_M8_PREP_HT1_REVIEW.md',BASE/'PACKAGE_HASHES.json',PRIOR/'SEAL.json',PRIOR/'EXECUTION_PREPARATION.json',DONOR_SOURCE/'READOUT.json',DONOR_SOURCE/'VERIFICATION.json',CAP_SOURCE/'CAP_ACTIVATION.json']
    for p in paths:pins[str(p.relative_to(ROOT))]=file_hash(p)
    plan=read(WORK/'PLAN.json');bindings=read(WORK/'EXECUTION_BINDINGS.json');required=validate_plan(plan)
    result={'state':'PREPARED_NOT_AUTHORIZED','phase':PHASE,'source_pins':pins,'plan_sha256':digest(plan),'bindings_sha256':digest(bindings),'confirmed_minimum_micro':required,
      'scope_counts':{'candidate':504,'first_review':1008,'E8':1008,'maximum_transient_recoveries':27,'historical_identity_exceptions':0},
      'cap_micro':CAP,'maximum_new_hold_micro':plan['maximum_hold_micro'],'retained_after_release_micro':RETAINED,'release_applied_micro':RELEASE,'new_hold_admitted_micro':0,
      'donor_closed_book_sha256':DONOR_SHA,'seal':False,'paid_calls_authorized':False,'launch_authorized':False,
      'seal_blocker':None if (WORK/'REQUOTED.json').exists() else 'Await authorized free re-quote',
      'prior_failed_requote_sha256':file_hash(WORK/'REQUOTE_FAILED.json'),
      'owner_confirmed_minimum_micro':{p:required[p] for p in ('google','minimax')},'openrouter_credit_mode':'advisory',
      'credit_amendment_sha256':file_hash(WORK/'OWNER_CREDIT_AMENDMENT.json')}
    if old.exists():
        staging=WORK/'EXECUTION_PREPARATION.credit-amendment.staged.json';save(staging,result);os.replace(staging,old)
    else:save(old,result)
    return {'state':result['state'],'pins':len(pins),'preparation_sha256':file_hash(WORK/'EXECUTION_PREPARATION.json'),'seal_blocker':result['seal_blocker']}
if __name__=='__main__':
    import json
    print(json.dumps(finalize()))
