"""Distinct continuation of exactly eleven verified-unsent original reviews.

The closed unit and all25 inherited tables remain byte/logically preserved.
A new append-only unit records the owner cap increase to$100 and retains the
entire old$5 unknown-charge hold; no historical authority row is rewritten.
Original payloads, identities, settings and scoring are unchanged. No resume.
"""
from contextlib import contextmanager
from datetime import datetime, timezone
from decimal import Decimal
import fcntl, hashlib, json, math, os, shutil, sqlite3, time
from pathlib import Path
from . import finer_clarification_panel_v3 as prep
from . import finer_clarification_panel_v3 as response
from . import finer_clarification_runtime_v3 as parent
from copy import deepcopy

ROOT=prep.ROOT
CANONICAL=ROOT/'work/compact-prospective-authority-v1/authority.sqlite'
BASE_BYTE_SHA='41da84d3d4bb3ec5927f3e8d14742edebf43579c11e3fd9b9fc9b7c05d91749b'
BASE_LOGICAL_SHA='311a92b407cd1ecdaadb80b50f9578f8b8629625ffdcd225fe5d4e8ba63e842d'
LEGACY=ROOT/'work/partner-beta-project-ledger-v3/aggregate.sqlite'
LEGACY_SHA='044072447b4440ff69311f75ac906c5fdc02089eb7d71d9a8d234f3aa5967f66'
UNIT='finer-unsent-v1'
VERSION='finer-unsent-same-authority-v1'
BASE_TABLES=parent.BASE_TABLES+parent.NEW_TABLES
NEW_TABLES=('cr_finer_unsent_v1_units','cr_finer_unsent_v1_requests','cr_finer_unsent_v1_audit')
require,sha=prep.require,prep.sha
def encoded(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def file_sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def stamp(text):
    d=datetime.fromisoformat(text.replace('Z','+00:00'));require(d.tzinfo is not None,'Timezone required');return d.timestamp()


def base_identity(db):
    def normal(v):return {'bytes_sha256':hashlib.sha256(v).hexdigest()} if isinstance(v,bytes) else v
    value={t:[[normal(v) for v in r] for r in db.execute('SELECT * FROM '+t+' ORDER BY 1')] for t in BASE_TABLES}
    return sha(value)


PROPOSAL='data/proposals/finer_unsent_v1.json'
PROPOSAL_SHA='562532b36f8e104ef3efebf83d213f14d053a3f4d760327c15354e1ff09617fd'


def source_pins():
    pins=parent.source_pins()
    for name in (PROPOSAL,'benchmark/partner_beta/finer_unsent_runtime_v1.py',
        'scripts/run_finer_unsent_v1.py','benchmark/partner_beta/finer_unsent_analysis_v1.py',
        'work/finer-unsent-v1/DESIGN.md','work/finer-clarification-v3/UNSENT_INVENTORY.json',
        'data/projections/finer_clarification_v3_closeout.json',
        'work/compact-prospective-authority-v1/finer-clarification-v3-closeout.json'):
        pins[name]=file_sha(ROOT/name)
    return dict(sorted(pins.items()))


def verify_sources(pins):
    require(pins==source_pins(),'Code or prepared sources changed')
    require(file_sha(LEGACY)==LEGACY_SHA,'Retired legacy ledger changed')


def proposal():
    require(file_sha(ROOT/PROPOSAL)==PROPOSAL_SHA,'Prepared continuation changed')
    return json.loads((ROOT/PROPOSAL).read_text())


POLICY={**parent.POLICY,'order':'original_slots21_through31_only_no_refill',
        'original_unknown20_excluded':True,'carry_full_parent_hold_as_unknown':True}


def rows():
    out=parent.rows()[21:]
    require(len(out)==11 and [r['original_slot'] for r in out]==list(range(21,32)), 'Only original unsent positions')
    require(sum(x['quote_micro'] for x in out)<=2000000,'Finite reservation exceeded')
    require([{k:r[k] for k in ('id','logical','semantic','payload_sha256','original_slot')} for r in out]==proposal()['requests'],'Frozen continuation inventory changed')
    return out


def permits_next(value,row,status,raw,complete):
    # The frozen decoder's result is never altered. Only batch stop policy differs.
    if not complete or status!=200 or not value.get('accounting') or value['accounting']['state']!='consistent_conservative_estimate':return False
    if value['state']=='accepted':return not value['stop']
    if value['state']!='rejected' or value.get('review_error')!='provider_or_review_contract_rejected':return False
    try:
        data=prep.strict_json(raw,2097152)
        require(data.get('model')==row['model'],'Wrong completed model')
        response.original_wire._text(row['judge'],data) # must be a complete, supported response
    except (ValueError,TypeError,KeyError,UnicodeError,RecursionError):return False
    return True


def make_manifest(now, prices, approval, *, simulation):
    """Pure construction; no DB is admitted by this function."""
    require(type(now) in (int,float) and math.isfinite(now),'Finite time required')
    require(prices['rates']=={'google':['0.75','3.75'],'minimax':['0.45','1.80']},'Price scope differs')
    require(prices['source_urls']==['https://aistudio.google.com/docs/pricing#gemini-3.8-flash',
        'https://platform.minimax.io/docs/pricing/overview'],'Published price sources required')
    observed,expiry=stamp(prices['observed_at']),stamp(prices['expires_at'])
    require(0<expiry-observed<=86400 and observed<=now and now+7200<=expiry,'Full two-hour price window required')
    require(approval['unit']==UNIT and approval['proposal_sha256']==PROPOSAL_SHA and approval['parent_closed_sha256']==BASE_LOGICAL_SHA and approval['panel_sha256']==prep.SOURCE_SHA
        and approval['maximum_calls']==11 and approval['policy']==POLICY and approval['envelope_micro']==2000000
        and approval['cap_micro']==100000000 and approval['no_retry_or_resume'] is True
        and approval['allow_public_materials'] is True and approval['accepted_uncertain_delivery'] is True
        and approval['carry_parent_full_hold_micro']==5000000 and approval['original_slots']==list(range(21,32))
        and approval['exclude_original_timeout_slot']==20,
        'Exact bounded approval required')
    require(approval['simulation_only'] is simulation,'Simulation and live authority cannot mix')
    require(stamp(approval['approved_at'])<=now<now+7200<=stamp(approval['expires_at']),'Full approval window required')
    require(bool(approval.get('owner_message_reference')),'Owner approval evidence required')
    return {'version':VERSION,'unit':UNIT,'panel_sha256':prep.SOURCE_SHA,'proposal_sha256':PROPOSAL_SHA,'rows_sha256':sha(rows()),
            'base_logical_sha256':BASE_LOGICAL_SHA,'base_byte_sha256':BASE_BYTE_SHA,
            'envelope_micro':2000000,'cap_micro':100000000,'base_retained_micro':49820000,'protected_parent_unknown_hold_micro':5000000,'previous_cap_micro':50000000,
            'maximum_calls':11,'started_not_before':now,'admission_latest':min(expiry,stamp(approval['expires_at']))-7200,
            'prices':prices,'approval':approval,'sources':source_pins(),'simulation_only':simulation,
            'window_seconds':7200,'request_timeout_seconds':POLICY['timeout_seconds'],'prospective_policy':POLICY,'response_max_bytes':2097152,
            'automatic_successor':False,'retries':0,'resume':False,'refill':False}


def disposable_copy(directory):
    """Explicit native rehearsal copy, never an active accounting authority."""
    directory=Path(directory).resolve();directory.mkdir(parents=True,exist_ok=False)
    require(file_sha(CANONICAL)==BASE_BYTE_SHA,'Canonical baseline changed')
    require(not any(Path(str(CANONICAL)+suffix).exists() for suffix in ('-wal','-journal')),'Writer journal present')
    target=directory/'rehearsal.sqlite';shutil.copyfile(CANONICAL,target)
    require(file_sha(target)==BASE_BYTE_SHA==file_sha(CANONICAL),'Copy changed during read')
    (directory/'REHEARSAL_ONLY.json').write_text(encoded({'simulation_only':True,'source_sha256':BASE_BYTE_SHA,'path':str(target)}))
    return target


@contextmanager
def lease(path):
    fd=os.open(Path(path).parent/'writer.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);yield
    finally:os.close(fd)


class Store:
    def __init__(self,path,manifest,*,simulation=True):
        self.path=Path(path).resolve();self.m=manifest;self.simulation=simulation
        self.schedule=rows();require(manifest['simulation_only'] is simulation,'Wrong execution lane')
        require(manifest==make_manifest(manifest['started_not_before'],manifest['prices'],manifest['approval'],simulation=simulation),'Manifest scope or sources differ')
        self.guard_path()

    def guard_path(self):
        require(self.path.is_file() and self.path.stat().st_nlink==1,'Existing non-hardlinked authority required')
        if self.simulation:
            require(self.path!=CANONICAL.resolve() and not os.path.samefile(self.path,CANONICAL),'Rehearsal cannot access real authority')
            marker=json.loads((self.path.parent/'REHEARSAL_ONLY.json').read_text())
            require(marker=={'simulation_only':True,'source_sha256':BASE_BYTE_SHA,'path':str(self.path)},'Unmarked rehearsal copy')
        else:
            require(self.path==CANONICAL.resolve(),'Only sole canonical authority may admit live work')
            require(self.m['approval']['simulation_only'] is False,'Real owner approval required')

    @contextmanager
    def tx(self):
        self.guard_path()
        db=sqlite3.connect(self.path.as_uri()+'?mode=rw',uri=True,timeout=.1,isolation_level=None);db.row_factory=sqlite3.Row
        try:
            db.execute('PRAGMA synchronous=FULL');db.execute('PRAGMA trusted_schema=OFF');db.execute('BEGIN IMMEDIATE')
            require(base_identity(db)==BASE_LOGICAL_SHA,'Inherited closed state changed')
            require(sha(self.schedule)==self.m['rows_sha256'] and self.m['panel_sha256']==prep.SOURCE_SHA,'Schedule differs')
            tables={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            require(tables in (set(BASE_TABLES),set(BASE_TABLES+NEW_TABLES)),'Foreign/partial accounting extension')
            if set(NEW_TABLES)<=tables:self.validate(db)
            yield db
            db.commit()
        except BaseException:
            if db.in_transaction:db.rollback()
            raise
        finally:db.close()

    def validate(self,db):
        unit=db.execute('SELECT * FROM cr_finer_unsent_v1_units').fetchall()
        require(len(unit)==1 and unit[0]['id']==UNIT and json.loads(unit[0]['manifest'])==self.m,'Installed unit differs')
        records=db.execute('SELECT * FROM cr_finer_unsent_v1_requests ORDER BY slot').fetchall()
        require(len(records)==11,'Request inventory changed')
        for i,(record,expected) in enumerate(zip(records,self.schedule)):
            require(record['slot']==i and record['id']==expected['id'] and json.loads(record['request'])==expected,'Request identity drift')
        by_id={r['id']:r for r in records}
        events=list(db.execute('SELECT seq,event,prev,digest FROM cr_finer_unsent_v1_audit ORDER BY seq'))
        prev=BASE_LOGICAL_SHA;states={r['id']:'unsent' for r in self.schedule};captures={};results={}
        unit_state='ready';held=2000000;started=None;deadline=None;reason=None
        for i,e in enumerate(events,1):
            require(e['seq']==i and e['prev']==prev and e['digest']==sha({'seq':i,'event':json.loads(e['event']),'prev':prev}),'Extension audit changed')
            prev=e['digest']
            event=json.loads(e['event']);kind=event['kind'];rid=event.get('id')
            require(event['simulation_only'] is self.simulation,'Audit lane changed')
            if kind=='admitted':
                require(i==1 and event['manifest_sha256']==sha(self.m),'Admission binding changed')
                require((event['new_hold_micro'],event['total_retained_micro'],event['prior_cap_micro'],event['new_cap_micro'],event['protected_parent_unknown_hold_micro'])==(2000000,51820000,50000000,100000000,5000000),'Cap increase or carried unknown hold changed')
            elif kind=='started':
                require(unit_state=='ready','Repeated start');unit_state='running';started=event['at'];deadline=event['deadline']
                require(deadline==started+7200,'Window changed')
            elif kind=='intent':
                require(unit_state=='running' and all(s in ('unsent','accepted','rejected') for s in states.values()) and all(permits_next(json.loads(by_id[k]['result']),json.loads(by_id[k]['request'])['row'],by_id[k]['http_status'],bytes(by_id[k]['raw']),bool(by_id[k]['complete'])) for k,v in states.items() if v in ('accepted','rejected')),'Invalid intent transition')
                require(rid==next(r['id'] for r in self.schedule if states[r['id']]=='unsent'),'Audit request order changed');states[rid]='intent'
            elif kind=='dispatch_boundary':require(states[rid]=='intent','Duplicate dispatch');states[rid]='dispatched'
            elif kind=='captured':require(states[rid]=='dispatched','Invalid capture');states[rid]='captured';captures[rid]=event
            elif kind=='settled':
                require(states[rid]=='captured' and event['state'] in ('accepted','rejected'),'Invalid settlement')
                states[rid]=event['state'];results[rid]=event['result_sha256'];held=event['held_micro']
            elif kind=='unknown':require(states[rid] in ('intent','dispatched'),'Invalid uncertainty transition');states[rid]='unknown'
            elif kind=='not_dispatched':require(states[rid]=='intent','Already dispatched');states[rid]='not_dispatched'
            elif kind=='stopped':unit_state='stopped';reason=event['reason']
            elif kind=='closed':
                require(unit_state in ('running','stopped') and not set(states.values())&{'intent','dispatched','captured'},'Incomplete closure')
                unit_state='closed';reason=event['reason']
            else:raise ValueError('Unknown audit event')
        require(bool(events),'Missing admission audit')
        require((unit[0]['state'],unit[0]['held_micro'],unit[0]['started'],unit[0]['deadline'],unit[0]['reason'])==(unit_state,held,started,deadline,reason),'Unit/audit state differs')
        for record in records:
            rid=record['id'];require(record['state']==states[rid],'Request/audit state differs')
            if rid in captures:
                c=captures[rid];require(record['raw'] is not None and hashlib.sha256(bytes(record['raw'])).hexdigest()==c['raw_sha256'] and record['http_status']==c['http_status'] and bool(record['complete'])==c['complete'],'Capture/audit differs')
            else:require(record['raw'] is None,'Unjournaled capture')
            if rid in results:require(record['result'] is not None and sha(json.loads(record['result']))==results[rid],'Result/audit differs')
            else:require(record['result'] is None,'Unjournaled result')
        self.exclusions(db)

    def exclusions(self,db):
        # Full inherited-table hash is also checked in every transaction.
        parent_manifest=json.loads(db.execute('SELECT manifest FROM cr_finer_v3_units').fetchone()[0])
        require(parent_manifest['simulation_only'] is False,'Only the actual closed parent may continue')
        # The parent replay was verified before freezing this inherited25-table
        # identity. Every transaction binds that full identity; never reopen it.
        old=db.execute('SELECT state,held_micro,reason FROM cr_finer_v3_units').fetchone()
        require(tuple(old)==('closed',5000000,'uncertain_execution'),'Parent unknown hold/state changed')
        old_records=list(db.execute('SELECT * FROM cr_finer_v3_requests ORDER BY slot'))
        require(len(old_records)==32 and old_records[20]['state']=='unknown' and old_records[20]['error']=='TimeoutError','Original timeout must remain unknown')
        require(self.schedule==rows(),'Only exact frozen original unsent identities permitted')
        inventory=json.loads((ROOT/'work/finer-clarification-v3/UNSENT_INVENTORY.json').read_text())
        require(inventory['never_dispatched_count']==11 and inventory['authority_sha256']==BASE_BYTE_SHA,'Verified inventory changed')
        events=[json.loads(x[0]) for x in db.execute('SELECT event FROM cr_finer_v3_audit')]
        for r in self.schedule:
            original=old_records[r['original_slot']]
            require(original['state']=='unsent' and all(original[k] is None for k in ('raw','http_status','complete','result','error')),'Original position consumed or uncertain')
            require(json.loads(original['request'])==r and original['id']==r['id'],'Original request bytes/identity changed')
            require(not any(e.get('id')==r['id'] for e in events),'Original intent or dispatch exists')
        authority=json.loads(db.execute('SELECT data FROM authority WHERE id=1').fetchone()[0])
        for field in ('id','logical','semantic','payload_sha256'):
            blocked=set(authority['exclusions'][field]);blocked.update(x[0] for x in db.execute('SELECT '+field+' FROM requests'))
            for table in ('cr_broader_requests','cr_broader_unsent_requests','cr_broader_remaining_requests','cr_balanced_controls_requests','cr_generalization_requests','cr_category_v2_requests'):
                blocked.update(json.loads(x[0])[field] for x in db.execute('SELECT request FROM '+table+' WHERE request IS NOT NULL'))
            blocked.update(json.loads(x['request'])[field] for x in old_records[:21])
            proposed=[x[field] for x in self.schedule]
            require(len(set(proposed))==11 and not set(proposed)&blocked,'Consumed/uncertain identity: '+field)

    def event(self,db,kind,**details):
        last=db.execute('SELECT seq,digest FROM cr_finer_unsent_v1_audit ORDER BY seq DESC LIMIT 1').fetchone()
        seq=last['seq']+1 if last else 1;prev=last['digest'] if last else BASE_LOGICAL_SHA
        value={'kind':kind,'simulation_only':self.simulation,**details}
        db.execute('INSERT INTO cr_finer_unsent_v1_audit VALUES(?,?,?,?)',(seq,encoded(value),prev,sha({'seq':seq,'event':value,'prev':prev})))

    def admit(self,now):
        verify_sources(self.m['sources'])
        require(self.m['started_not_before']<=now<=self.m['admission_latest'],'Admission/evidence window expired')
        # All original source captures and the finite semantic screen are checked
        # before the sole atomic installation transaction; payloads remain pinned.
        audit=json.loads((ROOT/'work/broader-development-preparation-v1/SOURCE_AUDIT.json').read_text())
        for n,h in audit['source_sha256'].items():require(file_sha(ROOT/n)==h,'Original source changed')
        screen=json.loads((ROOT/'work/finer-clarification-v3/EXCLUSION_SCREEN.json').read_text())
        for n,h in screen['source_sha256'].items():require(file_sha(ROOT/n)==h,'Screened historical source changed')
        with self.tx() as db:
            require(not db.execute("SELECT 1 FROM sqlite_master WHERE name='cr_finer_unsent_v1_units'").fetchone(),'Consumed unit; no second admission')
            require(db.execute('SELECT state FROM run WHERE id=1').fetchone()[0]=='closed','Original unit must stay closed')
            a=json.loads(db.execute('SELECT data FROM authority WHERE id=1').fetchone()[0])
            require(a['retained_micro']+a['envelope_micro']+db.execute('SELECT held_micro FROM cr_broader_units').fetchone()[0]+db.execute('SELECT held_micro FROM cr_broader_unsent_units').fetchone()[0]+db.execute('SELECT held_micro FROM cr_broader_remaining_units').fetchone()[0]+db.execute('SELECT held_micro FROM cr_balanced_controls_units').fetchone()[0]+db.execute('SELECT held_micro FROM cr_generalization_units').fetchone()[0]+db.execute('SELECT held_micro FROM cr_category_v2_units').fetchone()[0]+db.execute('SELECT held_micro FROM cr_finer_v3_units').fetchone()[0]==49820000 and a['cap_micro']==50000000,'Allowance changed')
            require(49820000+2000000<=self.m['cap_micro']==100000000,'Allowance cap at risk');self.exclusions(db)
            db.execute('CREATE TABLE cr_finer_unsent_v1_units(id TEXT PRIMARY KEY,manifest TEXT NOT NULL,state TEXT NOT NULL,started REAL,deadline REAL,held_micro INTEGER NOT NULL,reason TEXT)')
            db.execute('CREATE TABLE cr_finer_unsent_v1_requests(id TEXT PRIMARY KEY,slot INTEGER UNIQUE,request TEXT NOT NULL,state TEXT NOT NULL,raw BLOB,http_status INTEGER,complete INTEGER,result TEXT,error TEXT)')
            db.execute('CREATE TABLE cr_finer_unsent_v1_audit(seq INTEGER PRIMARY KEY,event TEXT NOT NULL,prev TEXT NOT NULL,digest TEXT NOT NULL)')
            db.execute('INSERT INTO cr_finer_unsent_v1_units VALUES(?,?,?,NULL,NULL,?,NULL)',(UNIT,encoded(self.m),'ready',2000000))
            for i,r in enumerate(self.schedule):db.execute('INSERT INTO cr_finer_unsent_v1_requests VALUES(?,?,?,?,NULL,NULL,NULL,NULL,NULL)',(r['id'],i,encoded(r),'unsent'))
            self.event(db,'admitted',manifest_sha256=sha(self.m),new_hold_micro=2000000,total_retained_micro=51820000,prior_cap_micro=50000000,new_cap_micro=100000000,protected_parent_unknown_hold_micro=5000000)

    def start(self,now):
        verify_sources(self.m['sources'])
        with self.tx() as db:
            unit=db.execute('SELECT * FROM cr_finer_unsent_v1_units').fetchone()
            require(unit['state']=='ready','Consumed execution; no resume')
            require(self.m['started_not_before']<=now<=self.m['admission_latest'],'Full execution window expired')
            deadline=now+7200
            db.execute("UPDATE cr_finer_unsent_v1_units SET state='running',started=?,deadline=?",(now,deadline))
            self.event(db,'started',at=now,deadline=deadline)

    def stop(self,db,reason):
        db.execute("UPDATE cr_finer_unsent_v1_units SET state='stopped',reason=?",(reason,));self.event(db,'stopped',reason=reason)

    def intent(self,position,now):
        verify_sources(self.m['sources'])
        with self.tx() as db:
            unit=db.execute('SELECT * FROM cr_finer_unsent_v1_units').fetchone()
            if unit['state']=='stopped':return None
            require(unit['state']=='running','Not running')
            if now>=min(unit['deadline'],stamp(self.m['prices']['expires_at']),stamp(self.m['approval']['expires_at'])):
                self.stop(db,'time_or_evidence_cutoff');return None
            if 49820000+unit['held_micro']>=100000000:
                self.stop(db,'allowance_threshold');return None
            require(not db.execute("SELECT 1 FROM cr_finer_unsent_v1_requests WHERE state NOT IN ('accepted','rejected','unsent')").fetchone(),'Unresolved request prevents continuation')
            for prior in db.execute("SELECT * FROM cr_finer_unsent_v1_requests WHERE state IN ('accepted','rejected')"):
                require(permits_next(json.loads(prior['result']),json.loads(prior['request'])['row'],prior['http_status'],bytes(prior['raw']),bool(prior['complete'])),'Prior outcome prevents continuation')
            first=db.execute("SELECT * FROM cr_finer_unsent_v1_requests WHERE state='unsent' ORDER BY slot LIMIT 1").fetchone()
            require(first is not None and first['slot']==position,'Order or consumed request')
            db.execute("UPDATE cr_finer_unsent_v1_requests SET state='intent' WHERE id=?",(first['id'],));self.event(db,'intent',id=first['id'],at=now)
            return json.loads(first['request'])

    def mark_dispatch(self,rid,now):
        verify_sources(self.m['sources'])
        with self.tx() as db:
            unit=db.execute('SELECT * FROM cr_finer_unsent_v1_units').fetchone();require(unit['state']=='running','Not running')
            require(db.execute('SELECT state FROM cr_finer_unsent_v1_requests WHERE id=?',(rid,)).fetchone()[0]=='intent','No unconsumed intent')
            if now>=min(unit['deadline'],stamp(self.m['prices']['expires_at']),stamp(self.m['approval']['expires_at'])):
                db.execute("UPDATE cr_finer_unsent_v1_requests SET state='not_dispatched',error='pre_send_cutoff' WHERE id=?",(rid,))
                self.event(db,'not_dispatched',id=rid,reason='pre_send_cutoff');self.stop(db,'pre_send_cutoff');return False
            db.execute("UPDATE cr_finer_unsent_v1_requests SET state='dispatched' WHERE id=?",(rid,));self.event(db,'dispatch_boundary',id=rid,at=now)
            return True

    def capture(self,rid,status,raw,complete):
        require(type(status) is int and type(raw) is bytes and len(raw)<=2097153 and type(complete) is bool,'Capture shape')
        with self.tx() as db:
            require(db.execute('SELECT state FROM cr_finer_unsent_v1_requests WHERE id=?',(rid,)).fetchone()[0]=='dispatched','No dispatch boundary')
            db.execute("UPDATE cr_finer_unsent_v1_requests SET state='captured',raw=?,http_status=?,complete=? WHERE id=?",(raw,status,int(complete),rid))
            self.event(db,'captured',id=rid,http_status=status,raw_sha256=hashlib.sha256(raw).hexdigest(),complete=complete)

    def settle(self,rid):
        with self.tx() as db:
            record=db.execute('SELECT * FROM cr_finer_unsent_v1_requests WHERE id=?',(rid,)).fetchone();require(record['state']=='captured','No committed capture')
            request=json.loads(record['request']);value=response.evaluate(request['row'],record['http_status'],bytes(record['raw']))
            if not record['complete']:
                value.update(state='rejected',review=None,component_result=None,stop=True,review_error='incomplete_capture')
            db.execute('UPDATE cr_finer_unsent_v1_requests SET state=?,result=? WHERE id=?',(value['state'],encoded(value),rid))
            totals=0
            for rec in db.execute('SELECT request,state,result FROM cr_finer_unsent_v1_requests'):
                r=json.loads(rec['result']) if rec['result'] else None
                totals+=(r['accounting']['estimate_micro'] if r and r.get('accounting') else
                         json.loads(rec['request'])['quote_micro'] if rec['state'] not in ('unsent',) else 0)
            held=max(2000000,totals);db.execute('UPDATE cr_finer_unsent_v1_units SET held_micro=?',(held,))
            self.event(db,'settled',id=rid,result_sha256=sha(value),state=value['state'],held_micro=held)
            if not permits_next(value,request['row'],record['http_status'],bytes(record['raw']),bool(record['complete'])) or held>2000000 or 49820000+held>=100000000:self.stop(db,'response_accounting_or_exposure_stop')
            return value

    def interrupt(self,rid,reason):
        with self.tx() as db:
            record=db.execute('SELECT state FROM cr_finer_unsent_v1_requests WHERE id=?',(rid,)).fetchone()
            require(record and record['state'] in ('intent','dispatched'),'No uncertain boundary')
            db.execute("UPDATE cr_finer_unsent_v1_requests SET state='unknown',error=? WHERE id=?",(reason,rid))
            self.event(db,'unknown',id=rid,reason=reason);self.stop(db,'uncertain_execution')

    def close(self):
        with self.tx() as db:
            unit=db.execute('SELECT * FROM cr_finer_unsent_v1_units').fetchone();require(unit['state'] in ('running','stopped'),'Not closable')
            require(not db.execute("SELECT 1 FROM cr_finer_unsent_v1_requests WHERE state IN ('intent','dispatched','captured')").fetchone(),'Unresolved committed state; read-only audit required')
            remaining=db.execute("SELECT count(*) FROM cr_finer_unsent_v1_requests WHERE state='unsent'").fetchone()[0]
            reason=unit['reason'] or ('planned_scope_complete' if remaining==0 else 'operator_stop')
            db.execute("UPDATE cr_finer_unsent_v1_units SET state='closed',reason=?",(reason,));self.event(db,'closed',reason=reason,unsent=remaining)


def execute(store,transport,clock=time.time,hook=lambda event,request:None,*,admit=False,monotonic=time.monotonic):
    """Sole driver, one pass. A crash never creates a restart entitlement."""
    with lease(store.path):
        if admit:store.admit(clock())
        started=clock();elapsed_start=monotonic();store.start(started)
        # A backwards wall-clock adjustment cannot lengthen this execution.
        def bounded_now():return max(clock(),started+max(0,monotonic()-elapsed_start))
        for i in range(11):
            request=store.intent(i,bounded_now())
            if request is None:break
            hook('after_intent',request)
            try:
                if not store.mark_dispatch(request['id'],bounded_now()):break
                hook('after_dispatch',request)
                status,raw,complete=transport(request)
            except Exception as exc:
                store.interrupt(request['id'],type(exc).__name__);break
            store.capture(request['id'],status,raw,complete);hook('after_capture',request)
            result=store.settle(request['id']);hook('after_settle',request)
            if not permits_next(result,request['row'],status,raw,complete):break
        store.close()
    return replay(store.path)


def replay(path):
    """Read-only saved state. Does not imply process liveness or close a unit."""
    p=Path(path).resolve()
    with sqlite3.connect(p.as_uri()+'?mode=ro',uri=True) as db:
        db.row_factory=sqlite3.Row;db.execute('BEGIN')
        require(base_identity(db)==BASE_LOGICAL_SHA,'Inherited state changed')
        unit=db.execute('SELECT * FROM cr_finer_unsent_v1_units').fetchone();require(unit is not None,'No admitted unit')
        m=json.loads(unit['manifest']);store=Store(p,m,simulation=m['simulation_only']);store.validate(db)
        records=list(db.execute('SELECT * FROM cr_finer_unsent_v1_requests ORDER BY slot'));counts={s:0 for s in ('unsent','not_dispatched','intent','dispatched','captured','accepted','rejected','unknown')}
        out=[];equal=True;known=0;unclassified=0
        for r in records:
            counts[r['state']]+=1;result=json.loads(r['result']) if r['result'] else None
            if result:
                expected=response.evaluate(json.loads(r['request'])['row'],r['http_status'],bytes(r['raw']))
                if not r['complete']:expected.update(state='rejected',review=None,component_result=None,stop=True,review_error='incomplete_capture')
                equal &= result==expected
                if result.get('accounting'):known+=result['accounting']['estimate_micro']
                else:unclassified+=1
            elif r['state'] not in ('unsent','not_dispatched'):unclassified+=1
            row=json.loads(r['request'])['row'];component=result.get('component_result') if result else None
            out.append({'slot':r['slot'],'original_slot':row['position'],'sample_id':row['sample_id'],'judge':row['model'],'language':row['language'],'state':r['state'],
                        'level':component['level'] if component else None,'grading_state':component['state'] if component else None})
        require(equal,'Stored result differs from saved-byte replay')
        return {'unit':UNIT,'state':unit['state'],'stop_reason':unit['reason'],'simulation_only':m['simulation_only'],
            'planned':11,'counts':counts,'results':out,'result_equality':equal,'source_identity_preserved':True,
            'final_verification':unit['state']=='closed' and not any(counts[s] for s in ('intent','dispatched','captured')),
            'known_conservative_estimate_usd':str(Decimal(known)/1000000),'unclassified_charge_requests':unclassified,
            'unit_retained_usd':str(Decimal(unit['held_micro'])/1000000),'total_retained_usd':str(Decimal(49820000+unit['held_micro'])/1000000),
            'remaining_usd':str(Decimal(100000000-49820000-unit['held_micro'])/1000000),'actual_charges_unknown':True,'cap_usd':'100.00','inherited_retained_usd':'49.82','protected_parent_unknown_hold_usd':'5.00','original_timeout_slot_excluded':20,
            'allowance_at_risk':49820000+unit['held_micro']>=100000000,
            'historical_scores_changed':False,'category_score':None,'canonical_score':None,'not_liveness_evidence':True}
