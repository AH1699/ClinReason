"""Offline preparation manifest only: not a seal, cap activation or paid go."""
from .common import *


def finalize():
    guard=read(WORK/'HISTORY_GUARD.json');pins=dict(guard['source_pins'])
    for rel,h in pins.items():require(file_hash(local(ROOT,rel))==h,'Frozen historical source drift')
    require(file_hash(DONOR/'book.sqlite')==DONOR_SHA,'Closed donor unchanged')
    names=['PLAN.json','SCOPE.json','SEED_STATE.json','PERMANENT_MISSING.json','BUDGET.json',
           'CARRY_FORWARD.json','RELEASE_PROPOSAL.json','RULES.json','UNIT_MEMBERSHIP.json',
           'INPUTS.json','EXECUTION_BINDINGS.json','HISTORY_GUARD.json','DESIGN.md','OWNER_GO_REQUIREMENTS.md']
    paths=[WORK/n for n in names]
    paths+=list((ROOT/'companions/bank_v2_batch2_r4').glob('*.py'))
    paths+=list((WORK/'candidate-requests').glob('*.json'))+list((WORK/'prepared-saved-answer-reviews').glob('*.json'))
    paths+=[DONOR/n for n in ('book.sqlite','READOUT.json','VERIFICATION.json','CLOSEOUT_OWNER.json')]
    paths+=[PRIOR/n for n in ('SEAL.json','CAP_ACTIVATION.json')]
    paths+=[ROOT/'docs'/n for n in ('BANK_V2_BATCH2_CLOSEOUT_REVIEW.md','BANK_V2_BATCH2_PROCESS_DEATH_NOTE.md')]
    for p in paths:pins[str(p.relative_to(ROOT))]=file_hash(p)
    plan=read(WORK/'PLAN.json');bindings=read(WORK/'EXECUTION_BINDINGS.json');budget=read(WORK/'BUDGET.json')
    result={'state':'PREPARED_NOT_AUTHORIZED','phase':PHASE,'source_pins':pins,'plan_sha256':digest(plan),
            'bindings_sha256':digest(bindings),'confirmed_minimum_micro':budget['incremental_provider_hold_minimum_micro'],
            'donor_closed_book_sha256':DONOR_SHA,'maximum_new_hold_micro':352648716,'scope_counts':{'candidate':238,'judge':487,'E8':487},
            'cap_micro':CAP,'aggregate_before_micro':PROTECTED,'release_proposed_micro':RELEASE,
            'retained_after_release_if_applied_micro':RETAINED,'release_applied_micro':0,'new_hold_admitted_micro':0,
            'seal':False,'paid_calls_authorized':False,'launch_authorized':False,'cap_changed':False,'price_fetches':0}
    save(WORK/'EXECUTION_PREPARATION.json',result)
    return {'state':result['state'],'pins':len(pins),'preparation_sha256':file_hash(WORK/'EXECUTION_PREPARATION.json')}

if __name__=='__main__':
    import json
    print(json.dumps(finalize()))
