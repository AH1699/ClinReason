"""Disabled production-shaped finer-v3 runtime and actual HTTP adapter.

Default registration lookup ALWAYS denies before I/O. Boundary tests inject a
fictional trusted registration and replace only credentials/HTTPSConnection.
No fixture runtime, simulated high-level transport or old live pilot is used.
"""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import MappingProxyType
from urllib.parse import urlsplit
import http.client
import base64
import hashlib
import os
import sqlite3

from . import finer_atomic_v3 as prior
from . import gated_http_v1 as http_core

atomic=prior.atomic
p=prior.p
VERSION='finer-production-seams-v1-disabled'
PRIOR='data/audit/finer_atomic_v3_verified_v1.json'
PRIOR_SHA='f8e29fad819a2b37452e222a2b9c21fc95e4e35d45072333686afe38df156218'
PRODUCTION_ENABLED=False
PRODUCTION_INTENTS=MappingProxyType({})
STORAGE_BINDINGS=MappingProxyType({})
SECURE_CREDENTIAL_PROVIDERS=MappingProxyType({})
PROJECT_STORE_ID='clinreason-nov5-additional-50-project-store-v1'
SOURCES=tuple(dict.fromkeys((*prior.IMPLEMENTATION,
    'benchmark/partner_beta/finer_production_v1.py','scripts/finer_production_v1.py',
    'benchmark/partner_beta/gated_http_v1.py','benchmark/partner_beta/gated_policy_v1.py')))


def trusted_registration(identity):
    # Intentionally unconditional. Populating a dict/JSON/CLI flag cannot enable.
    raise PermissionError('Production registration disabled before file, storage, credential or HTTP I/O')


def evidence_reader(): return atomic.liability.DiskEvidence()
def utc_now(): return datetime.now(timezone.utc)


def trusted_storage(store_id):
    binding=STORAGE_BINDINGS.get(store_id)
    p.require(binding is not None,'Stable project storage not enrolled')
    return deepcopy(binding)


def secure_credential(account_ref, profile):
    """Explicit code-owned provider reference; no env/config/file discovery."""
    supplier=SECURE_CREDENTIAL_PROVIDERS.get(account_ref)
    p.require(callable(supplier),'Secure credential provider not enrolled')
    return supplier(deepcopy(profile))


def sources(): return {name:p.digest(p.ROOT/name) for name in SOURCES}


def check_seal():
    p.require(p.digest(p.ROOT/PRIOR)==PRIOR_SHA,'Sealed readiness receipt changed')
    receipt=p.read(p.ROOT/PRIOR)
    for group in ('artifact_sha256','unchanged_ledger_sha256'):
        for name,want in receipt[group].items():p.require(p.digest(p.ROOT/name)==want,'Sealed artifact/history changed')


def validate_registration(record,identity):
    p.require(type(record) is dict and set(record)=={'version','plan_sha256','public_evidence_sha256',
        'implementation_sha256','storage','authorization','account','test_only'},'Exact registration shape required')
    p.require(p.sha(record)==identity and record['version']==VERSION,'Registration identity changed')
    p.require(type(record['test_only']) is bool,'Explicit execution scope required')
    p.require(record['plan_sha256']==prior.PLAN_SHA and record['public_evidence_sha256']==prior.EVIDENCE_SHA,'Frozen plan/evidence required')
    p.require(record['implementation_sha256']==sources(),'Implementation source binding changed')
    a=record['authorization'];s=record['storage'];account=record['account']
    p.require(set(a)=={'scope','not_before','valid_until','unit_seconds','max_calls','reserve_usd','cap_usd'},'Exact authority limits')
    p.require(a['scope']=='single_fixed_finer_v3_unit' and type(a['unit_seconds']) is int and type(a['max_calls']) is int
              and a['unit_seconds']==3600 and a['max_calls']==16
              and a['reserve_usd']=='7.100000' and a['cap_usd']=='50.000000','Authority limits changed')
    p.require(set(account)=={'provider','model','endpoint','auth_style','credential_ref'} and account=={
        'provider':'google','model':'gemini-3.8-flash','endpoint':'https://generativelanguage.googleapis.com/v1beta/interactions',
        'auth_style':'google_api_key','credential_ref':account['credential_ref']},'Exact provider binding required')
    p.require(type(account['credential_ref']) is str and account['credential_ref'].isidentifier(),'Opaque credential reference required')
    p.require(set(s)=={'store_id','directory','device','inode','owner_uid'} and s['store_id']==PROJECT_STORE_ID,
              'Stable project store identity required')
    p.require(s==trusted_storage(s['store_id']),'Per-run registration cannot replace project storage')
    p.require(all(type(s[k]) is int for k in ('device','inode','owner_uid')),'Exact filesystem identity required')
    start,end=map(datetime.fromisoformat,(a['not_before'],a['valid_until']))
    p.require(start.tzinfo is not None and end.tzinfo is not None and start<end,'Unzoned/empty authority interval')
    p.require(start<=utc_now() and utc_now()+timedelta(seconds=240)<=end,'Authority/whole-timeout expired')
    check_seal();plan,evidence=prior.read_inputs()
    p.require(evidence['model']==account['model'] and evidence['endpoint']==account['endpoint'],'Evidence profile mismatch')
    if not record['test_only']:
        p.require(evidence['exact_schema_acceptance_verified'] is True,'Exact schema acceptance remains unverified')
    return plan,evidence


class BoundStore:
    """Exact trusted directory/inode binding; generic durable storage, no factory bypass."""
    def __init__(self,record,identity):
        self.record=deepcopy(record);self.registration_identity=identity
        self.key=p.sha({'project_store_id':record['storage']['store_id']})
        self.directory=Path(record['storage']['directory'])
        self.path=self.directory/'claims.sqlite';self.lock_path=self.directory/'project.lock'
        self.inodes={};self.directory_guard()

    def directory_guard(self):
        s=self.record['storage'];d=self.directory
        p.require(s==trusted_storage(s['store_id']),'Stable storage binding revoked or changed')
        p.require(d.is_absolute() and d.resolve()==d and not d.is_symlink() and d.is_dir(), 'Exact existing unlinked storage directory required')
        p.require(d!=Path('/') and d!=p.ROOT and not p.ROOT.is_relative_to(d),'Broad storage root forbidden')
        st=d.stat()
        p.require((st.st_dev,st.st_ino,st.st_uid)==(s['device'],s['inode'],s['owner_uid'])
                  and st.st_uid==os.getuid() and st.st_mode&0o077==0,'Storage identity/owner/private permissions changed')

    def prepare(self):
        self.directory_guard()
        present=[x.exists() or x.is_symlink() for x in (self.path,self.lock_path)]
        p.require(present in ([False,False],[True,True]),'Partial storage initialization; never repair/recreate automatically')
        if not any(present):
            # Any uncertain partial initialization is retained, not overwritten.
            for path in (self.path,self.lock_path):
                fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600);os.close(fd)
            with sqlite3.connect(self.path) as db:
                db.executescript('PRAGMA journal_mode=DELETE; PRAGMA synchronous=FULL; CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT NOT NULL); CREATE TABLE claims(unit_id TEXT PRIMARY KEY,request_id TEXT UNIQUE NOT NULL,logical_id TEXT UNIQUE NOT NULL,payload_sha256 TEXT UNIQUE NOT NULL,reserve INTEGER NOT NULL CHECK(reserve>0),state TEXT NOT NULL,data TEXT NOT NULL); CREATE TABLE events(seq INTEGER PRIMARY KEY,body TEXT NOT NULL,hash TEXT NOT NULL);')
                # Preserve the shared audit grammar; fixture_key is a legacy
                # column name for the opaque store/registration identity.
                db.executemany('INSERT INTO meta VALUES (?,?)',[('version',atomic.VERSION),('fixture_key',self.key)])
        for path in (self.path,self.lock_path):
            p.require(not path.is_symlink() and path.is_file(),'Linked/nonregular store file')
            st=path.stat();self.inodes[path.name]=(st.st_dev,st.st_ino)
        self.guard()

    def guard(self):
        self.directory_guard()
        for path in (self.path,self.lock_path):
            p.require(path.is_file() and not path.is_symlink(),'Missing/linked store; never recreate')
            st=path.stat()
            p.require((st.st_dev,st.st_ino)==self.inodes.get(path.name) and st.st_nlink==1
                      and st.st_uid==os.getuid() and st.st_mode&0o077==0,'Store inode/link/permission changed')


class AdmissionWriter(atomic.AdmissionWriter):
    """Shared lock/transaction/evidence/audit/transition core on a bound store."""
    def __init__(self,store,reader,clock=utc_now):
        p.require(type(store) is BoundStore,'Exact bound store required')
        self.store,self.reader,self.clock=store,reader,clock;store.guard()

    def admit(self,binding,unit_plan):
        # The shared reservation algorithm, with execution scope supplied by the
        # trusted registration rather than the old fixture-only constant.
        unit_plan=atomic.plan(unit_plan)
        with self.locked():
            with self.transaction() as db:
                anchor,rows=self._bind(db,binding)
                p.require(unit_plan['unit_id'] not in rows,'Unit already consumed')
                p.require(unit_plan['request_id'] not in anchor['blocked'] and unit_plan['logical_id'] not in anchor['blocked']
                          and unit_plan['payload_sha256'] not in anchor['payloads'],'Historical identity/payload excluded')
                for row in rows.values():p.require(all(unit_plan[k]!=row[k] for k in ('request_id','logical_id','payload_sha256')),'Cross-unit replay forbidden')
                p.require(not any(r['state'] in ('claimed','uncertain') for r in rows.values()),'Uncertain claim blocks admission')
                amount=atomic.ticks(unit_plan['reserve_usd']);budget=anchor['inspection']['liabilities']
                total=atomic.ticks(budget['estimated_reserved_usd'])+sum(r['reserve'] for r in rows.values())+amount
                p.require(total<=atomic.ticks(budget['aggregate_cap_usd']),'Aggregate cap risk')
                row={k:v for k,v in unit_plan.items() if k!='reserve_usd'}
                row.update(reserve=amount,state='reserved',anchor_sha256=p.sha(anchor),fixture_only=self.store.record['test_only'],
                    inspection_sha256=p.sha(binding),admission_checked_at=self.clock().isoformat(),
                    inspection_issued_at=binding['issued_at'],inspection_expires_at=binding['expires_at'])
                db.execute('INSERT INTO claims VALUES (?,?,?,?,?,?,?)',tuple(row[k] for k in ('unit_id','request_id','logical_id','payload_sha256','reserve','state'))+(p.encoded(row),))
                self.event(db,'admitted',row)
                p.require(atomic.evidence(binding,self.reader,self.clock)==anchor,'Evidence changed before commit')
                self.audit(db);self.store.guard()
        return deepcopy(row)


class ProductionResolver:
    def resolve(self,identity):
        record=trusted_registration(identity)  # Unconditional real-world stop before I/O.
        plan,evidence=validate_registration(record,identity)
        return Runtime(record,identity,plan,evidence)


class Runtime:
    mode='production'  # Selects the REAL HTTP adapter branch, not MockHTTPFactory.
    def __init__(self,record,identity,plan,evidence):
        self.record,self.identity=deepcopy(record),identity
        self.plan,self.evidence=deepcopy(plan),deepcopy(evidence)
        self.plan_hash,self.evidence_hash=p.sha(plan),p.sha(evidence)
        self.implementation=deepcopy(record['implementation_sha256'])
        self.reader=evidence_reader();self.clock=utc_now
        self.binding=atomic.liability.inspect(self.reader,self.clock())
        self.anchor=atomic.evidence(self.binding,self.reader,self.clock)
        p.require(plan==prior.proposal.build(self.anchor['inspection']['liabilities']),'Current liabilities/frozen plan differ')
        for row in plan['requests']:
            p.require(row['prospective_request_id'] not in self.anchor['blocked'] and row['payload_sha256'] not in self.anchor['payloads'],'Closed pilot or uncertain identity/payload')
        self.started=self.clock();self.last_checked=self.started
        self.deadline=min(self.started+timedelta(seconds=3600),datetime.fromisoformat(record['authorization']['valid_until']),
                          datetime.fromisoformat(evidence['valid_until']))
        self.store=BoundStore(record,identity);self.path=self.store.directory/'finer-execution.sqlite';self.inode=None
        self.active=False;self.outer=None;self.outer_total=None;self.uid=None;self.checks=[]
        self.transport_manifest={'rows':[{'kind':'judge_first','model':r['payload']['model']} for r in plan['requests']],
            'judge_endpoint':record['account']['endpoint'],'fixture_only':record['test_only']}

    # Reuse the already-tested timing and child-path guards. Their contracts are
    # generic attributes; neither creates a fixture runtime nor a mock transport.
    time_guard=prior.FixtureRuntime.time_guard
    storage_guard=prior.FixtureRuntime.storage_guard

    def admit(self,manifest=None):
        p.require(trusted_registration(self.identity)==self.record,'Registration revoked or changed')
        p.require(manifest is None or manifest==self.transport_manifest,'Exact HTTP transport manifest required')
        p.require(p.sha(self.plan)==self.plan_hash and p.sha(self.evidence)==self.evidence_hash,'Plan/evidence changed')
        for path,want in self.implementation.items():p.require(p.digest(p.ROOT/path)==want,'Implementation drift')
        p.require(p.digest(p.ROOT/prior.PLAN)==prior.PLAN_SHA and p.digest(p.ROOT/prior.EVIDENCE)==prior.EVIDENCE_SHA,'Public evidence/plan changed')
        for path,want in self.plan['source_sha256'].items():p.require(p.digest(p.ROOT/path)==want,'Inherited source changed')

    def fresh(self,*,before_dispatch=True):
        self.admit();self.store.guard()
        at=self.clock()
        p.require(at>=self.last_checked and datetime.fromisoformat(self.evidence['observed_at'])<=at,'Future evidence/reversed clock')
        self.binding=atomic.liability.inspect(self.reader,at)
        p.require(atomic.evidence(self.binding,self.reader,self.clock)==self.anchor,'Current liabilities/history drift')
        finished=self.time_guard(before_dispatch=before_dispatch);self.last_checked=finished
        self.checks.append({'at':at.isoformat(),'verified_at':finished.isoformat(),'before_dispatch':before_dispatch,
                            'inspection_expires':self.binding['expires_at'],'unit_deadline':self.deadline.isoformat()})

    def pre_storage(self):
        self.admit();self.store.directory_guard()
        self.binding=atomic.liability.inspect(self.reader,self.clock())
        p.require(atomic.evidence(self.binding,self.reader,self.clock)==self.anchor,'Liabilities changed before storage initialization')
        self.time_guard()

    def execution_guard(self):
        p.require(self.active and self.uid is not None,'No bypass of durable execution claim')
        with AdmissionWriter(self.store,self.reader,self.clock).transaction() as db:
            _,rows=AdmissionWriter(self.store,self.reader,self.clock).audit(db)
            p.require(rows[self.uid]['state']=='claimed' and rows[self.uid]['reserve']==self.outer,'Outer claim changed')
            total=prior.ticks(self.anchor['inspection']['liabilities']['estimated_reserved_usd'])+sum(r['reserve'] for r in rows.values())
            p.require(total==self.outer_total and total<=prior.ticks('50'),'Aggregate claim/cap drift')

    def credential(self,profile):
        self.fresh();a=self.record['account']
        p.require(profile=={k:a[k] for k in ('endpoint','auth_style','model')},'Credential destination mismatch')
        return secure_credential(a['credential_ref'],profile)


class Unit(prior.Unit):
    def __init__(self,rt):
        super().__init__(rt);self.fixture=rt.record['test_only']
    @classmethod
    def create(cls,rt):
        # Same durable child schema and inherited state machine; runtime scope
        # comes from trusted binding, not from the old fixture factory.
        rt.execution_guard();rt.fresh();rt.storage_guard()
        fd=os.open(rt.path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
        st=os.fstat(fd);os.close(fd);rt.inode=(st.st_dev,st.st_ino)
        meta={'manifest_sha256':p.sha(rt.plan),'fixture':rt.record['test_only'],'closed':False,
              'stop_reason':None,'started_at':rt.started.isoformat(),'deadline':rt.deadline.isoformat(),
              'registration_sha256':rt.identity,'registration':deepcopy(rt.record)}
        with sqlite3.connect(rt.path) as db:
            db.execute('PRAGMA synchronous=FULL')
            db.executescript('CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT); CREATE TABLE requests(pos INTEGER PRIMARY KEY,id TEXT UNIQUE,data TEXT); CREATE TABLE events(seq INTEGER PRIMARY KEY,data TEXT,prev TEXT,hash TEXT);')
            db.execute('INSERT INTO meta VALUES (?,?)',('unit',p.encoded(meta)))
        unit=cls(rt)
        with unit.transaction() as db:unit.event(db,'admitted',meta)
        return unit

    def snapshot(self):
        # The sealed reader limits an entire journal event to the 2 MiB raw
        # response limit. Base64 plus a decoded value can exceed that. Keep the
        # same audit grammar here, with a bounded 8 MiB envelope, not a larger
        # provider read. No changes to the sealed reader or historical journals.
        self.rt.storage_guard()
        with sqlite3.connect(self.path.as_uri()+'?mode=ro',uri=True) as db:
            db.execute('BEGIN');meta,rows=self.meta(db),self.records(db)
            p.require(meta['registration_sha256']==p.sha(meta['registration'])==self.rt.identity
                      and meta['registration']==self.rt.record,'Durable registration binding changed')
            last,previous,seen_meta,sent={},'genesis',None,[]
            grammar={'dispatched':{'reserved'},'not_sent':{'reserved'},'accepted':{'dispatched'},
                     'rejected':{'dispatched'},'unknown':{'dispatched'}}
            for data,prev,h in db.execute('SELECT data,prev,hash FROM events ORDER BY seq'):
                event=prior.strict_json(data.encode(),8*1024*1024);action,value=event['action'],event['value']
                p.require(prev==previous and p.sha({'event':event,'previous':prev})==h,'Journal chain changed');previous=h
                p.require(seen_meta is None or not seen_meta['closed'],'Event after closure')
                if action=='admitted':
                    p.require(seen_meta is None,'Duplicate admission');seen_meta=value
                elif action=='closed':
                    p.require(seen_meta is not None and not seen_meta['closed'],'Duplicate closure')
                    clean=lambda x:{k:v for k,v in x.items() if k not in ('closed','closed_at','stop_reason')}
                    p.require(clean(value)==clean(seen_meta),'Closure identity changed');seen_meta=value
                else:
                    pos=value['position'];old=last.get(pos)
                    p.require(type(pos) is int and 0<=pos<16,'Invalid journal position')
                    job=self.m['requests'][pos]
                    p.require(value['id']==job['prospective_request_id'] and value['payload_sha256']==job['payload_sha256'],
                              'Journal request identity changed')
                    if action=='reserved':p.require(old is None and pos==len(last) and all(r['state']=='accepted' for r in last.values()),'Replay/order violation')
                    else:p.require(old is not None and old['state'] in grammar.get(action,set()),'Invalid journal transition')
                    p.require(value['state']==action,'Journal state differs');last[pos]=value
                    if action=='dispatched':sent.append(value['id'])
            p.require(meta==seen_meta and last=={r['position']:r for r in rows} and len(sent)==len(set(sent)), 'Journal/table mismatch')
            for row in rows:
                saved=row['capture']
                if saved is not None:
                    raw=base64.b64decode(saved['raw_base64'],validate=True)
                    p.require(len(raw)<=2097152 and hashlib.sha256(raw).hexdigest()==saved['raw_sha256']
                              and len(raw)==saved['captured_bytes'],'Captured body changed/too large')
            child=sum(r['exposure'] for r in rows);total=self.rt.outer_total+max(0,child-self.rt.outer)
            return {'unit':meta,'requests':rows,'dispatches':len(sent),'planned':16,'journal_tail':previous,
                'child_estimated_reserved_usd':prior.dollars(child),'outer_retained_reserve_usd':prior.dollars(self.rt.outer),
                'child_excess_usd':prior.dollars(max(0,child-self.rt.outer)),'simulated_total_usd':prior.dollars(total),
                'all_outer_claims_included':True,'simulated_remaining_usd':prior.dollars(max(0,prior.ticks('50')-total)),
                'child_counted_twice':False}


class HTTPRegistry:
    """The reviewed HTTP registry interface adapted to the frozen 16-slot plan."""
    def __init__(self,unit):self.unit=unit;self.runtime=unit.rt
    def get_manifest(self,iid):
        p.require(iid==self.runtime.identity,'Wrong intent');return deepcopy(self.runtime.transport_manifest)
    def reserve(self,iid,uid,slot,attempt,ctx):
        rt=self.runtime
        p.require(iid==rt.identity and uid==rt.uid and type(attempt) is int and attempt==0,'No retries or alternate unit')
        p.require(type(slot) is int and 0<=slot<16 and ctx=={'payload':self.unit.m['requests'][slot]['payload']},'Exact serialization context')
        return self.unit.reserve(slot)['id']
    def row(self,rid):return next(r for r in self.unit.snapshot()['requests'] if r['id']==rid)
    def dispatch(self,rid):return self.unit.transition(self.row(rid)['position'],'dispatched')
    def not_sent(self,rid,reason='credential_unavailable'):return self.unit.transition(self.row(rid)['position'],'not_sent',failure=reason)
    def uncertain(self,rid,reason,saved):
        return self.unit.transition(self.row(rid)['position'],'unknown',failure=reason,capture=normalize_capture(saved))
    def snapshot(self):return self.unit.snapshot()
    def complete(self,rid,response,saved,dispatched_at):
        row=self.row(rid);rt=self.runtime;job=self.unit.m['requests'][row['position']]
        failure=None
        try:rt.fresh(before_dispatch=False)
        except (ValueError,KeyError,TypeError,OSError):failure='post_response_integrity_failure'
        if rt.clock()-dispatched_at>timedelta(seconds=240) or rt.clock()>rt.deadline:failure=failure or 'post_response_time_overrun'
        value,bill,decode_failure=prior.decode(self.unit.m,job,response['http_status'],response['raw'])
        failure=failure or decode_failure
        return self.unit.transition(row['position'],'accepted' if failure is None else 'rejected',
            capture=normalize_capture(saved),value=value,bill=bill,failure=failure)


def normalize_capture(saved):
    return {'status':saved['http_status'],'complete':saved['complete'],'raw_base64':saved['body_base64'],
        'raw_sha256':saved['body_sha256'],'captured_bytes':saved['bytes'],'truncated_capture':saved.get('truncated_capture',False),
        'profile':saved['profile'],'limits':saved['limits']}


class HTTPAttempt(http_core.HTTPAttempt):
    """Reviewed HTTP interfaces plus final-boundary/time/capture checks.

Actual HTTPSConnection, credential callback, POST, getresponse, bounded read and
close run here. Tests replace HTTPSConnection and secure_credential only; there
is no high-level transport factory or alternate mock branch in this adapter.
"""
    def __init__(self,registry):super().__init__(registry,credential_supplier=registry.runtime.credential)
    def exchange(self,iid,uid,slot,attempt,ctx):
        rt=self.runtime;rt.admit();m=self.registry.get_manifest(iid);rt.admit(m)
        prof=http_core.profile(m,m['rows'][slot]);endpoint=urlsplit(prof['endpoint'])
        p.require(prof=={k:rt.record['account'][k] for k in ('endpoint','auth_style','model')}
            and endpoint.scheme=='https' and endpoint.hostname=='generativelanguage.googleapis.com'
            and endpoint.path=='/v1beta/interactions' and not endpoint.query and not endpoint.fragment
            and not endpoint.username and not endpoint.password and endpoint.port in (None,443),'Exact clean HTTPS endpoint required')
        rid=self.registry.reserve(iid,uid,slot,attempt,ctx)
        try:
            key=self.credential_supplier(prof)
            p.require(type(key) is str and key and key.isascii() and not any(c.isspace() for c in key),'Invalid credential')
        except BaseException:
            self.registry.not_sent(rid);raise ValueError('Credential boundary stopped; no resend') from None
        limits=http_core.p.request_limits(m,m['rows'][slot]);limit=limits['max_response_bytes']
        conn=None;raw=b'';status=None
        try:
            rt.fresh();self.registry.dispatch(rid)
            # Durable dispatch intent precedes construction as well as request.
            conn=http.client.HTTPSConnection(endpoint.hostname,port=443,timeout=limits['timeout_seconds'])
            rt.fresh();dispatched_at=rt.time_guard()
            conn.request('POST',endpoint.path,body=p.encoded(ctx['payload']).encode(),
                         headers={'Content-Type':'application/json','x-goog-api-key':key})
            response=conn.getresponse();status=response.status;raw=response.read(limit+1)
            p.require(type(raw) is bytes and len(raw)<=limit and getattr(response,'length',None) in (None,0),'Incomplete/oversized response')
            saved={**http_core.capture(raw,status,True),'profile':prof,'limits':limits}
            return self.registry.complete(rid,{'raw':raw,'http_status':status},saved,dispatched_at)
        except BaseException as exc:
            if isinstance(exc,http.client.IncompleteRead):raw=exc.partial
            row=self.registry.row(rid)
            if row['state']=='reserved':self.registry.not_sent(rid,'pre_send_guard')
            elif row['state']=='dispatched':
                data=raw[:limit] if type(raw) is bytes else b''
                saved={**http_core.capture(data,status,False),'profile':prof,'limits':limits,
                       'truncated_capture':type(raw) is bytes and len(raw)>limit}
                self.registry.uncertain(rid,'transport_or_capture_uncertain',saved)
            raise ValueError('HTTP attempt stopped; retained identity/cost, no retry') from None
        finally:
            key=None
            if conn is not None:
                try:conn.close()
                except OSError:pass


def run_authorized(identity,uid):
    rt=ProductionResolver().resolve(identity)
    rt.pre_storage();rt.store.prepare();rt.fresh()
    writer=AdmissionWriter(rt.store,rt.reader,rt.clock)
    envelope={'unit_id':uid,'request_id':p.sha({'unit':identity}),'logical_id':p.sha({'finer_plan':prior.PLAN_SHA}),
              'payload_sha256':p.sha({'requests':rt.plan['requests']}),'reserve_usd':'7.100000'}
    writer.admit(rt.binding,envelope)
    with writer.locked():
        rt.fresh()
        with writer.transaction() as db:
            _,rows=writer._bind(db,rt.binding)
            p.require(rows[uid]['state']=='reserved' and not any(r['state'] in ('claimed','uncertain') for r in rows.values()),'Consumed/concurrent execution')
            claimed=writer._transition(db,rows[uid],'claimed','execution_claimed')
            rt.outer,rt.uid=claimed['reserve'],uid
            rt.outer_total=prior.ticks(rt.anchor['inspection']['liabilities']['estimated_reserved_usd'])+sum(r['reserve'] for r in rows.values())
            writer.audit(db)
        rt.active=True
        try:
            unit=Unit.create(rt);registry=HTTPRegistry(unit);reason='all_sixteen_completed'
            for pos,job in enumerate(unit.m['requests']):
                try:row=HTTPAttempt(registry).exchange(identity,uid,pos,0,{'payload':job['payload']})
                except (ValueError,KeyError,TypeError,OSError):reason='boundary_or_transport_stop';break
                if row['state']!='accepted':reason=row['failure'];break
            unit.close(reason);snapshot=unit.snapshot()
            records={r['position']:{'state':{'not_sent':'not_dispatched','reserved':'not_dispatched','dispatched':'unknown'}.get(r['state'],r['state']),
                        'value':r['value'],'payload_sha256':r['payload_sha256']} for r in snapshot['requests']}
            try:acceptance=prior.proposal.inspect_results(unit.m,records,semantic_review_complete=False)
            except (ValueError,KeyError,TypeError,OSError):acceptance={'engineering_rule_met':False,'decision':'inconclusive_source_integrity'}
            if 'diagnostic' in acceptance:acceptance['diagnostic']['fixture_only']=rt.record['test_only']
            state='fixture_completed' if reason=='all_sixteen_completed' else 'uncertain'
            with writer.transaction() as db:
                writer.audit(db);writer._transition(db,claimed,state,'callback_completed' if state=='fixture_completed' else 'callback_uncertain');writer.audit(db)
            return {'version':VERSION,'binding_test_only':rt.record['test_only'],'production_enabled':False,'live_ready':False,
                'terminal_reason':reason,'budget':snapshot,'real_budget':deepcopy(rt.anchor['inspection']['liabilities']),
                'acceptance':acceptance,'inspection_checks':rt.checks,'implementation_sha256':rt.implementation,
                'registration_sha256':identity,'actual_provider_behavior_verified':False,'schema_acceptance_verified':False,
                'semantic_review_complete':False,'automatic_successor':False,'bindings':{'production':len(PRODUCTION_INTENTS),
                    'storage':len(STORAGE_BINDINGS),'credential':len(SECURE_CREDENTIAL_PROVIDERS)}}
        except BaseException:
            try:
                with writer.transaction() as db:
                    _,rows=writer.audit(db)
                    if rows[uid]['state']=='claimed':writer._transition(db,rows[uid],'uncertain','callback_uncertain')
            except BaseException:pass
            raise
        finally:rt.active=False
