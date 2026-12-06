"""Single-writer delta ledger with atomic intent, settlement and hold reduction.

One new book per batch. Historical authority is read-only and carried by a
sealed summary hash. No snapshots are embedded in individual events.
"""
from contextlib import contextmanager, ExitStack
import fcntl
import json
import os
import sqlite3
import time
from .common import FIELDS, encoded, sha, require
from .policy import completed_review_slots
from . import transfer


class Store:
    def __init__(self, path, authority, plan, clock=time.time):
        self.path=path; self.authority=authority; self.plan=plan; self.clock=clock; self.db=None

    @contextmanager
    def lease(self):
        with ExitStack() as stack:
            for name in sorted(self.authority['shared_lock_paths']):
                stream=stack.enter_context(open(name,'a+b'))
                fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB)
            self.db=sqlite3.connect(self.path,isolation_level=None)
            self.db.row_factory=sqlite3.Row
            self.db.execute('PRAGMA synchronous=FULL')
            self.db.execute('PRAGMA journal_mode=DELETE')
            try: yield self
            finally: self.db.close();self.db=None

    @contextmanager
    def transaction(self):
        require(self.db is not None,'Exclusive ledger lease required')
        self.db.execute('BEGIN IMMEDIATE')
        try:
            yield self.db
            self.db.execute('COMMIT')
        except BaseException:
            self.db.execute('ROLLBACK');raise

    def event(self, db, kind, delta):
        last=db.execute('SELECT seq,digest FROM events ORDER BY seq DESC LIMIT 1').fetchone()
        seq=1 if last is None else last['seq']+1;previous='0'*64 if last is None else last['digest']
        payload={'seq':seq,'previous':previous,'at':self.clock(),'kind':kind,'delta':delta}
        db.execute('INSERT INTO events VALUES(?,?,?,?)',(seq,previous,encoded(payload).decode(),sha(payload)))

    def create(self,before_commit=lambda:None):
        require(not self.db.execute("SELECT 1 FROM sqlite_master WHERE name='meta'").fetchone(),'One batch admission only')
        slots=self.plan['slots'];total=sum(s['quote_micro']*(2 if s['kind']=='judge' else 1) for s in slots)
        require(total==self.plan['maximum_hold_micro'] and total+self.authority['protected_current_micro']<=self.authority['cap_micro'],'Atomic aggregate budget exceeded')
        receipt=transfer.claim(self.authority,self.plan,self.path) if self.authority.get('capacity_transfer') else None
        with self.transaction() as db:
            db.execute('CREATE TABLE meta(plan_hash TEXT,authority_hash TEXT,held INTEGER,stop TEXT)')
            db.execute('CREATE TABLE slots(id TEXT PRIMARY KEY,provider TEXT,kind TEXT,quote INTEGER)')
            db.execute('CREATE TABLE attempts(id TEXT PRIMARY KEY,slot TEXT,provider TEXT,kind TEXT,logical TEXT,semantic TEXT,payload_sha256 TEXT,parent TEXT,quote INTEGER,state TEXT,cost INTEGER,capture_hash TEXT,format_reject INTEGER,transport_error INTEGER)')
            db.execute("CREATE UNIQUE INDEX one_inflight_per_provider ON attempts(provider) WHERE state='intent'")
            db.execute('CREATE UNIQUE INDEX one_replacement ON attempts(parent) WHERE parent IS NOT NULL')
            db.execute('CREATE TABLE events(seq INTEGER PRIMARY KEY,previous TEXT,payload TEXT,digest TEXT)')
            db.execute('INSERT INTO meta VALUES(?,?,?,NULL)',(sha(self.plan),sha(self.authority),total))
            db.executemany('INSERT INTO slots VALUES(?,?,?,?)',[(s['id'],s['provider'],s['kind'],s['quote_micro']) for s in slots])
            self.event(db,'admitted',{'plan_hash':sha(self.plan),'authority_hash':sha(self.authority),'held':total,
                'predecessor_summary_hash':self.authority['predecessor_summary_hash'],'capacity_transfer':receipt})
            before_commit()

    def claim(self, slot_id, request):
        require(slot_id not in self.plan.get('never_dispatch_slots',[]),'Protected absent-answer dependent cannot dispatch')
        with self.transaction() as db:
            require(db.execute('SELECT stop FROM meta').fetchone()[0] is None,'Stopped batch cannot dispatch')
            slot=db.execute('SELECT * FROM slots WHERE id=?',(slot_id,)).fetchone()
            require(slot and request['provider']==slot['provider'] and request['kind']==slot['kind'] and request['quote_micro']==slot['quote'],'Exact admitted slot/provider/quote')
            parent=request.get('replacement_of')
            previous=db.execute('SELECT * FROM attempts WHERE slot=?',(slot_id,)).fetchall()
            if parent:
                require(len(previous)==1 and previous[0]['id']==parent,'Only one direct replacement')
                first=previous[0]
                require(slot['kind']=='judge' and first['state']=='rejected' and first['format_reject']==1 and first['cost'] is not None,'Replacement requires known settled format rejection')
                require(all(request[k]==first[k] for k in FIELDS if k!='id') and request['id']!=parent,'Replacement keeps answer/rubric/settings/wire identities')
            else: require(not previous,'Original slot already attempted; no resend')
            for field in FIELDS:
                require(type(request[field]) is str and len(request[field])==64,'Bound identity required')
                require(request[field] not in self.authority['blocked'][field],'Historical identity protected: '+field)
                matches=db.execute(f'SELECT id FROM attempts WHERE {field}=?',(request[field],)).fetchall()
                require(not matches or parent and field!='id' and [r['id'] for r in matches]==[parent],'Duplicate or uncertain request identity: '+field)
            row=dict(id=request['id'],slot=slot_id,provider=slot['provider'],kind=slot['kind'],
                logical=request['logical'],semantic=request['semantic'],payload_sha256=request['payload_sha256'],
                parent=parent,quote=slot['quote'],state='intent',cost=None,capture_hash=None,format_reject=0,transport_error=0)
            db.execute('INSERT INTO attempts VALUES('+','.join('?' for _ in row)+')',tuple(row.values()))
            self.event(db,'intent',row)
        return {k:request[k] for k in FIELDS}

    def settle(self, ident, result, capture_hash, before_commit=lambda:None):
        with self.transaction() as db:
            row=db.execute('SELECT * FROM attempts WHERE id=?',(ident,)).fetchone()
            require(row and row['state']=='intent','A settled/unknown attempt cannot settle again')
            outcome=result['outcome'];cost=result['cost']
            require(outcome in ('accepted','rejected','unknown','provider_content_block','transport_unknown'),'Known terminal state')
            require(type(capture_hash) is str and len(capture_hash)==64,'Saved immutable capture required')
            if outcome in ('unknown','provider_content_block','transport_unknown'):
                require(cost is None,'Unproven charge keeps its entire quote, not a partial estimate');release=0
            else:
                require(type(cost) is int and 0<=cost<=row['quote'],'Validated provider usage within reserved cost')
                release=row['quote']-cost
            reject=bool(result['format_reject']);error=bool(result['transport_error'])
            require(outcome!='transport_unknown' or not reject and error,'Transport UNKNOWN remains a transport error, never a format replacement')
            require(outcome!='provider_content_block' or not reject and not error,'Content block is neither format rejection nor transport failure')
            require(not reject or row['kind']=='judge' and outcome=='rejected' and cost is not None,'Replacement eligibility independent of proposed score')
            delta={'id':ident,'state':outcome,'cost':cost,'capture_hash':capture_hash,
                'format_reject':int(reject),'transport_error':int(error),'released_micro':release}
            db.execute('UPDATE attempts SET state=?,cost=?,capture_hash=?,format_reject=?,transport_error=? WHERE id=?',
                (outcome,cost,capture_hash,int(reject),int(error),ident))
            db.execute('UPDATE meta SET held=held-?',(release,))
            self.event(db,'settled',delta)
            if outcome=='unknown': self._stop(db,'UNKNOWN delivery or accounting')
            before_commit()

    def _stop(self,db,reason):
        if db.execute('SELECT stop FROM meta').fetchone()[0] is None:
            db.execute('UPDATE meta SET stop=?',(reason,));self.event(db,'stopped',{'reason':reason})

    def stop(self,reason):
        with self.transaction() as db:self._stop(db,reason)

    def abandon_intents(self, witness):
        """Crash recovery records uncertainty; it never restarts a dispatched call."""
        for row in self.rows():
            if row['state']=='intent':
                self.settle(row['id'],{'outcome':'unknown','cost':None,'format_reject':False,'transport_error':True},witness(row))

    def rows(self):
        return [dict(r) for r in self.db.execute('SELECT * FROM attempts ORDER BY rowid')]

    def replay(self):
        """Independent event fold compared with tables, linear in delta count."""
        previous='0'*64;rows={};held=None;stop=None;event_count=0
        for event_count,row in enumerate(self.db.execute('SELECT * FROM events ORDER BY seq'),1):
            payload=json.loads(row['payload']);delta=payload['delta']
            require(payload['seq']==row['seq']==event_count and row['previous']==payload['previous']==previous and sha(payload)==row['digest'],'Event chain mismatch')
            previous=row['digest'];kind=payload['kind']
            if kind=='admitted':
                require(event_count==1 and delta['plan_hash']==sha(self.plan) and delta['authority_hash']==sha(self.authority),'Admission source mismatch')
                require(delta['held']==self.plan['maximum_hold_micro'] and delta['predecessor_summary_hash']==self.authority['predecessor_summary_hash'],'Admission budget/predecessor mismatch');held=delta['held']
                if self.authority.get('capacity_transfer'):transfer.replay(delta['capacity_transfer'],self.authority,self.plan,self.path)
                else:require(delta.get('capacity_transfer') is None,'Unexpected transfer')
            elif kind=='intent':
                require(delta['id'] not in rows,'Repeated intent event');rows[delta['id']]=dict(delta)
            elif kind=='settled':
                target=rows[delta['id']];require(target['state']=='intent','Repeated settlement event')
                expected=0 if delta['state'] in ('unknown','provider_content_block','transport_unknown') else target['quote']-delta['cost']
                require(expected==delta['released_micro'] and expected>=0,'Invalid release delta')
                target.update({k:v for k,v in delta.items() if k not in ('id','released_micro')});held-=expected
            elif kind=='stopped': require(stop is None,'Repeated stop event');stop=delta['reason']
            else: raise ValueError('Unknown delta event')
        require(list(rows.values())==self.rows(),'Materialized requests differ from event replay')
        meta=dict(self.db.execute('SELECT * FROM meta').fetchone())
        expected_slots=[(s['id'],s['provider'],s['kind'],s['quote_micro']) for s in self.plan['slots']]
        require([tuple(r) for r in self.db.execute('SELECT * FROM slots ORDER BY rowid')]==expected_slots,'Admitted slot table drift')
        require(meta=={'plan_hash':sha(self.plan),'authority_hash':sha(self.authority),'held':held,'stop':stop},'Budget/source/stop table drift')
        require(0<=held+self.authority['protected_current_micro']<=self.authority['cap_micro'],'Aggregate cap invariant')
        return {'event_count':event_count,'running_digest':previous,'pilot_committed_micro':held,
            'protected_current_micro':self.authority['protected_current_micro'],'stop':stop,
            'unused_reservations_remain_inside_commitment':True,'rows':list(rows.values())}


def stop_rule(results, forecast_micro, prior_content_blocks=None,prior_transport_unknowns=None):
    if any(r['outcome']=='unknown' for r in results):return 'UNKNOWN delivery or accounting'
    for provider in ('google','minimax','openrouter'):
        count=(prior_content_blocks or {}).get(provider,0)+sum(r['provider']==provider and r['outcome']=='provider_content_block' for r in results)
        if count>=3:return 'three_provider_content_blocks:'+provider
    for provider in ('google','minimax','openrouter'):
        count=(prior_transport_unknowns or {}).get(provider,0)+sum(r['provider']==provider and r['outcome']=='transport_unknown' for r in results)
        if count>=3:return 'three_transport_unknowns:'+provider
    for provider in ('google','minimax'):
        completed=completed_review_slots(results,provider)
        if sum(r['residual_failure'] for r in completed[-50:])>=5:
            return 'five_residual_failures_latest_50_completed_slots:'+provider
    for provider in ('google','minimax','openrouter'):
        stream=[r for r in results if r['provider']==provider]
        if len(stream)>=3 and all(r['transport_error'] for r in stream[-3:]):return 'three_consecutive_transport_errors:'+provider
    if sum(r['cost'] or 0 for r in results)>forecast_micro*3//2:return 'estimated_spend_above_1_5_forecast'
    return None
