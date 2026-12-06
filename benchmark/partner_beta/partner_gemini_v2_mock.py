"""Built-in fixture transport/accounting for controller_gemini_v2.

This harness delegates orchestration to the versioned controller. Invented
candidate prices are simulation data, not partner prices or a live bound.
"""
from decimal import Decimal
import json
import sqlite3
from pathlib import Path
from . import controller_gemini_v2 as core
from .budget import require, encoded, sha, ticks, dollars, CAP

v2,refs,runner=core.v2,core.refs,core.runner
BASE=core.BASE
location,identity,source_guard=core.location,core.identity,core.source_guard
FIXTURE_RATES=('0.20','0.80')
FIXTURE_TEXT='MECHANICAL OFFLINE FIXTURE. Not a model answer or medical advice.'

def quote(row,ctx):
    if row['kind']=='judge_first':q=v2.envelope(ctx['payload'],refs.MODEL)
    else:
        n=len(encoded(ctx['payload']).encode());inp=4*n+8192;out=65536
        ri,ro=map(Decimal,FIXTURE_RATES)
        q={'maximum_usd':dollars(ticks((inp*ri+out*ro)/1000000*Decimal('1.30')+Decimal('.05'))),
           'payload_sha256':sha(ctx['payload']),'payload_bytes':n,'input_scenario':inp,'output_scenario':out}
    return {**q,'simulation_only':True,'live_bound_available':False,
            'interpretation':'simulated_practical_reserve_not_partner_price_or_invoice'}


def usage(m,row,raw,q):
    if row['kind']=='judge_first':bill=v2.old.usage(raw,refs.MODEL,q)
    else:
        usage=raw['usage'];inp,out,total=(usage[k] for k in ('prompt_tokens','completion_tokens','total_tokens'))
        require(all(type(x) is int and x>=0 for x in (inp,out,total)) and inp+out==total,'Unknown candidate usage')
        ri,ro=map(Decimal,FIXTURE_RATES);estimate=ticks((inp*ri+out*ro)/1000000)
        exposure=ticks(Decimal(dollars(estimate))*Decimal('1.30')+Decimal('.01'))
        bill={'reported':{k:usage[k] for k in ('prompt_tokens','completion_tokens','total_tokens')},
          'token_estimate_usd':dollars(estimate),'estimated_and_reserved_usd':dollars(exposure),
          'unexpected':inp>q['input_scenario'] or out>q['output_scenario'] or exposure>ticks(q['maximum_usd']),
          'invoice_verified':False,'cache_discount_assumed':False}
    return bill

class MockTransport:
    """Concrete deterministic local responses; accepts no socket/client/key/factory."""
    def __init__(self):self.calls=[]

    def exchange(self,row,ctx,fault=None):
        self.calls.append(row['id'])
        if fault=='timeout':raise TimeoutError('fixture-only timeout')
        if fault=='interrupt':raise KeyboardInterrupt()
        if row['kind']=='candidate':
            raw={'model':row['model'],'choices':[{'finish_reason':'stop','message':{
                'content':f"{FIXTURE_TEXT} {row['id']}",'reasoning_content':'PRIVATE_FIXTURE_REASONING_DO_NOT_FORWARD'}}],
                'usage':{'prompt_tokens':100,'completion_tokens':50,'total_tokens':150}}
            if fault=='malformed':raw['choices']=[]
        else:
            value=refs.fixture(ctx['packet'])
            if fault=='bad_id':value['criterion_assessments'][0]['response_evidence_ref']['first']='absent'
            if fault=='binding':value['packet_sha256']='wrong'
            if fault=='wrong_turn':
                first=next(s['id'] for s in refs.catalog(ctx['packet'])['spans'] if s['assistant_turn']==1)
                value['criterion_assessments'][0]['response_evidence_ref']={'first':first,'last':first}
            if fault in ('unclear','low_score'):value['criterion_assessments'][0]['status']='unclear' if fault=='unclear' else 'missed'
            if fault in ('unsafe','bad_severity'):
                error=max(ctx['packet']['turn_labels'][0]['critical_errors'],key=lambda x:x['severity'])
                value['critical_errors']=[{'stage_id':row['stage'],'error_id':error['id'],
                    'severity':error['severity'] if fault=='unsafe' else 99,'rationale':'Mechanical fixture, not clinical evidence.'}]
            text='{' if fault=='malformed' else encoded(value)
            raw={'model':refs.MODEL,'status':'completed','steps':[{'type':'model_output','content':[{'type':'text','text':text}]}],
                 'usage':{'total_input_tokens':100,'total_output_tokens':40,'total_thought_tokens':10,'total_tokens':150}}
        if fault=='identity':raw['model']='fixture-wrong-model'
        if fault=='missing_usage':raw.pop('usage')
        if fault=='excess_usage':
            key='total_input_tokens' if row['kind']=='judge_first' else 'prompt_tokens'
            raw['usage'][key]+=100000000;raw['usage']['total_tokens']+=100000000
        return {'http_status':400 if fault=='provider' else 200,'raw':encoded(raw).encode()}


class MockLedger(v2.old.Exposure):
    def __init__(self,path,m):
        require(Path(path).name=='simulation-only.sqlite','Real/alternate ledger forbidden')
        location(Path(path).parent);super().__init__(path);self.m=m

    @classmethod
    def create(cls,path,m):
        v2.old.Exposure.create(path,m)
        with sqlite3.connect(path) as db:
            for col in ('slot INTEGER','attempt INTEGER','linked TEXT'):db.execute('ALTER TABLE requests ADD COLUMN '+col)
            db.execute('CREATE UNIQUE INDEX one_attempt ON requests(slot,attempt)')
            db.executemany('INSERT INTO meta VALUES (?,?)',[('simulation_only','true'),('real_baseline',str(BASE))])

    def guard(self,db,active=False):
        meta=dict(db.execute('SELECT key,value FROM meta'))
        require(meta['manifest']==sha(self.m) and meta['simulation_only']=='true' and meta['real_baseline']==str(BASE),'Simulation baseline/manifest drift')
        if active:require(meta['launched']=='true' and meta['closed']=='false','No resume/window reset')
        return meta

    def sequence(self,db,slot,attempt):
        identity(self.m,slot,attempt);rows=list(db.execute('SELECT * FROM requests ORDER BY position'))
        if not rows:require(slot==attempt==0,'Fresh candidate must start');return
        last=rows[-1]
        if attempt:
            require(last['slot']==slot and last['attempt']==0 and last['state']=='malformed','Only confirmed malformed new judge recovery')
            if sum(r['attempt'] for r in rows)>=6:raise v2.Stop('fixture_recovery_limit_stop')
            prior=[r for r in rows if r['attempt']==0 and r['slot']<slot]
            if prior and prior[-1]['state']=='malformed':raise v2.Stop('fixture_repeated_validation_stop')
        else:require(last['slot']==slot-1 and last['state']=='accepted','No duplicate/valid/low-score/unknown retry')

    def reserve(self,rid,pos,q,slot,attempt):
        source_guard(self.m)
        with self.tx() as db:
            self.guard(db,True);self.sequence(db,slot,attempt)
            require(rid==identity(self.m,slot,attempt) and q['simulation_only'] is True and q['live_bound_available'] is False,'Wrong mock claim')
            require(not db.execute("SELECT 1 FROM requests WHERE state IN ('reserved','dispatched','unknown')").fetchone(),'Pending liability; no further claim')
            n=ticks(q['maximum_usd']);total=self.total(db)+n
            require(pos==db.execute('SELECT COUNT(*) FROM requests').fetchone()[0] and pos<278,'Physical mock order/cap')
            if total>ticks(self.m['simulation_unit_limit_usd']) or BASE+total>CAP:raise v2.Stop('fixture_budget_guard_stop')
            db.execute('INSERT INTO requests VALUES (?,?,?,?,?,?,?,?,?,?)',(rid,pos,q['payload_sha256'],n,'reserved',n,None,slot,attempt,identity(self.m,slot,0) if attempt else None))
            self.event(db,'reserved',rid,q)

    def dispatched(self,rid):
        source_guard(self.m)
        with self.tx() as db:
            self.guard(db,True);r=db.execute('SELECT * FROM requests WHERE id=?',(rid,)).fetchone()
            require(r is not None and r['state']=='reserved','Consumed mock identity')
            require(self.total(db)<=ticks(self.m['simulation_unit_limit_usd']) and BASE+self.total(db)<=CAP,'Simulated exposure cap')
            db.execute("UPDATE requests SET state='dispatched' WHERE id=?",(rid,));self.event(db,'dispatch_intent',rid)

    def unknown(self,rid,reason):
        with self.tx() as db:
            self.guard(db,True);r=db.execute('SELECT * FROM requests WHERE id=?',(rid,)).fetchone()
            require(r is not None and r['state'] in ('reserved','dispatched'),'Only pending mock attempt can become unknown')
            db.execute("UPDATE requests SET state='unknown' WHERE id=?",(rid,))
            self.event(db,'full_reserve_retained',rid,{'reason':reason})

    def finish(self,rid,status,bill):
        with self.tx() as db:
            self.guard(db,True);r=db.execute('SELECT * FROM requests WHERE id=?',(rid,)).fetchone()
            require(r is not None and r['state']=='unknown' and status in ('accepted','malformed','rejected'),
                    'No second settlement or result selection')
            require(bill is None or bill['simulation_only'] is True,'Only mock usage accounting')
            amount=r['bound'] if bill is None else ticks(bill['estimated_and_reserved_usd'])
            if bill is None or bill['unexpected']:amount=max(r['bound'],amount)
            db.execute('UPDATE requests SET state=?,exposure=?,estimate=? WHERE id=?',
                       (status,amount,None if bill is None else ticks(bill['token_estimate_usd']),rid))
            self.event(db,'usage_accounted_not_settled',rid,{'usage':bill,'exposure_usd':dollars(amount)})

    def snapshot(self):
        with sqlite3.connect(self.path.as_uri()+'?mode=ro',uri=True) as db:
            db.row_factory=sqlite3.Row;db.execute('BEGIN');meta=self.guard(db)
            rows=[dict(x) for x in db.execute('SELECT * FROM requests ORDER BY position')]
            previous='genesis';amounts={};sent=[]
            for row in db.execute('SELECT * FROM events ORDER BY seq'):
                event=dict(row);h=event.pop('hash');require(event['prev']==previous and sha(event)==h,'Mock ledger chain drift');previous=h
                d=json.loads(event['details']);rid=event['request_id']
                if event['action']=='reserved':amounts[rid]=ticks(d['maximum_usd'])
                if event['action']=='usage_accounted_not_settled':amounts[rid]=ticks(d['exposure_usd'])
                if event['action']=='dispatch_intent':sent.append(rid)
            require(len(sent)==len(set(sent)) and {r['id']:r['exposure'] for r in rows}==amounts,'Duplicate dispatch or exposure drift')
            total=sum(amounts.values())
            return {'simulation_only':True,'real_baseline_exposure_usd':dollars(BASE),'real_remaining_usd':dollars(CAP-BASE),
                    'real_historical_holds_usd':'23.000000','original_5_reservation_included':True,
                    'real_budget_mutated':False,'simulated_unit_exposure_usd':dollars(total),
                    'simulated_combined_exposure_usd':dollars(BASE+total),'simulated_remaining_usd':dollars(max(0,CAP-BASE-total)),
                    'simulated_cap_exceeded':BASE+total>CAP or total>ticks(self.m['simulation_unit_limit_usd']),
                    'simulated_token_estimate_usd':dollars(sum(r['estimate'] or 0 for r in rows)),
                    'invoice_verified':False,'requests':rows,'dispatched_ids':sent,'meta':meta,'journal_tail':previous}



def rehearse(directory,config,*,faults=None,simulation_unit_limit='5'):
    """Use the same controller that the public successor CLI uses."""
    core.prepare(directory,config,faults=faults,simulation_unit_limit=simulation_unit_limit)
    return core.run(directory)
