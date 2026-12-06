"""Offline, write-once derivation; SQLite reads are restricted to the donor byte copy."""
import base64,hashlib,sqlite3,json,shutil,math
from collections import Counter
from copy import deepcopy
from .common import *
from .storage import BlobStore,SlimRow
from . import rate_limits as rate
from .reservations import donor_unused
from companions.bank_v2_batch2_r3.native import compile_review
from companions.bank_v2_batch2_r3.prices import quote


def prepare():
    require(file_hash(DONOR/'book.sqlite')==file_hash(DONOR_SOURCE/'book.sqlite')==DONOR_SHA,'Donor byte copy')
    old=read(PRIOR/'PLAN.json');bindings=read(WORK/'EXECUTION_BINDINGS.json');store=BlobStore(DONOR)
    with sqlite3.connect((DONOR/'book.sqlite').as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        require(db.execute('PRAGMA integrity_check').fetchall()==[('ok',)],'Copied integrity')
        meta=SlimRow({k:json.loads(v) for k,v in db.execute('SELECT k,v FROM meta')},store)
        require(meta['closed'] and meta['plan']==old and meta['history']==[],'Exact closed fresh-batch donor')
        slots={k:SlimRow(json.loads(v),store) for k,v in db.execute('SELECT id,v FROM slots')}
        attempts=[SlimRow(json.loads(v),store) for _,v in db.execute('SELECT id,v FROM attempts')]
        rows={sid:{k:row[k] for k in row} for sid,row in slots.items()}
        history=[];identities=deepcopy(old['historical_blocked_identities']);specs={s['id']:s for s in old['slots']}
        for a in attempts:
            req=a['request'];h={k:a[k] for k in a if k not in ('request','review_raw_base64','accepted_review_receipt','accounting','http_capture_blob')}
            h.update(collection_part=1,model=specs[a['slot_id']]['model'],route=rate.route(specs[a['slot_id']]),request_sha256=digest(req),request_identity={k:req[k] for k in identities},accepted_level=rows[a['slot_id']]['level'] if a['kind']=='judge' and a['outcome']=='accepted' else None)
            history.append(h)
            for k in identities:identities[k].append(req[k])
        history.sort(key=lambda a:a['completed_order'])
        require([a['completed_order'] for a in history]==list(range(1,226)),'Unchanged 225 settled results')
        used={a['slot_id'] for a in history}
        candidates={sid for sid,s in specs.items() if s['kind']=='candidate' and sid not in used}
        reviews={sid for sid,s in specs.items() if s['kind']=='judge' and sid not in used and (s['parent_slot'] in candidates or rows[s['parent_slot']]['state']=='accepted')}
        extra={sid for sid in reviews if specs[sid]['parent_slot'] not in candidates}
        require((len(candidates),len(reviews),len(extra))==(420,844,4),'Ordinary never-sent scope')
        require(all('TRIAGE-3-01' in sid and '-minimax' in sid and specs[sid]['model'] in ('anthropic/claude-opus-5.5','z-ai/glm-5.3-flash') for sid in extra),'Four exact Opus/GLM reviews')
        require(len(NAMED_EXCEPTIONS)==10 and len(NAMED_CHILDREN)==20,'Ten historical exceptions separately reserved')
        named={}
        for sid,aid in NAMED_EXCEPTIONS.items():
            a=next(a for a in history if a['id']==aid);require(a['outcome'] in rate.OUTCOMES and not a.get('recovery') and specs[sid]['model']==LING,'Only named qualifying Ling attempts')
            req=read(DONOR/'attempts'/aid/'REQUEST.json');cap=read(DONOR/'attempts'/aid/'HTTP_CAPTURE.json');raw=base64.b64decode(cap['raw_base64'],validate=True)
            require(rate.evidence(req,cap['status'],raw,cap['complete']) and cap['raw_sha256']==hashlib.sha256(raw).hexdigest() and digest(req)==a['request_sha256'],'Named evidence')
            named[sid]={'slot_id':sid,'attempt_id':aid,'request_path':str((DONOR/'attempts'/aid/'REQUEST.json').relative_to(ROOT)),'request_file_sha256':file_hash(DONOR/'attempts'/aid/'REQUEST.json'),'request_sha256':digest(req),'capture_file_sha256':file_hash(DONOR/'attempts'/aid/'HTTP_CAPTURE.json'),'reply_at':a['rate_limited_at'],'prior_classification':a['outcome'],'reserve_kept_micro':specs[sid]['quote_micro']}
        ordinary=candidates|reviews;sendable=ordinary|set(named)|NAMED_CHILDREN
        for sid in ordinary:
            require(rows[sid]['reason'].startswith('undispatched_at_close:'),'Never-sent only')
            rows[sid].update(state='pending',reason=None)
        for sid in named:rows[sid].update(state=rate.WAITING,reason='named_historical_transient_recovery_pending')
        for sid in NAMED_CHILDREN:rows[sid].update(state=rate.DEPENDENT,reason='candidate_recovery_pending')
        for sid in extra:
            s=specs[sid];parent=rows[s['parent_slot']]
            require(hashlib.sha256(parent['answer']['text'].encode()).hexdigest()==parent['answer_sha256'],'Saved accepted answer binding')
            req=compile_review(s,bindings['families'][s['family_id']],parent['answer'],bindings['reference_prices'],bindings['reference_prices']['observed_at'])
            require(all(req[k] not in identities[k] for k in identities),'Four reviews have never-sent identities')
            save(WORK/'prepared-saved-answer-reviews'/(sid+'.json'),req)
        carried={k:meta[k] for k in ('coverage_accepted','coverage_reviews','judge_pause_acknowledged','judge_pause_reviews','checkpoint_review')}
        require(carried['checkpoint_review'] is None,'Checkpoint remains required')
        routes={rate.route(s) for s in specs.values()}
        carried.update(collection_phase='main',recovery_phase=False,recovery_boundary=None,provider_cooldown_until={k:0 for k in routes},recovery_queue={},ling_answer_stop=None,phase_transitions=[])
        for sid,n in named.items():carried['recovery_queue'][sid]={'parent_attempt_id':n['attempt_id'],'rate_limited_at':n['reply_at'],'eligible_at':n['reply_at']+900,'provider':'openrouter','route':LING,'issued':False,'historical':True,'transient_outcome':n['prior_classification']}
        budget=rate.recovery_budget(specs,ordinary);holds=budget['provider_total_micro'];full=budget['maximum_total_micro']
        plan=deepcopy(old);plan.update(version='batch3-native-continuation-r2',sendable_slot_ids=sorted(sendable),ordinary_sendable_slot_ids=sorted(ordinary),named_recoveries=named,recovery_budget=budget,maximum_hold_micro=full,owner_amendment_sha256=file_hash(WORK/'OWNER_INSTRUCTION.json'),original_full_plan_sha256=digest(old),donor_closed_book_sha256=DONOR_SHA,historical_blocked_identities={k:sorted(set(v)) for k,v in identities.items()})
        main=sorted(sid for sid in sendable if specs[sid]['model']!=LING);ling=sorted(set(sendable)-set(main))
        require((len(main),len(ling),sum(specs[s]['kind']=='candidate' for s in main),sum(specs[s]['kind']=='candidate' for s in ling))==(1084,210,360,70),'Six-model main and Ling scope')
        plan['phases']={'main_slot_ids':main,'ling_slot_ids':ling,'ling_historical_audit_transient_replies':10,'ling_fresh_transient_reply_limit':10,'main_checkpoint_units':[1,2,3],'named_recovery_timing':'Ling end-of-phase recovery after ordinary unit 6; no historical exception in main'}
        forecast=0
        for sid in candidates:
            pr=bindings['profiles'][specs[sid]['model']]['rates_per_million'];forecast+=quote(3000,8000,pr['prompt'],pr['completion'])
        for p in ('google','minimax'):
            n=sum(specs[s]['provider']==p for s in reviews);pr=bindings['reference_prices']['rates'][p]
            forecast+=(n+math.ceil(n*.2))*quote(6000,2500,pr['input_rate_per_million_usd'],pr['output_rate_per_million_usd'])
        require(RETAINED+full<=CAP,'No trimming or cap change')
        save(WORK/'PLAN.json',plan);save(WORK/'SEED_STATE.json',{'batch':3,'donor_closed_book_sha256':DONOR_SHA,'history':history,'slots':rows,'carried_meta':carried})
        scope=[]
        for sid in sorted(sendable):
            s=specs[sid];parent=s['parent_slot'] if s['kind']=='judge' else sid;cp=local(ROOT,bindings['candidate_request_paths'][parent]);require(digest(read(cp))==bindings['candidate_request_digests'][parent],'Unchanged pinned request')
            item={'slot_id':sid,'closed_book_slot_id':sid,'donor_sha256':DONOR_SHA,'phase':'ling' if s['model']==LING else 'main','spec':s,'candidate_request_path':str(cp.relative_to(ROOT)),'candidate_request_file_sha256':file_hash(cp),'family_binding_sha256':digest(bindings['families'][s['family_id']]),'named_exception':named.get(sid)}
            if sid in extra:item.update(saved_accepted_answer_sha256=rows[parent]['answer_sha256'],prepared_review_path=str((WORK/'prepared-saved-answer-reviews'/(sid+'.json')).relative_to(ROOT)),prepared_review_file_sha256=file_hash(WORK/'prepared-saved-answer-reviews'/(sid+'.json')))
            scope.append(item)
        save(WORK/'SCOPE.json',{'slots':scope,'ordinary_candidates':420,'ordinary_reviews':844,'main_candidates':360,'main_reviews':724,'ling_ordinary_candidates':60,'ling_ordinary_reviews':120,'named_ling_recoveries':10,'named_waiting_reviews':20,'saved_answer_reviews':sorted(extra)})
        save(WORK/'PERMANENT_MISSING.json',{'candidates':[{'slot_id':sid,'reason':x['reason'],'report_label':('provider stream error' if 'TRIAGE-3-01' in sid else 'no final answer within the token limit')} for sid,x in rows.items() if specs[sid]['kind']=='candidate' and x['state']=='lost'],'dependent_reviews':[sid for sid,s in specs.items() if s['kind']=='judge' and s['parent_slot'] not in candidates|set(named) and rows[s['parent_slot']]['state']=='lost'],'never_sendable':True})
        reservations=donor_unused(old,history);known=sum(a['cost_micro'] or 0 for a in history);uncertain=sum(specs[a['slot_id']]['quote_micro'] for a in history if a['cost_micro'] is None)
        require(known==HISTORICAL_KNOWN and uncertain==355600 and meta['held_micro']-RELEASE==known+uncertain==DONOR_RETAINED,'Retain all sent costs and transient reserves')
        desc={'donor_closed_book_sha256':DONOR_SHA,'disposition':'release','amount_micro':RELEASE,'reservation_keys':sorted(x['reservation_key_sha256'] for x in reservations)}
        save(WORK/'RELEASE_PROPOSAL.json',{'state':'PROPOSED_UNAPPLIED','adapter':'batch3-stop1-cas-never-sent-v1','disposition':'release','donor_book_path':str((DONOR/'book.sqlite').relative_to(ROOT)),'donor_source_book_path':str((DONOR_SOURCE/'book.sqlite').relative_to(ROOT)),'donor_closed_book_sha256':DONOR_SHA,'amount_micro':RELEASE,'reservation_count':len(reservations),'reservations':reservations,'claim_descriptor':desc,'claim_id':'batch3-stop1-never-sent-'+digest(desc),'retained_donor_protection_micro':DONOR_RETAINED,'donor_known_cost_micro':known,'donor_unproven_reserves_micro':uncertain,'sent_settlement_margin_released_micro':0,'actual_release_micro':0,'registry_application':'Future reviewed adapter under both established locks; exclusive per-unit keys; fresh registry head and separate owner authority required. No registry read or mutation in this preparation.'})
        save(WORK/'BUDGET.json',{'state':'PROPOSED_UNAPPLIED','cap_micro':CAP,'aggregate_before_micro':PROTECTED,'proposed_release_micro':RELEASE,'retained_after_if_applied_micro':RETAINED,'maximum_new_hold_micro':full,'incremental_provider_hold_minimum_micro':holds,'owner_confirmed_providers':['google','minimax'],'openrouter_credit_advisory':True,'recovery_reserves':budget,'conditional_aggregate_after_admission_micro':RETAINED+full,'conditional_headroom_micro':CAP-RETAINED-full,'unreleased_aggregate_after_admission_micro':PROTECTED+full,'ordinary_planning_forecast_micro':forecast,'continuation_forecast_with_recovery_bounds_micro':forecast+sum(budget['named_recovery_and_reviews_E8_micro'].values())+sum(budget['new_slot_recovery_pool_micro'].values()),'forecast_basis':'Unchanged 3000/8000 candidate and 6000/2500 judge assumptions plus ceil(20% ordinary reviews) E8; named and dynamic recovery reserves conservatively added. Saved frozen rates only.','cumulative_forecast_stop_micro':160118976,'release_applied_micro':0,'new_hold_admitted_micro':0,'paid_calls':0})
        save(WORK/'CARRY_FORWARD.json',{'completion_orders':[1,225],'next_completion_order':226,'accepted_answers':72,'accepted_reviews':140,'transport_counts':read(DONOR/'READOUT.json')['counters'],'judge_windows_source':'225 unchanged history records in SEED_STATE.json','checkpoint_review':None,'ling_prior_transient_replies_audit':10,'new_route_counters':{k:0 for k in routes},'rules_and_membership_byte_identical':True})
    require(file_hash(DONOR/'book.sqlite')==file_hash(DONOR_SOURCE/'book.sqlite')==DONOR_SHA,'Donor unchanged')
    return {'scope':len(sendable),'holds':holds,'release_micro':RELEASE,'aggregate_after':RETAINED+full}

if __name__=='__main__':print(json.dumps(prepare()))
