"""Four-part accepted-only reporting, with exact no-collection passthrough."""
from copy import deepcopy
from .common import *
from . import scoring


def combine(prior,continuation,plan,scope):
    require(prior['closed'] and continuation['closed'],'Both books closed')
    require(continuation['donor_closed_book_sha256']==DONOR_SHA and continuation['plan_sha256']==digest(plan),'Exact continuation chain')
    old={r['answer_slot']:r for r in prior['answer_inventory']};new={r['answer_slot']:r for r in continuation['answer_inventory']}
    require(set(old)==set(new) and len(old)==504,'Fixed full answer identities')
    sendable={s['slot_id'] for s in scope['slots']};require(sendable==set(plan['sendable_slot_ids']),'Exact authorized scope')
    states={};evidence={};collected=0
    def added(sid,before,after):
        require(len(after)>=len(before) and all(all(a.get(k)==v for k,v in b.items()) for a,b in zip(after,before)),'Historical attempts unchanged and ordered')
        fresh=after[len(before):]
        require(all(a.get('collection_part')==6 for a in fresh),'Only part-6 new evidence')
        if fresh:
            require(sid in sendable,'No attempt outside continuation scope')
            if before:
                require(NAMED_EXCEPTIONS.get(sid)==before[-1]['attempt_id'] and len(fresh)==1 and fresh[0]['recovery'] and fresh[0]['recovery_of']==before[-1]['attempt_id'],'Only four named historical identities, one recovery')
            require(len({a['attempt_id'] for a in after})==len(after),'No repeated attempt identity')
        return fresh
    for sid,before in old.items():
        after=new[sid]
        require(all(after[k]==before[k] for k in ('family','model','language','category','unit','judge_slots')),'Same source lane')
        newcandidate=added(sid,before['candidate_attempts'],after['candidate_attempts']);collected+=len(newcandidate)
        if not newcandidate:
            require(after['candidate_state']==before['candidate_state'] and after['candidate_answer_sha256']==before['candidate_answer_sha256'],'No candidate result changed without a new authorized attempt')
        selected=after if newcandidate else before
        states[sid]={'state':selected['candidate_state'],'answer_sha256':selected['candidate_answer_sha256'],'level':None}
        evidence[sid]=deepcopy(selected['candidate_attempts'])
        for p,jid in before['judge_slots'].items():
            nj=added(jid,before['judges'][p]['attempts'],after['judges'][p]['attempts']);collected+=len(nj)
            if not nj:
                require(after['levels'][p]==before['levels'][p] and after['judges'][p]['accepted_review_sha256']==before['judges'][p]['accepted_review_sha256'],'No accepted judge result changed without new evidence')
                if jid not in sendable:
                    # `added` already proves exact prior values and no new
                    # attempts; later report schemas may add audit fields.
                    require({k:v for k,v in after['judges'][p].items() if k!='attempts'}=={k:v for k,v in before['judges'][p].items() if k!='attempts'},'Permanent/historical judge result stays exact')
            # An actually collected parent may change its dependent missingness.
            selected=after if nj or newcandidate and jid in sendable else before
            judge=selected['judges'][p]
            states[jid]={'state':judge['state'],'reason':judge['reason'],'review_sha256':judge['accepted_review_sha256'],'level':selected['levels'][p]}
            evidence[jid]=deepcopy(judge['attempts'])
    if not collected:
        # There is no fourth collection part to disclose. Preserve all prior
        # bytes' canonical value, including missing reasons and accounting.
        return deepcopy(prior)
    result=scoring.report(plan['slots'],states)
    for row in result['answer_inventory']:
        row['candidate_attempts']=evidence[row['answer_slot']]
        for p,jid in row['judge_slots'].items():row['judges'][p]['attempts']=evidence[jid]
    require(all(v['planned']==36 for v in result['model_language_lanes'].values()),'No denominator trimming')
    return {**result,'collection_parts':deepcopy(prior['collection_parts'])+[{'revision':6,'readout_sha256':digest(continuation)}],
            'four_part_collection_disclosed':True,'rate_limit_recovery':continuation['rate_limit_recovery'],
            'donor_closed_book_sha256':DONOR_SHA,'saved_results_regraded':False,
            'known_cost_all_parts_micro':HISTORICAL_KNOWN+continuation['known_cost_micro'],
            'aggregate_protected_micro':continuation['aggregate_protected_micro'],'closed':True}


def load_prior_readout():
    prep=read(WORK/'EXECUTION_PREPARATION.json')
    for path in (PRIOR/'stop-handoff-1/COMBINED_READOUT.json',WORK/'donor-copy/COMBINED_READOUT.json'):
        require(file_hash(path)==prep['source_pins'][str(path.relative_to(ROOT))],'Prior combined readout pin')
    return read(WORK/'donor-copy/COMBINED_READOUT.json')


def main():
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--continuation',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    require(file_hash(DONOR_SOURCE/'book.sqlite')==file_hash(DONOR/'book.sqlite')==DONOR_SHA,'Closed donor unchanged')
    save(a.output,combine(load_prior_readout(),read(a.continuation),read(WORK/'PLAN.json'),read(WORK/'SCOPE.json')))

if __name__=='__main__':main()
