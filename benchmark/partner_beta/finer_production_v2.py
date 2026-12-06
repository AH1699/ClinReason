"""Disabled additive acceptance-unit/own-ledger seam. No production enrollment.

One fixed, separately authorized validation unit may learn request acceptance
from its first PLANNED request. The first outcome is evidence for that payload,
not proof of schema enforcement, semantic adequacy or repeat consistency.
All cooperating writers share one pre-enrolled coordinator. No claim is made
that this advisory lock controls arbitrary external processes.
"""
from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import MappingProxyType
import base64
import json
import os
import sqlite3

from . import finer_production_v1 as old

p=old.p;atomic=old.atomic;prior=old.prior
VERSION='finer-production-v2-disabled-acceptance-unit'
PRODUCTION_ENABLED=False
PRODUCTION_INTENTS=MappingProxyType({})
STORAGE_BINDINGS=MappingProxyType({})
SECURE_CREDENTIAL_PROVIDERS=MappingProxyType({})
PROJECT_STORE_ID=old.PROJECT_STORE_ID
SOURCES=(*old.SOURCES,'benchmark/partner_beta/finer_production_v2.py')


def sources():return {path:p.digest(p.ROOT/path) for path in SOURCES}
def utc_now():return datetime.now(timezone.utc)
def evidence_reader():return atomic.liability.DiskEvidence()


def trusted_registration(identity):
    raise PermissionError('V2 production disabled before evidence, storage, credentials or HTTP')


def trusted_storage(identity):
    binding=STORAGE_BINDINGS.get(identity)
    p.require(binding is not None,'Project coordinator not enrolled')
    return deepcopy(binding)


def secure_credential(ref,profile):
    supplier=SECURE_CREDENTIAL_PROVIDERS.get(ref)
    p.require(callable(supplier),'Credential provider not enrolled')
    return supplier(deepcopy(profile))


def acceptance_contract(plan):
    return {'purpose':'one_fixed_schema_acceptance_validation_unit',
        'first_request_id':plan['requests'][0]['prospective_request_id'],
        'first_payload_sha256':plan['requests'][0]['payload_sha256'],
        'all_payloads_sha256':p.sha([x['payload_sha256'] for x in plan['requests']]),
        'all_schemas_sha256':p.sha([x['payload']['response_format'] for x in plan['requests']]),
        'validator_sources_sha256':p.sha(plan['source_sha256']),
        'prior_acceptance_asserted':False,'extra_preflight_allowed':False}


def validate_registration(record,identity):
    p.require(type(record) is dict and set(record)=={'version','plan_sha256','public_evidence_sha256',
        'implementation_sha256','storage','authorization','account','test_only','acceptance_contract'},'Exact v2 registration required')
    p.require(p.sha(record)==identity and record['version']==VERSION,'Registration identity changed')
    p.require(type(record['test_only']) is bool,'Explicit scope required; it never bypasses validation')
    p.require(record['plan_sha256']==prior.PLAN_SHA and record['public_evidence_sha256']==prior.EVIDENCE_SHA,'Frozen inputs required')
    p.require(record['implementation_sha256']==sources(),'Implementation binding changed')
    auth=record['authorization'];s=record['storage'];account=record['account']
    p.require(set(auth)=={'scope','not_before','valid_until','unit_seconds','max_calls','reserve_usd','cap_usd'},'Exact authority shape')
    p.require(auth['scope']=='single_fixed_schema_acceptance_validation_unit' and type(auth['unit_seconds']) is int
        and type(auth['max_calls']) is int and auth['unit_seconds']==3600 and auth['max_calls']==16
        and auth['reserve_usd']=='7.100000' and auth['cap_usd']=='50.000000','Fixed finite authority required')
    p.require(set(account)=={'provider','model','endpoint','auth_style','credential_ref'} and account=={
        'provider':'google','model':'gemini-3.8-flash','endpoint':'https://generativelanguage.googleapis.com/v1beta/interactions',
        'auth_style':'google_api_key','credential_ref':account['credential_ref']},'Exact provider profile required')
    p.require(type(account['credential_ref']) is str and account['credential_ref'].isidentifier(),'Opaque credential reference required')
    p.require(set(s)=={'store_id','directory','device','inode','owner_uid','files'} and s['store_id']==PROJECT_STORE_ID,
        'Exact coordinator binding required')
    p.require(s==trusted_storage(s['store_id']),'Per-unit registration cannot replace coordinator')
    p.require(set(s['files'])=={'claims.sqlite','project.lock'} and all(type(v) is list and len(v)==2
        and all(type(n) is int for n in v) for v in s['files'].values()),'Existing coordinator file identities required')
    start,end=map(datetime.fromisoformat,(auth['not_before'],auth['valid_until']))
    p.require(start.tzinfo is not None and end.tzinfo is not None and start<=utc_now()
        and utc_now()+timedelta(seconds=240)<=end,'Authority expired or unzoned')
    old.check_seal();plan,evidence=prior.read_inputs()
    p.require(record['acceptance_contract']==acceptance_contract(plan),'Exact acceptance-validation purpose/bindings required')
    p.require(all(evidence[k]==plan['provider'][k] for k in ('model','endpoint','generation_config')),'Provider/settings evidence mismatch')
    # No assertion that acceptance already happened. The gate below is durable
    # per-request evidence plus the exact finite validation authority, never a flag.
    return plan,evidence


class BoundStore(old.BoundStore):
    def __init__(self,record,identity):
        self.record=deepcopy(record);self.registration_identity=identity
        self.directory=Path(record['storage']['directory'])
        self.path=self.directory/'claims.sqlite';self.lock_path=self.directory/'project.lock'
        self.key=p.sha({'project_store_id':PROJECT_STORE_ID})
        self.inodes={k:tuple(v) for k,v in record['storage']['files'].items()}
        self.sidecars=set();self.guard()

    def directory_guard(self):
        s=self.record['storage'];d=self.directory
        p.require(s==trusted_storage(s['store_id']),'Coordinator binding revoked or changed')
        p.require(d.is_absolute() and d.resolve()==d and d.is_dir() and not any(x.is_symlink() for x in (d,*d.parents)),
            'Existing exact unlinked coordinator required')
        p.require(d!=Path('/') and d!=p.ROOT and not p.ROOT.is_relative_to(d),'Broad directory forbidden')
        st=d.stat();p.require((st.st_dev,st.st_ino,st.st_uid)==(s['device'],s['inode'],s['owner_uid'])
            and st.st_uid==os.getuid() and st.st_mode&0o077==0,'Coordinator identity/permissions changed')

    def prepare(self):
        # Initialization is a separate, unimplemented real enrollment operation.
        # Never recreate missing files or silently re-anchor an empty store.
        self.guard()

    @contextmanager
    def writing(self,name):
        p.require(name in ('claims.sqlite','finer-execution.sqlite'),'Unknown owned writer')
        sidecar=name+'-journal';p.require(sidecar not in self.sidecars,'Reentrant owned writer')
        p.require(not (self.directory/sidecar).exists(),'Uncertain prior journal; no automatic recovery')
        self.sidecars.add(sidecar)
        try:yield
        finally:self.sidecars.remove(sidecar)

    def inventory(self):
        self.guard()
        # The registered coordinator owns this table. Exact path/inode bindings
        # survive process/registration changes; an unknown DB is never cost zero.
        with sqlite3.connect(self.path.as_uri()+'?mode=ro',uri=True) as db:
            registered={name:(dev,ino) for name,dev,ino in db.execute('SELECT name,device,inode FROM own_files')}
            bindings=db.execute('SELECT binding_sha256 FROM coordinator_identity').fetchall()
            p.require(bindings==[(p.sha(self.record['storage']),)],'Persisted coordinator enrollment changed')
        p.require(registered.get('claims.sqlite')==self.inodes['claims.sqlite'] and
            set(registered)<= {'claims.sqlite','finer-execution.sqlite'},'Owned inventory changed')
        entries=list(self.directory.iterdir())
        p.require(not any(f.is_symlink() or f.is_dir() for f in entries),'Unknown linked/nested own storage')
        actual={f.name for f in entries if atomic.liability.LEDGER_NAME.search(f.name)}
        p.require(actual==set(registered)|(actual & self.sidecars),'Unknown/missing/uncertain own ledger inventory')
        for name,identity in registered.items():
            f=self.directory/name;st=f.stat()
            p.require(not f.is_symlink() and f.is_file() and st.st_nlink==1 and (st.st_dev,st.st_ino)==identity
                and st.st_uid==os.getuid() and st.st_mode&0o077==0,'Owned ledger identity/alias changed')
        p.require(len(set(registered.values()))==len(registered),'Duplicate owned ledger aliases')
        return registered


class OwnedEvidence:
    """Historical reader with an explicit separately-audited coordinator inventory.

Only registered own files (and the current exact SQLite writer sidecar) are
partitioned out of the historical scan. All historical hashes stay required.
Own claims are added once by AdmissionWriter, not folded into historical base.
"""
    def __init__(self,historical,store):self.historical,self.store=historical,store
    def read(self,rel):return self.historical.read(rel)
    def ledgers(self):
        owned=self.store.inventory();raw=self.historical.ledgers()
        p.require(len(raw)==len(set(raw)),'Duplicate ledger aliases')
        relative={str(self.store.directory/name) for name in (*owned,*self.store.sidecars)}
        if self.store.directory.is_relative_to(p.ROOT):
            relative|={str((self.store.directory/name).relative_to(p.ROOT)) for name in (*owned,*self.store.sidecars)}
            p.require({str((self.store.directory/name).relative_to(p.ROOT)) for name in owned}<=set(raw),
                'Registered own ledger absent from project scan')
        # Unknown work paths survive this partition and are rejected by the
        # unchanged historical inspection's exact 18-ledger inventory check.
        return tuple(sorted(x for x in raw if x not in relative))


class AdmissionWriter(old.AdmissionWriter):
    def __init__(self,store,reader,clock=utc_now):
        p.require(type(store) is BoundStore and type(reader) is OwnedEvidence and reader.store is store,
            'Bound own-store reader/writer required')
        self.store,self.reader,self.clock=store,reader,clock;store.guard()

    @contextmanager
    def transaction(self):
        with self.store.writing('claims.sqlite'),super().transaction() as db:yield db

    def audit(self,db):
        anchor,rows=super().audit(db)
        expected={'claims.sqlite':self.store.inodes['claims.sqlite']}
        actual={name:(dev,ino) for name,dev,ino in db.execute('SELECT name,device,inode FROM own_files')}
        p.require(db.execute('SELECT binding_sha256 FROM coordinator_identity').fetchall()[0][0]==p.sha(self.store.record['storage'])
            and db.execute('SELECT COUNT(*) FROM coordinator_identity').fetchone()[0]==1,'Coordinator identity changed')
        p.require(actual.get('claims.sqlite')==expected['claims.sqlite'] and set(actual)<={'claims.sqlite','finer-execution.sqlite'},
            'Coordinator ownership metadata changed')
        return anchor,rows

    def register_child(self,path):
        p.require(path==self.store.directory/'finer-execution.sqlite','Exact child ledger required')
        st=path.stat()
        with self.transaction() as db:
            self.audit(db)
            db.execute('INSERT INTO own_files VALUES (?,?,?)',(path.name,st.st_dev,st.st_ino))


class ProductionResolver:
    def resolve(self,identity):
        record=trusted_registration(identity)  # Unconditional default deny before I/O.
        plan,evidence=validate_registration(record,identity)
        return Runtime(record,identity,plan,evidence)


class Runtime(old.Runtime):
    def __init__(self,record,identity,plan,evidence):
        self.record,self.identity=deepcopy(record),identity
        self.plan,self.evidence=deepcopy(plan),deepcopy(evidence)
        self.plan_hash,self.evidence_hash=p.sha(plan),p.sha(evidence)
        self.implementation=deepcopy(record['implementation_sha256']);self.clock=utc_now
        self.store=BoundStore(record,identity);self.reader=OwnedEvidence(evidence_reader(),self.store)
        self.binding=atomic.liability.inspect(self.reader,self.clock());self.anchor=atomic.evidence(self.binding,self.reader,self.clock)
        p.require(plan==prior.proposal.build(self.anchor['inspection']['liabilities']),'Frozen plan/base mismatch')
        for row in plan['requests']:
            p.require(row['prospective_request_id'] not in self.anchor['blocked'] and row['payload_sha256'] not in self.anchor['payloads'],
                'Historical request/payload excluded')
        self.started=self.clock();self.last_checked=self.started
        self.deadline=min(self.started+timedelta(seconds=3600),datetime.fromisoformat(record['authorization']['valid_until']),
            datetime.fromisoformat(evidence['valid_until']))
        self.path=self.store.directory/'finer-execution.sqlite';self.inode=None
        self.active=False;self.outer=None;self.outer_total=None;self.uid=None;self.checks=[]
        self.transport_manifest={'rows':[{'kind':'judge_first','model':r['payload']['model']} for r in plan['requests']],
            'judge_endpoint':record['account']['endpoint'],'fixture_only':record['test_only']}

    def admit(self,manifest=None):
        p.require(trusted_registration(self.identity)==self.record,'Registration revoked or changed')
        p.require(manifest is None or manifest==self.transport_manifest,'Exact transport manifest required')
        p.require(p.sha(self.plan)==self.plan_hash and p.sha(self.evidence)==self.evidence_hash,'Plan/evidence changed')
        p.require(self.record['acceptance_contract']==acceptance_contract(self.plan),'Acceptance scope changed')
        for path,want in self.implementation.items():p.require(p.digest(p.ROOT/path)==want,'Implementation drift')
        p.require(p.digest(p.ROOT/prior.PLAN)==prior.PLAN_SHA and p.digest(p.ROOT/prior.EVIDENCE)==prior.EVIDENCE_SHA,'Frozen input drift')
        for path,want in self.plan['source_sha256'].items():p.require(p.digest(p.ROOT/path)==want,'Source drift')

    def execution_guard(self):
        p.require(self.active and self.uid is not None,'Durable execution claim required')
        writer=AdmissionWriter(self.store,self.reader,self.clock)
        with writer.transaction() as db:
            _,rows=writer.audit(db)
            p.require(rows[self.uid]['state']=='claimed' and rows[self.uid]['reserve']==self.outer,'Claim changed')
            total=prior.ticks(self.anchor['inspection']['liabilities']['estimated_reserved_usd'])+sum(r['reserve'] for r in rows.values())
            p.require(total==self.outer_total and total<=prior.ticks('50'),'Aggregate claim/cap drift')

    def credential(self,profile):
        self.fresh();account=self.record['account']
        p.require(profile=={k:account[k] for k in ('endpoint','auth_style','model')},'Credential destination mismatch')
        return secure_credential(account['credential_ref'],profile)


class Unit(old.Unit):
    @classmethod
    def create(cls,rt):
        rt.execution_guard();rt.fresh();rt.storage_guard()
        fd=os.open(rt.path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
        st=os.fstat(fd);os.close(fd);rt.inode=(st.st_dev,st.st_ino)
        AdmissionWriter(rt.store,rt.reader,rt.clock).register_child(rt.path)
        meta={'manifest_sha256':p.sha(rt.plan),'fixture':rt.record['test_only'],'closed':False,'stop_reason':None,
            'started_at':rt.started.isoformat(),'deadline':rt.deadline.isoformat(),
            'registration_sha256':rt.identity,'registration':deepcopy(rt.record)}
        with rt.store.writing(rt.path.name),sqlite3.connect(rt.path) as db:
            db.execute('PRAGMA synchronous=FULL')
            db.executescript('CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT); CREATE TABLE requests(pos INTEGER PRIMARY KEY,id TEXT UNIQUE,data TEXT); CREATE TABLE events(seq INTEGER PRIMARY KEY,data TEXT,prev TEXT,hash TEXT);')
            db.execute('INSERT INTO meta VALUES (?,?)',('unit',p.encoded(meta)))
        unit=cls(rt)
        with unit.transaction() as db:unit.event(db,'admitted',meta)
        return unit

    @contextmanager
    def transaction(self):
        with self.rt.store.writing(self.path.name),super().transaction() as db:yield db

    def reserve(self,pos):
        saved=self.snapshot();rows=saved['requests']
        if pos:
            first=rows[0] if rows else None
            p.require(first is not None and first['state']=='accepted' and first['id']==self.rt.record['acceptance_contract']['first_request_id'],
                'Durable valid first planned outcome required; no acceptance inheritance')
            p.require(request_acceptance(self.m,first)['request_accepted_observed'],'First request acceptance unverified')
        return super().reserve(pos)


def request_acceptance(plan,row):
    """Separates request acceptance from output validation and later adequacy."""
    capture=row['capture'];observed=False
    if capture and capture['complete'] and capture['status']==200:
        try:
            raw=prior.strict_json(base64.b64decode(capture['raw_base64'],validate=True),2097152)
            observed=raw.get('model')==plan['provider']['model'] and raw.get('status')=='completed'
        except (ValueError,TypeError,KeyError):pass
    return {'request_id':row['id'],'payload_sha256':row['payload_sha256'],
        'schema_sha256':p.sha(plan['requests'][row['position']]['payload']['response_format']),
        'request_accepted_observed':observed,'local_output_and_evidence_valid':row['state']=='accepted',
        'provider_schema_enforcement_verified':False,'semantic_clinical_adequacy_verified':False,
        'repeat_consistency_proven':False,'acceptance_scope':'this_exact_payload_only',
        'capture_sha256':capture['raw_sha256'] if capture else None}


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
            p.require(rows[uid]['state']=='reserved' and not any(r['state'] in ('claimed','uncertain') for r in rows.values()),'Consumed/concurrent claim')
            claimed=writer._transition(db,rows[uid],'claimed','execution_claimed')
            rt.outer,rt.uid=claimed['reserve'],uid
            rt.outer_total=prior.ticks(rt.anchor['inspection']['liabilities']['estimated_reserved_usd'])+sum(r['reserve'] for r in rows.values())
            writer.audit(db)
        rt.active=True
        try:
            unit=Unit.create(rt);registry=old.HTTPRegistry(unit);reason='all_sixteen_completed'
            for pos,job in enumerate(unit.m['requests']):
                try:row=old.HTTPAttempt(registry).exchange(identity,uid,pos,0,{'payload':job['payload']})
                except (ValueError,KeyError,TypeError,OSError):reason='boundary_or_transport_stop';break
                if row['state']!='accepted':reason=row['failure'];break
            unit.close(reason);snapshot=unit.snapshot()
            state='fixture_completed' if reason=='all_sixteen_completed' else 'uncertain'
            with writer.transaction() as db:
                writer.audit(db);writer._transition(db,claimed,state,'callback_completed' if state=='fixture_completed' else 'callback_uncertain');writer.audit(db)
            return {'version':VERSION,'binding_test_only':rt.record['test_only'],'production_enabled':False,'live_ready':False,
                'terminal_reason':reason,'budget':snapshot,'historical_budget':deepcopy(rt.anchor['inspection']['liabilities']),
                'request_acceptance':[request_acceptance(unit.m,r) for r in snapshot['requests']],
                'extra_preflight_calls':0,'schema_enforcement_verified':False,'semantic_review_complete':False,
                'automatic_successor':False,'all_cooperating_writers_require_same_coordinator':True,
                'arbitrary_external_writers_controlled':False}
        except BaseException:
            try:
                with writer.transaction() as db:
                    _,rows=writer.audit(db)
                    if rows[uid]['state']=='claimed':writer._transition(db,rows[uid],'uncertain','callback_uncertain')
            except BaseException:pass
            raise
        finally:rt.active=False
