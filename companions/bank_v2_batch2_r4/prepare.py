"""Write-once offline extraction from the reviewed closed book; no live checks."""
import base64
import hashlib
import math
import sqlite3
from collections import Counter, defaultdict
from copy import deepcopy
from .common import *
from . import policy
from companions.bank_v2_batch2_r3.launcher import compile_review
from companions.bank_v2_batch2_r3.prices import quote
from companions.bank_v2_m5 import release_registry as registry


def extract():
    require(file_hash(DONOR / 'book.sqlite') == DONOR_SHA, 'Closed donor bytes')
    oldplan = read(PRIOR / 'PLAN.json'); bindings = read(WORK / 'EXECUTION_BINDINGS.json')
    rows = {}; history = []; identities = deepcopy(oldplan['historical_blocked_identities']); answer_rows = {}
    with sqlite3.connect((DONOR / 'book.sqlite').as_uri() + '?mode=ro&immutable=1', uri=True) as db:
        require(db.execute('PRAGMA integrity_check').fetchall() == [('ok',)], 'Closed donor integrity')
        meta = {k: json.loads(v) for k,v in db.execute("SELECT k,v FROM meta WHERE k NOT IN ('bindings')")}
        require(meta['closed'] is True, 'Closed donor only')
        for sid, value in db.execute('SELECT id,v FROM slots'):
            row = json.loads(value)
            if 'answer' in row: answer_rows[sid] = row['answer']
            rows[sid] = {k:v for k,v in row.items() if k != 'answer'}
        for _, value in db.execute('SELECT id,v FROM attempts'):
            a = json.loads(value); request = a['request']
            h = {k:v for k,v in a.items() if k not in ('request','review_raw_base64','accepted_review_receipt','accounting')}
            h.update(request_identity={k:request[k] for k in identities}, request_sha256=digest(request),
                     accepted_level=rows[a['slot_id']]['level'] if a['kind']=='judge' and a['outcome']=='accepted' else None)
            history.append(h)
            for k in identities: identities[k].append(request[k])
    history.sort(key=lambda a:a['completed_order'])
    used = {a['slot_id'] for a in history}; specs = {s['id']:s for s in oldplan['slots']}
    candidates = {sid for sid in specs if specs[sid]['kind']=='candidate' and sid not in used}
    reviews = {sid for sid,s in specs.items() if s['kind']=='judge' and sid not in used and
               (s['parent_slot'] in candidates or rows[s['parent_slot']]['state']=='accepted')}
    extras = {sid for sid in reviews if specs[sid]['parent_slot'] not in candidates}
    dependent = {sid for sid,s in specs.items() if s['kind']=='judge' and sid not in used and sid not in reviews}
    require((len(candidates),len(reviews),len(extras),len(dependent)) == (238,487,11,6), 'Exact owner scope')
    sendable = candidates | reviews
    scope = []; saved_answers = {}
    for sid in sorted(sendable):
        spec = specs[sid]; parent = spec['parent_slot'] if spec['kind']=='judge' else sid
        cp = local(ROOT, bindings['candidate_request_paths'][parent])
        require(digest(read(cp))==bindings['candidate_request_digests'][parent], 'Pinned candidate request')
        entry = {'slot_id':sid,'closed_book_slot_id':sid,'closed_book_sha256':DONOR_SHA,
                 'spec':spec,'pinned_candidate_request_path':str(cp.relative_to(ROOT)),
                 'pinned_candidate_request_sha256':file_hash(cp),
                 'family_binding_sha256':digest(bindings['families'][spec['family_id']]),
                 'execution_bindings_sha256':file_hash(WORK/'EXECUTION_BINDINGS.json')}
        if sid in candidates:
            dest=WORK/'candidate-requests'/(sid+'.json');dest.parent.mkdir(exist_ok=True)
            with dest.open('xb') as f:f.write(cp.read_bytes())
            entry['candidate_copy']=str(dest.relative_to(ROOT));entry['candidate_request_sha256']=digest(read(dest))
        if sid in extras:
            answer=answer_rows[parent]
            require(hashlib.sha256(answer['text'].encode()).hexdigest()==rows[parent]['answer_sha256'], 'Saved accepted answer bytes')
            saved_answers[parent]=answer
            request=compile_review(spec,bindings['families'][spec['family_id']],answer,bindings['reference_prices'],bindings['reference_prices']['observed_at'])
            require(all(request[k] not in identities[k] for k in identities), 'Never-sent orphan review identity')
            path=WORK/'prepared-saved-answer-reviews'/(sid+'.json');save(path,request)
            entry.update(saved_accepted_answer_sha256=rows[parent]['answer_sha256'],
                         prepared_review_path=str(path.relative_to(ROOT)),prepared_review_sha256=digest(request),
                         prepared_review_file_sha256=file_hash(path))
        scope.append(entry)
    for sid in sendable:
        require(rows[sid]['state']=='lost' and rows[sid]['reason'].startswith('undispatched_at_close:'), 'Only administrative never-sent losses reopen')
        rows[sid]={'state':'pending','reason':None,'level':None,'answer_sha256':None,'review_sha256':None}
    for sid,answer in saved_answers.items(): rows[sid]['answer']=answer
    carried={k:meta[k] for k in ('coverage_accepted','coverage_reviews','judge_pause_acknowledged','judge_pause_reviews','checkpoint_review')}
    require(carried['checkpoint_review']['passed'] is True,'Checkpoint already passed')
    required={p:sum(specs[sid]['quote_micro']*(2 if specs[sid]['kind']=='judge' else 1) for sid in sendable if specs[sid]['provider']==p) for p in PROVIDERS}
    full=sum(required.values());plan=deepcopy(oldplan)
    plan.update(version='batch2-native-continuation-r4',sendable_slot_ids=sorted(sendable),
                maximum_hold_micro=full,original_full_plan_sha256=digest(oldplan),donor_closed_book_sha256=DONOR_SHA,
                historical_blocked_identities={k:sorted(set(v)) for k,v in identities.items()})
    # The original full-batch 1.5x forecast stop remains cumulative across parts.
    price=bindings['reference_prices'];profiles=bindings['profiles']
    forecast=sum(quote(3000,8000,profiles[specs[sid]['model']]['rates_per_million']['prompt'],profiles[specs[sid]['model']]['rates_per_million']['completion']) for sid in candidates)
    forecast_judges={p:sum(specs[sid]['provider']==p for sid in reviews) for p in ('google','minimax')}
    for p,n in forecast_judges.items():
        rate=price['rates'][p];forecast+=(n+math.ceil(n*.2))*quote(6000,2500,rate['input_rate_per_million_usd'],rate['output_rate_per_million_usd'])
    budget={'state':'PROPOSED_UNAPPLIED','cap_micro':CAP,'aggregate_before_micro':PROTECTED,
            'release_proposed_micro':RELEASE,'retained_after_if_applied_micro':RETAINED,
            'maximum_new_hold_micro':full,'incremental_provider_hold_minimum_micro':required,
            'conditional_aggregate_after_admission_micro':RETAINED+full,'conditional_uncommitted_micro':CAP-RETAINED-full,
            'unreleased_aggregate_after_admission_micro':PROTECTED+full,
            'continuation_planning_forecast_micro':forecast,'cumulative_batch_forecast_micro':oldplan['forecast_micro'],
            'cumulative_forecast_stop_micro':oldplan['forecast_micro']*3//2,
            'forecast_basis':'Same original 3000/8000 candidate and 6000/2500 judge token assumptions; ceil(20% of continuation reviews) E8 per judge; not fitted to saved costs. Runtime stop remains original full-batch forecast including prior cost.',
            'price_evidence':'Saved revision-3 bindings only; not fresh admission evidence',
            'release_applied_micro':0,'new_hold_admitted_micro':0,'cap_changed':False,'paid_calls':0}
    require(RETAINED+full<=CAP,'Full continuation must fit unchanged cap after proposed release')
    permanent={'candidate_dependent_reviews':[{'slot_id':s,'spec':specs[s],'reason':rows[s]['reason']} for s in sorted(dependent)],
               'unknowns':[a for a in history if a['outcome'] in ('unknown','transport_unknown')],
               'residual_rejects':[a for a in history if a['outcome']=='format_reject' and a['replacement']],
               'other_permanent_candidate_losses':[{'slot_id':s,'reason':v['reason']} for s,v in rows.items() if specs[s]['kind']=='candidate' and v['state']=='lost'],
               'never_sendable':True}
    save(WORK/'PLAN.json',plan);save(WORK/'SCOPE.json',{'donor_closed_book_sha256':DONOR_SHA,'slots':scope,'candidate_count':238,'review_count':487,'saved_answer_review_count':11})
    save(WORK/'SEED_STATE.json',{'slots':rows,'carried_meta':carried,'history':history,'donor_closed_book_sha256':DONOR_SHA})
    save(WORK/'PERMANENT_MISSING.json',permanent);save(WORK/'BUDGET.json',budget)
    save(WORK/'CARRY_FORWARD.json',{'coverage':policy.coverage(plan['slots'],rows,carried['coverage_accepted']),
         'judge_pauses':policy.judge_pauses(history,carried['judge_pause_acknowledged']),
         'counters':policy.counters(history,plan['lifetime_counters_before']),'checkpoint_review':carried['checkpoint_review'],
         'interpretation':'Reopen only the 725 proven-unsent sendable slots; administrative undispatched-at-close losses are pending, genuine final losses retained. Generic closeout UNKNOWNs remain permanently missing; they are not new continuation events.'})
    # Proposal only: same registry unit keys and atomic adapter pattern.
    reservations=[];attempt_positions={(a['slot_id'],bool(a['replacement'])) for a in history}
    for sid,spec in sorted(specs.items()):
        for e8 in ([False,True] if spec['kind']=='judge' else [False]):
            if (sid,e8) in attempt_positions:continue
            key={'donor_closed_book_sha256':DONOR_SHA,'slot_id':sid,'reservation_kind':'E8_replacement' if e8 else 'first'}
            reservations.append({**key,'reservation_key_sha256':digest(key),'amount_micro':spec['quote_micro'],'provider':spec['provider']})
    require(len(reservations)==1721 and sum(r['amount_micro'] for r in reservations)==RELEASE,'All and only 1721 never-sent reservations')
    descriptor={'donor_closed_book_sha256':DONOR_SHA,'disposition':'release','amount_micro':RELEASE,'reservation_keys':sorted(r['reservation_key_sha256'] for r in reservations)}
    audit=registry.inspect_registry(ROOT)
    save(WORK/'RELEASE_PROPOSAL.json',{'state':'PROPOSED_UNAPPLIED','adapter':'batch2-closed-json-journal-unsent-v1',
         'disposition':'release','donor_book_path':str((DONOR/'book.sqlite').relative_to(ROOT)),
         'donor_closed_book_sha256':DONOR_SHA,'amount_micro':RELEASE,'reservation_count':1721,'reservations':reservations,
         'claim_descriptor':descriptor,'claim_id':'batch2-r3-never-sent-'+digest(descriptor),
         'required_prior_claim_ids':sorted(audit['claim_amounts']),'registry_path':registry.REGISTRY,
         'registry_before_sha256':file_hash(ROOT/registry.REGISTRY),'actual_release_micro':0,
         'retained_donor_protection_micro':26306741,'sent_settlement_margin_released_micro':0,
         'proof_sources':{str((DONOR/name).relative_to(ROOT)):file_hash(DONOR/name) for name in ('book.sqlite','READOUT.json','VERIFICATION.json')},
         'budget_micro':{'cap':CAP,'protected_before':PROTECTED,'protected_after':RETAINED,'uncommitted_before':CAP-PROTECTED,'uncommitted_after':CAP-RETAINED}})
    return budget

if __name__=='__main__':
    import json
    print(json.dumps(extract()))
