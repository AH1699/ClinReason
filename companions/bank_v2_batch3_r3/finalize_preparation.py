"""Pin the new continuation after its one passing quote; preserve any prior draft."""
import os,shutil
from .common import *
from .native import validate_plan
from .requote import verify_authority,REVIEW


def finalize():
    require(not any((WORK/x).exists() for x in ('SEAL.json','OWNER_GO.json','execution')),'Never refresh a sealed or admitted package')
    verify_authority(WORK,ROOT);re=read(WORK/'REQUOTED.json');require(re['state']=='PASS','Passing one-use re-quote required')
    old=WORK/'EXECUTION_PREPARATION.json'
    if old.exists():
        preserved=WORK/'preparation-history'/('EXECUTION_PREPARATION-'+file_hash(old)+'.json')
        require(not preserved.exists(),'Preparation already preserved; no automatic retry')
        preserved.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(old,preserved)
    pins=dict(read(WORK/'PRESERVED_INPUT_HASHES.json'))
    for rel,h in pins.items():require(file_hash(local(ROOT,rel))==h,'Historical source drift: '+rel)
    exclude={'EXECUTION_PREPARATION.json','SEAL.json','OFFLINE_SEAL_CHECK.json','GO_BINDINGS_NOT_AUTHORITY.json','GO_MATERIALS.md','HANDOFF.md'}
    for p in list((ROOT/'companions/bank_v2_batch3_r3').glob('*.py'))+[p for p in WORK.rglob('*') if p.is_file() and p.name not in exclude and '__pycache__' not in str(p)]+[ROOT/REVIEW]:
        pins[str(p.relative_to(ROOT))]=file_hash(p)
    plan=read(WORK/'PLAN.json');bindings=read(WORK/'EXECUTION_BINDINGS.json');required=validate_plan(plan)
    require(re['provider_holds_micro']==required and re['maximum_new_hold_micro']==601278384,'Re-quote exact full hold')
    result={'state':'PREPARED_NOT_AUTHORIZED','phase':PHASE,'source_pins':pins,'plan_sha256':digest(plan),'bindings_sha256':digest(bindings),'confirmed_minimum_micro':required,'owner_confirmed_minimum_micro':{p:required[p] for p in ('google','minimax')},'maximum_new_hold_micro':plan['maximum_hold_micro'],'retained_after_release_micro':RETAINED,'cap_micro':CAP,'donor_closed_book_sha256':DONOR_SHA,'release_applied_micro':RELEASE,'new_hold_admitted_micro':0,'paid_calls_authorized':False,'launch_authorized':False,'seal':False,'seal_blocker':None,'scope_counts':{k:v for k,v in read(WORK/'SCOPE.json').items() if k!='slots'},'requote_sha256':file_hash(WORK/'REQUOTED.json'),'openrouter_credit_mode':'advisory'}
    staged=WORK/'EXECUTION_PREPARATION.staged.json';save(staged,result);os.replace(staged,old)
    return {'pins':len(pins),'preparation_sha256':file_hash(old)}

if __name__=='__main__':
    import json
    print(json.dumps(finalize()))
