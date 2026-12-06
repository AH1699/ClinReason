"""One specifically authorized fixed unit. No general production enrollment.

Uses the sealed v2 reader/writer, request gate and actual HTTP adapter. The v2
default resolver and its registries are not modified. This version owns exactly
one pinned enrollment, consent, source contract and consumed-plan identity.
"""
from copy import deepcopy
from datetime import datetime,timedelta,timezone
from pathlib import Path
import json
import os
import sqlite3

from . import finer_production_v2 as v

p=v.p;atomic=v.atomic;prior=v.prior
VERSION='finer-live-v3-one-unit'
UNIT_ID='9ad5c5cd-6b4b-445d-9805-30f35d316582'
DIRECTORY='work/finer-stage-v3-live-001'
STORE_DIRECTORY='work/finer-stage-v3-coordinator'
ENROLLMENT='data/audit/finer_live_v3_enrollment.json'
ENROLLMENT_SHA='a8170d8f36e09244273b1c71d6fa13eb8d77994e1f46daa70c8bae96b472347d'
CONSENT='data/audit/finer_live_v3_authority.json'
CONSENT_SHA='b35d994c493d0b7299575a786af4145151583b0306c83e6d26bfa6fbaefa446f'
EVIDENCE='data/audit/finer_live_v3_public_evidence.json'
EVIDENCE_SHA='83499bf32d8a702951536acb68af796c81efa2b0d0204f5ee63489b12ce7a253'
READY='data/audit/finer_live_v3_ready.json'
V2='data/audit/finer_production_v2_verified.json'
V2_SHA='eae2b2f785efe65bad5822fe23bf02066487e5d6219576a5d8f10976033afde0'
EXTRA_SOURCES=('benchmark/partner_beta/finer_live_v3.py','scripts/finer_live_v3.py','benchmark/local_settings.py')


def now():return datetime.now(timezone.utc)


def checked(path,sha):
    p.require(type(sha) is str and len(sha)==64,'Required specific binding not pinned')
    p.require(p.digest(p.ROOT/path)==sha,'Specific live binding changed: '+path)
    return p.read(p.ROOT/path)


def preserved():
    seal=checked(V2,V2_SHA)
    for path,sha in {**seal['protected_sha256'],**seal['artifact_sha256']}.items():
        p.require(p.digest(p.ROOT/path)==sha,'Sealed source/history changed: '+path)
    return seal


def source_hashes():return {**v.sources(),**{path:p.digest(p.ROOT/path) for path in EXTRA_SOURCES}}


def store_binding():
    value=checked(ENROLLMENT,ENROLLMENT_SHA)
    p.require(value['unit_id']==UNIT_ID and value['directory']==DIRECTORY and
        value['storage']['directory']==str(p.ROOT/STORE_DIRECTORY),'Wrong single-unit store')
    return deepcopy(value['storage'])


def credential_identity():
    path=p.ROOT/'.env.local';st=path.stat()
    p.require(path.is_file() and not path.is_symlink() and st.st_uid==os.getuid() and st.st_mode&0o077==0,
        'Existing private credential file required')
    return {'path':str(path),'device':st.st_dev,'inode':st.st_ino,'owner_uid':st.st_uid,'mtime_ns':st.st_mtime_ns}


def record_for_current_bindings():
    authority=checked(CONSENT,CONSENT_SHA);evidence=checked(EVIDENCE,EVIDENCE_SHA)
    plan,old_evidence=prior.read_inputs()
    p.require(authority['unit_id']==UNIT_ID and authority['max_calls']==16 and authority['reserve_usd']=='7.100000'
        and authority['cap_usd']=='50.000000' and authority['no_successor'] is True,'Specific finite authority mismatch')
    p.require(evidence['provider']=='google' and evidence['model']==plan['provider']['model']
        and evidence['endpoint']==plan['provider']['endpoint'] and evidence['generation_config']==plan['provider']['generation_config'],
        'Current provider/settings mismatch')
    for key in ('input_usd_per_million','output_including_thinking_usd_per_million'):
        p.require(evidence[key]==old_evidence[key]==plan['price_evidence']['saved'][key],'Price changed; no automatic repricing')
    expiry=min(datetime.fromisoformat(authority['valid_until']),datetime.fromisoformat(evidence['valid_until']),
        datetime.fromisoformat(old_evidence['valid_until']))
    p.require(datetime.fromisoformat(authority['not_before'])<=now() and
        datetime.fromisoformat(evidence['observed_at'])<=now() and now()+timedelta(seconds=240)<=expiry,'Consent/evidence expired')
    p.require(credential_identity()==authority['existing_credential_file'],'Known authorized credential source changed')
    return {'version':v.VERSION,'plan_sha256':prior.PLAN_SHA,'public_evidence_sha256':prior.EVIDENCE_SHA,
        'implementation_sha256':source_hashes(),'storage':store_binding(),'test_only':False,
        'authorization':{'scope':'single_fixed_schema_acceptance_validation_unit','not_before':authority['not_before'],
            'valid_until':expiry.isoformat(),'unit_seconds':3600,'max_calls':16,'reserve_usd':'7.100000','cap_usd':'50.000000'},
        'account':{'provider':'google','model':'gemini-3.8-flash','endpoint':'https://generativelanguage.googleapis.com/v1beta/interactions',
            'auth_style':'google_api_key','credential_ref':'existing_local_gemini_key'},
        'acceptance_contract':v.acceptance_contract(plan)}


class Store(v.BoundStore):
    def directory_guard(self):
        s=self.record['storage'];d=self.directory
        p.require(s==store_binding(),'Pinned coordinator cannot be replaced')
        p.require(d.is_absolute() and d.resolve()==d and d.is_dir() and not any(x.is_symlink() for x in (d,*d.parents)),
            'Unlinked pinned coordinator required')
        st=d.stat();p.require((st.st_dev,st.st_ino,st.st_uid)==(s['device'],s['inode'],s['owner_uid'])
            and st.st_uid==os.getuid() and st.st_mode&0o077==0,'Pinned coordinator identity changed')


class Writer(v.AdmissionWriter):
    def __init__(self,store,reader,clock=now):
        p.require(type(store) is Store and type(reader) is v.OwnedEvidence and reader.store is store,'Exact single-unit accounting')
        self.store,self.reader,self.clock=store,reader,clock;store.guard()


class Runtime(v.Runtime):
    def __init__(self,record):
        preserved();p.require(record==record_for_current_bindings(),'Exact current trusted binding required')
        self.record=deepcopy(record);self.identity=p.sha(record)
        self.plan,self.evidence=prior.read_inputs();self.plan_hash=p.sha(self.plan);self.evidence_hash=p.sha(self.evidence)
        self.implementation=deepcopy(record['implementation_sha256']);self.clock=now
        self.store=Store(record,self.identity);self.reader=v.OwnedEvidence(atomic.liability.DiskEvidence(),self.store)
        self.binding=atomic.liability.inspect(self.reader,self.clock());self.anchor=atomic.evidence(self.binding,self.reader,self.clock)
        p.require(self.plan==prior.proposal.build(self.anchor['inspection']['liabilities']),'Actual current base/frozen plan mismatch')
        for row in self.plan['requests']:
            p.require(row['prospective_request_id'] not in self.anchor['blocked'] and row['payload_sha256'] not in self.anchor['payloads'],
                'Already completed/uncertain/closed identity excluded')
        self.started=self.clock();self.last_checked=self.started
        self.deadline=min(self.started+timedelta(seconds=3600),datetime.fromisoformat(record['authorization']['valid_until']))
        self.path=self.store.directory/'finer-execution.sqlite';self.inode=None
        self.active=False;self.outer=None;self.outer_total=None;self.uid=None;self.checks=[]
        self.transport_manifest={'rows':[{'kind':'judge_first','model':r['payload']['model']} for r in self.plan['requests']],
            'judge_endpoint':record['account']['endpoint'],'fixture_only':False}

    def admit(self,manifest=None):
        p.require(self.record==record_for_current_bindings() and self.identity==p.sha(self.record),'Live binding revoked or changed')
        p.require(manifest is None or manifest==self.transport_manifest,'Exact manifest required')
        p.require(p.sha(self.plan)==self.plan_hash and p.sha(self.evidence)==self.evidence_hash,'Frozen plan/evidence changed')
        for path,sha in self.implementation.items():p.require(p.digest(p.ROOT/path)==sha,'Active implementation drift')
        for path,sha in self.plan['source_sha256'].items():p.require(p.digest(p.ROOT/path)==sha,'Active source drift')

    def execution_guard(self):
        p.require(self.active and self.uid==UNIT_ID,'Single durable execution claim required')
        writer=Writer(self.store,self.reader,self.clock)
        with writer.transaction() as db:
            _,rows=writer.audit(db)
            p.require(rows[self.uid]['state']=='claimed' and rows[self.uid]['reserve']==self.outer,'Durable claim changed')
            total=prior.ticks(self.anchor['inspection']['liabilities']['estimated_reserved_usd'])+sum(r['reserve'] for r in rows.values())
            p.require(total==self.outer_total and total<=prior.ticks('50'),'Actual aggregate claim risk')

    def credential(self,profile):
        self.execution_guard();self.fresh()
        p.require(profile=={k:self.record['account'][k] for k in ('endpoint','auth_style','model')},'Credential destination mismatch')
        p.require(credential_identity()==checked(CONSENT,CONSENT_SHA)['existing_credential_file'],'Credential source changed')
        from benchmark.local_settings import read_setting
        # Existing user-provided file only, no environment or alternate discovery.
        return read_setting(p.ROOT/'.env.local','GEMINI_API_KEY',environ={},secret=True)


class Unit(v.Unit):
    @classmethod
    def create(cls,rt):
        rt.execution_guard();rt.fresh();rt.storage_guard()
        fd=os.open(rt.path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
        st=os.fstat(fd);os.close(fd);rt.inode=(st.st_dev,st.st_ino)
        Writer(rt.store,rt.reader,rt.clock).register_child(rt.path)
        meta={'manifest_sha256':p.sha(rt.plan),'fixture':False,'closed':False,'stop_reason':None,
            'started_at':rt.started.isoformat(),'deadline':rt.deadline.isoformat(),
            'registration_sha256':rt.identity,'registration':deepcopy(rt.record)}
        with rt.store.writing(rt.path.name),sqlite3.connect(rt.path) as db:
            db.execute('PRAGMA synchronous=FULL')
            db.executescript('CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT); CREATE TABLE requests(pos INTEGER PRIMARY KEY,id TEXT UNIQUE,data TEXT); CREATE TABLE events(seq INTEGER PRIMARY KEY,data TEXT,prev TEXT,hash TEXT);')
            db.execute('INSERT INTO meta VALUES (?,?)',('unit',p.encoded(meta)))
        unit=cls(rt)
        with unit.transaction() as db:unit.event(db,'admitted',meta)
        return unit


def emit(event,**values):
    print(json.dumps({'event':event,'unit_id':UNIT_ID,'at':now().isoformat(),**values},sort_keys=True),flush=True)


class Registry(v.old.HTTPRegistry):
    def dispatch(self,rid):
        row=super().dispatch(rid)
        emit('durable_dispatch_intent',request_id=rid,position=row['position'])
        return row
    def complete(self,rid,response,saved,dispatched_at):
        row=super().complete(rid,response,saved,dispatched_at)
        emit('request_captured',request_id=rid,position=row['position'],http_status=response['http_status'],
            state=row['state'],failure=row['failure'],estimated_exposure_usd=prior.dollars(row['exposure']))
        return row


def run():
    ready=p.read(p.ROOT/READY)
    p.require(ready['version']==VERSION and ready['unit_id']==UNIT_ID and ready['implementation_sha256']==source_hashes()
        and ready['authority_sha256']==CONSENT_SHA and ready['evidence_sha256']==EVIDENCE_SHA
        and ready['enrollment_sha256']==ENROLLMENT_SHA,'Exact reviewed ready packet required')
    rt=Runtime(record_for_current_bindings());rt.pre_storage();rt.store.prepare();rt.fresh()
    writer=Writer(rt.store,rt.reader,rt.clock)
    envelope={'unit_id':UNIT_ID,'request_id':p.sha({'unit':rt.identity}),'logical_id':p.sha({'finer_plan':prior.PLAN_SHA}),
        'payload_sha256':p.sha({'requests':rt.plan['requests']}),'reserve_usd':'7.100000'}
    writer.admit(rt.binding,envelope)
    emit('paid_admission',max_calls=16,reserve_usd='7.100000',historical_base_usd=rt.anchor['inspection']['liabilities']['estimated_reserved_usd'])
    with writer.locked():
        rt.fresh()
        with writer.transaction() as db:
            _,rows=writer._bind(db,rt.binding)
            p.require(rows[UNIT_ID]['state']=='reserved' and not any(r['state'] in ('claimed','uncertain') for r in rows.values()),'Consumed/concurrent claim')
            claimed=writer._transition(db,rows[UNIT_ID],'claimed','execution_claimed')
            rt.outer,rt.uid=claimed['reserve'],UNIT_ID
            rt.outer_total=prior.ticks(rt.anchor['inspection']['liabilities']['estimated_reserved_usd'])+sum(r['reserve'] for r in rows.values())
            writer.audit(db)
        rt.active=True
        try:
            unit=Unit.create(rt);registry=Registry(unit);reason='all_sixteen_completed'
            for pos,job in enumerate(unit.m['requests']):
                try:row=v.old.HTTPAttempt(registry).exchange(rt.identity,UNIT_ID,pos,0,{'payload':job['payload']})
                except (ValueError,KeyError,TypeError,OSError):reason='boundary_or_transport_stop';break
                if row['state']!='accepted':reason=row['failure'];break
            unit.close(reason);snapshot=unit.snapshot()
            with writer.transaction() as db:
                writer.audit(db);state='fixture_completed' if reason=='all_sixteen_completed' else 'uncertain'
                writer._transition(db,claimed,state,'callback_completed' if state=='fixture_completed' else 'callback_uncertain');writer.audit(db)
            result={'version':VERSION,'unit_id':UNIT_ID,'terminal_reason':reason,'snapshot':snapshot,
                'actual_execution':True,'legacy_simulated_field_names_describe_actual_accounting_here':True,
                'request_acceptance':[v.request_acceptance(unit.m,r) for r in snapshot['requests']],
                'historical_budget':rt.anchor['inspection']['liabilities'],'no_resume':True,'no_successor':True,
                'original_holds_released':False,'outer_reserve_released':False,'invoice_claim':False}
            target=p.ROOT/DIRECTORY/'terminal.json'
            with target.open('x') as stream:json.dump(result,stream,ensure_ascii=False,sort_keys=True,indent=2);stream.flush();os.fsync(stream.fileno())
            emit('closed',reason=reason,dispatches=snapshot['dispatches'],planned=16,
                estimated_reserved_usd=snapshot['simulated_total_usd'],remaining_usd=snapshot['simulated_remaining_usd'])
            return result
        except BaseException:
            try:
                with writer.transaction() as db:
                    _,rows=writer.audit(db)
                    if rows[UNIT_ID]['state']=='claimed':writer._transition(db,rows[UNIT_ID],'uncertain','callback_uncertain')
            except BaseException:pass
            raise
        finally:rt.active=False
