"""One prospective unit appended to the sole compact authority.

All existing tables remain unchanged. Rehearsal uses marked disposable copies;
live access additionally requires an exact, externally approved launch packet.
This module itself has no HTTP or credential reader and no resume operation.
"""
from contextlib import contextmanager
from datetime import datetime, timezone
from decimal import Decimal
import fcntl, hashlib, json, math, os, shutil, sqlite3, time
from pathlib import Path
from . import broader_preparation as prep
from . import broader_response as response

ROOT=prep.ROOT
CANONICAL=ROOT/'work/compact-prospective-authority-v1/authority.sqlite'
BASE_BYTE_SHA='5a227272f06d9ba86d406c2b643f00bec89b778ddf84179b15d0db8227e33d3d'
BASE_LOGICAL_SHA='ae492a9a91cf530046ebedb643c1fd6fedddee8442350a2f8337f3740a0c13cc'
LEGACY=ROOT/'work/partner-beta-project-ledger-v3/aggregate.sqlite'
LEGACY_SHA='044072447b4440ff69311f75ac906c5fdc02089eb7d71d9a8d234f3aa5967f66'
UNIT='broader-development-fixed24-v1'
VERSION='broader-single-authority-extension-v1'
BASE_TABLES=('authority','run','requests','audit')
NEW_TABLES=('cr_broader_units','cr_broader_requests','cr_broader_audit')
require,sha=prep.require,prep.sha
def encoded(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def file_sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def stamp(text):
    d=datetime.fromisoformat(text.replace('Z','+00:00'));require(d.tzinfo is not None,'Timezone required');return d.timestamp()


def base_identity(db):
    def normal(v):return {'bytes_sha256':hashlib.sha256(v).hexdigest()} if isinstance(v,bytes) else v
    value={t:[[normal(v) for v in r] for r in db.execute('SELECT * FROM '+t+' ORDER BY 1')] for t in BASE_TABLES}
    return sha(value)


def source_pins():
    names={prep.SOURCE,prep.CONTRASTS_SOURCE,
        'benchmark/partner_beta/broader_preparation.py','benchmark/partner_beta/broader_response.py',
        'benchmark/partner_beta/broader_runtime.py','benchmark/partner_beta/broader_transport.py',
        'scripts/run_broader_development.py','benchmark/partner_beta/adapter.py','benchmark/partner_beta/budget.py',
        'benchmark/partner_beta/semantic_quote_provider_v3.py','benchmark/partner_beta/semantic_quote_contract_v2.py',
        'benchmark/partner_beta/anchored_components_v1.py','benchmark/partner_beta/anchored_components_v2.py',
        'benchmark/local_settings.py','config/finer_anchor_criteria_v1.json','data/audit/finer_anchor_pilot_v1_manifest.json',
        'work/broader-development-preparation-v1/SOURCE_AUDIT.json',
        'work/broader-development-preparation-v1/EXCLUSION_SCREEN.json',
        'work/broader-development-preparation-v1/PLANNED_PAYLOADS.json'}
    return {n:file_sha(ROOT/n) for n in sorted(names)}


def verify_sources(pins):
    require(pins==source_pins(),'Code or prepared sources changed')
    require(file_sha(LEGACY)==LEGACY_SHA,'Retired legacy ledger changed')


def rows():
    plan=prep.load();out=[]
    for r in plan['planned_reviews']:
        sample=next(s for s in plan['samples'] if s['sample_id']==r['sample_id'])
        logical=sha({'criterion':r['criterion_id'],'answer':sample['answer']['sha256'],
                     'context':sample['context_sha256'],'judge':r['model']})
        semantic=sha({'task':'existing_criterion_component_observation','target':r['semantic_target_sha256'],'judge':r['model']})
        body=prep.compose(sample,r['judge']);require(sha(body)==r['payload_sha256'],'Frozen wire changed')
        out.append({'id':sha({'logical':logical,'semantic':semantic}),'logical':logical,'semantic':semantic,
                    'payload_sha256':r['payload_sha256'],'row':r,'payload':body,
                    'quote_micro':int(Decimal(r['quote']['conservative_reservation_scenario_usd'])*1000000)})
    require(len(out)==24 and sum(r['quote_micro'] for r in out)<=4700000,'Fixed scope/envelope changed')
    return out


def make_manifest(now, prices, approval, *, simulation):
    """Pure construction; no DB is admitted by this function."""
    require(type(now) in (int,float) and math.isfinite(now),'Finite time required')
    require(prices['rates']=={'google':['0.75','3.75'],'minimax':['0.45','1.80']},'Price scope differs')
    require(prices['source_urls']==['https://aistudio.google.com/docs/pricing#gemini-3.8-flash',
        'https://platform.minimax.io/docs/pricing/overview'],'Published price sources required')
    observed,expiry=stamp(prices['observed_at']),stamp(prices['expires_at'])
    require(0<expiry-observed<=86400 and observed<=now and now+7200<=expiry,'Full two-hour price window required')
    require(approval['unit']==UNIT and approval['panel_sha256']==prep.SOURCE_SHA
        and approval['maximum_calls']==24 and approval['envelope_micro']==4700000
        and approval['cap_micro']==50000000 and approval['no_retry_or_resume'] is True
        and approval['allow_public_materials'] is True and approval['accepted_uncertain_delivery'] is True,
        'Exact bounded approval required')
    require(approval['simulation_only'] is simulation,'Simulation and live authority cannot mix')
    require(stamp(approval['approved_at'])<=now<now+7200<=stamp(approval['expires_at']),'Full approval window required')
    require(bool(approval.get('owner_message_reference')),'Owner approval evidence required')
    return {'version':VERSION,'unit':UNIT,'panel_sha256':prep.SOURCE_SHA,'rows_sha256':sha(rows()),
            'base_logical_sha256':BASE_LOGICAL_SHA,'base_byte_sha256':BASE_BYTE_SHA,
            'envelope_micro':4700000,'cap_micro':50000000,'base_retained_micro':8520000,
            'maximum_calls':24,'started_not_before':now,'admission_latest':min(expiry,stamp(approval['expires_at']))-7200,
            'prices':prices,'approval':approval,'sources':source_pins(),'simulation_only':simulation,
            'window_seconds':7200,'request_timeout_seconds':240,'response_max_bytes':2097152,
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
        unit=db.execute('SELECT * FROM cr_broader_units').fetchall()
        require(len(unit)==1 and unit[0]['id']==UNIT and json.loads(unit[0]['manifest'])==self.m,'Installed unit differs')
        records=db.execute('SELECT * FROM cr_broader_requests ORDER BY slot').fetchall()
        require(len(records)==24,'Request inventory changed')
        for i,(record,expected) in enumerate(zip(records,self.schedule)):
            require(record['slot']==i and record['id']==expected['id'] and json.loads(record['request'])==expected,'Request identity drift')
        events=list(db.execute('SELECT seq,event,prev,digest FROM cr_broader_audit ORDER BY seq'))
        prev=BASE_LOGICAL_SHA;states={r['id']:'unsent' for r in self.schedule};captures={};results={}
        unit_state='ready';held=4700000;started=None;deadline=None;reason=None
        for i,e in enumerate(events,1):
            require(e['seq']==i and e['prev']==prev and e['digest']==sha({'seq':i,'event':json.loads(e['event']),'prev':prev}),'Extension audit changed')
            prev=e['digest']
            event=json.loads(e['event']);kind=event['kind'];rid=event.get('id')
            require(event['simulation_only'] is self.simulation,'Audit lane changed')
            if kind=='admitted':require(i==1 and event['manifest_sha256']==sha(self.m),'Admission binding changed')
            elif kind=='started':
                require(unit_state=='ready','Repeated start');unit_state='running';started=event['at'];deadline=event['deadline']
                require(deadline==started+7200,'Window changed')
            elif kind=='intent':
                require(unit_state=='running' and all(s in ('unsent','accepted') for s in states.values()),'Invalid intent transition')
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
        authority=json.loads(db.execute('SELECT data FROM authority WHERE id=1').fetchone()[0])
        for field in ('id','logical','semantic','payload_sha256'):
            blocked=set(authority['exclusions'][field]);blocked.update(r[0] for r in db.execute('SELECT '+field+' FROM requests'))
            proposed=[r[field] for r in self.schedule]
            require(len(set(proposed))==24 and not set(proposed)&blocked,'Duplicate or inherited exclusion: '+field)
        screen=json.loads((ROOT/'work/broader-development-preparation-v1/EXCLUSION_SCREEN.json').read_text())
        require(screen['same_answer_target_matches']==[] and screen['new_payload_matches']==0,'Semantic preparation exclusion')
        require(file_sha(ROOT/'data/audit/real_history_protocol_lookup_v1_requests.json')==screen['registry_sha256'],'History registry changed')

    def event(self,db,kind,**details):
        last=db.execute('SELECT seq,digest FROM cr_broader_audit ORDER BY seq DESC LIMIT 1').fetchone()
        seq=last['seq']+1 if last else 1;prev=last['digest'] if last else BASE_LOGICAL_SHA
        value={'kind':kind,'simulation_only':self.simulation,**details}
        db.execute('INSERT INTO cr_broader_audit VALUES(?,?,?,?)',(seq,encoded(value),prev,sha({'seq':seq,'event':value,'prev':prev})))

    def admit(self,now):
        verify_sources(self.m['sources'])
        require(self.m['started_not_before']<=now<=self.m['admission_latest'],'Admission/evidence window expired')
        # All original source captures and the finite semantic screen are checked
        # before the sole atomic installation transaction; payloads remain pinned.
        audit=json.loads((ROOT/'work/broader-development-preparation-v1/SOURCE_AUDIT.json').read_text())
        for n,h in audit['source_sha256'].items():require(file_sha(ROOT/n)==h,'Original source changed')
        with self.tx() as db:
            require(not db.execute("SELECT 1 FROM sqlite_master WHERE name='cr_broader_units'").fetchone(),'Consumed unit; no second admission')
            require(db.execute('SELECT state FROM run WHERE id=1').fetchone()[0]=='closed','Original unit must stay closed')
            a=json.loads(db.execute('SELECT data FROM authority WHERE id=1').fetchone()[0])
            require(a['retained_micro']+a['envelope_micro']==8520000 and a['cap_micro']==50000000,'Allowance changed')
            require(8520000+4700000<=a['cap_micro'],'Allowance cap at risk');self.exclusions(db)
            db.execute('CREATE TABLE cr_broader_units(id TEXT PRIMARY KEY,manifest TEXT NOT NULL,state TEXT NOT NULL,started REAL,deadline REAL,held_micro INTEGER NOT NULL,reason TEXT)')
            db.execute('CREATE TABLE cr_broader_requests(id TEXT PRIMARY KEY,slot INTEGER UNIQUE,request TEXT NOT NULL,state TEXT NOT NULL,raw BLOB,http_status INTEGER,complete INTEGER,result TEXT,error TEXT)')
            db.execute('CREATE TABLE cr_broader_audit(seq INTEGER PRIMARY KEY,event TEXT NOT NULL,prev TEXT NOT NULL,digest TEXT NOT NULL)')
            db.execute('INSERT INTO cr_broader_units VALUES(?,?,?,NULL,NULL,?,NULL)',(UNIT,encoded(self.m),'ready',4700000))
            for i,r in enumerate(self.schedule):db.execute('INSERT INTO cr_broader_requests VALUES(?,?,?,?,NULL,NULL,NULL,NULL,NULL)',(r['id'],i,encoded(r),'unsent'))
            self.event(db,'admitted',manifest_sha256=sha(self.m),new_hold_micro=4700000,total_retained_micro=13220000)

    def start(self,now):
        verify_sources(self.m['sources'])
        with self.tx() as db:
            unit=db.execute('SELECT * FROM cr_broader_units').fetchone()
            require(unit['state']=='ready','Consumed execution; no resume')
            require(self.m['started_not_before']<=now<=self.m['admission_latest'],'Full execution window expired')
            deadline=now+7200
            db.execute("UPDATE cr_broader_units SET state='running',started=?,deadline=?",(now,deadline))
            self.event(db,'started',at=now,deadline=deadline)

    def stop(self,db,reason):
        db.execute("UPDATE cr_broader_units SET state='stopped',reason=?",(reason,));self.event(db,'stopped',reason=reason)

    def intent(self,position,now):
        verify_sources(self.m['sources'])
        with self.tx() as db:
            unit=db.execute('SELECT * FROM cr_broader_units').fetchone();require(unit['state']=='running','Not running')
            if now>=min(unit['deadline'],stamp(self.m['prices']['expires_at']),stamp(self.m['approval']['expires_at'])):
                self.stop(db,'time_or_evidence_cutoff');return None
            if 8520000+unit['held_micro']>=50000000:
                self.stop(db,'allowance_threshold');return None
            require(not db.execute("SELECT 1 FROM cr_broader_requests WHERE state NOT IN ('accepted','unsent')").fetchone(),'Unresolved request prevents continuation')
            first=db.execute("SELECT * FROM cr_broader_requests WHERE state='unsent' ORDER BY slot LIMIT 1").fetchone()
            require(first is not None and first['slot']==position,'Order or consumed request')
            db.execute("UPDATE cr_broader_requests SET state='intent' WHERE id=?",(first['id'],));self.event(db,'intent',id=first['id'],at=now)
            return json.loads(first['request'])

    def mark_dispatch(self,rid,now):
        verify_sources(self.m['sources'])
        with self.tx() as db:
            unit=db.execute('SELECT * FROM cr_broader_units').fetchone();require(unit['state']=='running','Not running')
            require(db.execute('SELECT state FROM cr_broader_requests WHERE id=?',(rid,)).fetchone()[0]=='intent','No unconsumed intent')
            if now>=min(unit['deadline'],stamp(self.m['prices']['expires_at']),stamp(self.m['approval']['expires_at'])):
                db.execute("UPDATE cr_broader_requests SET state='not_dispatched',error='pre_send_cutoff' WHERE id=?",(rid,))
                self.event(db,'not_dispatched',id=rid,reason='pre_send_cutoff');self.stop(db,'pre_send_cutoff');return False
            db.execute("UPDATE cr_broader_requests SET state='dispatched' WHERE id=?",(rid,));self.event(db,'dispatch_boundary',id=rid,at=now)
            return True

    def capture(self,rid,status,raw,complete):
        require(type(status) is int and type(raw) is bytes and len(raw)<=2097153 and type(complete) is bool,'Capture shape')
        with self.tx() as db:
            require(db.execute('SELECT state FROM cr_broader_requests WHERE id=?',(rid,)).fetchone()[0]=='dispatched','No dispatch boundary')
            db.execute("UPDATE cr_broader_requests SET state='captured',raw=?,http_status=?,complete=? WHERE id=?",(raw,status,int(complete),rid))
            self.event(db,'captured',id=rid,http_status=status,raw_sha256=hashlib.sha256(raw).hexdigest(),complete=complete)

    def settle(self,rid):
        with self.tx() as db:
            record=db.execute('SELECT * FROM cr_broader_requests WHERE id=?',(rid,)).fetchone();require(record['state']=='captured','No committed capture')
            request=json.loads(record['request']);value=response.evaluate(request['row'],record['http_status'],bytes(record['raw']))
            if not record['complete']:
                value.update(state='rejected',review=None,component_result=None,stop=True,review_error='incomplete_capture')
            db.execute('UPDATE cr_broader_requests SET state=?,result=? WHERE id=?',(value['state'],encoded(value),rid))
            totals=0
            for rec in db.execute('SELECT request,state,result FROM cr_broader_requests'):
                r=json.loads(rec['result']) if rec['result'] else None
                totals+=(r['accounting']['estimate_micro'] if r and r.get('accounting') else
                         json.loads(rec['request'])['quote_micro'] if rec['state'] not in ('unsent',) else 0)
            held=max(4700000,totals);db.execute('UPDATE cr_broader_units SET held_micro=?',(held,))
            self.event(db,'settled',id=rid,result_sha256=sha(value),state=value['state'],held_micro=held)
            if value['stop'] or held>4700000 or 8520000+held>=50000000:self.stop(db,'response_accounting_or_exposure_stop')
            return value

    def interrupt(self,rid,reason):
        with self.tx() as db:
            record=db.execute('SELECT state FROM cr_broader_requests WHERE id=?',(rid,)).fetchone()
            require(record and record['state'] in ('intent','dispatched'),'No uncertain boundary')
            db.execute("UPDATE cr_broader_requests SET state='unknown',error=? WHERE id=?",(reason,rid))
            self.event(db,'unknown',id=rid,reason=reason);self.stop(db,'uncertain_execution')

    def close(self):
        with self.tx() as db:
            unit=db.execute('SELECT * FROM cr_broader_units').fetchone();require(unit['state'] in ('running','stopped'),'Not closable')
            require(not db.execute("SELECT 1 FROM cr_broader_requests WHERE state IN ('intent','dispatched','captured')").fetchone(),'Unresolved committed state; read-only audit required')
            remaining=db.execute("SELECT count(*) FROM cr_broader_requests WHERE state='unsent'").fetchone()[0]
            reason=unit['reason'] or ('planned_scope_complete' if remaining==0 else 'operator_stop')
            db.execute("UPDATE cr_broader_units SET state='closed',reason=?",(reason,));self.event(db,'closed',reason=reason,unsent=remaining)


def execute(store,transport,clock=time.time,hook=lambda event,request:None,*,admit=False,monotonic=time.monotonic):
    """Sole driver, one pass. A crash never creates a restart entitlement."""
    with lease(store.path):
        if admit:store.admit(clock())
        started=clock();elapsed_start=monotonic();store.start(started)
        # A backwards wall-clock adjustment cannot lengthen this execution.
        def bounded_now():return max(clock(),started+max(0,monotonic()-elapsed_start))
        for i in range(24):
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
            if result['stop']:break
        store.close()
    return replay(store.path)


def replay(path):
    """Read-only saved state. Does not imply process liveness or close a unit."""
    p=Path(path).resolve()
    with sqlite3.connect(p.as_uri()+'?mode=ro',uri=True) as db:
        db.row_factory=sqlite3.Row;db.execute('BEGIN')
        require(base_identity(db)==BASE_LOGICAL_SHA,'Inherited state changed')
        unit=db.execute('SELECT * FROM cr_broader_units').fetchone();require(unit is not None,'No admitted unit')
        m=json.loads(unit['manifest']);store=Store(p,m,simulation=m['simulation_only']);store.validate(db)
        records=list(db.execute('SELECT * FROM cr_broader_requests ORDER BY slot'));counts={s:0 for s in ('unsent','not_dispatched','intent','dispatched','captured','accepted','rejected','unknown')}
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
            out.append({'slot':r['slot'],'sample_id':row['sample_id'],'judge':row['model'],'language':row['language'],'state':r['state'],
                        'level':component['level'] if component else None,'grading_state':component['state'] if component else None})
        require(equal,'Stored result differs from saved-byte replay')
        return {'unit':UNIT,'state':unit['state'],'stop_reason':unit['reason'],'simulation_only':m['simulation_only'],
            'planned':24,'counts':counts,'results':out,'result_equality':equal,'source_identity_preserved':True,
            'final_verification':unit['state']=='closed' and not any(counts[s] for s in ('intent','dispatched','captured')),
            'known_conservative_estimate_usd':str(Decimal(known)/1000000),'unclassified_charge_requests':unclassified,
            'unit_retained_usd':str(Decimal(unit['held_micro'])/1000000),'total_retained_usd':str(Decimal(8520000+unit['held_micro'])/1000000),
            'remaining_usd':str(Decimal(50000000-8520000-unit['held_micro'])/1000000),'actual_charges_unknown':True,
            'allowance_at_risk':8520000+unit['held_micro']>=50000000,
            'historical_scores_changed':False,'category_score':None,'canonical_score':None,'not_liveness_evidence':True}
