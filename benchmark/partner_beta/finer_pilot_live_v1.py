"""One fixed diagnostic unit, with exclusive admission and no restart path.

This does not modify the canonical scorer or its closed ledgers. The historical
baseline is carried into a new, anchored overlay. Unknown claims remain charged
at their full operational reserve. No SDK retries, redirects or fallback.
"""
from contextlib import contextmanager
from datetime import datetime, timezone, timedelta
from decimal import Decimal
import base64
import hashlib
import http.client
import json
import os
from pathlib import Path
import sqlite3
import tempfile

from . import finer_pilot_v1 as p
from .budget import ticks, dollars, safe
from .adapter import strict_json

ROOT=p.ROOT
MANIFEST='data/audit/finer_anchor_pilot_v1_manifest.json'
AUTHORITY='data/audit/finer_anchor_pilot_v1_admission.json'
DIRECTORY=ROOT/'work/finer-anchor-pilot-v1'
REGISTRY=DIRECTORY/'exposure.sqlite'
BASE=ticks('28.708905');CAP=ticks('50');UNIT=ticks('6')
OLD_LEDGERS={
 'work/partner-beta-v1/budget.sqlite':'3420e2042e22ad68d63e28097f52c25fce8e9ea0d90f14b9c344a47b59592184',
 'work/partner-beta-v2/breadth-001/exposure.sqlite':'d926ef38cc39bc6d256f3fc2dfdd8b44a03f09a1acf7c9cbe951ebc0e1798f80',
 'work/partner-beta-spending-v3/aggregate.sqlite':'1df0d21e9600522860433181544790e842ca047acf274b375a79f608779b4e83',
 'work/partner-beta-gemini-v2/spending.sqlite':'a8cb0c4ef055a3a492da5351a6b01356568bb7be1078143b21375bc4ec5a4100'}


def now():return datetime.now(timezone.utc)


def date(s):return datetime.fromisoformat(s.replace('Z','+00:00'))


def write_new(path,value):
    raw=(p.encoded(value)+'\n').encode();fd=os.open(safe(path),os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    try:
        with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
    finally:
        d=os.open(path.parent,os.O_RDONLY)
        try:os.fsync(d)
        finally:os.close(d)


def verify_authority():
    # Reviewed local authority, not a user-provided command-line flag/config.
    a=p.read(ROOT/AUTHORITY);m=p.read(ROOT/MANIFEST)
    p.require(a['native_provider_authority']=='01a1b203-989b-7821-a990-d52b9f431a29'
        and a['specific_owner_decision']=='Sentinel_5217f2337d4c819186ab0d99b8f29757'
        and a['scope']=='one_fixed_finer_diagnostic_not_production_adoption','Exact owner scope missing')
    p.require(p.digest(ROOT/MANIFEST)==a['manifest_sha256'] and m==p.build(),'Frozen sample/payload drift')
    p.require(a['baseline_usd']==dollars(BASE) and a['unit_cap_usd']==dollars(UNIT)
        and a['aggregate_cap_usd']==dollars(CAP) and a['max_calls']==16,'Budget/count binding')
    p.require(a['status']=='admitted_after_offline_checks' and a['historical_holds_usd']=='23.000000'
        and a['closed_v2_envelope_reused'] is False,'Admission scope drift')
    for rel,h in a['implementation_and_test_sha256'].items():p.require(p.digest(ROOT/rel)==h,'Readiness file changed: '+rel)
    for rel,h in OLD_LEDGERS.items():p.require(p.digest(ROOT/rel)==h,'Historical/concurrent liability changed: '+rel)
    p.require(not (ROOT/'work/partner-beta-project-ledger-v3/aggregate.sqlite').exists(),'Other project overlay requires reconciliation')
    p.require(date(a['admitted_at'])<=now()<date(a['expires_at']),'Consent/price evidence expired')
    return a,m


def decode(m,job,status,body):
    """Account usage even for invalid scoring output; uncertainty is fail-closed."""
    value=None;bill=None;reason='format_or_provider';raw=None
    try:
        raw=strict_json(body,2097152)
        p.require(raw.get('model')=='gemini-3.8-flash','Model identity')
        u=raw['usage'];keys=('total_input_tokens','total_output_tokens','total_thought_tokens','total_tokens')
        p.require(all(type(u.get(k)) is int and u[k]>=0 for k in keys),'Unknown usage')
        inp=u[keys[0]];out=u[keys[1]]+u[keys[2]]
        p.require(inp+out==u[keys[3]] and raw.get('fees_uncertain') is not True,'Incoherent usage/fees')
        b=m['plan']['proposed_budget'];q=job['proposed_cost']
        token=(Decimal(inp)*Decimal(b['input_usd_per_million'])+Decimal(out)*Decimal(b['output_including_thought_usd_per_million']))/1000000
        accounted=ticks(token*Decimal(b['accounted_usage_margin_multiplier'])+Decimal(b['accounted_usage_fixed_usd']))
        bill={'reported':{k:u[k] for k in keys},'token_estimate_usd':p.money(token),
            'estimated_reserved_usd':dollars(accounted),'invoice_verified':False,
            'unexpected':inp>q['input_scenario_tokens'] or out>q['output_scenario_tokens']
                or accounted>ticks(q['proposed_request_reserve_usd']) or status!=200}
    except (ValueError,KeyError,TypeError,AttributeError):pass
    try:
        p.require(status==200 and raw['model']=='gemini-3.8-flash' and raw['status']=='completed','Identity/completion')
        text=''.join(c['text'] for s in raw['steps'] if s.get('type')=='model_output' for c in s.get('content',[]) if c.get('type')=='text')
        candidate=strict_json(text.encode(),2097152)
        packet=next(x for x in m['packets'] if x['packet_id']==job['packet_id'])
        value=p.validate_output(candidate,packet['packet'],packet['supplements']);reason=None
    except (ValueError,KeyError,TypeError,AttributeError,StopIteration):pass
    if bill is None or bill['unexpected']:reason='unknown_or_unexpected_usage'
    return value,bill,reason


class Unit:
    def __init__(self,path,m,*,fixture=False):
        self.path=safe(path);self.m=m;self.fixture=fixture
        p.require(self.path.exists(),'No implicit registry initialization')
        p.require((fixture and self.path.is_relative_to(Path(tempfile.gettempdir()).resolve()) and not self.path.is_relative_to(ROOT))
            or (not fixture and self.path==REGISTRY),'Exact registry location required')

    @classmethod
    def create(cls,path,m,admission,*,fixture=False):
        path=safe(path)
        p.require((fixture and path.is_relative_to(Path(tempfile.gettempdir()).resolve()) and not path.is_relative_to(ROOT))
            or (not fixture and path==REGISTRY),'Exact registry location required')
        if not fixture:
            a,actual=verify_authority();p.require(m==actual and admission==a,'Admission mismatch')
        fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
        started=now();deadline=min(started+timedelta(seconds=3600),date(admission['expires_at']))
        with sqlite3.connect(path) as db:
            db.execute('PRAGMA synchronous=FULL')
            db.executescript('CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT); CREATE TABLE requests(pos INTEGER PRIMARY KEY,id TEXT UNIQUE,data TEXT); CREATE TABLE events(seq INTEGER PRIMARY KEY,data TEXT,prev TEXT,hash TEXT);')
            meta={'manifest_sha256':p.sha(m),'admission':admission,'fixture':fixture,'closed':False,'stop_reason':None,
                'started_at':started.isoformat(),'deadline':deadline.isoformat(),'baseline_usd':dollars(BASE),'unit_cap_usd':dollars(UNIT)}
            db.execute('INSERT INTO meta VALUES (?,?)',('unit',p.encoded(meta)))
        unit=cls(path,m,fixture=fixture)
        with unit.transaction() as db:unit.event(db,'admitted',meta)
        return unit

    @contextmanager
    def transaction(self):
        safe(self.path)
        with sqlite3.connect(self.path.as_uri()+'?mode=rw',uri=True,timeout=10) as db:
            db.execute('PRAGMA synchronous=FULL');db.execute('PRAGMA trusted_schema=OFF');db.execute('BEGIN IMMEDIATE')
            yield db

    def event(self,db,action,value):
        last=db.execute('SELECT hash FROM events ORDER BY seq DESC LIMIT 1').fetchone()
        prev=last[0] if last else 'genesis';e={'at':now().isoformat(),'action':action,'value':value}
        db.execute('INSERT INTO events(data,prev,hash) VALUES (?,?,?)',(p.encoded(e),prev,p.sha({'event':e,'previous':prev})))

    def records(self,db):return [json.loads(r[0]) for r in db.execute('SELECT data FROM requests ORDER BY pos')]

    def meta(self,db):
        a=json.loads(db.execute("SELECT value FROM meta WHERE key='unit'").fetchone()[0])
        p.require(a['manifest_sha256']==p.sha(self.m) and a['fixture']==self.fixture,'Manifest/runtime changed');return a

    def reserve(self,pos):
        if not self.fixture:verify_authority()
        with self.transaction() as db:
            meta=self.meta(db);rows=self.records(db)
            p.require(not meta['closed'] and now()+timedelta(seconds=240)<date(meta['deadline']),'Closed/deadline risk')
            p.require(type(pos) is int and pos==len(rows) and 0<=pos<16 and all(r['state']=='accepted' for r in rows),'Order/consumed or uncertain slot')
            j=self.m['requests'][pos];q=j['proposed_cost'];amount=ticks(q['proposed_request_reserve_usd'])
            p.require(p.sha(j['payload'])==j['payload_sha256'] and q==p.cost_envelope(j['payload'],self.m['plan']['proposed_budget']),'Exact payload/cost binding')
            total=sum(r['exposure'] for r in rows)+amount;p.require(total<=UNIT and BASE+total<=CAP,'Aggregate/unit cap risk')
            r={'position':pos,'id':j['request_id'],'payload_sha256':j['payload_sha256'],'state':'reserved','exposure':amount,'billing':None,'value':None,'capture':None,'failure':None}
            db.execute('INSERT INTO requests VALUES (?,?,?)',(pos,r['id'],p.encoded(r)));self.event(db,'reserved',r)
        return r

    def transition(self,pos,state,*,capture=None,value=None,bill=None,failure=None):
        with self.transaction() as db:
            meta=self.meta(db);r=json.loads(db.execute('SELECT data FROM requests WHERE pos=?',(pos,)).fetchone()[0])
            allowed={'reserved':{'dispatched','not_sent'},'dispatched':{'accepted','rejected','unknown'}}
            p.require(not meta['closed'] and state in allowed.get(r['state'],set()),'Consumed transition forbidden')
            if state=='dispatched':
                p.require(now()+timedelta(seconds=240)<date(meta['deadline']),'Deadline before socket')
            r.update(state=state,capture=capture,value=value,billing=bill,failure=failure)
            if bill is not None:
                cost=ticks(bill['estimated_reserved_usd'])
                r['exposure']=max(r['exposure'],cost) if bill['unexpected'] else cost
            db.execute('UPDATE requests SET data=? WHERE pos=?',(p.encoded(r),pos));self.event(db,state,r)
        return r

    def close(self,reason):
        with self.transaction() as db:
            m=self.meta(db);p.require(not m['closed'],'Unit is terminal; no reopen')
            m.update(closed=True,stop_reason=reason,closed_at=now().isoformat())
            db.execute("UPDATE meta SET value=? WHERE key='unit'",(p.encoded(m),));self.event(db,'closed',m)

    def snapshot(self):
        with sqlite3.connect(self.path.as_uri()+'?mode=ro',uri=True) as db:
            db.execute('BEGIN')
            m=self.meta(db);rows=self.records(db);prev='genesis';last={};sent=[];last_meta=None
            for data,previous,h in db.execute('SELECT data,prev,hash FROM events ORDER BY seq'):
                e=json.loads(data);p.require(previous==prev and p.sha({'event':e,'previous':previous})==h,'Journal changed');prev=h
                if e['action'] in ('admitted','closed'):last_meta=e['value']
                else:last[e['value']['position']]=e['value']
                if e['action']=='dispatched':sent.append(e['value']['id'])
            p.require(last_meta==m and last=={r['position']:r for r in rows} and len(sent)==len(set(sent)),'Ledger/journal mismatch')
            exposure=sum(r['exposure'] for r in rows)
            # Active envelope is reserved for this unit; only its never-dispatched
            # remainder becomes available at terminal close, not any old hold.
            monitored=BASE+(exposure if m['closed'] else max(UNIT,exposure))
            return {'unit':m,'requests':rows,'dispatches':len(sent),'planned':16,'journal_tail':prev,
                'new_token_estimate_usd':dollars(sum(ticks(r['billing']['token_estimate_usd']) for r in rows if r['billing'])),
                'new_estimated_reserved_usd':dollars(exposure),'aggregate_estimated_reserved_usd':dollars(monitored),
                'remaining_usd':dollars(max(0,CAP-monitored)),'historical_holds_usd':'23.000000','invoice_verified':False}


def exchange(unit,pos,*,factory=None,supplier=None):
    if not unit.fixture:
        verify_authority();p.require(factory is None and supplier is None,'Production injection forbidden')
    else:p.require(callable(factory) and callable(supplier),'Isolated fixture needs fake transport/key')
    unit.reserve(pos);j=unit.m['requests'][pos]
    try:
        if unit.fixture:key=supplier()
        else:
            from benchmark.local_settings import read_setting
            key=read_setting(ROOT/'.env.local','GEMINI_API_KEY',secret=True)
        p.require(type(key) is str and key and key.isascii() and not any(c.isspace() for c in key),'Credential unavailable')
    except BaseException:
        unit.transition(pos,'not_sent',failure='known_pre_send_credential_failure');return False
    conn=None;raw=b'';status=None
    try:
        if not unit.fixture:verify_authority()
        unit.transition(pos,'dispatched')
        conn=(factory or http.client.HTTPSConnection)('generativelanguage.googleapis.com',port=443,timeout=240)
        conn.request('POST','/v1beta/interactions',body=p.encoded(j['payload']).encode(),headers={'Content-Type':'application/json','x-goog-api-key':key})
        response=conn.getresponse();status=response.status;raw=response.read(2097153)
        p.require(len(raw)<=2097152 and getattr(response,'length',None) in (None,0),'Incomplete/oversize response')
        capture={'http_status':status,'complete':True,'raw_base64':base64.b64encode(raw).decode(),'raw_sha256':hashlib.sha256(raw).hexdigest()}
        value,bill,reason=decode(unit.m,j,status,raw)
        unit.transition(pos,'accepted' if reason is None else 'rejected',capture=capture,value=value,bill=bill,failure=reason)
        return reason is None
    except BaseException as exc:
        if isinstance(exc,http.client.IncompleteRead):raw=exc.partial
        row=unit.snapshot()['requests'][pos]
        if row['state'] in ('reserved','dispatched'):
            unit.transition(pos,'unknown' if row['state']=='dispatched' else 'not_sent',
                capture={'http_status':status,'complete':False,'raw_base64':base64.b64encode(raw[:2097152]).decode(),'raw_sha256':hashlib.sha256(raw[:2097152]).hexdigest()},failure='interrupted_or_uncertain_no_resend')
        return False
    finally:
        key=None
        if conn is not None:
            try:conn.close()
            except OSError:pass


def run():
    a,m=verify_authority()
    p.require(not DIRECTORY.exists(),'Single unit already exists; never resume or replace')
    DIRECTORY.mkdir(mode=0o700) # Exclusive singleton claim, including crash-before-DB.
    write_new(DIRECTORY/'admission.json',a)
    unit=Unit.create(REGISTRY,m,a)
    reason='all_sixteen_completed'
    try:
        for pos in range(16):
            if not exchange(unit,pos):reason='first_failure_no_retry';break
    except BaseException:reason='guard_or_executor_interruption_no_resume'
    unit.close(reason);report=unit.snapshot();write_new(DIRECTORY/'terminal.json',report)
    return compact(report)


def replay():
    m=p.read(ROOT/MANIFEST);unit=Unit(REGISTRY,m);s=unit.snapshot()
    p.require(s['unit']['closed'],'Active journal is not final verification')
    p.require(p.read(DIRECTORY/'terminal.json')==s,'Terminal record mismatch')
    accepted={r['position']:r['value'] for r in s['requests'] if r['state']=='accepted'}
    bank={m['requests'][i]['packet_id']:v for i,v in accepted.items() if i<12}
    return {'budget':s,'ordinal_inventory':p.inventory(m['packets'],bank),'repeat_readout':p.repeat_readout(m,accepted)}


def compact(s):
    return {k:v for k,v in s.items() if k not in ('requests','unit')}|{'closed':s['unit']['closed'],
        'stop_reason':s['unit']['stop_reason'],'accepted':sum(r['state']=='accepted' for r in s['requests']),
        'states':{state:sum(r['state']==state for r in s['requests']) for state in sorted({r['state'] for r in s['requests']})}}
