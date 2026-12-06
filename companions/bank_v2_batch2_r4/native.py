"""Continuation state with frozen r3 outcome semantics and slim CAS persistence."""
import base64
import hashlib
import time
from contextlib import contextmanager
from copy import deepcopy
from .common import *
from .storage import SlimStorage, SlimRow, REF, IDENTITIES
from . import policy, scoring
from .journal import PriceCheckFailure
from companions.bank_v2_batch2_r3.native import NativeRuntime as PriorRuntime
from companions.bank_v2_batch2_r3.native import compile_review, replacement, router, ling, wire, account


def validate_plan(plan):
    require(plan['version']=='batch2-native-continuation-r4' and plan['donor_closed_book_sha256']==DONOR_SHA, 'Reviewed continuation donor')
    specs={s['id']:s for s in plan['slots']};ids=plan['sendable_slot_ids']
    require(len(specs)==1512 and len(ids)==len(set(ids))==725 and set(ids)<=set(specs), 'Exact full reporting and continuation scope')
    require(sum(specs[i]['kind']=='candidate' for i in ids)==238 and sum(specs[i]['kind']=='judge' for i in ids)==487, '238 candidates and 487 reviews')
    require({specs[i]['unit'] for i in ids}=={4,5,6}, 'Rest of unit 4, then 5 and 6')
    required={p:sum(specs[i]['quote_micro']*(2 if specs[i]['kind']=='judge' else 1) for i in ids if specs[i]['provider']==p) for p in PROVIDERS}
    require(sum(required.values())==plan['maximum_hold_micro']==352648716, 'Untrimmed frozen continuation ceiling')
    require(plan['forecast_micro']==106745984,'Original cumulative Batch 2 forecast unchanged')
    return required


def allocations(state):
    remaining=validate_plan(state['meta']['plan']);known=dict.fromkeys(PROVIDERS,0)
    specs={s['id']:s for s in state['meta']['plan']['slots']}
    for a in state['attempts'].values():
        if a['cost_micro'] is not None:
            remaining[a['provider']]-=specs[a['slot_id']]['quote_micro'];known[a['provider']]+=a['cost_micro']
    result={p:{'known_current_cost_micro':known[p],'outstanding_current_reserve_micro':remaining[p],
               'current_account_minimum_micro':remaining[p],'initial_allocation_required_micro':remaining[p]+known[p]} for p in PROVIDERS}
    for p,v in result.items():require(v['initial_allocation_required_micro']<=state['meta']['admission']['owner_observations'][p]['remaining_micro'],'Incremental provider allocation')
    return result


class NativeRuntime(SlimStorage, PriorRuntime):
    _validate_plan=staticmethod(validate_plan)

    @classmethod
    def create_native(cls,path,plan,admission,bindings,seed=None):
        required=validate_plan(plan);seed=read(WORK/'SEED_STATE.json') if seed is None else seed
        require(seed['donor_closed_book_sha256']==DONOR_SHA and seed['carried_meta']['checkpoint_review']['passed'] is True,'Bound closed source and passed checkpoint')
        require(admission['native_admitted'] is True and admission['cap_micro']==CAP and admission['historical_aggregate_micro']==RETAINED,'Same cap; only proposed-release-adjusted protection admitted after approval')
        require(admission['maximum_new_hold_micro']==sum(required.values()) and RETAINED+sum(required.values())<=CAP,'Whole continuation admission')
        require(admission['plan_sha256']==digest(plan) and admission['bindings_sha256']==digest(bindings),'Plan and bindings')
        for p,n in required.items():require(admission['owner_observations'][p]['remaining_micro']>=n,'Incremental-only full hold')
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
        new=[{**a,'accepted_level':state['slots'][a['slot_id']]['level'] if a['kind']=='judge' and a['outcome']=='accepted' else None}
             for a in state['attempts'].values() if a['outcome'] is not None]
        return sorted(state['meta']['history']+new,key=lambda a:a['completed_order'])

    @classmethod
    def _refresh(cls,state):
        # Closed-part generic UNKNOWNs are protected history, not newly occurring
        # UNKNOWN events in the authorized continuation. Synthetic closeout
        # classifications must not manufacture consecutive transport failures.
        records=cls._records(state)
        active=[a for a in records if not (a.get('offline_closeout_instruction_sha256') and a['id'] not in state['attempts'])]
        reasons=policy.stop_reasons(active,state['meta']['plan']['forecast_micro'])
        state['meta']['stop_reasons']=sorted(set(state['meta']['stop_reasons']+reasons))

    @classmethod
    def _dispatch_block(cls,state):
        # Prior implementation uses self._records and unchanged policy methods;
        # seed includes the passed checkpoint and genuine carried coverage.
        return super()._dispatch_block(state)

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
            allocations(s)
            units=policy.completed_units(plan['slots'],s['slots']);current=next((u for u in range(1,7) if u not in units),None)
            require(spec['unit']==current,'Complete each unit before chaining')
            require(slot['state'] in ('pending','replacement_pending'),'No resend of terminal/inflight slot')
            require(request['provider']==spec['provider'] and request['model']==spec['request_model'] and request['quote_micro']==spec['quote_micro'],'Exact lane and full quote')
            raw=base64.b64decode(request['wire_base64'],validate=True)
            require(hashlib.sha256(raw).hexdigest()==request['payload_sha256'],'Exact serialized wire')
            for k in IDENTITIES:
                require(type(request[k]) is str and len(request[k])==64 and all(c in '0123456789abcdef' for c in request[k]),'Identity hash syntax')
                require(request[k] not in plan['historical_blocked_identities'][k],'Historical no-resend protection')
            require(not any(a['provider']==spec['provider'] and a['outcome'] is None for a in s['attempts'].values()),'One in-flight per provider')
            previous=[a for a in s['attempts'].values() if a['slot_id']==slot_id];parent=request.get('replacement_of')
            if slot['state']=='replacement_pending':
                require(len(previous)==1 and parent==previous[0]['id'] and spec['kind']=='judge','Exactly one E8')
                first=previous[0];require(first['outcome']=='format_reject' and first['cost_micro'] is not None,'Only known decoder reject unlocks E8')
                old=first['request']
                require(request['id']!=parent and all(request[k]==old[k] for k in ('logical','semantic','payload_sha256','wire_base64','provider','model','candidate_answer_sha256','compiled_review_sha256','contract_version')),'Identical E8 bytes and bindings')
            else:require(not previous and parent is None,'One first attempt')
            for k in IDENTITIES:
                matches=[a for a in s['attempts'].values() if a['request_identity'][k]==request[k]]
                require(not matches or parent and k!='id' and len(matches)==1 and matches[0]['id']==parent,'Duplicate/uncertain identity')
            if spec['kind']=='candidate':require(digest(request)==s['meta']['bindings']['candidate_request_digests'][slot_id],'Pinned candidate bytes unchanged')
            else:self._candidate_binding(s,spec,request)
            s['attempts'][request['id']]={'id':request['id'],'slot_id':slot_id,'provider':spec['provider'],'kind':spec['kind'],
                'replacement':bool(parent),'request':deepcopy(request),'request_identity':{k:request[k] for k in IDENTITIES},
                'outcome':None,'cost_micro':None,'transport_error':False,'capture_sha256':None,'completed_order':None}
            slot['state']='inflight'
        return request['id']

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
        try:return super().settle_http(ident,captured,**kw)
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
        for a in s['attempts'].values():
            request=a['request'];require({k:request[k] for k in IDENTITIES}==a['request_identity'],'Slim identity index matches immutable request')
            if a['outcome'] in policy.UNPROVEN:require(a['cost_micro'] is None,'Unknown full reserve retained')
            if 'review_raw_sha256' in a:
                raw=base64.b64decode(a['review_raw_base64'],validate=True)
                require(hashlib.sha256(raw).hexdigest()==a['review_raw_sha256']==a['capture_sha256'],'Review evidence unchanged')
            if a.get('http_capture_sha256'):
                require('http_capture_blob' in a and digest(a['http_capture_blob'])==a['http_capture_sha256'],'Atomic immutable HTTP capture reference')
        return {**result,'hold_conservation':True,'plan_hash':s['meta']['plan_hash'],'offline_only':True,'donor_closed_book_sha256':DONOR_SHA}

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
                'collection_part':4 if a['id'] in s['attempts'] else 3})
        for row in result['answer_inventory']:
            row['candidate_attempts']=byslot.get(row['answer_slot'],[])
            for p,sid in row['judge_slots'].items():row['judges'][p]['attempts']=byslot.get(sid,[])
        cost=sum(a['cost_micro'] or 0 for a in s['attempts'].values())
        return {**result,'closed':meta['closed'],'dispatch_block':self._dispatch_block(s),'stop_reasons':meta['stop_reasons'],
            'held_micro':meta['held_micro'],'known_cost_micro':cost,'known_cost_both_parts_micro':cost+25534045,
            'aggregate_protected_micro':RETAINED+meta['held_micro'],'historical_retained_micro':RETAINED,'cap_micro':CAP,
            'coverage':policy.coverage(meta['plan']['slots'],s['slots'],meta['coverage_accepted']),
            'judge_pauses':policy.judge_pauses(records,meta['judge_pause_acknowledged']),
            'counters':policy.counters(records,meta['plan']['lifetime_counters_before']),
            'checkpoint_review':meta['checkpoint_review'],'provider_allocations':allocations(s),
            'saved_results_regraded':False,'collection_parts':[3,4],'donor_closed_book_sha256':DONOR_SHA,
            'plan_sha256':meta['plan_hash'],'offline_only':False}
