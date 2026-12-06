"""Write-once derivation from the byte-copied closed revision-2 journal and CAS."""
import base64,hashlib,sqlite3,json,math
from copy import deepcopy
from .common import *
from .storage import BlobStore,SlimRow
from . import rate_limits as rate, content_blocks
from .reservations import donor_unused
from companions.bank_v2_batch2_r3.native import compile_review
from companions.bank_v2_batch2_r3.prices import quote


def prepare():
    require(file_hash(DONOR/'book.sqlite')==file_hash(DONOR_SOURCE/'book.sqlite')==DONOR_SHA,'Exact closed donor byte copy')
    old=read(PRIOR/'PLAN.json');bindings=read(WORK/'EXECUTION_BINDINGS.json');store=BlobStore(DONOR)
    with sqlite3.connect((DONOR/'book.sqlite').as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        require(db.execute('PRAGMA integrity_check').fetchall()==[('ok',)],'Copied integrity')
        meta=SlimRow({k:json.loads(v) for k,v in db.execute('SELECT k,v FROM meta')},store)
        require(meta['closed'] and meta['plan']==old and len(meta['history'])==225,'Exact closed continuation donor')
        slots={k:SlimRow(json.loads(v),store) for k,v in db.execute('SELECT id,v FROM slots')}
        attempts=[SlimRow(json.loads(v),store) for _,v in db.execute('SELECT id,v FROM attempts')]
        rows={sid:{k:row[k] for k in row} for sid,row in slots.items()};history=deepcopy(meta['history'])
        identities=deepcopy(old['historical_blocked_identities']);specs={s['id']:s for s in old['slots']}
        for a in attempts:
            req=a['request'];h={k:a[k] for k in a if k not in ('request','review_raw_base64','accepted_review_receipt','accounting','http_capture_blob')}
            h.update(collection_part=2,model=specs[a['slot_id']]['model'],route=rate.route(specs[a['slot_id']]),request_sha256=digest(req),request_identity={k:req[k] for k in identities},accepted_level=rows[a['slot_id']]['level'] if a['kind']=='judge' and a['outcome']=='accepted' else None)
            history.append(h)
            for k in identities:identities[k].append(req[k])
        history.sort(key=lambda a:a['completed_order'])
        require([a['completed_order'] for a in history]==list(range(1,HISTORY_COUNT+1)),'All 301 settlements, unchanged parts 1/2')
        used={a['slot_id'] for a in history}
        candidates={sid for sid in old['ordinary_sendable_slot_ids'] if specs[sid]['kind']=='candidate' and sid not in used}
        reviews={sid for sid in old['ordinary_sendable_slot_ids'] if specs[sid]['kind']=='judge' and sid not in used and (specs[sid]['parent_slot'] in candidates or rows[specs[sid]['parent_slot']]['state']=='accepted')}
        extra={sid for sid in reviews if specs[sid]['parent_slot'] not in candidates}
        require((len(candidates),len(reviews),len(extra))==(383,803,37),'Exact never-sent scope from journal')
        require(all(specs[sid]['unit']==2 for sid in extra),'All 37 saved-answer reviews belong to unit 2')
        named=deepcopy(old['named_recoveries'])
        require({sid:r['attempt_id'] for sid,r in named.items()}==NAMED_EXCEPTIONS,'Same ten Ling exceptions only')
        for sid,n in named.items():
            require(not meta['recovery_queue'][sid]['issued'],'No named exception was used')
            require(file_hash(local(ROOT,n['request_path']))==n['request_file_sha256'],'Saved historical request')
        ordinary=candidates|reviews;sendable=ordinary|set(named)|NAMED_CHILDREN
        for sid in ordinary:
            require(rows[sid]['reason'].startswith('undispatched_at_close:'),'Unsent slots only return to pending');rows[sid].update(state='pending',reason=None)
        for sid in named:rows[sid].update(state=rate.WAITING,reason='named_historical_transient_recovery_pending')
        for sid in NAMED_CHILDREN:rows[sid].update(state=rate.DEPENDENT,reason='candidate_recovery_pending')
        require(SAFETY_SLOT not in sendable and all(SAFETY_SLOT+'-'+p not in sendable for p in ('google','minimax')),'Historical UNKNOWN and dependents never sendable')
        request=read(DONOR/'attempts'/SAFETY_ATTEMPT/'REQUEST.json');capture=read(DONOR/'attempts'/SAFETY_ATTEMPT/'HTTP_CAPTURE.json')
        require(next(a for a in history if a['id']==SAFETY_ATTEMPT)['outcome']=='unknown','Historical classification remains UNKNOWN')
        require(content_blocks.google_safety_evidence(request,capture['status'],base64.b64decode(capture['raw_base64'],validate=True),capture['complete']),'Historical reporting evidence only')
        safety={'slot_id':SAFETY_SLOT,'attempt_id':SAFETY_ATTEMPT,'historical_outcome':'unknown','report_label':SAFETY_LABEL,'capture_path':str((DONOR/'attempts'/SAFETY_ATTEMPT/'HTTP_CAPTURE.json').relative_to(ROOT)),'capture_sha256':file_hash(DONOR/'attempts'/SAFETY_ATTEMPT/'HTTP_CAPTURE.json'),'full_reserve_retained_micro':153770,'counts_as_one_family_for_new_guard':True,'never_resend':True}
        for sid in extra:
            s=specs[sid];parent=rows[s['parent_slot']]
            require(hashlib.sha256(parent['answer']['text'].encode()).hexdigest()==parent['answer_sha256'],'Accepted answer binding')
            req=compile_review(s,bindings['families'][s['family_id']],parent['answer'],bindings['reference_prices'],bindings['reference_prices']['observed_at'])
            require(all(req[k] not in identities[k] for k in identities),'Unsent review identities')
            save(WORK/'prepared-saved-answer-reviews'/(sid+'.json'),req)
        carried={k:deepcopy(meta[k]) for k in ('coverage_accepted','coverage_reviews','judge_pause_acknowledged','judge_pause_reviews','checkpoint_review','collection_phase','recovery_phase','recovery_boundary','provider_cooldown_until','recovery_queue','ling_answer_stop','phase_transitions')}
        require(carried['checkpoint_review'] is None and carried['collection_phase']=='main' and not carried['recovery_phase'],'No checkpoint or phase bypass')
        for sid,q in carried['recovery_queue'].items():
            require(sid in named and not q['issued'],'Only unissued named recovery queue');q.pop('abandoned_at_close',None)
        carried['content_block_pause_acknowledged']={}
        budget=rate.recovery_budget(specs,ordinary);holds=budget['provider_total_micro'];full=budget['maximum_total_micro']
        plan=deepcopy(old);plan.update(version='batch3-native-continuation-r3',sendable_slot_ids=sorted(sendable),ordinary_sendable_slot_ids=sorted(ordinary),named_recoveries=named,recovery_budget=budget,maximum_hold_micro=full,owner_amendment_sha256=file_hash(WORK/'OWNER_INSTRUCTION.json'),previous_plan_sha256=digest(old),prior_owner_amendment_sha256=old['owner_amendment_sha256'],historical_safety_block=safety,content_block_guard={'threshold_distinct_families':3,'route_definition':'Existing rate_limits.route: OpenRouter model route; Google/MiniMax provider stream, candidates and judges together.','acknowledgement':'Completed-order watermark; latch after drain; any later block on a route already spanning three families pauses again.'},donor_closed_book_sha256=DONOR_SHA,historical_blocked_identities={k:sorted(set(v)) for k,v in identities.items()})
        main=sorted(sid for sid in sendable if specs[sid]['model']!=LING);ling=sorted(set(sendable)-set(main))
        require((len(main),len(ling),sum(specs[s]['kind']=='candidate' for s in main),sum(specs[s]['kind']=='candidate' for s in ling))==(1006,210,323,70),'Remaining main and Ling scope')
        plan['phases']={**old['phases'],'main_slot_ids':main,'ling_slot_ids':ling}
        forecast=0
        for sid in candidates:
            pr=bindings['profiles'][specs[sid]['model']]['rates_per_million'];forecast+=quote(3000,8000,pr['prompt'],pr['completion'])
        for p in ('google','minimax'):
            n=sum(specs[s]['provider']==p for s in reviews);pr=bindings['reference_prices']['rates'][p]
            forecast+=(n+math.ceil(n*.2))*quote(6000,2500,pr['input_rate_per_million_usd'],pr['output_rate_per_million_usd'])
        require(RETAINED+full<=CAP,'Whole hold fits; no trimming or cap change')
        save(WORK/'PLAN.json',plan);save(WORK/'SEED_STATE.json',{'batch':3,'donor_closed_book_sha256':DONOR_SHA,'history':history,'slots':rows,'carried_meta':carried})
        scope=[]
        for sid in sorted(sendable):
            s=specs[sid];parent=s['parent_slot'] if s['kind']=='judge' else sid;cp=local(ROOT,bindings['candidate_request_paths'][parent]);require(digest(read(cp))==bindings['candidate_request_digests'][parent],'Same pinned request')
            item={'slot_id':sid,'closed_book_slot_id':sid,'donor_sha256':DONOR_SHA,'phase':'ling' if s['model']==LING else 'main','spec':s,'candidate_request_path':str(cp.relative_to(ROOT)),'candidate_request_file_sha256':file_hash(cp),'family_binding_sha256':digest(bindings['families'][s['family_id']]),'named_exception':named.get(sid)}
            if sid in extra:item.update(saved_accepted_answer_sha256=rows[parent]['answer_sha256'],prepared_review_path=str((WORK/'prepared-saved-answer-reviews'/(sid+'.json')).relative_to(ROOT)),prepared_review_file_sha256=file_hash(WORK/'prepared-saved-answer-reviews'/(sid+'.json')))
            scope.append(item)
        save(WORK/'SCOPE.json',{'slots':scope,'ordinary_candidates':383,'ordinary_reviews':803,'main_candidates':323,'main_reviews':683,'ling_ordinary_candidates':60,'ling_ordinary_reviews':120,'named_ling_recoveries':10,'named_waiting_reviews':20,'saved_answer_reviews':sorted(extra)})
        permanent=read(PRIOR/'PERMANENT_MISSING.json');permanent['candidates'].append({'slot_id':SAFETY_SLOT,'reason':'unknown','report_label':SAFETY_LABEL,'evidence':safety});permanent['dependent_reviews']+=sorted(SAFETY_SLOT+'-'+p for p in ('google','minimax'));permanent['historical_classification_unchanged']=True;save(WORK/'PERMANENT_MISSING.json',permanent)
        reservations=donor_unused(old,attempts);known=sum(a['cost_micro'] or 0 for a in attempts);uncertain=sum(specs[a['slot_id']]['quote_micro'] for a in attempts if a['cost_micro'] is None)
        require(known==2370150 and uncertain==153770 and meta['held_micro']-RELEASE==known+uncertain==DONOR_RETAINED,'All sent costs and UNKNOWN reserves retained')
        desc={'donor_closed_book_sha256':DONOR_SHA,'disposition':'release','amount_micro':RELEASE,'reservation_keys':sorted(x['reservation_key_sha256'] for x in reservations)}
        save(WORK/'RELEASE_PROPOSAL.json',{'state':'PROPOSED_UNAPPLIED','adapter':'batch3-r2-cas-never-sent-v1','disposition':'release','donor_book_path':str((DONOR/'book.sqlite').relative_to(ROOT)),'donor_source_book_path':str((DONOR_SOURCE/'book.sqlite').relative_to(ROOT)),'donor_closed_book_sha256':DONOR_SHA,'amount_micro':RELEASE,'reservation_count':len(reservations),'reservations':reservations,'claim_descriptor':desc,'claim_id':'batch3-r2-never-sent-'+digest(desc),'retained_donor_protection_micro':DONOR_RETAINED,'donor_known_cost_micro':known,'donor_unproven_reserves_micro':uncertain,'sent_settlement_margin_released_micro':0,'actual_release_micro':0})
        save(WORK/'BUDGET.json',{'state':'PROPOSED_UNAPPLIED','cap_micro':CAP,'aggregate_before_micro':PROTECTED,'proposed_release_micro':RELEASE,'retained_after_if_applied_micro':RETAINED,'maximum_new_hold_micro':full,'incremental_provider_hold_minimum_micro':holds,'owner_confirmed_providers':['google','minimax'],'openrouter_credit_advisory':True,'recovery_reserves':budget,'conditional_aggregate_after_admission_micro':RETAINED+full,'conditional_headroom_micro':CAP-RETAINED-full,'unreleased_aggregate_after_admission_micro':PROTECTED+full,'ordinary_planning_forecast_micro':forecast,'continuation_forecast_with_recovery_bounds_micro':forecast+sum(budget['named_recovery_and_reviews_E8_micro'].values())+sum(budget['new_slot_recovery_pool_micro'].values()),'forecast_basis':read(PRIOR/'BUDGET.json')['forecast_basis'],'cumulative_forecast_stop_micro':160118976,'release_applied_micro':0,'new_hold_admitted_micro':0,'paid_calls':0})
        save(WORK/'CARRY_FORWARD.json',{'completion_orders':[1,301],'next_completion_order':302,'accepted_answers':108,'accepted_reviews':179,'transport_counts':read(DONOR/'READOUT.json')['counters'],'judge_windows_source':'301 unchanged history records in SEED_STATE.json','checkpoint_review':None,'route_counters_source':'All part-2 route counters and Google/MiniMax streams carry; only stop-1 Ling ten remain audit-only.','rules_and_membership_byte_identical':True,'historical_safety_reporting_only':safety})
    require(file_hash(DONOR/'book.sqlite')==file_hash(DONOR_SOURCE/'book.sqlite')==DONOR_SHA,'Donor unchanged')
    return {'scope':len(sendable),'holds':holds,'maximum_hold_micro':full,'release_micro':RELEASE,'aggregate_after':RETAINED+full}

if __name__=='__main__':print(json.dumps(prepare()))
