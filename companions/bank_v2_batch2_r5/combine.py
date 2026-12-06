"""Offline three-part accepted-only reporting. Never decode or regrade a result."""
from copy import deepcopy
from .common import *
from . import scoring


def combine(prior, continuation, plan, scope):
    require(prior['closed'] and continuation['closed'],'Both books must be closed')
    require(continuation['donor_closed_book_sha256']==DONOR_SHA and continuation['plan_sha256']==digest(plan),'Continuation chain')
    old={r['answer_slot']:r for r in prior['answer_inventory']};new={r['answer_slot']:r for r in continuation['answer_inventory']}
    require(set(old)==set(new) and len(old)==504,'Fixed full planned answer identities')
    sendable={s['slot_id'] for s in scope['slots']};states={};evidence={}
    require(sendable==set(plan['sendable_slot_ids']),'Approved continuation scope')
    for sid,oldrow in old.items():
        fresh=new[sid]
        require(all(fresh[k]==oldrow[k] for k in ('family','model','language','category','unit','judge_slots')),'Same source lane')
        row=fresh if sid in sendable else oldrow
        if sid==NAMED_SLOT:
            require(oldrow['candidate_state']=='lost' and len(oldrow['candidate_attempts'])==1 and oldrow['candidate_attempts'][0]['attempt_id']==NAMED_ATTEMPT and oldrow['candidate_attempts'][0]['outcome']=='unknown','Only named historical 429 may reopen')
            require(all(fresh['candidate_attempts'][0].get(k)==v for k,v in oldrow['candidate_attempts'][0].items()),'Prior UNKNOWN evidence unchanged')
        elif sid in sendable:require(not oldrow['candidate_attempts'],'Ordinary candidates must be never sent')
        if sid not in sendable:
            require(fresh['candidate_state']==oldrow['candidate_state'] and fresh['candidate_answer_sha256']==oldrow['candidate_answer_sha256'] and len(fresh['candidate_attempts'])==len(oldrow['candidate_attempts']) and all(all(a.get(k)==v for k,v in b.items()) for a,b in zip(fresh['candidate_attempts'],oldrow['candidate_attempts'])),'Prior candidate unchanged')
        states[sid]={'state':row['candidate_state'],'answer_sha256':row['candidate_answer_sha256'],'level':None}
        evidence[sid]=deepcopy(row['candidate_attempts'])
        for p,jid in oldrow['judge_slots'].items():
            chosen=fresh if jid in sendable else oldrow
            if jid not in sendable:
                require(fresh['judges'][p]['state']==oldrow['judges'][p]['state'] and fresh['judges'][p]['accepted_review_sha256']==oldrow['judges'][p]['accepted_review_sha256'] and fresh['levels'][p]==oldrow['levels'][p],'Never overwrite saved judge result or permanent loss')
            judge=chosen['judges'][p]
            states[jid]={'state':judge['state'],'reason':judge['reason'],'review_sha256':judge['accepted_review_sha256'],'level':chosen['levels'][p]}
            evidence[jid]=deepcopy(judge['attempts'])
            if jid in sendable:require(not oldrow['judges'][p]['attempts'],'Only never-sent prior review may be filled')
    result=scoring.report(plan['slots'],states)
    for row in result['answer_inventory']:
        row['candidate_attempts']=evidence[row['answer_slot']]
        for p,jid in row['judge_slots'].items():row['judges'][p]['attempts']=evidence[jid]
    require(all(v['planned']==36 for v in result['model_language_lanes'].values()),'36 planned per lane; no denominator trimming')
    return {**result,'collection_parts':[{'revision':3,'readout_sha256':digest(read(CAP_SOURCE/'execution/batch2/READOUT.json'))},{'revision':4,'readout_sha256':digest(read(DONOR/'READOUT.json'))},{'revision':5,'readout_sha256':digest(continuation)}],
            'three_part_collection_disclosed':True,'rate_limit_recovery':continuation['rate_limit_recovery'],'donor_closed_book_sha256':DONOR_SHA,'saved_results_regraded':False,
            'known_cost_all_parts_micro':HISTORICAL_KNOWN+continuation['known_cost_micro'],
            'aggregate_protected_micro':continuation['aggregate_protected_micro'],'closed':True}


def load_prior_readout():
    """Bind both inputs used to describe the first two collection parts."""
    prep=read(WORK/'EXECUTION_PREPARATION.json')
    for path in (PRIOR/'stop-handoff-1/COMBINED_READOUT.json', CAP_SOURCE/'execution/batch2/READOUT.json'):
        require(file_hash(path)==prep['source_pins'][str(path.relative_to(ROOT))],'Pinned prior combined/readout bytes changed')
    return read(PRIOR/'stop-handoff-1/COMBINED_READOUT.json')


def main():
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--continuation',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    require(file_hash(DONOR/'book.sqlite')==DONOR_SHA,'Closed source unchanged')
    require(file_hash(DONOR/'READOUT.json')==read(WORK/'RELEASE_PROPOSAL.json')['proof_sources'][str((DONOR/'READOUT.json').relative_to(ROOT))],'Original accepted readout binding')
    save(a.output,combine(load_prior_readout(),read(a.continuation),read(WORK/'PLAN.json'),read(WORK/'SCOPE.json')))

if __name__=='__main__':main()
