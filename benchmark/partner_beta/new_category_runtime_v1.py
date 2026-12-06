"""One finite dependent category unit; append-only same authority, no resume."""
from contextlib import contextmanager
from datetime import datetime,timezone
from decimal import Decimal
import fcntl,hashlib,json,os,shutil,sqlite3,time
from pathlib import Path
from . import symptom_panel_runtime_v1 as parent,new_category_pilot_v1 as p
ROOT=p.ROOT;CANONICAL=parent.CANONICAL;LEGACY=parent.LEGACY;LEGACY_SHA=parent.LEGACY_SHA
UNIT='new-category-pilot-v1';TABLES=('cr_new_category_v1_units','cr_new_category_v1_requests','cr_new_category_v1_audit')
BASE_TABLES=parent.BASE_TABLES+parent.NEW_TABLES
BASE_SHA='8a3ae6d57bc7bd8606d3cd4be1cbb5e286ea52d0321751b749fbdf36a483ea22'
BASE_LOGICAL='70fa7452f6fd926348d931667af15642b84774592dc7023bd264ac7a5d550ed8'
BASE_HOLD=60420000;HOLD=3000000;CAP=100000000;WINDOW=7200
require=p.require;sha=p.sha;encoded=p.encoded;file_sha=parent.file_sha;stamp=parent.stamp
WORK=ROOT/'work/new-category-pilot-v1'

def base_identity(db):
    return sha({t:[[{'bytes_sha256':hashlib.sha256(v).hexdigest()} if isinstance(v,bytes) else v for v in row] for row in db.execute('SELECT * FROM '+t+' ORDER BY 1')] for t in BASE_TABLES})

def source_pins():
    pins=parent.source_pins()
    for name in (p.SOURCE,'benchmark/partner_beta/new_category_pilot_v1.py','benchmark/partner_beta/new_category_runtime_v1.py',
        'benchmark/partner_beta/new_category_transport_v1.py','benchmark/partner_beta/new_category_analysis_v1.py','scripts/run_new_category_pilot_v1.py',
        'benchmark/partner_beta/new_category_readiness_v1.py','data/proposals/new_category_readiness_v1.json',
        'tests/test_new_category_pilot_v1.py','tests/test_new_category_native_v1.py',
        'work/new-category-pilot-v1/DESIGN.md','work/new-category-pilot-v1/EXCLUSION_SCREEN.json',
        'work/new-category-pilot-v1/HISTORY_RECHECK.json','work/new-category-pilot-v1/BASELINE.json','work/new-category-pilot-v1/OWNER_AUTHORITY_CONTEXT.json'):
        pins[name]=file_sha(ROOT/name)
    return dict(sorted(pins.items()))

def verify_sources(pins):require(pins==source_pins() and file_sha(LEGACY)==LEGACY_SHA,'Frozen sources changed')

def make_manifest(now,prices,authority,simulation):
    require(type(now) in (float,int) and __import__('math').isfinite(now),'Invalid clock')
    require(prices['source_urls']==['https://aistudio.google.com/docs/pricing#gemini-3.8-flash','https://platform.minimax.io/docs/pricing/overview'],'Official prices required')
    require(prices['rates']=={'google':['0.75','3.75'],'minimax':['0.45','1.80']},'Price change')
    observed,expiry=stamp(prices['observed_at']),stamp(prices['expires_at'])
    require(0<expiry-observed<=86400 and observed<=now and now+WINDOW+600<=expiry,'Full price window unavailable')
    require(authority['unit']==UNIT and authority['source_sha256']==p.SOURCE_SHA and authority['maximum_calls']==24 and authority['hold_micro']==HOLD
        and authority['cap_micro']==CAP and authority['prior_holds_micro']==BASE_HOLD and authority['no_resend'] is True
        and authority['allow_public_materials'] is True and authority['simulation_only'] is simulation and authority['owner_message_reference'],'Bounded owner scope differs')
    require(stamp(authority['approved_at'])<=now and now+WINDOW+600<=stamp(authority['expires_at']),'Authority window unavailable')
    quotes=[p.quote(row) for row in p.schedule() if row['mode']=='numeric']
    require(sum(int(Decimal(x['conservative_reservation_scenario_usd'])*1000000) for x in quotes)<=HOLD and BASE_HOLD+HOLD<CAP,'Budget risk')
    return {'unit':UNIT,'version':p.VERSION,'source_sha256':p.SOURCE_SHA,'schedule':p.schedule(),'schedule_sha256':sha(p.schedule()),
        'base_sha256':BASE_SHA,'base_logical_sha256':BASE_LOGICAL,'simulation_only':simulation,'authority':authority,'prices':prices,
        'sources':source_pins(),'created_at':now,'admit_before':min(expiry,stamp(authority['expires_at']))-WINDOW-600,'hold_micro':HOLD,'cap_micro':CAP,'base_retained_micro':BASE_HOLD,'window_seconds':WINDOW}


def disposable_copy(directory):
    d=Path(directory).resolve();d.mkdir(parents=True,exist_ok=False)
    require(file_sha(CANONICAL)==BASE_SHA,'Baseline changed')
    require(not any(Path(str(CANONICAL)+s).exists() for s in ('-wal','-journal')),'Active authority journal')
    target=d/'rehearsal.sqlite';shutil.copyfile(CANONICAL,target)
    require(file_sha(target)==BASE_SHA==file_sha(CANONICAL),'Copy drift')
    (d/'REHEARSAL_ONLY.json').write_text(encoded({'source':BASE_SHA,'path':str(target),'simulation_only':True}));return target


class Store:
    def __init__(self,path,manifest):
        self.path=Path(path).resolve();self.m=manifest;self.sim=manifest['simulation_only'];self.rows=p.schedule()
        require(manifest==make_manifest(manifest['created_at'],manifest['prices'],manifest['authority'],self.sim),'Manifest differs')
        self.guard()
    def guard(self):
        require(self.path.is_file() and self.path.stat().st_nlink==1,'Existing single-link authority required')
        if self.sim:
            require(self.path!=CANONICAL.resolve() and not os.path.samefile(self.path,CANONICAL),'Simulation cannot touch authority')
            require(json.loads((self.path.parent/'REHEARSAL_ONLY.json').read_text())=={'source':BASE_SHA,'path':str(self.path),'simulation_only':True},'Rehearsal marker differs')
        else:require(self.path==CANONICAL.resolve(),'Sole live authority required')
    @contextmanager
    def tx(self):
        self.guard();verify_sources(self.m['sources'])
        require(self.rows==p.schedule()==self.m['schedule'] and sha(self.rows)==self.m['schedule_sha256'],'Fixed schedule changed')
        db=sqlite3.connect(self.path.as_uri()+'?mode=rw',uri=True,timeout=.1,isolation_level=None);db.row_factory=sqlite3.Row
        try:
            db.execute('PRAGMA synchronous=FULL');db.execute('PRAGMA trusted_schema=OFF');db.execute('BEGIN IMMEDIATE')
            require(base_identity(db)==BASE_LOGICAL,'Inherited state changed')
            tables={x[0] for x in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            require(tables in (set(BASE_TABLES),set(BASE_TABLES+TABLES)),'Foreign/partial accounting extension')
            if set(TABLES)<=tables:self.validate(db)
            yield db;db.commit()
        except BaseException:
            if db.in_transaction:db.rollback()
            raise
        finally:db.close()
    def unit_snapshot(self,db):
        value=dict(db.execute('SELECT * FROM cr_new_category_v1_units').fetchone());value['manifest']=sha(json.loads(value['manifest']));return value
    def row_snapshot(self,db,slot):
        r=dict(db.execute('SELECT * FROM cr_new_category_v1_requests WHERE slot=?',(slot,)).fetchone());r['raw']=hashlib.sha256(r['raw']).hexdigest() if r['raw'] is not None else None;return r
    def event(self,db,kind,slot=None,**details):
        last=db.execute('SELECT seq,digest FROM cr_new_category_v1_audit ORDER BY seq DESC LIMIT 1').fetchone();seq=last['seq']+1 if last else 1;prev=last['digest'] if last else BASE_LOGICAL
        ev={'kind':kind,'slot':slot,'details':details,'simulation_only':self.sim,'unit':self.unit_snapshot(db),'row':self.row_snapshot(db,slot) if slot is not None else None}
        db.execute('INSERT INTO cr_new_category_v1_audit VALUES(?,?,?,?)',(seq,encoded(ev),prev,sha({'seq':seq,'event':ev,'prev':prev})))
    def validate(self,db):
        units=db.execute('SELECT * FROM cr_new_category_v1_units').fetchall();require(len(units)==1 and units[0]['id']==UNIT and json.loads(units[0]['manifest'])==self.m,'Installed scope differs')
        records=list(db.execute('SELECT * FROM cr_new_category_v1_requests ORDER BY slot'));require(len(records)==24,'Task inventory drift')
        prev=BASE_LOGICAL;states={r['slot']:'unsent' for r in records};latest={};lastunit=None;started=False;closed=False
        transitions={'intent':('unsent','intent'),'dispatch':('intent','dispatched'),'capture':('dispatched','captured'),'settle':('captured',None),'unknown':('dispatched','unknown'),'skip':('unsent','skipped'),'no_dispatch':('intent','not_dispatched')}
        for index,e in enumerate(db.execute('SELECT * FROM cr_new_category_v1_audit ORDER BY seq'),1):
            v=json.loads(e['event']);require(e['seq']==index and e['prev']==prev and e['digest']==sha({'seq':index,'event':v,'prev':prev}) and v['simulation_only'] is self.sim and not closed,'Audit drift')
            prev=e['digest'];k=v['kind'];slot=v['slot'];lastunit=v['unit']
            if k=='admit':require(index==1 and lastunit['state']=='ready','Admission drift')
            elif k=='start':require(not started and lastunit['state']=='running','Repeated start');started=True
            elif k in transitions:
                before,after=transitions[k];require(started and states[slot]==before,'Invalid state transition')
                after=v['row']['state'] if k=='settle' else after
                if k=='settle':require(after in ('accepted','rejected'),'Invalid outcome')
                require(v['row']['state']==after,'Audit transition differs');states[slot]=after;latest[slot]=v['row']
            elif k=='stop':require(lastunit['state']=='stopped','Stop drift')
            elif k=='close':require(not set(states.values())&{'intent','dispatched','captured'} and lastunit['state']=='closed','Incomplete closure');closed=True
            else:raise ValueError('Unknown event')
        require(lastunit==self.unit_snapshot(db),'Unit state differs from audit')
        accepted={}
        for r,planned in zip(records,self.rows):
            require(r['slot']==planned['slot'] and r['id']==planned['id'] and json.loads(r['planned'])==planned and r['state']==states[r['slot']],'Task/audit drift')
            if r['slot'] in latest:require(self.row_snapshot(db,r['slot'])==latest[r['slot']],'Saved record differs from audit')
            else:require(all(r[k] is None for k in ('request','raw','status','complete','result','error')),'Unjournaled data')
            if r['request']:
                answer=None
                if planned['kind']=='review':
                    require(planned['parent_slot'] in accepted,'Missing bound candidate');answer=accepted[planned['parent_slot']]['answer']
                require(json.loads(r['request'])==p.request(planned,answer),'Dynamic request drift')
            if planned['kind']=='candidate' and r['state']=='accepted':accepted[r['slot']]=json.loads(r['result'])['data']
        require(units[0]['held_micro']>=HOLD,'Hold released')
        self.exclusions(db,records)
    def exclusions(self,db,records=()):
        screen=json.loads((WORK/'EXCLUSION_SCREEN.json').read_text())
        require(not screen['matching_history_records'] and not screen['candidate_prompt_matches'],'Old target screen failed')
        require(file_sha(ROOT/'data/audit/real_history_protocol_lookup_v1_requests.json')==screen['registry_sha256'],'Registry drift')
        authority=json.loads(db.execute('SELECT data FROM authority WHERE id=1').fetchone()[0])
        for field in ('id','logical','semantic','payload_sha256'):
            blocked=set(authority['exclusions'][field]);blocked.update(x[0] for x in db.execute('SELECT '+field+' FROM requests'))
            if field=='payload_sha256':blocked.update(screen['historical_payload_hashes'])
            if field=='semantic':blocked.update(screen['historical_semantic_hashes'])
            for table in BASE_TABLES:
                if table.startswith('cr_') and table.endswith('_requests'):blocked.update(json.loads(x[0])[field] for x in db.execute('SELECT request FROM '+table+' WHERE request IS NOT NULL'))
            actual=[json.loads(r['request'])[field] for r in records if r['request']]
            require(len(actual)==len(set(actual)) and not set(actual)&blocked,'Duplicate consumed request: '+field)
        require(db.execute('SELECT state FROM cr_finer_v3_requests WHERE slot=20').fetchone()[0]=='unknown' and db.execute('SELECT held_micro FROM cr_finer_v3_units').fetchone()[0]==5000000,'Original timeout and full hold protected')
        require(all(db.execute('SELECT state FROM '+t).fetchone()[0]=='closed' for t in BASE_TABLES if t.startswith('cr_') and t.endswith('_units')),'Prior unit open')
    def duplicate(self,db,request):
        screen=json.loads((WORK/'EXCLUSION_SCREEN.json').read_text())
        authority=json.loads(db.execute('SELECT data FROM authority WHERE id=1').fetchone()[0])
        for field in ('id','logical','semantic','payload_sha256'):
            values=set(authority['exclusions'][field]);values.update(x[0] for x in db.execute('SELECT '+field+' FROM requests'))
            if field=='payload_sha256':values.update(screen['historical_payload_hashes'])
            if field=='semantic':values.update(screen['historical_semantic_hashes'])
            for table in BASE_TABLES+TABLES:
                if table.startswith('cr_') and table.endswith('_requests'):
                    values.update(json.loads(x[0])[field] for x in db.execute('SELECT request FROM '+table+' WHERE request IS NOT NULL'))
            if request[field] in values:return True
        return False
    def admit(self,now):
        require(self.m['created_at']<=now<=self.m['admit_before'],'Full window expired')
        recheck=json.loads((WORK/'HISTORY_RECHECK.json').read_text())
        require(not recheck['matches'] and not recheck['missing_registered_payload_paths'],'History evidence unavailable')
        for name,digest in recheck['source_payload_sha256'].items():require(file_sha(ROOT/name)==digest,'Registered historical payload changed')
        with self.tx() as db:
            require(not db.execute("SELECT 1 FROM sqlite_master WHERE name='cr_new_category_v1_units'").fetchone(),'Consumed unit')
            a=json.loads(db.execute('SELECT data FROM authority WHERE id=1').fetchone()[0]);total=a['retained_micro']+a['envelope_micro']
            total+=sum(db.execute('SELECT held_micro FROM '+t).fetchone()[0] for t in BASE_TABLES if t.startswith('cr_') and t.endswith('_units'))
            require(total==BASE_HOLD and a['cap_micro']==50000000 and json.loads(db.execute('SELECT manifest FROM cr_symptom_panel_v1_units').fetchone()[0])['cap_micro']==CAP and total+HOLD<CAP,'Budget changed');self.exclusions(db)
            db.execute('CREATE TABLE cr_new_category_v1_units(id TEXT PRIMARY KEY,manifest TEXT,state TEXT,started REAL,deadline REAL,held_micro INTEGER,reason TEXT)')
            db.execute('CREATE TABLE cr_new_category_v1_requests(slot INTEGER PRIMARY KEY,id TEXT UNIQUE,planned TEXT,state TEXT,request TEXT,raw BLOB,status INTEGER,complete INTEGER,result TEXT,error TEXT)')
            db.execute('CREATE TABLE cr_new_category_v1_audit(seq INTEGER PRIMARY KEY,event TEXT,prev TEXT,digest TEXT)')
            db.execute('INSERT INTO cr_new_category_v1_units VALUES(?,?,?,NULL,NULL,?,NULL)',(UNIT,encoded(self.m),'ready',HOLD))
            for row in self.rows:db.execute('INSERT INTO cr_new_category_v1_requests VALUES(?,?,?,?,NULL,NULL,NULL,NULL,NULL,NULL)',(row['slot'],row['id'],encoded(row),'unsent'))
            self.event(db,'admit')
    def start(self,now):
        with self.tx() as db:
            u=db.execute('SELECT * FROM cr_new_category_v1_units').fetchone();require(u['state']=='ready' and now<=self.m['admit_before'],'No resume or late start')
            db.execute("UPDATE cr_new_category_v1_units SET state='running',started=?,deadline=?",(now,now+WINDOW));self.event(db,'start')
    def stop(self,db,reason):
        db.execute("UPDATE cr_new_category_v1_units SET state='stopped',reason=?",(reason,));self.event(db,'stop',reason=reason)
    def next(self,slot,now):
        with self.tx() as db:
            u=db.execute('SELECT * FROM cr_new_category_v1_units').fetchone();require(u['state']=='running','Not running')
            if now>=min(u['deadline'],stamp(self.m['prices']['expires_at']),stamp(self.m['authority']['expires_at'])):self.stop(db,'time_or_evidence_cutoff');return None
            require(not db.execute("SELECT 1 FROM cr_new_category_v1_requests WHERE state IN ('intent','dispatched','captured','unknown','not_dispatched')").fetchone(),'Uncertain/incomplete boundary')
            for r in db.execute("SELECT result FROM cr_new_category_v1_requests WHERE result IS NOT NULL"):require(json.loads(r[0])['continue'],'Prior accounting/delivery stop')
            first=db.execute("SELECT * FROM cr_new_category_v1_requests WHERE state='unsent' ORDER BY slot LIMIT 1").fetchone();require(first and first['slot']==slot,'Order or consumed request')
            row=self.rows[slot];answer=None
            if row['mode']=='observation_only':
                db.execute("UPDATE cr_new_category_v1_requests SET state='skipped',error='observation_only_deferred' WHERE slot=?",(slot,));self.event(db,'skip',slot);return 'skip'
            if row['kind']=='review':
                dep=db.execute('SELECT * FROM cr_new_category_v1_requests WHERE slot=?',(row['parent_slot'],)).fetchone()
                if dep['state']!='accepted':
                    require(dep['state']=='rejected','Dependency not final');db.execute("UPDATE cr_new_category_v1_requests SET state='skipped',error='candidate_unusable' WHERE slot=?",(slot,));self.event(db,'skip',slot);return 'skip'
                answer=json.loads(dep['result'])['data']['answer']
            req=p.request(row,answer)
            if self.duplicate(db,req):
                db.execute("UPDATE cr_new_category_v1_requests SET state='skipped',error='duplicate_identity_protected' WHERE slot=?",(slot,));self.event(db,'skip',slot);self.stop(db,'duplicate_identity_protected');return None
            known=sum(json.loads(x[0])['accounting']['estimate_micro'] for x in db.execute('SELECT result FROM cr_new_category_v1_requests WHERE result IS NOT NULL') if json.loads(x[0]).get('accounting'))
            if known+req['quote_micro']>HOLD or BASE_HOLD+max(u['held_micro'],known+req['quote_micro'])>=CAP:self.stop(db,'budget_risk');return None
            db.execute("UPDATE cr_new_category_v1_requests SET state='intent',request=? WHERE slot=?",(encoded(req),slot));self.event(db,'intent',slot)
            self.exclusions(db,list(db.execute('SELECT * FROM cr_new_category_v1_requests')));return req
    def dispatch(self,slot,now):
        with self.tx() as db:
            u=db.execute('SELECT * FROM cr_new_category_v1_units').fetchone();r=db.execute('SELECT state FROM cr_new_category_v1_requests WHERE slot=?',(slot,)).fetchone();require(u['state']=='running' and r[0]=='intent','No fresh intent')
            if now>=min(u['deadline'],stamp(self.m['prices']['expires_at']),stamp(self.m['authority']['expires_at'])):
                db.execute("UPDATE cr_new_category_v1_requests SET state='not_dispatched',error='pre_send_cutoff' WHERE slot=?",(slot,));self.event(db,'no_dispatch',slot);self.stop(db,'pre_send_cutoff');return False
            db.execute("UPDATE cr_new_category_v1_requests SET state='dispatched' WHERE slot=?",(slot,));self.event(db,'dispatch',slot);return True
    def capture(self,slot,status,raw,complete):
        require(type(status) is int and type(raw) is bytes and len(raw)<=2097153 and type(complete) is bool,'Capture shape')
        with self.tx() as db:
            require(db.execute('SELECT state FROM cr_new_category_v1_requests WHERE slot=?',(slot,)).fetchone()[0]=='dispatched','No dispatch')
            db.execute("UPDATE cr_new_category_v1_requests SET state='captured',status=?,raw=?,complete=? WHERE slot=?",(status,raw,int(complete),slot));self.event(db,'capture',slot)
    def settle(self,slot):
        with self.tx() as db:
            r=db.execute('SELECT * FROM cr_new_category_v1_requests WHERE slot=?',(slot,)).fetchone();require(r['state']=='captured','No capture')
            result=p.evaluate(json.loads(r['request']),r['status'],bytes(r['raw']),bool(r['complete']))
            db.execute('UPDATE cr_new_category_v1_requests SET state=?,result=? WHERE slot=?',(result['state'],encoded(result),slot))
            known=sum(json.loads(x[0])['accounting']['estimate_micro'] for x in db.execute('SELECT result FROM cr_new_category_v1_requests WHERE result IS NOT NULL') if json.loads(x[0]).get('accounting'))
            db.execute('UPDATE cr_new_category_v1_units SET held_micro=?',(max(HOLD,known),));self.event(db,'settle',slot)
            if not result['continue'] or known>HOLD:self.stop(db,'delivery_accounting_or_exposure_stop')
            return result
    def unknown(self,slot,error):
        with self.tx() as db:
            require(db.execute('SELECT state FROM cr_new_category_v1_requests WHERE slot=?',(slot,)).fetchone()[0]=='dispatched','No uncertain dispatch')
            db.execute("UPDATE cr_new_category_v1_requests SET state='unknown',error=? WHERE slot=?",(error,slot));self.event(db,'unknown',slot);self.stop(db,'uncertain_delivery')
    def close(self):
        with self.tx() as db:
            u=db.execute('SELECT * FROM cr_new_category_v1_units').fetchone();require(u['state'] in ('running','stopped'),'Already closed')
            require(not db.execute("SELECT 1 FROM cr_new_category_v1_requests WHERE state IN ('intent','dispatched','captured')").fetchone(),'Incomplete journal')
            reason=u['reason'] or ('planned_scope_complete' if not db.execute("SELECT 1 FROM cr_new_category_v1_requests WHERE state='unsent'").fetchone() else 'operator_stop')
            db.execute("UPDATE cr_new_category_v1_units SET state='closed',reason=?",(reason,));self.event(db,'close')


def execute(store,transport,clock=time.time,monotonic=time.monotonic,hook=lambda e,v:None):
    with parent.lease(store.path):
        store.admit(clock());store.start(clock());wall=clock();mono=monotonic()
        current=lambda:max(clock(),wall+max(0,monotonic()-mono))
        for row in store.rows:
            req=store.next(row['slot'],current())
            if req is None:break
            if req=='skip':continue
            hook('intent',req)
            if not store.dispatch(row['slot'],current()):break
            hook('dispatched',req)
            try:status,raw,complete=transport(req)
            except Exception as exc:store.unknown(row['slot'],type(exc).__name__);break
            store.capture(row['slot'],status,raw,complete);hook('captured',req)
            result=store.settle(row['slot']);hook('settled',req)
            if not result['continue'] or result.get('accounting',{}).get('state')!='consistent_conservative_estimate':break
        store.close()
    return replay(store.path)


def replay(path):
    path=Path(path).resolve()
    with sqlite3.connect(path.as_uri()+'?mode=ro',uri=True) as db:
        db.row_factory=sqlite3.Row;db.execute('BEGIN');require(base_identity(db)==BASE_LOGICAL,'Inherited state drift')
        u=db.execute('SELECT * FROM cr_new_category_v1_units').fetchone();require(u is not None,'No unit')
        m=json.loads(u['manifest']);store=Store(path,m);store.validate(db)
        records=[];counts={x:0 for x in ('unsent','intent','dispatched','captured','accepted','rejected','unknown','not_dispatched','skipped')};known=0;token=Decimal(0);unclassified=0
        for r in db.execute('SELECT * FROM cr_new_category_v1_requests ORDER BY slot'):
            row=json.loads(r['planned']);req=json.loads(r['request']) if r['request'] else None;result=json.loads(r['result']) if r['result'] else None;counts[r['state']]+=1
            if result:
                require(result==p.evaluate(req,r['status'],bytes(r['raw']),bool(r['complete'])),'Saved-byte replay differs')
                if result['accounting']:known+=result['accounting']['estimate_micro'];token+=Decimal(result['accounting']['token_estimate_usd'])
                else:unclassified+=1
            elif r['state'] in ('intent','dispatched','captured','unknown'):unclassified+=1
            records.append({'row':row,'state':r['state'],'request_sha256':sha(req) if req else None,'payload_sha256':req['payload_sha256'] if req else None,
                'answer_sha256':p.text_sha(req['answer']) if req and req['answer'] is not None else None,'raw_sha256':hashlib.sha256(bytes(r['raw'])).hexdigest() if r['raw'] is not None else None,'result':result,'error':r['error']})
        return {'format':'new-category-pilot-closeout-v1','unit':UNIT,'state':u['state'],'stop_reason':u['reason'],'planned_calls':24,'planned_tasks':24,'counts':counts,'records':records,
            'simulation_only':m['simulation_only'],'result_equality':True,'source_identity_preserved':True,'final_verification':u['state']=='closed' and not any(counts[s] for s in ('intent','dispatched','captured')),
            'budget':{'allowance_usd':'100.00','inherited_holds_usd':'60.42','unit_retained_usd':str(Decimal(u['held_micro'])/1000000),'total_retained_usd':str(Decimal(BASE_HOLD+u['held_micro'])/1000000),
                'available_usd':str(Decimal(CAP-BASE_HOLD-u['held_micro'])/1000000),'known_conservative_estimate_usd':str(Decimal(known)/1000000),'token_estimate_usd':str(token),
                'unclassified_charge_requests':unclassified,'estimate_included_in_hold':True,'old_holds_released':False,'invoice_verified':False,'old_unknown_resolved':False,'older_liabilities_separate_usd':'81.253258'},
            'historical_regrading':False,'clinical_validation':False,'not_liveness_evidence':True}
