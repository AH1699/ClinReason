"""Write the authorized freeze and null go materials; never creates a go/run."""
from .common import *
from . import finalize_preparation,freeze_checks,releases
from .credit import price_freshness

def go_bindings(prep,plan,frozen,requote,preparation_hash):
    return {'owner_go':None,'owner_balance_confirmation':None,'no_competing_spend':None,'claude_check':None,'batch3_recovery_confirmed':None,'owner_evidence':None,'go_message_at':None,'claude_evidence':None,
      'phase':PHASE,'contract_version':'source-evidence-flat-output-v1','execution_preparation_sha256':preparation_hash,'plan_sha256':digest(plan),'rules_sha256':plan['rules_sha256'],'unit_membership_sha256':plan['unit_membership_sha256'],'donor_closed_book_sha256':DONOR_SHA,'confirmed_minimum_micro':{p:prep['confirmed_minimum_micro'][p] for p in ('google','minimax')},'owner_amendment_sha256':plan['owner_amendment_sha256'],'credit_amendment_sha256':plan['credit_amendment_sha256'],'maximum_new_hold_micro':plan['maximum_hold_micro'],**{k:v for k,v in frozen.items() if k not in ('state','checked_at','paid_calls','network_calls','preparation_sha256')},'openrouter_information_only':{'observation':requote['openrouter_observation'],'warnings':requote['credit_warnings'],'worst_case_hold_micro':requote['provider_holds_micro']['openrouter']}}

def run():
    import time
    require(not any((WORK/n).exists() for n in ('SEAL.json','OFFLINE_SEAL_CHECK.json','GO_BINDINGS_NOT_AUTHORITY.json','OWNER_GO.json','execution')),'One authorized seal only')
    re=read(WORK/'REQUOTED.json');require(re['state']=='PASS','Re-quote passed')
    price_freshness(read(WORK/'requote-01/prices/BOUND_PRICES.json'),time.time())
    receipt=releases.reconcile(ROOT,WORK/'RELEASE_PROPOSAL.json');require(receipt==read(WORK/'RELEASE_RECEIPT.json'),'Independent release receipt binding')
    finalize_preparation.finalize();prep=read(WORK/'EXECUTION_PREPARATION.json');plan=read(WORK/'PLAN.json')
    save(WORK/'SEAL.json',{'state':'FROZEN','execution_preparation_sha256':file_hash(WORK/'EXECUTION_PREPARATION.json'),'source_pins':prep['source_pins'],'release_receipt_sha256':digest(receipt),'donor_closed_book_sha256':DONOR_SHA,'cap_micro':CAP,'cap_activation_sha256':file_hash(WORK/'CAP_ACTIVATION.json'),'requote_sha256':file_hash(WORK/'REQUOTED.json'),'paid_calls_authorized':False,'go_authorized':False,'launch_authorized':False})
    checked=freeze_checks.check();go=go_bindings(prep,plan,checked,re,file_hash(WORK/'EXECUTION_PREPARATION.json'))
    save(WORK/'GO_BINDINGS_NOT_AUTHORITY.json',go)
    return {n:file_hash(WORK/n) for n in ('EXECUTION_PREPARATION.json','SEAL.json','OFFLINE_SEAL_CHECK.json','GO_BINDINGS_NOT_AUTHORITY.json')}

if __name__=='__main__':
    import json
    print(json.dumps(run()))
