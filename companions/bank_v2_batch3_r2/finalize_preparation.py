"""Refresh only the preserved unsealed preparation after the passing free quote."""
import os
from .common import *
from .native import validate_plan
from .requote import verify_authority

REVIEWS=('docs/BANK_V2_M8_PAID_STOP_1_REVIEW.md','docs/BANK_V2_M8_R2_PACKAGE_REVIEW.md','docs/BANK_V2_M8_R2_GATE_STOP_REVIEW.md')

def finalize():
    require(not any((WORK/x).exists() for x in ('SEAL.json','OWNER_GO.json','execution')),'Never refresh a sealed or admitted package')
    verify_authority(WORK,ROOT);re=read(WORK/'REQUOTED.json');require(re['state']=='PASS','Passing one-use re-quote required')
    old=WORK/'EXECUTION_PREPARATION.json';preserved=WORK/'preparation-history/before-freeze-path'/old.relative_to(ROOT)
    require(file_hash(old)==file_hash(preserved)=='99e9eeb37692dc8bdc6f1a5cfb2dff7ddac9e9323ee987ebd7bc8107e3424263','Only preserved prior preparation may be superseded')
    pins=dict(read(PRIOR/'EXECUTION_PREPARATION.json')['source_pins'])
    for rel,h in pins.items():require(file_hash(local(ROOT,rel))==h,'Historical source drift: '+rel)
    exclude={'EXECUTION_PREPARATION.json','SEAL.json','OFFLINE_SEAL_CHECK.json','GO_BINDINGS_NOT_AUTHORITY.json','GO_MATERIALS.md','HANDOFF.md'}
    for p in list((ROOT/'companions/bank_v2_batch3_r2').glob('*.py'))+[p for p in WORK.rglob('*') if p.is_file() and p.name not in exclude and '__pycache__' not in str(p)]+[ROOT/x for x in REVIEWS]:
        pins[str(p.relative_to(ROOT))]=file_hash(p)
    plan=read(WORK/'PLAN.json');bindings=read(WORK/'EXECUTION_BINDINGS.json');required=validate_plan(plan)
    require(re['provider_holds_micro']==required and re['maximum_new_hold_micro']==638460280,'Re-quote exact full hold')
    result={'state':'PREPARED_NOT_AUTHORIZED','phase':PHASE,'source_pins':pins,'plan_sha256':digest(plan),'bindings_sha256':digest(bindings),'confirmed_minimum_micro':required,'owner_confirmed_minimum_micro':{p:required[p] for p in ('google','minimax')},'maximum_new_hold_micro':plan['maximum_hold_micro'],'retained_after_release_micro':RETAINED,'cap_micro':CAP,'donor_closed_book_sha256':DONOR_SHA,'release_applied_micro':RELEASE,'new_hold_admitted_micro':0,'paid_calls_authorized':False,'launch_authorized':False,'seal':False,'seal_blocker':None,'scope_counts':{k:v for k,v in read(WORK/'SCOPE.json').items() if k!='slots'},'requote_sha256':file_hash(WORK/'REQUOTED.json'),'openrouter_credit_mode':'advisory'}
    staged=WORK/'EXECUTION_PREPARATION.freeze-path.staged.json';save(staged,result);os.replace(staged,old)
    return {'pins':len(pins),'preparation_sha256':file_hash(old)}

if __name__=='__main__':
    import json
    print(json.dumps(finalize()))
