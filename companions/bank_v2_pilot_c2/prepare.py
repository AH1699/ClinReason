"""Prepare C2's exact 176 unsent slots and a prospective conserved transfer."""
from collections import Counter
from copy import deepcopy
import json
import sqlite3
from pathlib import Path
from .common import ROOT,WORK,PREVIOUS_WORK,ORIGINAL_WORK,PRICE_DIR,FIELDS,PROVIDERS,read,digest,sha,save,require
from . import requests,preflight
from companions.bank_v2_pilot_c1 import requests as original_requests
from companions.bank_v2_pilot_c1.store import Store as ParentStore


def build():
    inputs=read(WORK/'CONTINUATION_INPUTS.json')
    for name,h in inputs['preserved_parent_files'].items():require(digest(ROOT/name)==h,'C1 preservation: '+name)
    oldplan=read(PREVIOUS_WORK/'PLAN.json');oldauth=read(PREVIOUS_WORK/'AUTHORITY_PROPOSAL.json')
    audit=read(PREVIOUS_WORK/'run/VERIFICATION.json');book=PREVIOUS_WORK/'run/authority.sqlite'
    handoff=read(PREVIOUS_WORK/'run/HANDOFF.json');exit_record=read(PREVIOUS_WORK/'launch/EXECUTOR_EXIT.json')
    require(handoff['verified'] and handoff['stop'] and exit_record['exit_code']==0,'Closed C1 required')
    require(digest(book)==audit['book_sha256']==inputs['closed_book_sha256'],'Closed source digest')
    require(not any(Path(str(book)+s).exists() for s in ('-wal','-journal')),'Closed source SQLite required')
    store=ParentStore(book,oldauth,oldplan);store.db=sqlite3.connect(book.as_uri()+'?mode=ro&immutable=1',uri=True);store.db.row_factory=sqlite3.Row
    try:replay=store.replay()
    finally:store.db.close()
    rows=replay['rows'];require(len(rows)==125 and all(r['state']!='intent' for r in rows),'Exact terminal C1 attempts')
    require(replay['running_digest']==audit['running_digest'],'Source event fold')
    attempted={r['slot'] for r in rows};require(len(attempted)==122,'Three direct replacements')
    for filename in ('REQUEST.json','CAPTURE.json'):
        require({p.parent.name for p in (PREVIOUS_WORK/'run/attempts').glob('*/'+filename)}=={r['id'] for r in rows},'No orphan/uncaptured attempt')
    for r in rows:
        path=PREVIOUS_WORK/'run/attempts'/r['id'];req=read(path/'REQUEST.json');cap=read(path/'CAPTURE.json')
        require(all(req[k]==r[k] for k in FIELDS) and digest(path/'CAPTURE.json')==r['capture_hash'],'Exact C1 attempt binding')
        require(cap['result']['outcome']==r['state'] and cap['result']['cost']==r['cost'],'C1 settlement binding')
    permanent=oldplan['never_dispatch_slots'];slots=[s for s in oldplan['slots'] if s['id'] not in attempted and s['id'] not in permanent]
    require(len(slots)==176 and len(permanent)==2,'176 dispatchable unsent slots; two excluded dependents')
    counts=Counter((s['kind'],s['lane']) for s in slots)
    require(counts=={('candidate','candidate'):37,('judge','candidate'):83,('judge','anchor'):56},'Fixed C2 inventory')
    combined=audit['combined'];require(len(combined['accepted'])==132 and len(combined['records'])==137,'Inherited combined outcomes counted once')
    unknown=[r for r in rows if r['state']=='unknown'];require(len(unknown)==1,'One C1 UNKNOWN')
    u=unknown[0];cap=read(PREVIOUS_WORK/'run/attempts'/u['id']/'CAPTURE.json')
    require(cap['wire']['status']==0 and cap['wire']['complete'] is False and cap['wire']['error_class']=='AbsoluteTransportDeadline' and not cap['wire']['raw_base64'],'Reviewed C1 timeout evidence')
    uslot=next(s for s in oldplan['slots'] if s['id']==u['slot'])
    incident={'slot':u['slot'],'request_id':u['id'],**{k:uslot[k] for k in ('provider','model','language','kind','lane')},
        'historical_outcome':'unknown','reclassified':False,'retained_micro':u['quote'],
        'recognition_basis':'Owner-approved C1 stop review; historical timeout unchanged. Prospective witnesses are required only for new calls.'}
    prices=read(PRICE_DIR/'PRICE_EVIDENCE.json');profiles=read(PRICE_DIR/'PROFILES.json');bank=read(PREVIOUS_WORK/'BANK.json')
    oldc=read(PREVIOUS_WORK/'CANDIDATE_REQUESTS.json');olda=read(PREVIOUS_WORK/'ANCHOR_REQUESTS.json');anchors=read(PREVIOUS_WORK/'ANCHOR_INPUTS.json')
    candidates={};anchor_requests={};ready={}
    for s in slots:
        f=next(f for f in bank['families'] if f['id']==s['family'])
        if s['kind']=='candidate':
            r=requests.candidate(s,bank,profiles,prices,prices['observed_at']);require(r==oldc[s['id']],'Candidate request changed');candidates[s['id']]=r
        elif s['lane']=='anchor':
            r=requests.review(s,f,anchors[s['answer_slot']],prices,prices['observed_at']);require(r==olda[s['id']],'Anchor request changed');anchor_requests[s['id']]=r
        elif s['answer_slot'] in combined['accepted']:
            answer=combined['accepted'][s['answer_slot']]['answer'];require(answer is not None,'Accepted source answer')
            r=requests.review(s,f,answer,prices,prices['observed_at'])
            require(r==original_requests.review(s,f,answer,prices,prices['observed_at']),'Saved-answer review changed');ready[s['id']]=r
    auth=deepcopy(oldauth)
    for field in FIELDS:
        auth['blocked'][field]=sorted(set(auth['blocked'][field])|{r[field] for r in rows})
        values=[r[field] for r in [*candidates.values(),*anchor_requests.values(),*ready.values()]]
        require(len(set(values))==len(values) and not set(values)&set(auth['blocked'][field]),'Identity collision: '+field)
    byprovider={p:sum(s['quote_micro']*(2 if s['kind']=='judge' else 1) for s in slots if s['provider']==p) for p in PROVIDERS};amount=sum(byprovider.values())
    before=oldauth['protected_current_micro']+replay['pilot_committed_micro'];protected=before-amount
    transfer={'version':'C1-unsent-to-C2-v1','source_book_path':str(book.relative_to(ROOT)),
        'source_book_sha256':digest(book),'source_running_digest':replay['running_digest'],
        'source_commitment_before_micro':replay['pilot_committed_micro'],'source_commitment_after_micro':replay['pilot_committed_micro']-amount,
        'amount_micro':amount,'by_provider_micro':byprovider,
        'slot_capacity_micro':{s['id']:s['quote_micro']*(2 if s['kind']=='judge' else 1) for s in slots},
        'permanently_missing_slots':permanent,'untouched_older_protection_micro':oldauth['protected_current_micro'],
        'aggregate_before_micro':before,'aggregate_after_micro':before,'new_reserved_money_micro':0,
        'exclusive_claim_path':str(ROOT/'work/bank-v2-pilot-capacity-transfers-v1'/(digest(book)+'.json')),
        'effect':'Prospective only; one exclusive claim under shared locks plus committed new-book admission. Parent book remains unchanged.'}
    costs={p:sum(r['cost'] or 0 for r in combined['records'] if r['provider']==p) for p in PROVIDERS}
    unknownholds={p:oldplan['prior_unknown_reserve_by_provider_micro'][p]+sum(r['quote'] for r in rows if r['provider']==p and r['state']=='unknown') for p in PROVIDERS}
    oldcapacity=preflight.remaining_capacity(oldplan,rows)
    retained={p:oldcapacity[p]-byprovider[p]-sum(r['quote'] for r in rows if r['provider']==p and r['state']=='unknown') for p in PROVIDERS}
    require(all(v>=0 for v in retained.values()),'Never transfer attempted-slot unused replacement reserve')
    summary={'parent_seal_sha256':inputs['parent_seal_sha256'],'closed_book_sha256':digest(book),
        'closed_running_digest':replay['running_digest'],'total_current_before_micro':before,
        'transfer_micro':amount,'total_current_after_micro':protected+amount,'protected_current_micro':protected,
        'C1_retained_after_transfer_micro':transfer['source_commitment_after_micro'],'untouched_older_protection_micro':oldauth['protected_current_micro'],
        'retained_unused_C1_capacity_by_provider_micro':retained,'known_cost_by_provider_micro':costs,'unknown_reserve_by_provider_micro':unknownholds,
        'cap_micro':auth['cap_micro'],'available_micro':auth['cap_micro']-before,
        'new_reserve_added_micro':0,'unproven_charge_reserves_released':False,'historical_books_rewritten':False}
    auth.update(protected_current_micro=protected,predecessor_summary_hash=sha(summary),capacity_transfer=transfer)
    plan=deepcopy(oldplan)
    plan.update(version='bank-v2-pilot-m3-c2',slots=slots,units=6,execution_units=sorted({s['unit'] for s in slots}),
        planned_calls=176,planned_candidates=37,planned_candidate_reviews=83,planned_anchor_reviews=56,
        eligible_first_attempts=176,maximum_replacement_calls=139,eligible_replacements=139,
        maximum_physical_calls=315,eligible_maximum_physical_calls=315,
        first_attempt_hold_micro=sum(s['quote_micro'] for s in slots),replacement_hold_micro=sum(s['quote_micro'] for s in slots if s['kind']=='judge'),
        maximum_hold_micro=amount,maximum_hold_by_provider_micro=byprovider,protected_current_micro=protected,
        after_full_commitment_available_micro=auth['cap_micro']-before,never_dispatch_slots=[],excluded_permanent_dependents=permanent,
        prior_known_cost_by_provider_micro=costs,prior_unknown_reserve_by_provider_micro=unknownholds,
        prior_retained_capacity_by_provider_micro=retained,prior_transport_unknowns={p:int(p=='google') for p in PROVIDERS},
        continuation_parent_summary_sha256=sha(summary),capacity_transfer_sha256=sha(transfer),
        continuation_approval_scope='C2 preparation only; Claude checkpoint and later owner go before any admission',
        planned_new_run_directory=str((WORK/'run').relative_to(ROOT)),planned_new_book=str((WORK/'run/authority.sqlite').relative_to(ROOT)))
    bindpaths=[book,PREVIOUS_WORK/'run/VERIFICATION.json',PREVIOUS_WORK/'run/HANDOFF.json',ORIGINAL_WORK/'PLAN.json',PREVIOUS_WORK/'launch/EXECUTOR_EXIT.json']
    binding={'source_hashes':{str(p.relative_to(ROOT)):digest(p) for p in bindpaths},
        'verification_path':str((PREVIOUS_WORK/'run/VERIFICATION.json').relative_to(ROOT)),
        'original_plan_path':str((ORIGINAL_WORK/'PLAN.json').relative_to(ROOT)),'historical_transport_incidents':[incident],
        'historical_unknowns_preserved':2,'known_outcomes_counted_once':135,'accepted_outcomes_counted_once':132,'accepted_candidate_answers':34}
    rules={'approved_source':'C1 stop review and current owner instruction','new_terminal_outcome':'transport_unknown',
        'qualifier':'A bound transport witness proves request() returned after send; no complete HTTP response observed; recognized post-send timeout/reset/EOF, or short response body. Pre-send failures, broken workers, malformed accounting, full HTTP responses and unsupported failures remain ordinary UNKNOWN.',
        'transport_stop':'Three cumulative transport UNKNOWNs on one provider; Google starts at one historical timeout. Separate from content-block counter. Existing three-consecutive-transport-errors rule retained with historical stream tail.',
        'reserve_and_retry':'Full reserve retained, no resend, no E8 replacement; no candidate answer or grade. Dependents remain missing.',
        'reporting':'Fixed 312-slot pilot denominators; all historical results unchanged and counted once. Transport UNKNOWNs reported per provider/model/language/lane, excluded from P6 and not E7 residual failures.',
        'transfer':'Only 176 never-sent slot capacities, including unused permitted replacements, transfer at atomic C2 admission. Immutable C1 ledger is not edited. Single-use durable claim prevents reuse; failures after claim stop without releasing capacity.',
        'retained_capacity':'Attempted slots unused replacement reserves and two permanently absent dependents stay with C1. Provider arithmetic includes retained C1 capacity once, after transfer, plus all prior known costs and UNKNOWN quotes.',
        'deadline':'Unchanged 30 November 18:48 EST no-new-dispatch guard; finish before 19:00 EST.',
        'M5':'Apply the approved transport-UNKNOWN policy to future M5 design; no M5 implementation in this checkpoint.',
        'paid_calls':0,'native_admitted':False}
    readyall={**candidates,**anchor_requests,**ready}
    proof={'ready_requests':len(readyall),'candidate_requests':len(candidates),'anchor_requests':len(anchor_requests),'saved_answer_reviews':len(ready),
        'ready_request_identities':{sid:{k:r[k] for k in FIELDS} for sid,r in readyall.items()},
        'ready_request_full_object_sha256':{sid:sha(r) for sid,r in readyall.items()},
        'future_dependent_reviews':74,'compiler':'Exact R1/C1 functions; future accepted answer is sole deferred input.',
        'excluded_permanent_dependents':permanent,'paid_calls':0}
    require(len(readyall)==102 and amount==60215860 and before==225183389,'Exact audited transfer and request inventory')
    return {**{n:read(PREVIOUS_WORK/n) for n in ('BANK.json','ANCHOR_INPUTS.json','BASELINE_COMPARISON.json','PASS_CRITERIA.json')},
        'PLAN.json':plan,'AUTHORITY_PROPOSAL.json':auth,'CAPACITY_TRANSFER.json':transfer,'PARENT_SUMMARY.json':summary,
        'CANDIDATE_REQUESTS.json':candidates,'ANCHOR_REQUESTS.json':anchor_requests,'INHERITED.json':binding,
        'CONTINUATION_RULES.json':rules,'IDENTITY_PROOF.json':proof}


def main():
    artifacts=build();require(not any((WORK/n).exists() for n in artifacts),'Preserve prepared artifacts')
    for name,value in artifacts.items():save(WORK/name,value)
    p=artifacts['PLAN.json'];print(json.dumps({k:p[k] for k in ('planned_calls','maximum_physical_calls','maximum_hold_micro','protected_current_micro','after_full_commitment_available_micro')}))

if __name__=='__main__':main()
