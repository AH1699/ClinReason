"""Prepare only the closed R1 book's unsent complement. No admission/network."""
from collections import Counter
from copy import deepcopy
from datetime import datetime
import base64
import json
import sqlite3
from .common import ROOT, WORK, PREVIOUS_WORK, PRIOR_RUN, PRICE_DIR, FIELDS, PROVIDERS, read, digest, sha, save, require
from . import requests, content_blocks
from companions.bank_v2_pilot_r1 import requests as original_requests
from companions.bank_v2_pilot_r1.store import Store as OriginalStore


def build():
    inputs=read(WORK/'CONTINUATION_INPUTS.json')
    for name,h in inputs['preserved_parent_files'].items():require(digest(ROOT/name)==h,'Preserved parent changed: '+name)
    oldplan=read(PREVIOUS_WORK/'PLAN.json');oldauthority=read(PREVIOUS_WORK/'AUTHORITY_PROPOSAL.json')
    old=read(PRIOR_RUN/'VERIFICATION.json');handoff=read(PRIOR_RUN/'HANDOFF.json');book=PRIOR_RUN/'authority.sqlite'
    require(digest(book)==old['book_sha256']==inputs['closed_book_sha256'] and handoff['verified'] and handoff['stop'],'Closed verified stop required')
    require(not any(__import__('pathlib').Path(str(book)+s).exists() for s in ('-wal','-journal')),'Unclosed parent book')
    store=OriginalStore(book,oldauthority,oldplan)
    store.db=sqlite3.connect(book.as_uri()+'?mode=ro&immutable=1',uri=True);store.db.row_factory=sqlite3.Row
    try:replay=store.replay()
    finally:store.db.close()
    rows=replay['rows'];attempted={r['slot'] for r in rows}
    require(len(rows)==len(attempted)==12 and all(r['state']!='intent' for r in rows),'Twelve terminal attempts')
    require(replay['running_digest']==old['running_digest'] and replay['pilot_committed_micro']==old['pilot_committed_micro'],'Closed audit disagreement')
    require({p.parent.name for p in (PRIOR_RUN/'attempts').glob('*/REQUEST.json')}=={r['id'] for r in rows},'Unclaimed dispatch material')
    require({p.parent.name for p in (PRIOR_RUN/'attempts').glob('*/CAPTURE.json')}=={r['id'] for r in rows},'Incomplete capture inventory')
    for r in rows:
        path=PRIOR_RUN/'attempts'/r['id'];req=read(path/'REQUEST.json');cap=read(path/'CAPTURE.json')
        require(digest(path/'CAPTURE.json')==r['capture_hash'] and all(req[k]==r[k] for k in FIELDS),'Parent request/capture binding')
        require(cap['result']['outcome']==r['state'] and cap['result']['cost']==r['cost'],'Parent settlement binding')
    slots=[s for s in oldplan['slots'] if s['id'] not in attempted]
    require(len(slots)==300,'Exact never-dispatched complement')
    unknown=[r for r in rows if r['state']=='unknown'];require(len(unknown)==1,'One protected UNKNOWN')
    unknown=unknown[0];oldslot=next(s for s in oldplan['slots'] if s['id']==unknown['slot'])
    cap=read(PRIOR_RUN/'attempts'/unknown['id']/'CAPTURE.json');req=read(PRIOR_RUN/'attempts'/unknown['id']/'REQUEST.json')
    require(content_blocks.evidence(req,cap['wire']['status'],base64.b64decode(cap['wire']['raw_base64']),cap['wire']['complete']),'Historical incident has explicit block evidence')
    incident={k:oldslot[k] for k in ('id','provider','model','language','kind','lane')}
    incident.update(request_id=unknown['id'],historical_outcome='unknown',reclassified=False,retained_micro=unknown['quote'])
    blocked_deps=[s['id'] for s in slots if s.get('answer_slot')==unknown['slot']]
    require(len(blocked_deps)==2,'Two protected absent-answer dependencies')
    prices=read(PRICE_DIR/'PRICE_EVIDENCE.json');profiles=read(PRICE_DIR/'PROFILES.json')
    bank=read(PREVIOUS_WORK/'BANK.json');original_candidates=read(PREVIOUS_WORK/'CANDIDATE_REQUESTS.json')
    original_anchors=read(PREVIOUS_WORK/'ANCHOR_REQUESTS.json');candidates={};anchors={};ready={};proof={}
    for s in slots:
        f=next(f for f in bank['families'] if f['id']==s['family']);r=None
        if s['kind']=='candidate':
            r=requests.candidate(s,bank,profiles,prices,prices['observed_at']);require(r==original_candidates[s['id']],'Candidate bytes or identities changed');candidates[s['id']]=r
        elif s['lane']=='anchor':
            answer=read(PREVIOUS_WORK/'ANCHOR_INPUTS.json')[s['answer_slot']]
            r=requests.review(s,f,answer,prices,prices['observed_at']);require(r==original_anchors[s['id']],'Anchor bytes or identities changed');anchors[s['id']]=r
        elif s['answer_slot'] in old['accepted']:
            answer=old['accepted'][s['answer_slot']]['answer'];require(answer is not None,'Accepted candidate answer source')
            r=requests.review(s,f,answer,prices,prices['observed_at'])
            require(r==original_requests.review(s,f,answer,prices,prices['observed_at']),'Saved-answer review differs from R1');ready[s['id']]=r
        if r:proof[s['id']]={k:r[k] for k in (*FIELDS,'request_bytes_base64')}
    authority=deepcopy(oldauthority)
    for field in FIELDS:
        authority['blocked'][field]=sorted(set(authority['blocked'][field])|{r[field] for r in rows})
        values=[r[field] for r in [*candidates.values(),*anchors.values(),*ready.values()]]
        require(len(values)==len(set(values)) and not set(values)&set(authority['blocked'][field]),'Prepared identity collision: '+field)
    protected=oldauthority['protected_current_micro']+replay['pilot_committed_micro']
    costs={p:sum(r['cost'] or 0 for r in rows if r['provider']==p) for p in PROVIDERS}
    unknownholds={p:sum(r['quote'] for r in rows if r['provider']==p and r['state']=='unknown') for p in PROVIDERS}
    parent={'book_path':str(book.relative_to(ROOT)),'book_sha256':digest(book),'running_digest':replay['running_digest'],
        'parent_seal_sha256':digest(PREVIOUS_WORK/'SEAL.json'),'prior_protected_micro':oldauthority['protected_current_micro'],
        'closed_pilot_commitment_micro':replay['pilot_committed_micro'],'protected_current_micro':protected,
        'known_cost_by_provider_micro':costs,'unknown_reserve_by_provider_micro':unknownholds,
        'old_unused_capacity_micro':replay['pilot_committed_micro']-sum(costs.values())-sum(unknownholds.values()),
        'old_unused_capacity_also_protected':True,'historical_holds_released':False,'historical_outcomes_reclassified':False,
        'cap_micro':oldauthority['cap_micro'],'available_micro':oldauthority['cap_micro']-protected}
    authority.update(protected_current_micro=protected,predecessor_summary_hash=sha(parent))
    byprovider={p:sum(s['quote_micro']*(2 if s['kind']=='judge' else 1) for s in slots if s['provider']==p) for p in PROVIDERS}
    total=sum(byprovider.values());require(total+protected<=authority['cap_micro'],'Full prospective hold exceeds cap')
    counts=Counter((s['kind'],s['lane']) for s in slots);require(counts=={('candidate','candidate'):66,('judge','candidate'):139,('judge','anchor'):95},'Exact continuation inventory')
    plan=deepcopy(oldplan)
    plan.update(version='bank-v2-pilot-m3-c1',slots=slots,planned_calls=300,planned_candidates=66,planned_candidate_reviews=139,
        planned_anchor_reviews=95,maximum_replacement_calls=234,maximum_physical_calls=534,
        eligible_first_attempts=298,eligible_replacements=232,eligible_maximum_physical_calls=530,
        first_attempt_hold_micro=sum(s['quote_micro'] for s in slots),replacement_hold_micro=sum(s['quote_micro'] for s in slots if s['kind']=='judge'),
        maximum_hold_micro=total,maximum_hold_by_provider_micro=byprovider,protected_current_micro=protected,
        after_full_commitment_available_micro=authority['cap_micro']-protected-total,
        never_dispatch_slots=blocked_deps,full_pilot_planned={'slots':312,'candidate_answers':72,'candidate_reviews':144,'anchor_reviews':96},
        prior_content_blocks={p:int(p=='google') for p in PROVIDERS},prior_known_cost_by_provider_micro=costs,
        prior_unknown_reserve_by_provider_micro=unknownholds,finish_before_local=inputs['finish_before_local'],
        finish_before_epoch=datetime.fromisoformat(inputs['finish_before_local']).timestamp(),closeout_margin_seconds=720,
        continuation_parent_summary_sha256=sha(parent),continuation_approval_scope='offline preparation; Claude check then explicit continuation go',
        planned_new_run_directory=str((WORK/'run').relative_to(ROOT)),planned_new_book=str((WORK/'run/authority.sqlite').relative_to(ROOT)))
    binding={'source_hashes':{str(p.relative_to(ROOT)):digest(p) for p in [book,PRIOR_RUN/'VERIFICATION.json',PRIOR_RUN/'HANDOFF.json',PREVIOUS_WORK/'PLAN.json']},
        'verification_path':str((PRIOR_RUN/'VERIFICATION.json').relative_to(ROOT)),
        'plan_path':str((PREVIOUS_WORK/'PLAN.json').relative_to(ROOT)),
        'historical_block_incidents':[incident],'historical_unknown_excluded_from_new_stop_evaluation':True,
        'known_outcomes_counted_once':11,'accepted_candidate_answers':5}
    rules={'approved_recommendations':[1,2,3],'new_outcome':'provider_content_block','explicit_code':'content_blocked',
        'qualifier':'Complete HTTP response; structured error.code exactly content_blocked; no usage field anywhere; no contradictory successful output/model.',
        'unsupported_codes':'No inference from prose, HTTP status or undocumented provider codes; fall through unchanged R1 accounting.',
        'reserve':'Full slot reserve retained, charge unknown, no release or estimate; no resend or replacement.',
        'dependent_reviews':'Missing when accepted candidate answer unavailable; full planned denominators retained.',
        'stop':'Three cumulative blocks on one provider stream (candidate plus judge), including one already observed Google incident. Every other new UNKNOWN stops immediately.',
        'historical_UNKNOWN':'Unchanged outcome and hold; incident counter only. Excluded from prospective UNKNOWN control seed, never resent.',
        'P_criteria':'Original sealed PASS_CRITERIA copied unchanged; missingness and matched-cell P2 unchanged. Blocks reported separately by provider/model/language/role, excluded from P6 and E7 format failures.',
        'balances':'Original owner observations carried forward, prior conservative settled cost and UNKNOWN reserve deducted. No new native console receipt. Fresh automated OpenRouter and public prices required before future admission.',
        'deadline':'No dispatch at or after finish deadline minus 720 seconds (600-second longest transport plus 120-second closeout allowance); final deadline recorded in handoff.',
        'paid_calls':0}
    return {**{name:read(PREVIOUS_WORK/name) for name in ('BANK.json','ANCHOR_INPUTS.json','BASELINE_COMPARISON.json','PASS_CRITERIA.json')},
        'PLAN.json':plan,'CANDIDATE_REQUESTS.json':candidates,'ANCHOR_REQUESTS.json':anchors,
        'PARENT_SUMMARY.json':parent,'AUTHORITY_PROPOSAL.json':authority,'INHERITED.json':binding,'CONTINUATION_RULES.json':rules,
        'IDENTITY_PROOF.json':{'ready_requests':len(proof),'candidate_requests':len(candidates),'anchor_requests':len(anchors),'saved_answer_reviews':len(ready),
            'ready_request_identities':{sid:{k:v for k,v in r.items() if k!='request_bytes_base64'} for sid,r in proof.items()},
            'ready_request_full_object_sha256':{sid:sha(r) for sid,r in {**candidates,**anchors,**ready}.items()},
            'deferred_compiler':'R1 review compiler unchanged; future accepted answer is the sole deferred input.',
            'protected_dependents':blocked_deps,'paid_calls':0}}


def main():
    artifacts=build();require(not any((WORK/name).exists() for name in artifacts),'Preserve previous preparation')
    for name,value in artifacts.items():save(WORK/name,value)
    p=artifacts['PLAN.json'];print(json.dumps({k:p[k] for k in ('planned_calls','eligible_first_attempts','maximum_hold_micro','maximum_hold_by_provider_micro','after_full_commitment_available_micro')}))

if __name__=='__main__':main()
