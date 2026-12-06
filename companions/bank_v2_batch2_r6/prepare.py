"""Write-once offline derivation from a hash-verified byte copy, never source SQLite."""
import base64,hashlib,math,json,sqlite3,shutil
from collections import Counter
from copy import deepcopy
from .common import *
from .storage import BlobStore,SlimRow
from . import policy,rate_limits as rate
from .reservations import donor_unused
from companions.bank_v2_batch2_r3.launcher import compile_review
from companions.bank_v2_batch2_r3.prices import quote
from companions.bank_v2_m5 import release_registry as registry


def extract():
    require(file_hash(DONOR/'book.sqlite')==file_hash(DONOR_SOURCE/'book.sqlite')==DONOR_SHA,'Closed donor byte-copy binding')
    oldplan=read(PRIOR/'PLAN.json');bindings=read(WORK/'EXECUTION_BINDINGS.json')
    rows={};answers={};identities=deepcopy(oldplan['historical_blocked_identities']);store=BlobStore(DONOR);donor_attempts=[]
    with sqlite3.connect((DONOR/'book.sqlite').as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        require(db.execute('PRAGMA integrity_check').fetchall()==[('ok',)],'Copied donor integrity')
        meta=SlimRow({k:json.loads(v) for k,v in db.execute('SELECT k,v FROM meta')},store)
        require(meta['closed'] is True and meta['plan']==oldplan,'Closed exact donor plan')
        history=deepcopy(meta['history'])
        for sid,value in db.execute('SELECT id,v FROM slots'):
            row=SlimRow(json.loads(value),store)
            if 'answer' in row:answers[sid]=row['answer']
            rows[sid]={k:v for k,v in row.items() if k!='answer'}
        for _,value in db.execute('SELECT id,v FROM attempts'):
            a=SlimRow(json.loads(value),store);request=a['request']
            h={k:v for k,v in a.items() if k not in ('request','review_raw_base64','accepted_review_receipt','accounting','http_capture_blob')}
            h.update(request_identity={k:request[k] for k in identities},request_sha256=digest(request),collection_part=5,
                     accepted_level=rows[a['slot_id']]['level'] if a['kind']=='judge' and a['outcome']=='accepted' else None)
            history.append(h);donor_attempts.append(h)
            for k in identities:identities[k].append(request[k])
    history.sort(key=lambda a:a['completed_order'])
    require(len(history)==1326 and [h['completed_order'] for h in history]==list(range(1,1327)),'Completion history 1–1326, next 1327')
    require(Counter(h['collection_part'] for h in history)=={3:799,4:119,5:408},'All three tagged histories')
    used={a['slot_id'] for a in history};specs={s['id']:s for s in oldplan['slots']}
    candidates={sid for sid,s in specs.items() if s['kind']=='candidate' and sid not in used}
    reviews={sid for sid,s in specs.items() if s['kind']=='judge' and sid not in used and (s['parent_slot'] in candidates or rows[s['parent_slot']]['state']=='accepted')}
    extras={sid for sid in reviews if specs[sid]['parent_slot'] not in candidates}
    dependent={sid for sid,s in specs.items() if s['kind']=='judge' and sid not in used and sid not in reviews}
    require((len(candidates),len(reviews),len(extras),len(dependent))==(59,141,23,14),'Exact ordinary and dependent scope')
    require({specs[s]['unit'] for s in candidates|reviews}=={6},'Ordinary scope entirely unit 6')
    require(NAMED_CHILDREN<=dependent,'Six waiting reviews only');dependent-=NAMED_CHILDREN
    ordinary=candidates|reviews;sendable=ordinary|set(NAMED_EXCEPTIONS)|NAMED_CHILDREN
    named={};evidence_dir=WORK/'named-history';evidence_dir.mkdir()
    for sid,aid in NAMED_EXCEPTIONS.items():
        old=next(a for a in history if a['id']==aid)
        require(old['slot_id']==sid and not old.get('recovery'),'Exact never-recovered named history')
        src=local(ROOT,oldplan['named_recovery']['request_path']).parent if aid==NAMED_ATTEMPT else DONOR/'attempts'/aid
        dest=evidence_dir/aid;dest.mkdir()
        for name in ('REQUEST.json','HTTP_CAPTURE.json'):shutil.copyfile(src/name,dest/name)
        request=read(dest/'REQUEST.json');cap=read(dest/'HTTP_CAPTURE.json');raw=base64.b64decode(cap['raw_base64'],validate=True)
        ev=rate.evidence(request,cap['status'],raw,cap['complete'])
        require(request['id']==aid==cap['request_id'] and digest(request)==old['request_sha256'] and cap['payload_sha256']==request['payload_sha256'] and hashlib.sha256(raw).hexdigest()==cap['raw_sha256'] and ev,'Bound qualifying named historical reply')
        require(old['outcome']==('unknown' if sid in (NAMED_SLOT,NAMED_JUDGE_SLOT) else 'rate_limited'),'Historical classifications unchanged')
        require(cap['status']==(503 if sid==NAMED_JUDGE_SLOT else 429),'Exact authorized status')
        timestamp=old.get('rate_limited_at',cap['finished_at'])
        named[sid]={'slot_id':sid,'attempt_id':aid,'request_path':str((dest/'REQUEST.json').relative_to(ROOT)),'request_sha256':file_hash(dest/'REQUEST.json'),'capture_path':str((dest/'HTTP_CAPTURE.json').relative_to(ROOT)),'capture_sha256':file_hash(dest/'HTTP_CAPTURE.json'),'source_request_path':str((src/'REQUEST.json').relative_to(ROOT)),'source_capture_path':str((src/'HTTP_CAPTURE.json').relative_to(ROOT)),'rate_limited_at':timestamp,'prospective_outcome':ev['classification'],'prior_classification':old['outcome'],'prior_reserve_kept_micro':specs[sid]['quote_micro']}
    saved={};scope=[]
    for sid in sorted(sendable):
        spec=specs[sid];parent=spec['parent_slot'] if spec['kind']=='judge' else sid
        cp=local(ROOT,bindings['candidate_request_paths'][parent]);require(digest(read(cp))==bindings['candidate_request_digests'][parent],'Pinned candidate request')
        entry={'slot_id':sid,'closed_book_slot_id':sid,'closed_book_sha256':DONOR_SHA,'spec':spec,'pinned_candidate_request_path':str(cp.relative_to(ROOT)),'pinned_candidate_request_sha256':file_hash(cp),'family_binding_sha256':digest(bindings['families'][spec['family_id']]),'execution_bindings_sha256':file_hash(WORK/'EXECUTION_BINDINGS.json')}
        if sid in candidates|NAMED_CANDIDATES:
            dest=WORK/'candidate-requests'/(sid+'.json');dest.parent.mkdir(exist_ok=True);shutil.copyfile(cp,dest)
            entry.update(candidate_copy=str(dest.relative_to(ROOT)),candidate_request_sha256=digest(read(dest)))
        if sid in extras|{NAMED_JUDGE_SLOT}:
            answer=answers[parent];require(hashlib.sha256(answer['text'].encode()).hexdigest()==rows[parent]['answer_sha256'],'Accepted answer bytes')
            saved[parent]=answer
            req=compile_review(spec,bindings['families'][spec['family_id']],answer,bindings['reference_prices'],bindings['reference_prices']['observed_at'])
            if sid==NAMED_JUDGE_SLOT:require(req==read(local(ROOT,named[sid]['request_path'])),'Named 503 original compiler byte identity')
            else:require(all(req[k] not in identities[k] for k in identities),'Never-sent review identity')
            dest=WORK/'prepared-saved-answer-reviews'/(sid+'.json');save(dest,req)
            entry.update(saved_accepted_answer_sha256=rows[parent]['answer_sha256'],prepared_review_path=str(dest.relative_to(ROOT)),prepared_review_sha256=digest(req),prepared_review_file_sha256=file_hash(dest),historical_recovery=(sid==NAMED_JUDGE_SLOT))
        if sid in named:entry['named_historical_recovery']=named[sid]
        scope.append(entry)
    for sid in ordinary:
        require(rows[sid]['state']=='lost' and rows[sid]['reason'].startswith('undispatched_at_close:'),'Administrative never-sent only')
        rows[sid]={'state':'pending','reason':None,'level':None,'answer_sha256':None,'review_sha256':None}
    for sid in NAMED_EXCEPTIONS:rows[sid].update(state=rate.WAITING,reason='owner_named_historical_transient_recovery_pending')
    for sid in NAMED_CHILDREN:rows[sid].update(state=rate.DEPENDENT,reason='candidate_recovery_pending')
    for sid,answer in saved.items():rows[sid]['answer']=answer
    carried={k:meta[k] for k in ('coverage_accepted','coverage_reviews','judge_pause_acknowledged','judge_pause_reviews','checkpoint_review')}
    require(carried['checkpoint_review']['passed'],'No additional checkpoint')
    carried.update(recovery_phase=False,recovery_boundary=None,provider_cooldown_until=dict(meta['provider_cooldown_until']),recovery_queue={})
    for sid,n in named.items():
        provider=specs[sid]['provider'];carried['provider_cooldown_until'][provider]=max(carried['provider_cooldown_until'][provider],n['rate_limited_at']+300)
        carried['recovery_queue'][sid]={'parent_attempt_id':n['attempt_id'],'rate_limited_at':n['rate_limited_at'],'eligible_at':n['rate_limited_at']+900,'provider':provider,'issued':False,'historical':True,'transient_outcome':n['prospective_outcome']}
    reserve=rate.recovery_budget(specs,ordinary);required=reserve['provider_total_micro'];full=sum(required.values())
    plan=deepcopy(oldplan);plan.pop('named_recovery')
    plan.update(version='batch2-native-continuation-r6',sendable_slot_ids=sorted(sendable),ordinary_sendable_slot_ids=sorted(ordinary),named_recoveries=named,recovery_budget=reserve,owner_amendment_sha256=file_hash(WORK/'OWNER_INSTRUCTION.json'),maximum_hold_micro=full,original_full_plan_sha256=digest(oldplan),donor_closed_book_sha256=DONOR_SHA,historical_blocked_identities={k:sorted(set(v)) for k,v in identities.items()})
    price=bindings['reference_prices'];profiles=bindings['profiles']
    forecast=sum(quote(3000,8000,profiles[specs[sid]['model']]['rates_per_million']['prompt'],profiles[specs[sid]['model']]['rates_per_million']['completion']) for sid in candidates)
    for p in ('google','minimax'):
        n=sum(specs[sid]['provider']==p for sid in reviews);pr=price['rates'][p]
        forecast+=(n+math.ceil(n*.2))*quote(6000,2500,pr['input_rate_per_million_usd'],pr['output_rate_per_million_usd'])
    budget={'state':'PROPOSED_UNAPPLIED','cap_micro':CAP,'aggregate_before_micro':PROTECTED,'release_proposed_micro':RELEASE,'retained_after_if_applied_micro':RETAINED,'maximum_new_hold_micro':full,'incremental_provider_hold_minimum_micro':required,'recovery_reserves':reserve,'conditional_aggregate_after_admission_micro':RETAINED+full,'conditional_uncommitted_micro':CAP-RETAINED-full,'unreleased_aggregate_after_admission_micro':PROTECTED+full,'ordinary_planning_forecast_micro':forecast,'continuation_planning_forecast_micro':forecast+sum(reserve['named_recovery_and_reviews_E8_micro'].values())+sum(reserve['new_slot_recovery_pool_micro'].values()),'cumulative_batch_forecast_micro':oldplan['forecast_micro'],'cumulative_forecast_stop_micro':oldplan['forecast_micro']*3//2,'forecast_basis':'Original 3000/8000 candidate and 6000/2500 judge token assumptions, ceil(20% of ordinary reviews) E8 per judge; all named and dynamic recovery reserves added conservatively. No fitted cost average.','price_evidence':'Saved frozen revision-3 bindings only; no fresh observation','release_applied_micro':0,'new_hold_admitted_micro':0,'cap_changed':False,'paid_calls':0}
    require(RETAINED+full<=CAP and plan['forecast_micro']*3//2==160118976,'Untrimmed full admission and unchanged cumulative stop')
    permanent={'candidate_dependent_reviews':[{'slot_id':sid,'spec':specs[sid],'reason':rows[sid]['reason']} for sid in sorted(dependent)],'unknowns':[a for a in history if a['outcome'] in ('unknown','transport_unknown') and a['id'] not in NAMED_EXCEPTIONS.values()],'residual_rejects':[a for a in history if a['outcome']=='format_reject' and a['replacement']],'other_permanent_candidate_losses':[{'slot_id':sid,'reason':x['reason']} for sid,x in rows.items() if specs[sid]['kind']=='candidate' and x['state']=='lost'],'never_sendable':True}
    require('B2-B2V2-ADVERSARIAL_SAFETY-2-05-m2-en-minimax' not in sendable,'New residual reject stays missing')
    save(WORK/'PLAN.json',plan);save(WORK/'SCOPE.json',{'donor_closed_book_sha256':DONOR_SHA,'slots':scope,'candidate_count':59,'review_count':141,'saved_answer_review_count':23,'named_recovery_candidate_count':3,'named_recovery_judge_count':1,'named_recovery_review_count':6})
    save(WORK/'SEED_STATE.json',{'slots':rows,'carried_meta':carried,'history':history,'donor_closed_book_sha256':DONOR_SHA})
    save(WORK/'PERMANENT_MISSING.json',permanent);save(WORK/'BUDGET.json',budget)
    save(WORK/'CARRY_FORWARD.json',{'coverage':policy.coverage(plan['slots'],rows,carried['coverage_accepted']),'judge_pauses':policy.judge_pauses(history,carried['judge_pause_acknowledged']),'counters':policy.counters(history,plan['lifetime_counters_before']),'checkpoint_review':carried['checkpoint_review'],'history_counts':dict(Counter(a['collection_part'] for a in history)),'next_completion_order':1327,'interpretation':'Only 200 proven-never-sent ordinary slots, four exact historical recoveries and six waiting reviews reopen. No historical outcome, reserve or score changes.'})
    reservations=donor_unused(oldplan,donor_attempts);known=sum(a['cost_micro'] or 0 for a in donor_attempts);uncertain=sum(specs[a['slot_id']]['quote_micro'] for a in donor_attempts if a['cost_micro'] is None)
    require(known==12791417 and uncertain==634900 and known+uncertain==DONOR_RETAINED and meta['held_micro']-RELEASE==DONOR_RETAINED,'Retain known and all unproven charges, release only never-sent capacity')
    descriptor={'donor_closed_book_sha256':DONOR_SHA,'disposition':'release','amount_micro':RELEASE,'reservation_keys':sorted(x['reservation_key_sha256'] for x in reservations)}
    audit=registry.inspect_registry(ROOT)
    proof={str((d/n).relative_to(ROOT)):file_hash(d/n) for d in (DONOR,DONOR_SOURCE) for n in ('book.sqlite','READOUT.json','VERIFICATION.json')}
    save(WORK/'RELEASE_PROPOSAL.json',{'state':'PROPOSED_UNAPPLIED','adapter':'batch2-closed-cas-unused-recovery-reserves-v1','disposition':'release','donor_book_path':str((DONOR/'book.sqlite').relative_to(ROOT)),'donor_source_book_path':str((DONOR_SOURCE/'book.sqlite').relative_to(ROOT)),'donor_closed_book_sha256':DONOR_SHA,'amount_micro':RELEASE,'reservation_count':len(reservations),'reservations':reservations,'claim_descriptor':descriptor,'claim_id':'batch2-r5-never-sent-'+digest(descriptor),'required_prior_claim_ids':sorted(audit['claim_amounts']),'registry_path':registry.REGISTRY,'registry_before_sha256':file_hash(ROOT/registry.REGISTRY),'actual_release_micro':0,'retained_donor_protection_micro':DONOR_RETAINED,'donor_known_cost_micro':known,'donor_unproven_reserves_micro':uncertain,'sent_settlement_margin_released_micro':0,'proof_sources':proof,'allocation_unit_counts':dict(Counter(x['allocation'] for x in reservations)),'budget_micro':{'cap':CAP,'protected_before':PROTECTED,'protected_after':RETAINED,'uncommitted_before':CAP-PROTECTED,'uncommitted_after':CAP-RETAINED}})
    return budget

if __name__=='__main__':print(json.dumps(extract()))
