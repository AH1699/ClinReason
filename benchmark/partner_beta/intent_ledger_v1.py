"""Anchored project overlay with intent-wide identity, budgets and recovery caps.

Mutable admission currently permits only isolated temporary mock ledgers. The
same intent/unit/claim interfaces are used by the public transport controller.
"""
from contextlib import contextmanager
from datetime import timedelta
from pathlib import Path
import json
import os
import sqlite3

from . import gated_policy_v1 as p
from .budget import require,sha,encoded,ticks,dollars,CAP,safe,utc


class Registry:
    def __init__(self,path,runtime=None):
        self.runtime=runtime
        if runtime is not None:runtime.admit();runtime.storage_path(path)
        self.path=safe(path);require(self.path.exists(),'Registry absent; never auto-reset')
        with self.connection() as db:self.anchor=json.loads(db.execute("SELECT value FROM meta WHERE key='anchor'").fetchone()[0])
        p.guard_anchor(self.anchor)
        self.bundle=p.shared.runner.panel()

    @classmethod
    def create(cls,path,runtime):
        runtime.admit();path=runtime.storage_path(path);anchor=p.anchors()
        require(path.parent.is_dir(),'Temporary project directory missing')
        fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
        with sqlite3.connect(path) as db:
            db.executescript('''CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
                CREATE TABLE intents(id TEXT PRIMARY KEY,measurement TEXT UNIQUE NOT NULL,manifest TEXT NOT NULL);
                CREATE TABLE units(id TEXT PRIMARY KEY,intent TEXT NOT NULL,data TEXT NOT NULL);
                CREATE TABLE requests(id TEXT PRIMARY KEY,logical TEXT NOT NULL,attempt INTEGER NOT NULL,
                    intent TEXT NOT NULL,unit TEXT NOT NULL,data TEXT NOT NULL,UNIQUE(logical,attempt));
                CREATE TABLE banned(id TEXT PRIMARY KEY);
                CREATE TABLE events(seq INTEGER PRIMARY KEY,at TEXT,action TEXT,details TEXT,prev TEXT,hash TEXT);''')
            db.executemany('INSERT INTO meta VALUES (?,?)',[('anchor',encoded(anchor)),('anchor_sha256',sha(anchor)),('halted','false'),('runtime_mode',runtime.mode)])
            db.executemany('INSERT INTO banned VALUES (?)',[(x,) for x in anchor['blocked']])
        return cls(path,runtime)

    @contextmanager
    def connection(self,write=False):
        if write:
            require(self.runtime is not None,'Read-only registry');self.runtime.admit();self.runtime.storage_path(self.path)
        safe(self.path)
        db=sqlite3.connect(self.path.as_uri()+('?mode=rw' if write else '?mode=ro'),uri=True,timeout=10)
        db.row_factory=sqlite3.Row
        try:
            db.execute('PRAGMA trusted_schema=OFF')
            if write:db.execute('PRAGMA synchronous=FULL');db.execute('BEGIN IMMEDIATE')
            else:db.execute('BEGIN')
            yield db
            if write:db.commit()
        except BaseException:db.rollback();raise
        finally:db.close()

    def guard(self,db,active=False):
        meta=dict(db.execute('SELECT key,value FROM meta'))
        require(meta['anchor_sha256']==sha(self.anchor) and json.loads(meta['anchor'])==self.anchor,'Baseline/anchor tampered')
        if self.runtime is not None:require(meta['runtime_mode']==self.runtime.mode,'Real/mock registry mode mismatch')
        require([r[0] for r in db.execute('SELECT id FROM banned ORDER BY id')]==self.anchor['blocked'],'Consumed history omitted')
        self.audit_state(db)
        if active:require(meta['halted']=='false','Uncertain/excess liability: all new admission halted')
        return meta

    @staticmethod
    def audit_state(db):
        """Reject altered commitments BEFORE a later admission, not just at replay."""
        previous='genesis';claims={};units={};intents={};halted=False;sent=set()
        for row in db.execute('SELECT * FROM events ORDER BY seq'):
            e=dict(row);h=e.pop('hash');require(e['prev']==previous and sha(e)==h,'Event chain changed');previous=h
            d=json.loads(e['details'])
            if 'request_id' in d:claims[d['request_id']]=d['request_sha256']
            if 'unit' in d:units[d['unit']['id']]=d['unit']
            if e['action']=='intent_frozen':intents[d['id']]=d['manifest_sha256']
            if e['action']=='halted':halted=True
            if e['action']=='dispatch_intent':
                require(d['request_id'] not in sent,'Duplicate dispatch event');sent.add(d['request_id'])
        actual={}
        for row in db.execute('SELECT * FROM requests'):
            r=json.loads(row['data']);require(all(r[k]==row[k] for k in ('id','logical','attempt','intent','unit')),'SQL claim changed')
            actual[r['id']]=sha(r)
        require(actual==claims,'Commitment/result changed before admission')
        require(units=={r['id']:json.loads(r['data']) for r in db.execute('SELECT * FROM units')},'Unit state changed')
        require(intents=={r['id']:sha(json.loads(r['manifest'])) for r in db.execute('SELECT * FROM intents')},'Intent changed')
        require(halted==(db.execute("SELECT value FROM meta WHERE key='halted'").fetchone()[0]=='true'),'Halt state changed')

    @staticmethod
    def events(db,action,details):
        last=db.execute('SELECT seq,hash FROM events ORDER BY seq DESC LIMIT 1').fetchone()
        v={'seq':last['seq']+1 if last else 1,'at':utc(),'action':action,'details':encoded(details),'prev':last['hash'] if last else 'genesis'}
        db.execute('INSERT INTO events VALUES (?,?,?,?,?,?)',(*v.values(),sha(v)))

    @staticmethod
    def requests(db):return [json.loads(r[0]) for r in db.execute('SELECT data FROM requests ORDER BY rowid')]

    def update(self,db,r,action):
        db.execute('UPDATE requests SET data=? WHERE id=?',(encoded(r),r['id']))
        self.events(db,action,{'request_id':r['id'],'request_sha256':sha(r)})

    def halt(self,db,reason):
        db.execute("UPDATE meta SET value='true' WHERE key='halted'")
        self.events(db,'halted',{'reason':reason})

    def intent(self,config):
        self.runtime.admit();p.guard_anchor(self.anchor);m=p.manifest(config,self.anchor,self.runtime.clock())
        return self.bind_exact_intent(m)

    def bind_exact_intent(self,m):
        self.runtime.admit(m);require(m['anchor_sha256']==sha(self.anchor),'Intent anchor binding')
        iid=sha({'measurement':m['measurement_sha256']})
        with self.connection(True) as db:
            self.guard(db,True)
            require(not db.execute('SELECT 1 FROM intents WHERE id=? OR measurement=?',(iid,m['measurement_sha256'])).fetchone(),'Intent already exists; use its unsent inventory without resetting it')
            db.execute('INSERT INTO intents VALUES (?,?,?)',(iid,m['measurement_sha256'],encoded(m)))
            self.events(db,'intent_frozen',{'id':iid,'manifest_sha256':sha(m)})
        return iid

    def bind_authorized_intent(self):
        """Production registration interface; the empty trust registry denies now."""
        self.runtime.admit();require(self.runtime.mode!='mock_http','Not a production intent')
        m=p.PRODUCTION_INTENTS[self.runtime.intent_digest]['manifest'];self.runtime.admit(m)
        return self.bind_exact_intent(m)

    def get_manifest(self,iid,db=None):
        if db is None:
            with self.connection() as conn:return self.get_manifest(iid,conn)
        row=db.execute('SELECT manifest FROM intents WHERE id=?',(iid,)).fetchone();require(row is not None,'Unknown intent')
        return json.loads(row[0])

    def start_unit(self,iid,uid):
        self.runtime.admit();require(type(uid) is str and uid and len(uid)<=100,'Unit ID required')
        with self.connection(True) as db:
            self.guard(db,True);m=self.get_manifest(iid,db);self.runtime.admit(m)
            reqs=self.requests(db)
            require(not any(r['state'] in ('reserved','dispatched','unknown') for r in reqs),'Pending or abandoned claim; no new unit')
            require(not any(json.loads(r[0])['state']=='active' for r in db.execute('SELECT data FROM units')),'Another unit active')
            cfg=m['operator_config'];at=self.runtime.clock()
            unit={'id':uid,'intent':iid,'started_at':at.isoformat(),'deadline':min(at+timedelta(seconds=cfg['unit_seconds']),p.timestamp(m['deadline']),p.timestamp(m['prices']['expires_at'])).isoformat(),
                  'cap_usd':cfg['unit_cap_usd'],'max_calls':cfg['unit_max_calls'],'state':'active','reason':None}
            db.execute('INSERT INTO units VALUES (?,?,?)',(uid,iid,encoded(unit)))
            self.events(db,'unit_opened',{'unit':unit})
        return unit

    def close_unit(self,uid,reason):
        with self.connection(True) as db:
            self.guard(db)
            row=db.execute('SELECT data FROM units WHERE id=?',(uid,)).fetchone();require(row is not None,'Unit absent')
            u=json.loads(row[0]);require(u['state']=='active','Closed unit cannot reopen')
            u.update(state='closed',reason=reason)
            db.execute('UPDATE units SET data=? WHERE id=?',(encoded(u),uid));self.events(db,'unit_closed',{'unit':u})

    def context(self,m,slot,db):
        row=m['rows'][slot];answers={};accepted={}
        for r in self.requests(db):
            if r['state']=='accepted':accepted[r['job_id']]=r
        require(all(x in accepted for x in row['dependencies']),'Unmet stage dependency')
        for stage in p.shared.runner.STAGES:
            job=f"candidate__{row['cell_id']}__{stage}"
            if job in accepted:answers[stage]=accepted[job]['value']['text']
        return p.shared.context(m,self.bundle,row,answers)

    def next_slot(self,iid):
        with self.connection() as db:
            m=self.get_manifest(iid,db);rows=[r for r in self.requests(db) if r['intent']==iid]
            for slot in range(len(m['rows'])):
                found=[r for r in rows if r['slot']==slot]
                if any(r['state']=='accepted' for r in found):continue
                if not found:return slot,0
                if len(found)==1 and found[0]['state']=='malformed' and found[0]['recoverable']:return slot,1
                raise ValueError('Consumed or uncertain slot is not unsent inventory')
            return None

    def reserve(self,iid,uid,slot,attempt,ctx):
        self.runtime.admit();p.guard_anchor(self.anchor)
        with self.connection(True) as db:
            self.guard(db,True);m=self.get_manifest(iid,db);self.runtime.admit(m)
            require(type(slot) is int and 0<=slot<272 and type(attempt) is int and attempt in (0,1),'Invalid logical attempt')
            row=m['rows'][slot];logical=p.logical_id(row['id']);rid=sha({'logical':logical,'attempt':attempt})
            require(not db.execute('SELECT 1 FROM banned WHERE id IN (?,?)',(logical,rid)).fetchone(),'Historical completed/uncertain identity blocked')
            require(not db.execute('SELECT 1 FROM requests WHERE id=?',(rid,)).fetchone(),'Physical identity permanently consumed')
            require(ctx==self.context(m,slot,db),'Exact payload/config/catalog binding failed')
            allrows=self.requests(db);prior=[r for r in allrows if r['intent']==iid]
            require(not any(r['state'] in ('reserved','dispatched','unknown') for r in allrows),'Pending liability blocks new requests')
            require(all(any(r['slot']==s and r['state']=='accepted' for r in prior) for s in range(slot)),'Original order required')
            same=[r for r in allrows if r['logical']==logical]
            if attempt:
                require(row['kind']=='judge_first' and len(same)==1 and same[0]['attempt']==0 and same[0]['state']=='malformed'
                        and same[0]['recoverable'] and same[0]['context']==ctx and same[0]['intent']==iid,'Only linked byte-identical malformed judge recovery')
                require(sum(r['attempt'] for r in prior)<6,'Whole-intent recovery ceiling')
                require(not any(r['slot']==slot-1 and r['attempt']==0 and r['state']=='malformed' for r in prior),'Repeated consecutive malformed judgments')
            else:require(not same,'Logical request consumed even under another intent/unit')
            ur=db.execute('SELECT data FROM units WHERE id=? AND intent=?',(uid,iid)).fetchone();require(ur is not None,'Unit binding absent')
            unit=json.loads(ur[0]);require(unit['state']=='active','Unit closed')
            require(self.runtime.clock()+timedelta(seconds=p.request_limits(m,row)['timeout_seconds'])<p.timestamp(unit['deadline']),'Unit deadline risk')
            q=p.quote(m,row,ctx);amount=ticks(q['maximum_usd']);own=[r for r in prior if r['unit']==uid]
            require(len(prior)<m['operator_config']['intent_max_calls'] and len(own)<unit['max_calls'],'Intent/unit request ceiling')
            require(sum(r['exposure'] for r in own)+amount<=ticks(unit['cap_usd']),'Unit budget ceiling')
            require(sum(r['exposure'] for r in prior)+amount<=ticks(m['operator_config']['intent_cap_usd']),'Whole-intent budget ceiling')
            require(p.BASE+sum(r['exposure'] for r in allrows)+amount<=CAP,'Cumulative project budget ceiling')
            r={'id':rid,'logical':logical,'attempt':attempt,'intent':iid,'unit':uid,'slot':slot,'job_id':row['id'],
               'context':ctx,'quote':q,'state':'reserved','exposure':amount,'estimate':None,'recoverable':False,
               'linked':same[0]['id'] if attempt else None,'value':None,'capture':None,'billing':None,'failure':None}
            db.execute('INSERT INTO requests VALUES (?,?,?,?,?,?)',(rid,logical,attempt,iid,uid,encoded(r)))
            self.events(db,'reserved',{'request_id':rid,'request_sha256':sha(r)})
        return rid

    def dispatch(self,rid):
        with self.connection(True) as db:
            self.guard(db,True);r=self.get_request(rid,db);m=self.get_manifest(r['intent'],db);self.runtime.admit(m)
            unit=json.loads(db.execute('SELECT data FROM units WHERE id=?',(r['unit'],)).fetchone()[0])
            require(r['state']=='reserved' and unit['state']=='active','Dispatch already consumed or unit closed')
            require(self.runtime.clock()+timedelta(seconds=p.request_limits(m,m['rows'][r['slot']])['timeout_seconds'])<p.timestamp(unit['deadline']),'Deadline before socket')
            r['state']='dispatched';self.update(db,r,'dispatch_intent')

    def get_request(self,rid,db):
        row=db.execute('SELECT data FROM requests WHERE id=?',(rid,)).fetchone();require(row is not None,'Request absent')
        return json.loads(row[0])

    def uncertain(self,rid,reason,capture=None):
        with self.connection(True) as db:
            self.guard(db);r=self.get_request(rid,db)
            require(r['state'] in ('reserved','dispatched'),'Completed/uncertain request cannot be rewritten')
            r.update(state='unknown',failure=reason,capture=capture);self.update(db,r,'uncertainty_retained');self.halt(db,reason)

    def not_sent(self,rid,reason='pre_send_credential_or_config'):
        with self.connection(True) as db:
            self.guard(db);r=self.get_request(rid,db);require(r['state']=='reserved','Pre-send classification requires no dispatch intent')
            require(reason in ('pre_send_credential_or_config','pre_send_deadline_or_dispatch_guard'),'Known pre-send classification required')
            r.update(state='not_sent',failure=reason,capture=None)
            self.update(db,r,'known_not_sent_claim_retained');self.halt(db,reason)

    def complete(self,rid,response,capture):
        with self.connection(True) as db:
            self.guard(db);r=self.get_request(rid,db);require(r['state']=='dispatched','Only first completed response')
            m=self.get_manifest(r['intent'],db);row=m['rows'][r['slot']]
            value,bill,failure,recoverable=p.evaluate(m,row,r['context'],response)
            amount=r['exposure'] if bill is None else ticks(bill['estimated_reserved_usd'])
            if bill is None or bill['unexpected']:amount=max(r['exposure'],amount)
            state='accepted' if value is not None else ('malformed' if recoverable else 'rejected')
            r.update(state=state,value=value,billing=bill,failure=failure,recoverable=recoverable,capture=capture,
                     exposure=amount,estimate=None if bill is None else ticks(bill['token_estimate_usd']))
            self.update(db,r,'usage_accounted_not_invoice')
            if bill is None or bill['unexpected'] or state=='rejected' or state=='malformed' and r['attempt']==1:
                self.halt(db,'uncertain_cost_or_nonrecoverable_response')
        return r

    def mark_abandoned(self,uid):
        # Explicit offline diagnostic: retain liability and identity; never resume.
        with self.connection() as db:ids=[r['id'] for r in self.requests(db) if r['unit']==uid and r['state'] in ('reserved','dispatched')]
        for rid in ids:self.uncertain(rid,'abandoned_reservation_or_dispatch')
        return ids

    def snapshot(self):
        with self.connection() as db:
            meta=self.guard(db);requests=self.requests(db);previous='genesis';hashes={};units={};intents={};halted=False;sent=[]
            for row in db.execute('SELECT * FROM events ORDER BY seq'):
                e=dict(row);h=e.pop('hash');require(e['prev']==previous and sha(e)==h,'Event chain changed');previous=h
                d=json.loads(e['details'])
                if 'request_id' in d:hashes[d['request_id']]=d['request_sha256']
                if 'unit' in d:units[d['unit']['id']]=d['unit']
                if e['action']=='intent_frozen':intents[d['id']]=d['manifest_sha256']
                if e['action']=='halted':halted=True
                if e['action']=='dispatch_intent':sent.append(d['request_id'])
            require(len(sent)==len(set(sent)) and hashes=={r['id']:sha(r) for r in requests},'Identity or request state changed')
            require(units=={r['id']:json.loads(r['data']) for r in db.execute('SELECT * FROM units')},'Unit record changed')
            require(intents=={r['id']:sha(json.loads(r['manifest'])) for r in db.execute('SELECT * FROM intents')},'Intent record changed')
            require(halted==(meta['halted']=='true'),'Halt state changed')
            for row in db.execute('SELECT * FROM requests'):
                r=json.loads(row['data']);require(all(r[k]==row[k] for k in ('id','logical','attempt','intent','unit')),'SQL identity binding changed')
            amount=sum(r['exposure'] for r in requests)
            return {'fixture_only':meta['runtime_mode']=='mock_http','baseline_usd':dollars(p.BASE),'real_remaining_usd':dollars(CAP-p.BASE),
                    'simulated_additional_exposure_usd':dollars(amount),'simulated_combined_exposure_usd':dollars(p.BASE+amount),
                    'simulated_remaining_usd':dollars(max(0,CAP-p.BASE-amount)),
                    'available_for_new_dispatch_usd':dollars(0 if halted else max(0,CAP-p.BASE-amount)),
                    'halted':halted,'cap_exceeded':p.BASE+amount>CAP,'requests':requests,'units':units,'intents':intents,
                    'dispatches':len(sent),'dispatch_ids':sent,'journal_tail':previous,'historical_banned_count':len(self.anchor['blocked'])}
