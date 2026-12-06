"""Round3 entry. Shared reviewed executor/validator; separate go required.

No inference happens on import or during M2 preparation.
"""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import time
import sys
from .common import ROOT,WORK,M1,read,save,sha,digest,require,VerifiedSources
from .release import reconcile
from companions.bank_v2_round2_m2_r1.runtime import execute, NativeBoundary, deadline_guard
from companions.bank_v2_round2_m2_r1.verify import verify
from companions.bank_v2_pilot_c2.store import Store
from companions.bank_v2_pilot_c2.transport import native_send


def owner_observations(approval, minimums):
    require(approval.get('owner_balance_confirmation') is True,'Explicit owner yes/no confirmation required at paid go')
    at=approval.get('go_message_at')
    require(type(at) in (int,float) and 0<at<=time.time(),'Actual go-message timestamp required')
    require(approval.get('confirmed_minimum_micro')==minimums,'Owner confirms the displayed sealed provider minima')
    require(approval.get('no_competing_spend') is True and approval.get('owner_evidence'),'Bound owner allocation with no competing spend')
    return {p:{'provider':p,'state':'owner_observed','observer':'owner','remaining_micro':n,
        'observed_at':at,'source':approval['owner_evidence']} for p,n in minimums.items()}


def authorize(approval):
    seal=read(WORK/'SEAL.json')
    require(approval.get('phase')=='pilot' and approval.get('seal_sha256')==digest(WORK/'SEAL.json'),'New go bound to exact round3 seal')
    require(approval.get('owner_go') is True and approval.get('claude_check') is True and approval.get('claude_evidence') and approval.get('owner_evidence'),'Separate paid go and Claude M2 check')
    require(approval.get('selected_variant')=='original' and approval.get('parent_closed_book_sha256')==seal['parent_closed_book_sha256'],'Original contract and closed parent binding')
    require(approval.get('release_receipt_sha256')==seal['release_receipt_sha256'],'Go bound to applied release overlay')
    return owner_observations(approval,read(WORK/'BALANCE_PREFLIGHT.json')['minimum_micro'])


def load_artifacts():
    names=('BANK','PLAN','ANCHOR_INPUTS','CANDIDATE_REQUESTS','ANCHOR_REQUESTS','AUTHORITY_PROPOSAL')
    a={name+'.json':read(WORK/(name+'.json')) for name in names}
    a.update(prices=read(WORK/'CEILING_PRICE_EVIDENCE.json'),profiles=read(WORK/'CANDIDATE_PROFILES.json'),simulation_only=False)
    return a


def verify_release():
    receipt=reconcile(ROOT,M1/'HOLD_RELEASE_PROPOSAL.json',M1/'HOLD_RELEASE_PROTOCOL.json')
    require(receipt==read(WORK/'RELEASE_RECEIPT.json') and receipt['state']=='APPLIED','Committed exclusive release required')
    a=read(WORK/'AUTHORITY_PROPOSAL.json')
    require(receipt['budget_micro']['protected_after_release_if_applied']==a['protected_current_micro'],'Release counted exactly once in new aggregate authority')
    require(a['protected_current_micro']+read(WORK/'PLAN.json')['maximum_hold_micro']<=a['cap_micro'],'Ceiling exceeds available allowance; return to owner without trimming')


def main():
    import argparse
    p=argparse.ArgumentParser(description='Round3 original-contract pilot; no M2 dispatch')
    p.add_argument('--go',type=Path,required=True);args=p.parse_args()
    require(sys.version_info[:3]==(3,11,13),'Python 3.11.13 required')
    approval=read(args.go);observations=authorize(approval)
    VerifiedSources().verify(read(WORK/'SEAL.json')['sources']);verify_release()
    a=load_artifacts();deadline_guard(a['PLAN.json'],time.time())
    run=WORK/'execution/pilot';require(not run.exists(),'Consumed native directory; no relaunch/resend')
    run.mkdir(parents=True);save(run/'ADMISSION_ARTIFACTS.json',a)
    balance_dir=run/'owner-observations'
    # OpenRouter confirmation is preserved too, but automated credit remains authoritative.
    for provider,value in observations.items():save(balance_dir/(provider+'.json'),value)
    boundary=NativeBoundary(run,a,balance_dir)
    try:initial_prices=boundary(a['PLAN.json']['execution_units'][0],[])
    except BaseException as exc:
        save(run/'HANDOFF.json',{'admitted':False,'paid_calls':0,'stop':type(exc).__name__+':'+str(exc)[:180]});return
    with ProcessPoolExecutor(max_workers=3,mp_context=get_context('spawn')) as pool:
        def independent(directory,artifacts):return pool.submit(verify,directory,artifacts).result()
        store=Store(run/'authority.sqlite',a['AUTHORITY_PROPOSAL.json'],a['PLAN.json'])
        with store.lease():
            verify_release();store.create()
            execute(store,run,a,pool,native_send,boundary,independent,initial_prices)
    # Stop for Claude M3. No automatic continuation or second run.

if __name__=='__main__':main()
