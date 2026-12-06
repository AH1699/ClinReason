"""Atomic fresh-epoch reservation/state primitive; no provider or launch API.

An executing adapter must hold lease() across the entire run (including network
waits). Native installation still requires a source-bound bounded ready packet.
Tests use disposable files; this module never modifies an inherited ledger.
"""
from contextlib import contextmanager,ExitStack
from pathlib import Path
import fcntl,hashlib,json,math,os,sqlite3,time
from .unified_scoring_design_v1 import require
from .unified_scoring_v1 import sha

FIELDS=('id','logical','semantic','payload_sha256')


class EpochStore:
    def __init__(self,path,authority,*,clock=time.time):
        self.path=Path(path);self.a=authority;self.clock=clock;self.owned=False;self.active_units=set();self.owner_pid=None

    def verify(self):
        require(self.a['simulation_only'] is True,'Native adapter is not installed; this primitive is for disposable proof only')
        require(self.a['fresh_cap_micro']==100000000 and self.a['prior_retained_micro']==67420000 and self.a['older_separate_liabilities_usd']=='81.253258','Exact epoch and protected liabilities')
        require(set(self.a['blocked'])==set(FIELDS),'Complete inherited identity classes')
        for path,digest in self.a['protected_files'].items():require(hashlib.sha256(Path(path).read_bytes()).hexdigest()==digest,'Inherited source drift')
        require(len(self.a['shared_lock_paths'])==2 and len(set(self.a['shared_lock_paths']))==2,'Canonical and legacy shared ownership locks required')

    @contextmanager
    def lease(self):
        require(not self.owned,'Already owning this run')
        with ExitStack() as stack:
            for path in sorted(self.a['shared_lock_paths']):
                f=stack.enter_context(open(path,'rb'));fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
            self.owned=True;self.owner_pid=os.getpid()
            try:self.verify();yield self
            finally:self.owned=False;self.active_units.clear();self.owner_pid=None

    def create(self):
        require(self.owned,'Exclusive shared lease required');self.verify()
        self.path.parent.mkdir(parents=True,exist_ok=True)
        fd=os.open(self.path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
        with sqlite3.connect(self.path) as db:
            db.execute('PRAGMA synchronous=FULL')
            db.executescript('''CREATE TABLE epoch(id INTEGER PRIMARY KEY CHECK(id=1), authority TEXT NOT NULL, blocked_reason TEXT);
            CREATE TABLE units(id TEXT PRIMARY KEY, spec TEXT NOT NULL, state TEXT NOT NULL, held INTEGER NOT NULL, known INTEGER NOT NULL, reason TEXT);
            CREATE TABLE requests(id TEXT PRIMARY KEY, unit TEXT NOT NULL, position INTEGER NOT NULL, logical TEXT UNIQUE NOT NULL, semantic TEXT UNIQUE NOT NULL, payload_sha256 TEXT UNIQUE NOT NULL, quote INTEGER NOT NULL, state TEXT NOT NULL, cost INTEGER, result_hash TEXT, UNIQUE(unit,position));
            CREATE TABLE events(seq INTEGER PRIMARY KEY, previous TEXT NOT NULL, body TEXT NOT NULL, digest TEXT NOT NULL);''')
            db.execute('INSERT INTO epoch VALUES(1,?,NULL)',(json.dumps(self.a,sort_keys=True),));db.commit()

    @contextmanager
    def transaction(self):
        require(self.owned and self.owner_pid==os.getpid(),'No action without exclusive whole-run ownership');self.verify()
        require(self.path.is_file(),'Installed epoch required')
        db=sqlite3.connect(self.path,timeout=0);db.row_factory=sqlite3.Row
        try:
            db.execute('PRAGMA synchronous=FULL');db.execute('BEGIN IMMEDIATE')
            require(json.loads(db.execute('SELECT authority FROM epoch').fetchone()[0])==self.a,'Authority changed')
            self.audit(db);yield db;db.commit()
        except BaseException:db.rollback();raise
        finally:db.close()

    def state(self,db):
        return {t:[dict(r) for r in db.execute('SELECT * FROM '+t+' ORDER BY 1')] for t in ('epoch','units','requests')}

    def event(self,db,kind):
        row=db.execute('SELECT digest FROM events ORDER BY seq DESC LIMIT 1').fetchone();previous=row[0] if row else '0'*64
        body=json.dumps({'kind':kind,'state':self.state(db)},sort_keys=True,separators=(',',':'));digest=sha({'previous':previous,'body':body})
        db.execute('INSERT INTO events(previous,body,digest) VALUES(?,?,?)',(previous,body,digest))

    def audit(self,db):
        previous='0'*64;last=None
        for row in db.execute('SELECT * FROM events ORDER BY seq'):
            require(row['previous']==previous and row['digest']==sha({'previous':previous,'body':row['body']}),'Audit chain mismatch');previous=row['digest'];last=json.loads(row['body'])
        if last:require(last['state']==self.state(db),'State differs from append-only audit')
        else:require(db.execute('SELECT count(*) FROM units').fetchone()[0]==0 and db.execute('SELECT count(*) FROM requests').fetchone()[0]==0,'Missing admission audit')

    def admit(self,spec,requests,*,before_commit=lambda:None):
        with self.transaction() as db:
            require(db.execute('SELECT blocked_reason FROM epoch').fetchone()[0] is None,'Epoch blocked by uncertainty/overrun')
            require(not db.execute("SELECT 1 FROM units WHERE state='running'").fetchone(),'A writer is active; no competing admission')
            require(type(spec['hold_micro']) is int and spec['hold_micro']>0 and requests and spec['maximum_calls']==len(requests),'Fixed bounded scope')
            now=self.clock()
            require(all(type(v) in (int,float) and math.isfinite(v) for v in (now,spec['deadline'],spec['evidence_expires_at'],spec['window_seconds'])),'Finite time/evidence bounds')
            require(0<spec['window_seconds']<=28800 and now<spec['deadline']<=spec['evidence_expires_at'] and spec['deadline']-now<=spec['window_seconds'],'Time/evidence bound')
            require(type(spec['plan_sha256']) is str and len(spec['plan_sha256'])==64,'Frozen plan required')
            require(spec['requests_sha256']==sha(requests),'Fixed request manifest changed')
            require(sum(r['quote_micro'] for r in requests)<=spec['hold_micro'] and all(type(r['quote_micro']) is int and r['quote_micro']>0 for r in requests),'All requests must fit full reservation')
            total=db.execute('SELECT COALESCE(sum(held),0) FROM units').fetchone()[0]
            require(total+spec['hold_micro']<=self.a['fresh_cap_micro'],'Fresh allowance exhausted; old unused balances do not roll over')
            for field in FIELDS:
                values=[r[field] for r in requests]
                require(all(type(v) is str and len(v)==64 and all(c in '0123456789abcdef' for c in v) for v in values),'Exact identity hashes required')
                require(len(set(values))==len(values) and not set(values)&set(self.a['blocked'][field]),'Consumed or uncertain inherited identity')
            db.execute('INSERT INTO units VALUES(?,?,?,?,?,NULL)',(spec['unit'],json.dumps(spec,sort_keys=True),'running',spec['hold_micro'],0))
            for i,r in enumerate(requests):
                db.execute('INSERT INTO requests VALUES(?,?,?,?,?,?,?,?,NULL,NULL)',(r['id'],spec['unit'],i,r['logical'],r['semantic'],r['payload_sha256'],r['quote_micro'],'pending'))
            self.event(db,'admitted');before_commit()
        self.active_units.add(spec['unit'])

    def _close(self,db,unit,reason):
        require(not db.execute("SELECT 1 FROM requests WHERE unit=? AND state='intent'",(unit,)).fetchone(),'Cannot close over an unresolved in-flight intent')
        db.execute("UPDATE requests SET state='not_dispatched' WHERE unit=? AND state='pending'",(unit,))
        db.execute("UPDATE units SET state='closed',reason=? WHERE id=?",(reason,unit))

    def claim(self,unit):
        require(unit in self.active_units,'No adoption/resume of a previous lease or process')
        with self.transaction() as db:
            u=db.execute('SELECT * FROM units WHERE id=?',(unit,)).fetchone();require(u and u['state']=='running','Closed/unknown unit cannot resume')
            require(not db.execute("SELECT 1 FROM requests WHERE unit=? AND state='intent'",(unit,)).fetchone(),'Existing delivery intent must never be resent')
            spec=json.loads(u['spec'])
            if self.clock()>=spec['deadline']:
                self._close(db,unit,'time_limit');self.event(db,'closed_at_time_limit');return None
            r=db.execute("SELECT * FROM requests WHERE unit=? AND state='pending' ORDER BY position LIMIT 1",(unit,)).fetchone()
            if not r:self._close(db,unit,'planned_scope_complete');self.event(db,'closed_complete');return None
            if u['known']+r['quote']>u['held']:
                self._close(db,unit,'next_quote_exceeds_remaining_reservation');self.event(db,'closed_before_quote_overrun');return None
            db.execute("UPDATE requests SET state='intent' WHERE id=?",(r['id'],));self.event(db,'intent_before_dispatch')
            return dict(r)

    def settle(self,request_id,outcome,cost_micro,result_hash,*,usage_consistent=True):
        with self.transaction() as db:
            r=db.execute('SELECT * FROM requests WHERE id=?',(request_id,)).fetchone();require(r and r['state']=='intent','Request consumed, not claimed, or uncertain; never settle twice')
            require(r['unit'] in self.active_units,'Only the admitting owner may settle this unit')
            require(outcome in ('accepted','rejected','unknown'),'Explicit outcome required')
            require(cost_micro is None or type(cost_micro) is int and cost_micro>=0,'Invalid accounting amount')
            unknown=outcome=='unknown' or not usage_consistent or cost_micro is None
            require(result_hash is None or type(result_hash) is str and len(result_hash)==64,'Saved result hash required')
            require(unknown or result_hash is not None,'Known settlement needs saved result')
            db.execute('UPDATE requests SET state=?,cost=?,result_hash=? WHERE id=?',('unknown' if unknown else outcome,cost_micro,result_hash,request_id))
            u=db.execute('SELECT * FROM units WHERE id=?',(r['unit'],)).fetchone()
            known=u['known']+((cost_micro or 0) if usage_consistent else 0)
            # Preserve a supplied uncertain amount conservatively without calling it a known estimate.
            held=max(u['held'],known,u['known']+(cost_micro or 0))
            db.execute('UPDATE units SET known=?,held=? WHERE id=?',(known,held,r['unit']))
            total=db.execute('SELECT sum(held) FROM units').fetchone()[0]
            reason='uncertain_delivery_or_accounting' if unknown else 'cost_exceeds_reserved_scenario' if held>u['held'] else None
            if total>self.a['fresh_cap_micro']:reason='recorded_exposure_exceeds_cap'
            if reason:
                db.execute('UPDATE epoch SET blocked_reason=?',(reason,));self._close(db,r['unit'],reason)
            self.event(db,'settled')

    def snapshot(self):
        with self.transaction() as db:
            state=self.state(db);held=sum(r['held'] for r in state['units'])
            return {'simulation_only':self.a['simulation_only'],'new_held_micro':held,'fresh_available_micro':self.a['fresh_cap_micro']-held,
                'prior_retained_micro':self.a['prior_retained_micro'],'older_separate_liabilities_usd':self.a['older_separate_liabilities_usd'],
                'actual_charges_unknown':True,'old_holds_released':False,'state':state,'audit_verified':True}
