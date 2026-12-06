"""Continuation state with frozen r3 outcome semantics and slim CAS persistence."""
import base64
import hashlib
import time
from contextlib import contextmanager
from copy import deepcopy
from .common import *
from .storage import SlimStorage, SlimRow, REF, IDENTITIES
from . import policy, scoring
from . import rate_limits as rate
from .rate_limits import recovery_request
from .journal import PriceCheckFailure
from . import content_blocks
from companions.bank_v2_m5_r2.runtime import valid_hash
from companions.bank_v2_batch2_r3.native import NativeRuntime as PriorRuntime
from companions.bank_v2_batch2_r3.native import compile_review, replacement, router, ling, wire, account


def validate_plan(plan):
    from companions.bank_v2_m5.admission import validate_plan as structural
    require(plan['version']=='batch3-native-continuation-r3' and plan['batch']==3 and plan['recovery_enabled'] is True,'Reviewed continuation only')
    specs={s['id']:s for s in plan['slots']};ordinary=set(plan['ordinary_sendable_slot_ids']);sendable=set(plan['sendable_slot_ids'])
    require(len(specs)==1512 and len(ordinary)==ORDINARY_COUNT and len(sendable)==SENDABLE_COUNT,'Fixed full reporting universe and exact continuation')
    require(sendable==ordinary|set(NAMED_EXCEPTIONS)|NAMED_CHILDREN and not ordinary & (set(NAMED_EXCEPTIONS)|NAMED_CHILDREN),'Only named historical exceptions')
    require({k:v['attempt_id'] for k,v in plan['named_recoveries'].items()}==NAMED_EXCEPTIONS,'Exact named request identities')
    require(not ({SAFETY_SLOT,SAFETY_SLOT+'-google',SAFETY_SLOT+'-minimax'} & sendable),'Historical safety UNKNOWN and dependents are permanently missing')
    require(plan['historical_safety_block']['attempt_id']==SAFETY_ATTEMPT and plan['historical_safety_block']['historical_outcome']=='unknown' and plan['content_block_guard']['threshold_distinct_families']==3,'Exact prospective amendment and historical reporting evidence')
    base=sum(s['quote_micro']*(2 if s['kind']=='judge' else 1) for s in specs.values())
    structural({**plan,'version':'bank-v2-M5-offline-plan-v1','offline_only':True,'maximum_hold_micro':base})
    require(base==734664672 and plan['forecast_micro']==106745984,'Frozen bounds and cumulative forecast')
    budget=rate.recovery_budget(specs,ordinary)
    require(budget==plan['recovery_budget'] and budget['maximum_total_micro']==plan['maximum_hold_micro'],'Untrimmed whole-continuation hold')
    require(set(plan['phases']['main_slot_ids'])=={sid for sid in sendable if specs[sid]['model']!=LING},'Exact main membership')
    require(set(plan['phases']['ling_slot_ids'])=={sid for sid in sendable if specs[sid]['model']==LING},'Exact Ling membership')
    return budget['provider_total_micro']


def allocations(state):
    remaining=validate_plan(state['meta']['plan']);known=dict.fromkeys(PROVIDERS,0)
    specs={s['id']:s for s in state['meta']['plan']['slots']}
    for a in state['attempts'].values():
        if a['cost_micro'] is not None:
            remaining[a['provider']]-=specs[a['slot_id']]['quote_micro'];known[a['provider']]+=a['cost_micro']
    result={p:{'known_current_cost_micro':known[p],'outstanding_current_reserve_micro':remaining[p],
               'current_account_minimum_micro':remaining[p],'initial_allocation_required_micro':remaining[p]+known[p]} for p in PROVIDERS}
    full=validate_plan(state['meta']['plan'])
    for p,v in result.items():
        require(0<=v['initial_allocation_required_micro']<=full[p],'Full provider reservation conserved')
        if p!='openrouter':require(v['initial_allocation_required_micro']<=state['meta']['admission']['owner_observations'][p]['remaining_micro'],'Incremental native provider balance')
    return result


class NativeRuntime(SlimStorage, PriorRuntime):
    _validate_plan=staticmethod(validate_plan)

    @classmethod
    def create_native(cls,path,plan,admission,bindings,seed=None):
        required=validate_plan(plan);seed=read(WORK/'SEED_STATE.json') if seed is None else seed
        require(seed['batch']==3 and len(seed['history'])==HISTORY_COUNT and seed['donor_closed_book_sha256']==DONOR_SHA and seed['carried_meta']['checkpoint_review'] is None,'Closed stop-1 history; no checkpoint bypass')
        require(admission['native_admitted'] is True and admission['cap_micro']==CAP and admission['historical_aggregate_micro']==RETAINED,'Same cap; only proposed-release-adjusted protection admitted after approval')
        require(admission['maximum_new_hold_micro']==sum(required.values()) and RETAINED+sum(required.values())<=CAP,'Whole continuation admission')
        require(admission['plan_sha256']==digest(plan) and admission['bindings_sha256']==digest(bindings),'Plan and bindings')
        for p in ('google','minimax'):require(admission['owner_observations'][p]['remaining_micro']>=required[p],'Incremental-only native balance; OpenRouter hold remains reserved')
        runtime=cls(path);path=Path(path)
        with runtime.lease():
            with path.open('xb'):pass
            with runtime._db() as db:db.executescript('CREATE TABLE meta(k TEXT PRIMARY KEY,v TEXT);CREATE TABLE slots(id TEXT PRIMARY KEY,v TEXT);CREATE TABLE attempts(id TEXT PRIMARY KEY,v TEXT);CREATE TABLE events(seq INTEGER PRIMARY KEY,previous TEXT,body TEXT,hash TEXT);')
            with runtime._transaction() as (_,s):
                s['meta']={'plan':plan,'plan_hash':digest(plan),'admission':admission,'bindings':bindings,
                           'history':seed['history'],'held_micro':sum(required.values()),'stop_reasons':[],
                           'closed':False,'pause':None,'decisions':{},'boundaries':[],'input_bound_failure':None,
                           'donor_closed_book_sha256':DONOR_SHA,**deepcopy(seed['carried_meta'])}
                s['slots']=deepcopy(seed['slots'])
        return runtime

    @staticmethod
    def _records(state):
        new=[{**a,'collection_part':CURRENT_PART,'route':rate.route(NativeRuntime._specs(state)[a['slot_id']]),'model':NativeRuntime._specs(state)[a['slot_id']]['model'],'accepted_level':state['slots'][a['slot_id']]['level'] if a['kind']=='judge' and a['outcome']=='accepted' else None}
             for a in state['attempts'].values() if a['outcome'] is not None]
        return sorted(state['meta']['history']+new,key=lambda a:a['completed_order'])

    @classmethod
    def _refresh(cls,state):
        reasons=policy.stop_reasons(cls._records(state),state['meta']['plan']['forecast_micro'])
        state['meta']['stop_reasons']=sorted(set(state['meta']['stop_reasons']+reasons))
        cls._ling_limit(state)

    @classmethod
    def _dispatch_block(cls,state):
        m=state['meta']
        if m['closed']:return 'closed_book'
        if m['stop_reasons']:return 'stop:'+m['stop_reasons'][0]
        if m.get('free_check_failure'):return 'free_check_failed:'+m['free_check_failure']['stage']
        if any(r['pause_required'] for r in policy.content_block_pauses(cls._records(state),m['plan']['slots'],m.get('content_block_pause_acknowledged',{})).values()):return 'owner_content_block_family_decision_required'
        if any(r['pause_required'] for lane,r in policy.coverage(m['plan']['slots'],state['slots'],m['coverage_accepted']).items() if not (m.get('ling_answer_stop') and lane.startswith(LING+'|'))):return 'owner_answer_coverage_decision_required'
        if any(r['pause_required'] for r in policy.judge_pauses(cls._records(state),m['judge_pause_acknowledged']).values()):return 'owner_systematic_judge_failure_decision_required'
        if all(u in policy.completed_units(m['plan']['slots'],state['slots']) for u in (1,2,3)) and not m['checkpoint_review']:return 'three_unit_collection_validity_review_required'
        if m.get('input_bound_failure'):return 'judge_input_bound_owner_decision_required'
        return None

    @classmethod
    def _ling_limit(cls,state):
        m=state['meta']
        if m['collection_phase']!='ling' or m.get('ling_answer_stop'):return
        counter=policy.route_counters(cls._records(state))[LING]
        if counter['transient_replies']<10:return
        m['ling_answer_stop']={'reason':'ten_transient_replies:'+LING,'at':time.time(),'new_transient_replies':counter['transient_replies'],'prior_audit_transient_replies':10,'drain_accepted_answer_reviews':True}
        for spec in m['plan']['slots']:
            row=state['slots'][spec['id']]
            if spec['kind']!='candidate' or spec['model']!=LING or row['state'] in policy.FINAL:continue
            require(row['state']!='inflight','One OpenRouter stream must settle before Ling stop')
            row.update(state='lost',reason='provider_failure:ling_transient_limit')
            if spec['id'] in m['recovery_queue']:m['recovery_queue'][spec['id']]['abandoned_at_ling_limit']=True
            for child in m['plan']['slots']:
                if child.get('parent_slot')==spec['id']:
                    require(state['slots'][child['id']]['state'] not in ('inflight','accepted'),'No review before accepted parent')
                    state['slots'][child['id']].update(state='lost',reason='candidate_dependent:provider_failure:ling_transient_limit')

    def phase_final(self,state):
        return all(state['slots'][s['id']]['state'] in policy.FINAL for s in policy.phase_slots(state['meta']['plan']['slots'],state['meta']['collection_phase']))

    def begin_ling(self,evidence):
        with self._transaction() as (_,s):
            m=s['meta'];require(m['collection_phase']=='main' and m['recovery_phase'] and self.phase_final(s),'Main including recovery must be final')
            require(self._dispatch_block(s) is None and not any(a['outcome'] is None for a in s['attempts'].values()),'Drained main without stop/pause')
            require(m['boundaries'] and m['boundaries'][-1]==evidence and evidence.get('ling_phase_check') is True,'Fresh Ling boundary')
            m['collection_phase']='ling';m['recovery_phase']=False;m['recovery_boundary']=None
            m['phase_transitions'].append({'from':'main','to':'ling','boundary_sha256':digest(evidence)})

    def recovery_parent(self,state,slot_id):
        q=state['meta']['recovery_queue'][slot_id];ident=q['parent_attempt_id']
        if q.get('historical'):
            require(NAMED_EXCEPTIONS.get(slot_id)==ident,'Exact named historical exception')
            n=state['meta']['plan']['named_recoveries'][slot_id];p=local(ROOT,n['request_path'])
            require(file_hash(p)==n['request_file_sha256'],'Named request unchanged')
            return read(p)
        return state['attempts'][ident]['request']

    def expected_request(self,state,spec):
        slot=state['slots'][spec['id']];b=state['meta']['bindings']
        if slot['state']==rate.WAITING:
            return recovery_request(self.recovery_parent(state,spec['id']))
        if spec['kind']=='candidate':return read(local(ROOT,b['candidate_request_paths'][spec['id']]))
        parent=state['slots'][spec['parent_slot']]
        if parent['state']!='accepted':return None
        expected=compile_review(spec,b['families'][spec['family_id']],parent['answer'],b['reference_prices'],b['reference_prices']['observed_at'])
        return replacement(expected,expected['id']) if slot['state']=='replacement_pending' else expected

    def eligible(self,state,spec,now):
        slot=state['slots'][spec['id']];m=state['meta']
        if (spec['model']==LING)!=(m['collection_phase']=='ling'):return False
        if spec['kind']=='candidate' and spec['model']==LING and m.get('ling_answer_stop'):return False
        if now<m['provider_cooldown_until'][rate.route(spec)]:return False
        if slot['state']==rate.WAITING:
            q=m['recovery_queue'][spec['id']]
            return m['recovery_phase'] and not q['issued'] and now>=q['eligible_at']
        if slot['state'] not in ('pending','replacement_pending'):return False
        if spec['kind']=='judge' and state['slots'][spec['parent_slot']]['state']!='accepted':return False
        if m['recovery_phase']:return True
        complete=policy.completed_units(m['plan']['slots'],state['slots'],m['collection_phase'])
        return spec['unit']==next((u for u in range(1,7) if u not in complete),None)

    def claim(self,slot_id,request,before_commit=lambda:None,after_commit=lambda:None):
        def expiry():
            prices=self.snapshot()['meta']['admission']['fresh_prices'];now=time.time()
            if not prices['observed_at']<=now<prices['expires_at']:raise PriceCheckFailure('Price expired before dispatch intent')
        expiry()
        def before():expiry();before_commit()
        with self._transaction(before,after_commit) as (_,s):
            require(self._dispatch_block(s) is None,'Dispatch blocked:'+str(self._dispatch_block(s)))
            plan=s['meta']['plan'];spec=self._specs(s)[slot_id];slot=s['slots'][slot_id]
            require(slot_id in plan['sendable_slot_ids'],'Permanent or historical slot cannot send')
            allocations(s);require(self.eligible(s,spec,time.time()),'Unit, cooldown or recovery delay blocks claim')
            require(request==self.expected_request(s,spec),'Exact pinned original/E8/recovery request')
            if spec['kind']=='candidate':
                require(digest(rate.original_request_view(request))==s['meta']['bindings']['candidate_request_digests'][slot_id],'Candidate pinned digest changed')
            recovering=slot['state']==rate.WAITING;parent=request.get('replacement_of');recovery_of=request.get('recovery_of')
            require(bool(recovery_of)==recovering,'Recovery identity only in recovery phase')
            require(request['provider']==spec['provider'] and request['model']==spec['request_model'] and request['quote_micro']==spec['quote_micro'],'Exact lane and full quote')
            raw=base64.b64decode(request['wire_base64'],validate=True)
            require(hashlib.sha256(raw).hexdigest()==request['payload_sha256'],'Exact serialized wire')
            require(not any(a['provider']==spec['provider'] and a['outcome'] is None for a in s['attempts'].values()),'One in-flight per provider')
            previous=sorted((a for a in s['attempts'].values() if a['slot_id']==slot_id),key=lambda a:a['completed_order'])
            allowed={a['id'] for a in previous} if recovering or parent else set()
            if recovering:
                q=s['meta']['recovery_queue'][slot_id]
                require(not q['issued'] and recovery_of==q['parent_attempt_id'],'Exactly one recovery')
                if not q.get('historical'):
                    require(sum(a.get('recovery',False) and not s['meta']['recovery_queue'][a['slot_id']].get('historical') and rate.route(self._specs(s)[a['slot_id']])==rate.route(spec) for a in s['attempts'].values())<9,'Bounded per-route recovery pool; named exceptions separate')
                if q.get('historical'):require(NAMED_EXCEPTIONS.get(slot_id)==recovery_of and not previous,'Only exact named historical identity once');allowed.add(recovery_of)
                else:require(previous and previous[-1]['id']==recovery_of and previous[-1]['outcome'] in rate.OUTCOMES and not previous[-1].get('recovery'),'Only evidenced rate limit may recover')
                q.update(issued=True,recovery_attempt_id=request['id'],claimed_at=time.time())
            elif parent:
                require(len(previous)==1 and previous[0]['id']==parent and previous[0]['outcome']=='format_reject' and previous[0]['cost_micro'] is not None and not previous[0].get('recovery'),'Original E8 only')
            else:require(not previous,'One first attempt')
            for k in IDENTITIES:
                require(type(request[k]) is str and len(request[k])==64 and all(c in '0123456789abcdef' for c in request[k]),'Identity syntax')
                historical=[a for a in s['meta']['history'] if a['request_identity'][k]==request[k]]
                require(not historical or recovering and NAMED_EXCEPTIONS.get(slot_id)==recovery_of and k!='id' and all(a['id']==recovery_of for a in historical),'Historical no-resend protection')
                if request[k] in plan['historical_blocked_identities'][k]:require(historical and recovering and NAMED_EXCEPTIONS.get(slot_id)==recovery_of and k!='id','No unexplained blocked identity')
                matches=[a for a in s['attempts'].values() if a['request_identity'][k]==request[k]]
                require(not matches or k!='id' and all(a['id'] in allowed for a in matches),'Duplicate or uncertain identity')
            if spec['kind']=='judge':
                require(s['slots'][spec['parent_slot']]['state']=='accepted' and request['candidate_answer_sha256']==s['slots'][spec['parent_slot']]['answer_sha256'],'Accepted answer binding')
            s['attempts'][request['id']]={'id':request['id'],'slot_id':slot_id,'provider':spec['provider'],'kind':spec['kind'],
                'replacement':bool(parent),'recovery':recovering,'recovery_of':recovery_of,'request':deepcopy(request),'request_identity':{k:request[k] for k in IDENTITIES},
                'outcome':None,'cost_micro':None,'transport_error':False,'capture_sha256':None,'completed_order':None,
                'claimed_at':time.time(),'cooldown_until_at_claim':s['meta']['provider_cooldown_until'][rate.route(spec)],'route':rate.route(spec),'collection_phase':s['meta']['collection_phase'],
                'recovery_boundary_sha256':s['meta']['recovery_boundary'] if recovering else None}
            slot['state']='inflight'
        return request['id']

    def begin_recovery(self,evidence):
        with self._transaction() as (_,s):
            m=s['meta']
            require(not m['recovery_phase'] and self._dispatch_block(s) is None and not any(a['outcome'] is None for a in s['attempts'].values()),'One recovery phase after drain')
            require(policy.completed_units(m['plan']['slots'],s['slots'],m['collection_phase'])==list(range(1,7)),'All units complete before recovery')
            require(m['boundaries'] and m['boundaries'][-1]==evidence and evidence.get('recovery_phase_check') is True,'Fresh recovery boundary required')
            m['recovery_phase']=True;m['recovery_boundary']=digest(evidence)

    def recovery_report(self,state):
        records=self._records(state);queue=state['meta']['recovery_queue'];cs=policy.counters(records,state['meta']['plan']['lifetime_counters_before'])
        return {'amendment_disclosed':True,'historical_classifications_unchanged':True,'named_historical_attempts':NAMED_EXCEPTIONS,
                'counts':{p:{'rate_limited_replies':cs[p]['rate_limited_replies'],
                    'provider_unavailable_replies':cs[p]['provider_unavailable_replies'],'transient_replies':cs[p]['transient_replies'],
                    'recovery_attempts':sum(a.get('recovery',False) and a['provider']==p for a in records),
                    'accepted_recoveries':sum(a.get('recovery',False) and a['provider']==p and a['outcome']=='accepted' for a in records)} for p in PROVIDERS},
                'queue':queue,'phase_started':state['meta']['recovery_phase'],'route_counters':policy.route_counters(records),'collection_phase':state['meta']['collection_phase'],'ling_answer_stop':state['meta'].get('ling_answer_stop')}

    @contextmanager
    def _transaction(self,*args,**kwargs):
        with super()._transaction(*args,**kwargs) as pair:
            yield pair
            pending=getattr(self,'_pending_capture',None)
            if pending:
                ident,ref=pending;a=pair[1]['attempts'].get(ident)
                if a and a.get('http_capture_sha256')==ref[REF]:a['http_capture_blob']=ref

    def capture(self,ident,captured):
        return self.store.publish(self.path.parent/'attempts'/ident/'HTTP_CAPTURE.json',captured)

    def settle_http(self,ident,captured,**kw):
        ref=self.capture(ident,captured);self._pending_capture=(ident,ref)
        try:
            request=self.snapshot()['attempts'][ident]['request']
            raw=base64.b64decode(captured['raw_base64'],validate=True)
            require(captured['request_id']==ident and captured['payload_sha256']==request['payload_sha256'] and captured['raw_sha256']==hashlib.sha256(raw).hexdigest(),'Bound raw capture before classification')
            block=content_blocks.google_safety_evidence(request,captured['status'],raw,captured['complete'])
            if block:
                with self._transaction(kw.get('before_commit',lambda:None),kw.get('after_commit',lambda:None)) as (_,state):
                    a=state['attempts'][ident];a.update(http_capture_sha256=digest(captured),content_block_evidence=block)
                    self._settle(state,ident,'provider_content_block',None,digest(captured))
                return 'provider_content_block'
            ev=rate.evidence(request,captured['status'],raw,captured['complete'])
            if ev:
                with self._transaction(kw.get('before_commit',lambda:None),kw.get('after_commit',lambda:None)) as (_,state):
                    a=state['attempts'][ident];a.update(http_capture_sha256=digest(captured),transient_evidence=ev)
                    self._settle(state,ident,ev['classification'],None,digest(captured))
                return ev['classification']
            if request.get('recovery_of') and request['provider']=='openrouter':
                decoded=rate.router_capture(request,captured['status'],raw,captured['complete'])
                if not captured['complete'] or decoded['accounting'] is None:
                    return self.settle_wire_terminal(ident,status=captured['status'],raw=raw,complete=captured['complete'],witness=captured.get('transport_evidence'),http_capture_sha256=digest(captured),**kw)
                answer=decoded['answer'];accounting=decoded['accounting'];cost=accounting['conservative_estimate_micro']
                with self._transaction(kw.get('before_commit',lambda:None),kw.get('after_commit',lambda:None)) as (_,state):
                    a=state['attempts'][ident];a.update(http_capture_sha256=digest(captured),accounting=accounting)
                    outcome='accepted' if answer else 'final_missing'
                    self._settle(state,ident,outcome,cost,digest(captured),answer_text=answer['text'] if answer else None)
                    if answer:state['slots'][a['slot_id']]['answer']=answer
                return outcome
            return super().settle_http(ident,captured,**kw)
        finally:self._pending_capture=None

    def settle_unclassified_http(self,ident,captured):
        ref=self.capture(ident,captured);self._pending_capture=(ident,ref)
        try:return super().settle_unclassified_http(ident,captured)
        finally:self._pending_capture=None

    def recover_uncertain_intents(self):
        """No resend; bind any already saved CAS capture in UNKNOWN settlement."""
        self._require_lease()
        with self._transaction() as (_,s):
            for ident,a in s['attempts'].items():
                if a['outcome'] is not None:continue
                path=self.path.parent/'attempts'/ident/'HTTP_CAPTURE.json'
                if path.exists():
                    cap=read(path);raw=base64.b64decode(cap['raw_base64'],validate=True)
                    require(cap['request_id']==ident and cap['payload_sha256']==a['request_identity']['payload_sha256'] and cap['raw_sha256']==hashlib.sha256(raw).hexdigest(),'Uncertain saved capture binding')
                    ref=self.store.put(cap);a.update(http_capture_sha256=ref[REF],http_capture_blob=ref)
                self._settle(s,ident,'unknown',None,digest({'unreconciled_intent':ident}),transport_error=True)

    def record_boundary(self,evidence):
        with self._transaction() as (_,s):
            require(evidence['plan_sha256']==s['meta']['plan_hash'],'Exact boundary plan')
            s['meta']['admission']['fresh_prices']=evidence['fresh_prices'];s['meta']['boundaries'].append(evidence);allocations(s)

    def verify(self):
        result=self.verify_storage();s=self.snapshot();plan=s['meta']['plan'];specs=self._specs(s)
        require(digest(plan)==s['meta']['plan_hash'],'Unchanged continuation plan')
        reduced=sum(specs[a['slot_id']]['quote_micro']-a['cost_micro'] for a in s['attempts'].values() if a['cost_micro'] is not None)
        require(sum(validate_plan(plan).values())-reduced==s['meta']['held_micro'],'Hold conservation')
        for key in plan['recovery_budget']['new_slot_recovery_maximum_counts']:
            require(sum(a.get('recovery',False) and not s['meta']['recovery_queue'][a['slot_id']].get('historical') and rate.route(specs[a['slot_id']])==key for a in s['attempts'].values())<=9,'Independent per-route pool count')
        require(sum(a.get('recovery',False) and s['meta']['recovery_queue'][a['slot_id']].get('historical') for a in s['attempts'].values())<=10,'Separate ten named recovery reserves')
        for a in s['attempts'].values():
            require(a['claimed_at']>=a['cooldown_until_at_claim'],'Independent provider cooldown check')
            if a.get('recovery'):
                q=s['meta']['recovery_queue'][a['slot_id']]
                require(q['issued'] and q['recovery_attempt_id']==a['id'] and a['claimed_at']>=q['eligible_at']>=q['rate_limited_at']+900,'Independent one-shot and delay proof')
                require(a['recovery_boundary_sha256'] in {digest(e) for e in s['meta']['boundaries'] if e.get('recovery_phase_check')},'Recovery free-boundary binding')
                require(a['request']==recovery_request(self.recovery_parent(s,a['slot_id'])),'Independent exact recovery request')
            request=a['request'];require({k:request[k] for k in IDENTITIES}==a['request_identity'],'Slim identity index matches immutable request')
            if a['kind']=='candidate':
                require(digest(rate.original_request_view(request))==s['meta']['bindings']['candidate_request_digests'][a['slot_id']],'Candidate pinned digest changed')
            if a['outcome'] in policy.UNPROVEN:require(a['cost_micro'] is None,'Unknown full reserve retained')
            if 'review_raw_sha256' in a:
                raw=base64.b64decode(a['review_raw_base64'],validate=True)
                require(hashlib.sha256(raw).hexdigest()==a['review_raw_sha256']==a['capture_sha256'],'Review evidence unchanged')
            if a.get('http_capture_sha256'):
                require('http_capture_blob' in a and digest(a['http_capture_blob'])==a['http_capture_sha256'],'Atomic immutable HTTP capture reference')
            if a.get('content_block_evidence',{}).get('prospective_revision')==3:
                captured=a['http_capture_blob'];raw=base64.b64decode(captured['raw_base64'],validate=True)
                require(a['outcome']=='provider_content_block' and a['cost_micro'] is None and content_blocks.google_safety_evidence(request,captured['status'],raw,captured['complete'])==a['content_block_evidence'],'Independent exact safety-block evidence and full reserve')
        return {**result,'hold_conservation':True,'plan_hash':s['meta']['plan_hash'],'offline_only':True,'donor_closed_book_sha256':DONOR_SHA}

    @staticmethod
    def missing_answer_cause(row,state,records):
        """Presentation only: no classification, slot state, level or score changes."""
        if row['candidate_state']!='lost':return None
        sid=row['answer_slot']
        historical={
            'B3-B3V2-TRIAGE-3-01-m6-en':'provider stream error',
            'B3-B3V2-KNOWLEDGE-3-01-m6-en':'no final answer within the token limit',
        }
        if sid==SAFETY_SLOT:return SAFETY_LABEL
        if sid in historical:return historical[sid]
        reason=state['slots'][sid].get('reason') or ''
        attempts=[a for a in records if a['slot_id']==sid and a['kind']=='candidate']
        if any(a['outcome']=='provider_content_block' for a in attempts):return SAFETY_LABEL
        if reason=='provider_failure:ling_transient_limit' or any(a.get('recovery') and a['outcome'] in {'rate_limited','provider_unavailable','unknown','transport_unknown','provider_content_block'} for a in attempts):
            return 'provider failure'
        if any(a['outcome']=='final_missing' for a in attempts) or reason=='final_missing':return 'no final answer'
        if reason.startswith('undispatched_at_close:'):
            return 'not collected: '+reason
        return reason or 'missing: recorded cause unavailable'

    def report(self):
        s=self.snapshot();meta=s['meta'];records=self._records(s);result=scoring.report(meta['plan']['slots'],s['slots'])
        byslot={}
        for a in records:
            if a['id'] in s['attempts']:
                current=s['attempts'][a['id']];ref=dict.__getitem__(current,'request')
                request_hash=ref[REF];payload=current['request_identity']['payload_sha256']
            else:request_hash=a['request_sha256'];payload=a['request_identity']['payload_sha256']
            byslot.setdefault(a['slot_id'],[]).append({'attempt_id':a['id'],'request_sha256':request_hash,'payload_sha256':payload,
                'outcome':a['outcome'],'replacement':a['replacement'],'capture_sha256':a['capture_sha256'],
                'http_capture_sha256':a.get('http_capture_sha256'),'review_raw_sha256':a.get('review_raw_sha256'),
                'collection_part':CURRENT_PART if a['id'] in s['attempts'] else a.get('collection_part',1),
                'recovery':a.get('recovery',False),'recovery_of':a.get('recovery_of')})
        flagged=set(meta['plan']['v2_1_family_ids'])
        kept=[x for x in meta['plan']['slots'] if x['family_id'] not in flagged]
        sensitivity=scoring.report(kept,{x['id']:s['slots'][x['id']] for x in kept})
        sensitivity['primary_reporting_unit']='29 planned answers per model x language; excludes all seven v2.1 families'
        for row in result['answer_inventory']:
            row.update(version='v2.1' if row['family'] in flagged else 'v2',sensitivity_exclude=row['family'] in flagged)
            row['candidate_attempts']=byslot.get(row['answer_slot'],[])
            row['missing_answer_attribution']=self.missing_answer_cause(row,s,records)
            if row['answer_slot']==SAFETY_SLOT:row['safety_filter_evidence']=meta['plan']['historical_safety_block']
            for p,sid in row['judge_slots'].items():
                row['judges'][p]['attempts']=byslot.get(sid,[])
                if row['answer_slot']==SAFETY_SLOT or any(a['outcome']=='provider_content_block' for a in byslot.get(sid,[])):
                    row['judges'][p]['missing_attribution']=SAFETY_LABEL
                    row['judges'][p]['safety_filter_evidence']=meta['plan']['historical_safety_block'] if row['answer_slot']==SAFETY_SLOT else {'attempt_ids':[a['attempt_id'] for a in byslot[sid] if a['outcome']=='provider_content_block']}

        for row in sensitivity['answer_inventory']:
            row['missing_answer_attribution']=self.missing_answer_cause(row,s,records)
            for p,sid in row['judge_slots'].items():
                if row['answer_slot']==SAFETY_SLOT or any(a['outcome']=='provider_content_block' for a in byslot.get(sid,[])):
                    row['judges'][p]['missing_attribution']=SAFETY_LABEL

        cost=sum(a['cost_micro'] or 0 for a in s['attempts'].values())
        credit_checks=[{'scope':'admission',**meta['admission'].get('openrouter_credit_check',{})}]+[{'scope':'boundary',**e.get('openrouter_credit_check',{})} for e in meta['boundaries']]
        return {**result,'openrouter_credit_checks':credit_checks,'openrouter_credit_warnings':[c for c in credit_checks if c.get('warnings')],'ling_missing_answer_disclosure':'Missing answers are excluded from scores, never scored zero; each is labelled by its recorded cause.','collection_phase':meta['collection_phase'],'ling_answer_stop':meta.get('ling_answer_stop'),'excluding_v2_1':sensitivity,'excluded_family_ids':sorted(flagged),'post_ceiling_disclosure':meta['plan']['post_ceiling_disclosure'],'closed':meta['closed'],'dispatch_block':self._dispatch_block(s),'stop_reasons':meta['stop_reasons'],
            'held_micro':meta['held_micro'],'known_cost_micro':cost,'known_cost_all_parts_micro':cost+HISTORICAL_KNOWN,
            'aggregate_protected_micro':RETAINED+meta['held_micro'],'historical_retained_micro':RETAINED,'cap_micro':CAP,
            'coverage':policy.coverage(meta['plan']['slots'],s['slots'],meta['coverage_accepted']),
            'judge_pauses':policy.judge_pauses(records,meta['judge_pause_acknowledged']),
            'counters':policy.counters(records,meta['plan']['lifetime_counters_before']),
            'content_block_family_pauses':policy.content_block_pauses(records,meta['plan']['slots'],meta.get('content_block_pause_acknowledged',{})),
            'checkpoint_review':meta['checkpoint_review'],'provider_allocations':allocations(s),
            'saved_results_regraded':False,'collection_parts':['Batch 3 M8 stop 1','Batch 3 continuation revision 2','Batch 3 continuation revision 3'], 'rate_limit_recovery':self.recovery_report(s),'donor_closed_book_sha256':DONOR_SHA,
            'plan_sha256':meta['plan_hash'],'offline_only':False}

    @classmethod
    def _settle(cls, state, ident, outcome, cost, capture_sha, *, transport_error=False,
                answer_text=None, level=None, review_sha256=None):
        attempt = state['attempts'][ident]
        require(attempt['outcome'] is None, 'Completed/uncertain attempt cannot settle twice')
        require(valid_hash(capture_sha), 'Immutable capture hash required')
        spec = cls._specs(state)[attempt['slot_id']]; slot = state['slots'][attempt['slot_id']]
        require(slot['state'] == 'inflight', 'Only dispatched intent can complete')
        require(outcome in {'accepted', 'format_reject', 'final_missing'} | policy.UNPROVEN, 'Declared outcome only')
        if outcome in policy.UNPROVEN:
            require(cost is None, 'Unknown charge must retain full attempt reserve')
        else:
            require(type(cost) is int and 0 <= cost <= spec['quote_micro'], 'Known accounted cost within quote')
            state['meta']['held_micro'] -= spec['quote_micro'] - cost
        if outcome == 'format_reject':
            require(spec['kind'] == 'judge' and cost is not None and not transport_error, 'E8 only for complete known-charge judge format reject')
        order = len(cls._records(state))+1
        attempt.update(outcome=outcome, cost_micro=cost, capture_sha256=capture_sha,
                       transport_error=transport_error, completed_order=order)
        recovering=attempt.get('recovery',False)
        if recovering:
            state['meta']['recovery_queue'][attempt['slot_id']]['outcome']=outcome
            if spec['kind']=='candidate':
                for child in state['meta']['plan']['slots']:
                    if child.get('parent_slot')==spec['id'] and state['slots'][child['id']]['state']==rate.DEPENDENT:
                        state['slots'][child['id']].update(state='pending',reason=None)
        if outcome in rate.OUTCOMES:
            now=time.time();attempt['rate_limited_at']=now
            state['meta']['provider_cooldown_until'][rate.route(spec)]=now+rate.COOLDOWN_SECONDS
            if not recovering:
                slot.update(state=rate.WAITING,reason=outcome+'_pending_recovery')
                state['meta']['recovery_queue'][attempt['slot_id']]={'parent_attempt_id':ident,'rate_limited_at':now,
                    'eligible_at':now+rate.RECOVERY_DELAY_SECONDS,'provider':attempt['provider'],'route':rate.route(spec),'issued':False,'historical':False,'transient_outcome':outcome}
                if spec['kind']=='candidate':
                    for child in state['meta']['plan']['slots']:
                        if child.get('parent_slot')==spec['id']:
                            require(state['slots'][child['id']]['state']=='pending','No dependent dispatch before answer')
                            state['slots'][child['id']].update(state=rate.DEPENDENT,reason='candidate_recovery_pending')
                cls._refresh(state);return
        if outcome == 'accepted':
            require(not transport_error, 'Accepted accounted response cannot also be a transport error')
            slot.update(state='accepted', reason=None)
            if spec['kind'] == 'candidate':
                require(type(answer_text) is str and bool(answer_text.strip()), 'Accepted candidate text required')
                slot['answer_sha256'] = hashlib.sha256(answer_text.encode()).hexdigest()
            else:
                require(level is None or type(level) is int and 0 <= level <= 4, 'Numeric/null review exactly as validated')
                require(valid_hash(review_sha256), 'Accepted review hash required')
                slot.update(level=level, review_sha256=review_sha256)
        elif outcome == 'format_reject' and not attempt['replacement'] and not recovering:
            slot.update(state='replacement_pending', reason=None)
        else:
            slot.update(state='lost', reason='residual_format_failure' if outcome == 'format_reject' else outcome)
            if spec['kind'] == 'candidate':
                for child in state['meta']['plan']['slots']:
                    if child.get('parent_slot') == spec['id']:
                        require(state['slots'][child['id']]['state'] == 'pending', 'Dependent review must not dispatch without answer')
                        state['slots'][child['id']].update(state='lost', reason='candidate_dependent:'+slot['reason'])
        cls._refresh(state)


    def pause_record(self):
     state=self.snapshot();reason=self._dispatch_block(state)
     require(reason and not reason.startswith('stop:') and reason!='closed_book' and not any(a['outcome'] is None for a in state['attempts'].values()),'Pause only after drain, never hard-stop override')
     if state['meta']['pause']:return state['meta']['pause']
     record={'reason':reason,'plan_sha256':state['meta']['plan_hash'],'rules_sha256':state['meta']['plan']['rules_sha256'],'go_sha256':state['meta']['admission']['go_sha256'],'event_head_before':self.verify()['event_head'],'coverage':policy.coverage(state['meta']['plan']['slots'],state['slots'],state['meta']['coverage_accepted']),'judge_pauses':policy.judge_pauses(self._records(state),state['meta']['judge_pause_acknowledged']),'content_block_family_pauses':policy.content_block_pauses(self._records(state),state['meta']['plan']['slots'],state['meta'].get('content_block_pause_acknowledged',{})),'free_check_failure':state['meta'].get('free_check_failure'),'at':time.time()}
     with self._transaction() as (_,s):s['meta']['pause']=record
     return record

    def validate_decision(self,decision):
     s=self.snapshot();m=s['meta'];pause=m['pause']
     require(pause and not m['closed'] and not m['stop_reasons'] and not any(a['outcome'] is None for a in s['attempts'].values()),'Drained active pause only')
     require(decision.get('owner_resume') is True and decision.get('owner_evidence') and decision.get('pause_sha256')==digest(pause) and decision.get('plan_sha256')==m['plan_hash'] and decision.get('go_sha256')==m['admission']['go_sha256'],'Owner decision exact pause/run bindings')
     tick=decision.get('message_at');require(type(tick) in (float,int) and 0<=time.time()-tick<=21600,'Fresh actual decision-message time')
     require(digest(decision) not in m['decisions'] and decision.get('action') in ('resume','stop'),'Single-use explicit owner action')

    def accept_decision(self,decision,root=ROOT):
     with self._transaction() as (_,s):
      m=s['meta'];pause=m['pause'];require(pause and not m['closed'] and not m['stop_reasons'] and not any(a['outcome'] is None for a in s['attempts'].values()),'Drained active pause only')
      require(decision.get('owner_resume') is True and decision.get('owner_evidence') and decision.get('pause_sha256')==digest(pause) and decision.get('plan_sha256')==m['plan_hash'] and decision.get('go_sha256')==m['admission']['go_sha256'],'Owner decision exact pause/run bindings')
      tick=decision.get('message_at');require(type(tick) in (float,int) and 0<=time.time()-tick<=21600,'Fresh actual decision-message time')
      key=digest(decision);require(key not in m['decisions'],'Single-use decision')
      require(decision['action'] in ('resume','stop'),'Explicit decision action')
      if decision['action']=='stop':m['stop_reasons'].append('owner_stopped_at_pause')
      else:
       if m.get('free_check_failure'):
        require(m['boundaries'] and m['boundaries'][-1].get('resume_pause_sha256')==digest(pause),'Successful checks bound to this exact pause before resume')
        m['free_check_failure']=None
       require(not m['input_bound_failure'],'Input overflow needs a separately reviewed design; no automatic omission or bound increase')
       for route,row in pause.get('content_block_family_pauses',{}).items():
        if row['pause_required']:m.setdefault('content_block_pause_acknowledged',{})[route]=row['last_trigger_order']
       for lane,row in pause['coverage'].items():
        if row['pause_required']:m['coverage_accepted'][lane]=row['lost']
       for provider,row in pause['judge_pauses'].items():
        if row['pause_required']:m['judge_pause_acknowledged'][provider]=row['last_trigger_order']
       if all(u in policy.completed_units(m['plan']['slots'],s['slots']) for u in (1,2,3)) and not m['checkpoint_review']:
        e=decision.get('claude_evidence',{});require(e.get('path') and file_hash(local(root,e['path']))==e.get('sha256'),'Claude checkpoint review required')
        require(decision.get('source_identity_accounting_ok') is True and decision.get('verified_prompt_rubric_defect') is False and decision.get('unresolved_flags')==[],'Passed collection/validity checkpoint only')
        m['checkpoint_review']={'passed':True,'evidence':e,'decision_sha256':key}
       m['coverage_reviews'].append({'pause_sha256':digest(pause),'decision_sha256':key});m['judge_pause_reviews'].append({'pause_sha256':digest(pause),'decision_sha256':key})
      m['decisions'][key]=deepcopy(decision);m.setdefault('decision_results',{})[key]={'resumed':decision['action']=='resume'};m['pause']=None

    def close(self):
        with self._transaction() as (_,state):
            m=state['meta'];require(not m['closed'] and not any(a['outcome'] is None for a in state['attempts'].values()),'Close once after drain')
            if not m['stop_reasons']:
                require(m['collection_phase']=='ling' and m['recovery_phase'] and all(row['state'] in policy.FINAL for row in state['slots'].values()),'Complete ordinary and recovery collection before normal close')
            for sid,row in state['slots'].items():
                if row['state'] not in policy.FINAL:
                    if sid in m['recovery_queue']:m['recovery_queue'][sid]['abandoned_at_close']=True
                    row.update(state='lost',reason='undispatched_at_close:'+row['state'])
            m['closed']=True
