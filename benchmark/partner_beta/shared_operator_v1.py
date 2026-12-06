"""Versioned shared registry/runtime join; no production installation enabled.

OwnedCoordinator is financial authority. The existing execute_unit and
HTTPAttempt drive this adapter. Synthetic HTTP is a strictly registered boundary,
not a fixture runner/FixtureStore substitute. Acceptance never invokes secure
handles; the prospective transport branch is inactive and is not live-tested.
"""
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass
import base64
import hashlib
import http.client as stdlib_http_client
import json
import os
from pathlib import Path
import shutil
import threading
from types import MappingProxyType, MethodType
from urllib.parse import urlsplit
from unittest.mock import patch

from . import owned_coordinator_v1 as owned
from . import gated_controller_v3 as controller
from . import gated_http_v1 as http
from . import offline_operator_v1 as formatting
from . import https_observation_v1 as observation

p, policy, coverage = owned.p, owned.policy, owned.coverage
VERSION = 'shared-owned-operator-v1-corrected'
SELF = 'benchmark/partner_beta/shared_operator_v1.py'
ARCHIVE = 'benchmark/partner_beta/shared_archive_v1.py'
CLI = 'scripts/shared_operator_v1.py'
PARENT = 'data/audit/owned_coordinator_v1_verified.json'
PARENT_SHA = '63c4fa4cb0fbab6e4e52d547787fa7ff5eab780b0f622aef8de5986e27a1ab0e'
BASE = p.ROOT / 'data/fixtures/shared_operator_v1'
ORIGINS = p.ROOT / 'data/provenance/shared_operator_v1'
NAMES = ('owned-shared-join-a', 'owned-shared-join-b')
CEILINGS = dict(zip(NAMES, (272, 5)))
FAULTS = {NAMES[0]: (), NAMES[1]: ({'slot':1,'attempt':0,'fault':'unclear'}, {'slot':4,'attempt':0,'fault':'timeout'})}
_PRODUCTION_OPERATORS = MappingProxyType({})
_PRODUCTION_TRANSPORTS = MappingProxyType({})
_SYNTHETIC_OPERATORS = {}
_ISOLATED_BOUND_OPERATORS = {}
_ISOLATED_BOUND_TRANSPORTS = {}
_RUNNING = {}
_MUTEX = threading.Lock()
_ORIGINAL_SEND = http.MockConnection.request
_ORIGINAL_HTTPS = stdlib_http_client.HTTPSConnection
_ORIGINAL_PROFILE = http.profile


def request_profile(m,row):
    if m.get('semantic_version')==owned.semantic.VERSION:
        return owned.semantic.profile(m,row)
    if 'experimental_profile' in m:
        p.require(row['kind']=='judge_first' and row['model']==m['experimental_profile']['model'],'Experimental judge profile mismatch')
        return deepcopy(m['experimental_profile'])
    return _ORIGINAL_PROFILE(m,row)


def sources():
    p.require(p.digest(p.ROOT/PARENT)==PARENT_SHA,'Accepted coordinator receipt changed')
    prior=p.read(p.ROOT/PARENT)
    p.require(all(owned.experiments.source_matches(n,h) for n,h in prior['artifact_sha256'].items()),'Accepted coordinator history changed')
    return {**coverage.sources(),PARENT:PARENT_SHA,owned.SELF:p.digest(p.ROOT/owned.SELF),
            **{n:p.digest(p.ROOT/n) for n in (SELF,ARCHIVE,CLI,owned.experiments.SELF,'benchmark/partner_beta/gated_http_v1.py',
                'benchmark/partner_beta/https_observation_v1.py',owned.semantic.SELF,
                'benchmark/partner_beta/anchored_components_v1.py','benchmark/partner_beta/anchored_components_v2.py',
                'benchmark/partner_beta/allowance_epoch_v1.py','benchmark/partner_beta/allowance_enforcement_v1.py',
                'data/proposals/project_allowance_20261110_v1.json',
                'data/audit/allowance_enforcement_v1_plan.json',
                owned.semantic.REVIEW_SOURCE)}}


def paths(uid):
    bound=[e for (_,name),e in _ISOLATED_BOUND_OPERATORS.items() if name==uid]
    if bound:
        p.require(len(bound)==1 and bound[0].record.domain=='isolated-synthetic-no-real-novelty','Exact isolated origin required')
        root=bound[0].record.root
        return root/'packages'/uid,root/'origins'/uid
    installed={entry.uid for entry in _PRODUCTION_OPERATORS.values()}
    p.require(uid in NAMES or uid in installed,'No such code-owned run origin')
    package,origin=BASE/uid,ORIGINS/uid
    p.require(package==package.resolve() and origin==origin.resolve(),'Linked operator origin forbidden')
    return package,origin


def _new(path,value):
    with path.open('x',encoding='utf-8') as stream:
        stream.write(p.encoded(value));stream.flush();os.fsync(stream.fileno())


def _marks(path):
    s=path.stat();return [s.st_dev,s.st_ino,s.st_uid]


@dataclass(eq=False)
class _Entry:
    uid: str
    record: object
    consumed: bool = False
    supplier_callbacks: int = 0


@dataclass(frozen=True,eq=False)
class _TransportAuthority:
    project_id: str
    run_id: str
    accounts_json: str
    supplier_handles: object
    source_json: str
    connection_type: object = _ORIGINAL_HTTPS


def bound_authority(entry, transport):
    key=(entry.record.project_id,entry.uid)
    isolated=entry.record.domain=='isolated-synthetic-no-real-novelty'
    entries,transports=(_ISOLATED_BOUND_OPERATORS,_ISOLATED_BOUND_TRANSPORTS) if isolated else (_PRODUCTION_OPERATORS,_PRODUCTION_TRANSPORTS)
    p.require(entries.get(key) is entry and transports.get(key) is transport and type(transport) is _TransportAuthority and
              (transport.project_id,transport.run_id)==key and transport.source_json==entry.record.source_json,
              'No exact account-bound transport installation')
    if isolated:
        import tempfile
        p.require(entry.record.root.is_relative_to(Path(tempfile.gettempdir()).resolve()) and
                  not entry.record.root.is_relative_to(p.ROOT) and transport.connection_type is not _ORIGINAL_HTTPS,
                  'Injected HTTP only in isolated temporary installation')
    else:
        p.require(transport.connection_type is _ORIGINAL_HTTPS,'Actual connection implementation cannot be caller injected')
    return isolated


def run(project_id,uid):
    # Public production entry remains denied before storage, secrets or finance.
    entry=_PRODUCTION_OPERATORS.get((project_id,uid))
    if entry is None:raise PermissionError('Production operator catalogue empty; no activation or credential access')
    store=owned.ApplicationResolver().resolve(project_id)  # Complete real history required before claims.
    p.require(type(entry) is _Entry and entry.record is store.record and entry.uid==uid,'Exact application installation required')
    transport=_PRODUCTION_TRANSPORTS.get((project_id,uid))
    p.require(type(transport) is _TransportAuthority,'No authenticated installed transport authority')
    return _execute(entry,transport=transport)


class JoinedStore(owned.OwnedCoordinator):
    def close_known(self,token,closure):
        self._permit(token,'unit');uid=token.unit_id
        def apply(db,snap):
            unit=deepcopy(snap['tables']['units'][uid]);rows=[r for r in snap['tables']['requests'].values() if r['unit']==uid]
            p.require(unit['state']=='running' and rows and not any(r['state'] in ('reserved','dispatched','sent') for r in rows),
                      'Active/uncertain acknowledgement cannot be presented as a known closure')
            p.require(closure['version']==VERSION and closure['run_id']==uid and closure['plan_sha256']==unit['plan_sha256'] and
                      closure['request_sha256']=={r['id']:p.sha(r) for r in rows} and closure['known_operator_closed'] is True,
                      'Closure does not bind the authoritative terminal rows')
            unsettled=any(r['id'] in snap['accounting']['financial_uncertainty'] for r in rows)
            unit.update(state='closed_uncertain' if unsettled or any(r['state']=='unknown' for r in rows) else 'closed',closure=p.sha(closure))
            self._set(db,'units',uid,unit)
        self._write('joined-close:'+uid,'joined_known_close',apply)
        self.permits={key:value for key,value in self.permits.items() if value.unit_id!=uid}


class Runtime:
    def __init__(self,entry,store,transport=None):
        self.entry=entry;self.store=store;self.transport=transport
        self.mode='mock_http' if transport is None else 'production'
        self.registry=None;self._credential=None
    def admit(self,manifest=None):
        e=self.entry
        p.require(_RUNNING.get(e.uid) is self and type(e) is _Entry,'Unregistered runtime')
        if self.mode=='mock_http':
            p.require(_SYNTHETIC_OPERATORS.get(e.uid) is e and e.record.domain=='isolated-synthetic-no-real-novelty',
                      'Unregistered/unverified source domain before claim or supplier')
        else:
            bound_authority(e,self.transport)
        self.store.guard();owned._history(e.record)
        plan=owned._load(e.record.plans_json)[e.uid]
        p.require(plan['sources_sha256']==sources() and (manifest is None or manifest==plan['manifest']),
                  'Exact shared operator source/plan binding changed')
        owned.validate_plan(e.record,e.uid,plan,e.record.clock())
        if self.mode!='mock_http':
            p.require(owned._load(self.transport.accounts_json)==plan['accounts'] and all(
                self.transport.supplier_handles[a['supplier_handle']] is e.record.handles[a['supplier_handle']]
                for a in plan['accounts'].values()),'Opaque existing supplier/account binding differs')
    def storage_path(self,path):
        self.admit();p.require(Path(path)==self.store.path,'One authoritative coordinator only');return path

    def http_connection_factory(self):
        self.admit();p.require(self.mode=='production','Only the bound account transport uses this hook')
        isolated=bound_authority(self.entry,self.transport)
        if not isolated:
            p.require(stdlib_http_client.HTTPSConnection is _ORIGINAL_HTTPS is observation.STANDARD_HTTPS,
                      'Standard HTTPS class changed; no production factory substitution')
        return self.transport.connection_type

    def observe_connection(self,connection,profile,limits):
        self.admit();isolated=bound_authority(self.entry,self.transport)
        reg=self.registry;snap=self.store.snapshot();rid=reg.pending_request
        p.require(rid is not None and rid in snap['tables']['requests'],'No matching consumed send')
        claim=snap['tables']['requests'][rid];row=reg.manifest['rows'][claim['slot']]
        p.require(claim['unit']==self.entry.uid and claim['state']=='sent' and
                  claim['account']==reg.plan['accounts'][row['kind']] and
                  profile==http.profile(reg.manifest,row) and limits==policy.request_limits(reg.manifest,row),
                  'Observation requires the exact durable send-consumed account/profile/limits')
        route=urlsplit(profile['endpoint']);port=route.port or 443;timeout=limits['timeout_seconds']
        if type(connection) is observation.STANDARD_HTTPS:
            # Actual production and the zero-socket real-constructor regression
            # share this exact per-instance observation path.
            return observation.attach(connection,route.hostname,port,timeout,reg.capture_wire)
        p.require(isolated and type(connection) is self.transport.connection_type and
                  not hasattr(connection,'observed_route') and 'request' not in connection.__dict__,
                  'Only a registered isolated inert transport may use a nonstandard connection')
        connection.observed_route=[{'host':route.hostname,'port':port,'timeout':timeout}]
        def observed(conn,method,url,body=None,headers=None,*,encode_chunked=False):
            p.require(not encode_chunked,'Unexpected transport encoding')
            return reg.capture_wire(conn,method,url,body,headers)
        connection.request=MethodType(observed,connection)
        return connection

    def credential_supplier(self,profile):
        # Prospective branch only. Both actual catalogues are empty and acceptance
        # forbids invoking this method or any existing secure handle.
        self.admit();p.require(self.mode=='production','Synthetic path cannot invoke secure supplier')
        reg=self.registry;rid=reg.pending_request
        snap=self.store.snapshot()
        p.require(not snap['accounting']['financial_uncertainty'],'Unresolved financial outcome blocks supplier access')
        claim=snap['tables']['requests'][rid];row=reg.manifest['rows'][claim['slot']]
        p.require(claim['state']=='reserved' and profile==http.profile(reg.manifest,row),'Durable exact claim must precede credential access')
        handle=self.transport.supplier_handles[claim['account']['supplier_handle']]
        p.require(callable(handle),'Existing secure supplier handle is not installed')
        value=handle(profile);self._credential=(rid,value)
        return value


class Registry:
    """The original controller/HTTP registry interface, backed by OwnedCoordinator."""
    def __init__(self,runtime,registration,package,progress=None):
        self.runtime=runtime;self.store=runtime.store;self.uid=runtime.entry.uid;self.registration=registration
        self.plan=registration['plan'];self.manifest=self.plan['manifest'];self.iid=p.sha({'measurement':self.manifest['measurement_sha256']})
        self.bundle=None if owned.experiments.enabled(self.plan) or owned.semantic.enabled(self.plan) else policy.shared.runner.panel();self.anchor=registration['source_anchor'];self.package=package
        self.tokens={};self.unit=None;self.closed=None;self.observations={};self.events=[];self.progress=progress
        self.pending_request=None;runtime.registry=self
        self.event_path=package/'exchange-events.jsonl'
        with self.event_path.open('x'):pass
        self.event_mark=_marks(self.event_path)

    def event(self,action,rid,value):
        p.require(_marks(self.event_path)==self.event_mark and not self.event_path.is_symlink(),'Exchange journal identity changed')
        body={'seq':len(self.events)+1,'previous':self.events[-1]['sha256'] if self.events else 'genesis',
              'action':action,'request_id':rid,'value':deepcopy(value)}
        item={'body':body,'sha256':p.sha(body)}
        with self.event_path.open('a',encoding='utf-8') as stream:
            stream.write(p.encoded(item)+'\n');stream.flush();os.fsync(stream.fileno())
        self.events.append(item)

    def get_manifest(self,iid,db=None):
        p.require(iid==self.iid,'Foreign intent');return deepcopy(self.manifest)

    @contextmanager
    def connection(self):yield self.store.snapshot()

    def context(self,m,slot,snap):
        p.require(m==self.manifest,'Manifest changed')
        row=m['rows'][slot];accepted={r['job_id']:r for r in snap['tables']['requests'].values() if r['unit']==self.uid and r['state']=='accepted'}
        return owned.request_context(self.plan,row,accepted)

    def start_unit(self,iid,uid):
        self.runtime.admit();p.require((iid,uid)==(self.iid,self.uid) and self.unit is None,'No start/resume')
        self.unit=self.store.admit(uid,self.plan);self.store.start(self.unit)

    def next_slot(self,iid):
        p.require(iid==self.iid,'Foreign intent')
        snap=self.store.snapshot();rows=sorted((r for r in snap['tables']['requests'].values() if r['unit']==self.uid),key=lambda r:r['slot'])
        if snap['accounting']['financial_uncertainty']:return None
        p.require([r['slot'] for r in rows]==list(range(len(rows))),'Original order changed')
        if any(r['state']!='accepted' for r in rows):return None
        return None if len(rows)==len(self.manifest['rows']) else (len(rows),0)

    def reserve(self,iid,uid,slot,attempt,ctx):
        self.runtime.admit(self.manifest)
        p.require((iid,uid)==(self.iid,self.uid) and attempt==0 and slot<len(self.manifest['rows']) and
                  len(self.observations)<(CEILINGS[uid] if self.runtime.mode=='mock_http' else self.manifest['operator_config']['unit_max_calls']),
                  'No retry/refill/extra request')
        row=self.manifest['rows'][slot];account=self.plan['accounts'][row['kind']]
        token=self.store.claim(self.unit,slot,ctx,account);rid=token.request_id
        self.tokens[rid]=token;self.observations[rid]={'slot':slot,'wire':None,'capture':None,'failure':None}
        self.pending_request=rid
        self.event('claimed',rid,{'slot':slot,'context_sha256':p.sha(ctx),'account':account})
        return rid

    def dispatch(self,rid):
        token=self.tokens.pop(rid);row=self.manifest['rows'][self.observations[rid]['slot']];account=self.plan['accounts'][row['kind']]
        send=self.store.dispatch(token,account);self.store.consume_send(send,account)
        self.event('single_use_send_consumed',rid,{'account':account})

    def capture_wire(self,connection,method,path,body,headers):
        if self.runtime.mode=='mock_http':row=connection.f.row;ctx=connection.f.ctx
        else:
            saved=self.store.snapshot()['tables']['requests'][self.pending_request]
            row=self.manifest['rows'][saved['slot']];ctx=saved['context']
        prof=http.profile(self.manifest,row)
        rid=p.sha({'logical':policy.logical_id(row['id']),'attempt':0});obs=self.observations[rid]
        claim=self.store.snapshot()['tables']['requests'][rid]
        credential='FIXTURE-NOT-A-CREDENTIAL'
        if self.runtime.mode!='mock_http':
            p.require(self.runtime._credential is not None and self.runtime._credential[0]==rid,'No matching ephemeral secure supplier value')
            credential=self.runtime._credential[1]
        expected={'Content-Type':'application/json'}
        expected['x-goog-api-key' if prof['auth_style']=='google_api_key' else 'Authorization']=(
            credential if prof['auth_style']=='google_api_key' else 'Bearer '+credential)
        p.require(claim['state']=='sent' and claim['account']==self.plan['accounts'][row['kind']] and
                  obs['wire'] is None and method=='POST' and path==(urlsplit(prof['endpoint']).path or '/') and
                  body==p.encoded(ctx['payload']).encode() and headers==expected and
                  claim['context']==ctx and claim['payload_sha256']==p.sha(json.loads(body)),
                  'Exact owned claim/account/transport bytes required')
        target=urlsplit(prof['endpoint'])
        route=connection.f.calls if self.runtime.mode=='mock_http' else connection.observed_route
        p.require(route==[{'host':target.hostname,'port':target.port or 443,
                  'timeout':policy.request_limits(self.manifest,row)['timeout_seconds']}], 'Actual synthetic connection route differs')
        # Only the existing sender's fixed fake token is observed; never persist a credential value.
        wire={'method':method,'path':path,'profile':prof,'body_base64':base64.b64encode(body).decode(),
              'body_sha256':hashlib.sha256(body).hexdigest(),'headers_contract':('fixed_builtin_fake_token_only' if self.runtime.mode=='mock_http' else 'existing_secure_supplier_value_not_persisted'),
              'account':claim['account'],'settings_sha256':p.sha(self.manifest['config']['adapter']),
              'plan_sha256':p.sha(self.plan),'source_sha256':p.sha(sources())}
        obs['wire']=wire;self.event('wire_entered',rid,wire)
        self.runtime._credential=None
        if self.runtime.mode=='mock_http':return _ORIGINAL_SEND(connection,method,path,body=body,headers=headers)
        return self.runtime.transport.connection_type.request(connection,method,path,body=body,headers=headers)

    def complete(self,rid,response,capture):
        self.store.record_outcome(self.unit,rid,response['raw'],response['http_status'])
        self.observations[rid]['capture']=deepcopy(capture);self.event('capture',rid,capture)
        record=self._requests(self.store.snapshot())[-1]
        if self.progress and len(self.observations)%25==0:self.progress({'run_id':self.uid,'saved_requests':len(self.observations),'limit':self.manifest['operator_config']['unit_max_calls']})
        return record

    def uncertain(self,rid,reason,capture=None):
        self.store.retain_unknown(self.unit,rid)
        self.observations[rid].update(failure=reason,capture=deepcopy(capture));self.event('unknown',rid,{'failure':reason,'capture':capture})

    def not_sent(self,rid,reason='credential_not_sent'):
        self.uncertain(rid,reason,None)  # Conservative retention, never a release/retry.

    def _requests(self,snap):
        return project_requests(self.plan,self.uid,snap,self.observations)

    def snapshot(self):
        snap=self.store.snapshot();rows=self._requests(snap)
        return projection_snapshot(self.registration,snap,rows,self.closed)

    def close_unit(self,uid,reason):
        p.require(uid==self.uid and self.closed is None and self.unit is not None,'No duplicate/unstarted closure')
        snap=self.store.snapshot();own=[r for r in snap['tables']['requests'].values() if r['unit']==uid]
        p.require(not snap['accounting']['pending_acknowledgements'] and
                  not any(r['state'] in ('reserved','dispatched','sent') for r in own),'Unresolved acknowledgement or active request: no closed archive')
        if self.runtime.mode=='mock_http':
            expected=272 if uid==NAMES[0] else 5
            p.require(len(own)==expected and (all(r['state']=='accepted' for r in own) if uid==NAMES[0] else
                      sorted(r['state'] for r in own)==['accepted']*4+['unknown']),
                      'Unexpected stop: preserve and fail, no replacement lifecycle')
        closure={'version':VERSION,'run_id':uid,'known_operator_closed':True,'terminal_reason':reason,
            'registration_sha256':p.digest(self.package/'registration.json'),'plan_sha256':p.sha(self.plan),
            'request_sha256':{r['id']:p.sha(r) for r in own},'exchange_events_sha256':p.digest(self.event_path),
            'unknown_requests':sum(r['state']=='unknown' for r in own),'automatic_resume':False}
        closure['financial_uncertainty']=deepcopy(snap['accounting']['financial_uncertainty'])
        self.store.close_known(self.unit,closure);self.closed=closure
        _new(self.package/'closure.json',closure)


def project_requests(plan,uid,snap,observations):
    rows=[];m=plan['manifest']
    for claim in sorted((r for r in snap['tables']['requests'].values() if r['unit']==uid),key=lambda r:r['slot']):
        row=m['rows'][claim['slot']];obs=observations[claim['id']];cap=obs['capture']
        bill=failure=None;recoverable=False
        if claim['state'] in ('accepted','rejected'):
            p.require(cap is not None and cap['complete'],'Terminal outcome needs ordinary capture')
            raw=base64.b64decode(cap['body_base64'],validate=True)
            value,bill,failure,recoverable=owned.evaluate(m,row,claim['context'],{'raw':raw,'http_status':cap['http_status']})
            p.require(value==claim['value'] and claim['outcome']=={'raw_hex':raw.hex(),'http_status':cap['http_status']},'Owned outcome/capture differs')
        else:failure=obs['failure']
        rows.append({**deepcopy(claim),'intent':p.sha({'measurement':m['measurement_sha256']}),'attempt':0,'linked':None,
            'state':'dispatched' if claim['state']=='sent' else claim['state'],'capture':deepcopy(cap),
            'failure':failure,'recoverable':recoverable,'billing':bill,'dispatch_entered':obs['wire'] is not None})
    return rows


def projection_snapshot(registration,snap,rows,closure):
    uid=registration['run_id'];m=registration['plan']['manifest'];iid=p.sha({'measurement':m['measurement_sha256']})
    unit=snap['tables']['units'].get(uid);state='closed' if closure is not None else 'running'
    return {'fixture_only':registration['domain']=='isolated-synthetic-no-real-novelty','intents':{iid:p.sha(m)},'units':{} if unit is None else {uid:{'state':state,'intent':iid}},
        'requests':rows,'dispatch_ids':[r['id'] for r in rows if r['dispatch_entered']],
        'dispatches':sum(r['dispatch_entered'] for r in rows),'halted':bool(snap['accounting']['financial_uncertainty']) or any(r['state'] in ('unknown','rejected') for r in rows),
        'journal_tail':snap['accounting']['journal_tail'],'owned_accounting':snap['accounting']}


def execute_synthetic(uid,*,progress=None):
    entry=_SYNTHETIC_OPERATORS.get(uid)
    p.require(type(entry) is _Entry and entry.uid==uid and uid in NAMES and not entry.consumed,'No fresh exact synthetic operator')
    return _execute(entry,progress=progress)


def _execute(entry,*,transport=None,progress=None):
    uid=entry.uid;synthetic=transport is None
    if synthetic:p.require(_SYNTHETIC_OPERATORS.get(uid) is entry and uid in NAMES,'No synthetic authority')
    else:bound_authority(entry,transport)
    p.require(not entry.consumed,'Consumed operator entry; no resume')
    p.require(_MUTEX.acquire(blocking=False),'Shared operator busy; no concurrent lifecycle')
    package,origin=paths(uid);runtime=None
    try:
        p.require(not package.exists() and not origin.exists(),'Run origin consumed; never replace/resume')
        # Refuse incomplete/real/unverified source before any claim or fake supplier.
        isolated=entry.record.domain=='isolated-synthetic-no-real-novelty'
        p.require(isolated or (not synthetic and entry.record.domain=='real-project'),'No real/unverified test source')
        owned._history(entry.record)
        resolved=(owned._resolve(owned._ISOLATED_INSTALLATIONS,entry.record.project_id) if isolated else
                  owned.ApplicationResolver().resolve(entry.record.project_id))
        store=JoinedStore(resolved.record,resolved.catalogue)
        plan=owned._load(entry.record.plans_json)[uid]
        p.require(plan['sources_sha256']==sources(),'Shared join sources not installed before admission')
        entry.consumed=True
        package.mkdir(parents=True,mode=0o700);origin.mkdir(parents=True,mode=0o700)
        metadata=owned._load(entry.record.metadata_json);anchor=metadata['baseline_snapshot']
        registration={'version':VERSION,'run_id':uid,'domain':entry.record.domain,'project_id':entry.record.project_id,
            'plan':plan,'source_sha256':sources(),'root':str(entry.record.root),'owner':entry.record.owner,
            'installation_marks':owned._load(entry.record.marks_json),'metadata_json':entry.record.metadata_json,
            'plans_json':entry.record.plans_json,'source_json':entry.record.source_json,
            'source_anchor':{k:v for k,v in anchor.items() if k!='snapshot_sha256'},
            'package':str(package),'package_marks':_marks(package),'origin_marks':_marks(origin),
            'before_claim':True,'supplier_handles_invoked':False,'fixture_transport_only':isolated,'no_resume':True,
            'transport_binding':None if synthetic else {'project_id':transport.project_id,'run_id':transport.run_id,
                'accounts_json':transport.accounts_json,'source_json':transport.source_json}}
        _new(package/'registration.json',registration);_new(origin/'registration.json',registration)
        runtime=Runtime(entry,store,transport);_RUNNING[uid]=runtime;runtime.admit()
        reg=Registry(runtime,registration,package,progress)
        def send(connection,*args,**kwargs):return reg.capture_wire(connection,*args,**kwargs)
        if synthetic:
            with patch.object(http.MockConnection,'request',send):
                controller.execute_unit(reg,reg.iid,uid,faults=list(FAULTS[uid]))
        else:
            # HTTPAttempt constructs the installed connection and binds its
            # instance observer only after durable send consumption. Never patch
            # the stdlib class global (Python 3.9 super() depends on its identity).
            with patch.object(http,'profile',request_profile):
                controller.execute_unit(reg,reg.iid,uid,credential_supplier=runtime.credential_supplier)
        p.require(reg.closed is not None and not reg.tokens,'No legitimate terminal operator closure')
        with store.locked():shutil.copyfile(store.path,package/'execution.sqlite')
        _new(package/'manifest.json',plan['manifest'])
        core=('registration.json','closure.json','exchange-events.jsonl','execution.sqlite','manifest.json')
        closed={'version':VERSION,'run_id':uid,'registration_sha256':p.digest(origin/'registration.json'),
            'artifact_sha256':{n:p.digest(package/n) for n in core},'artifact_marks':{n:_marks(package/n) for n in core},
            'known_private_closure':True,'source_sha256':sources()}
        _new(origin/'closed.json',closed)
    except BaseException as exc:
        if package.exists() and not (package/'interrupted.json').exists():
            _new(package/'interrupted.json',{'version':VERSION,'exception_type':type(exc).__name__,'message':str(exc),
                'no_resume':True,'closed_verified':False,'automatic_repair':False})
        raise
    finally:
        _RUNNING.pop(uid,None);_MUTEX.release()
    from . import shared_archive_v1 as archive
    value=archive.report(uid)
    _new(package/'analysis.json',value)
    if owned.experiments.enabled(plan) or owned.semantic.enabled(plan):return value
    for language in ('en','zh'):
        with (package/('ANALYSIS_'+language.upper()+'.md')).open('x',encoding='utf-8') as stream:stream.write(archive.render(value,language))
    return value
