"""Offline persisted saved-answer integration of the sealed timing contract.

No live binding, credentials, network or adoption. The old controller and its
closed records are unchanged. Private fixtures exercise real persisted checks.
"""
from copy import deepcopy
from datetime import datetime,timedelta
from pathlib import Path
import hashlib,http.client,re,tempfile,time
from urllib.parse import urlsplit
from . import saved_extension_v1 as e
from . import transport_timing_v1 as timing

p=e.p;old=e.old;history=e.history;persisted=e.persisted;exact=e.exact
prior=old.phases;transport=timing.old
Writer=e.Writer
CAP=e.CAP;BASE=e.BASE;OUTER=e.OUTER;HEADROOM=e.HEADROOM
VERSION='saved-answer-timing-v1-offline'
SOURCE='benchmark/partner_beta/saved_answer_timing_v1.py'
PRODUCTION_ENABLED=False
TRUSTED_BINDING=None
invalid_evidence=timing.invalid_evidence
timing_failure=timing.timing_failure


def sources():return {**e.sources(),**timing.sources(),SOURCE:p.digest(p.ROOT/SOURCE)}
def protocol():return {'integration_version':VERSION,'timing_contract':deepcopy(timing.CONTRACT),
    'sources_sha256':sources(),'timing_sources_sha256':timing.sources()}
def now():return old.now()
def evidence_reader():return e.evidence_reader()
def reconstitute(plan,anchor):return e.reconstitute(plan,anchor)


def trusted_binding(identity=None):
    if TRUSTED_BINDING is None:raise PermissionError('No offline timing fixture binding; no I/O')
    b=deepcopy(TRUSTED_BINDING)
    p.require(b.get('test_only') is True and (identity is None or identity==b['registration_sha256']),
        'Only a private fictional binding is permitted')
    root=persisted.canonical_path(b['fixture_root'])
    p.require(root.is_relative_to(Path(tempfile.gettempdir()).resolve()) and not root.is_relative_to(p.ROOT)
        and root!=Path(tempfile.gettempdir()).resolve(),'Isolated temporary fixture root required')
    for path in (b['ready_path'],b['plan_path'],b['storage']['directory'],b['storage']['lock_path'],b['credential_file']['path']):
        p.require(persisted.canonical_path(path).is_relative_to(root),'No real execution or credential path permitted')
    return b


def offline_credential(*args,**kwargs):
    raise PermissionError('Inert lowest credential seam required; no real key access')


def offline_connection(*args,**kwargs):
    raise PermissionError('Inert lowest HTTP seam required; no real network')


def load_registration(identity):
    b=trusted_binding(identity)
    ready_path=persisted.canonical_path(b['ready_path']);plan_path=persisted.canonical_path(b['plan_path'])
    for path in (b['storage']['directory'],b['storage']['lock_path'],b['credential_file']['path']):persisted.canonical_path(path)
    marks=old.file_identity(ready_path),old.file_identity(plan_path)
    p.require(p.digest(ready_path)==b['ready_sha256'] and p.digest(plan_path)==b['plan_sha256'],'Frozen ready/plan bytes differ')
    ready=p.read(ready_path);record=ready['record'];plan=p.read(plan_path)
    p.require(set(ready)=={'record','plan_file_sha256'} and ready['plan_file_sha256']==b['plan_sha256'] and
        plan==record['plan'] and marks==(old.file_identity(ready_path),old.file_identity(plan_path)) and
        p.digest(ready_path)==b['ready_sha256'] and p.digest(plan_path)==b['plan_sha256'],'Persisted registration read-back differs')
    p.require(p.sha(record)==identity==b['registration_sha256'] and record['version']==VERSION and
        type(record['test_only']) is bool and record['test_only']==b['test_only'] and record['unit_id']==b['unit_id'] and
        record['storage']==b['storage'] and record['authorization']==b['authorization'] and
        record['account']==b['account']=={'endpoint':old.ENDPOINT,'auth_style':'google_api_key','model':old.refs.MODEL},
        'Exact registration/account/storage/authority binding required')
    p.require(record['timing_protocol']==protocol(),'Explicit prospective timing protocol required')
    return record


def secure_credential(profile,rt):
    p.require(type(rt) is Runtime and trusted_binding(rt.identity)==rt.enrollment and
        load_registration(rt.identity)==rt.record and profile==rt.record['account'],'Pinned credential/account binding changed')
    expected=rt.enrollment['credential_file'];path=persisted.canonical_path(expected['path'])
    p.require(exact.verify(str(path),exact.dumps(expected))==expected,'Credential metadata changed')
    rt.time_guard()
    key=offline_credential(path,'GEMINI_API_KEY',environ={},secret=True)
    p.require(exact.verify(str(path),exact.dumps(expected))==expected and type(key) is str and bool(key),
        'Secure inert key read invalid')
    return key


class Runtime(e.Runtime):
    def __init__(self,identity):
        self.enrollment=trusted_binding(identity);self.record=load_registration(identity);self.identity=identity
        self.clock=now;self.started=self.clock();self.last_checked=self.started
        a=self.record['authorization'];count=self.record['plan']['max_calls']
        start,end=map(datetime.fromisoformat,(a['not_before'],a['valid_until']))
        p.require(count in (12,24) and a['max_calls']==count and a['reserve_usd']=='2.000000' and
            a['cap_usd']=='50.000000' and a['minimum_remaining_usd']=='10.000000' and
            a['unit_seconds']==7200 and a['local_work_room_seconds']==180 and end-start==timedelta(seconds=7200) and
            all(a[k] is True for k in ('no_successor','no_retry','no_resume','no_refill','no_fallback','no_replacement')),
            'Exact new bounded authorization required')
        self.deadline=end;self.evidence=self.record['plan']['price'];old.price_guard(self.evidence,self.clock)
        p.require(start<=self.started and end<=datetime.fromisoformat(self.evidence['valid_until']),'Fixed enrollment/evidence deadline invalid')
        self.store=old.Store(self.record);self.reader=evidence_reader();self.active=False
        self.anchor,self.binding=history.inspect(self.reader,self.clock,self.store.own())
        p.require(old.ticks(self.anchor['budget']['estimated_reserved_total_usd'])==BASE and
            CAP-BASE-OUTER>=HEADROOM,'Changed liabilities threaten protected headroom')
        history.check_jobs(self.anchor,self.record['plan']['requests'])
        self.plan,self.reconstitution=reconstitute(self.record['plan'],self.anchor)
        self.implementation=deepcopy(self.record['implementation']);self.uid=self.record['unit_id']
        self.outer=OUTER;self.outer_total=BASE+OUTER;self.path=self.store.directory/'judge-execution.sqlite'
        self.inode=None;self.checks=[]
        self.transport_manifest={'rows':[{'kind':'judge_first','model':old.refs.MODEL} for _ in range(count)],
            'judge_endpoint':old.ENDPOINT,'fixture_only':self.record['test_only']}
        self.fresh()

    def admit(self,manifest=None,*,before_dispatch=True):
        p.require(trusted_binding(self.identity)==self.enrollment and load_registration(self.identity)==self.record and
            self.plan==self.record['plan'] and self.implementation==sources(),'Frozen enrollment/implementation changed')
        p.require(manifest is None or manifest==self.transport_manifest,'Transport manifest changed')
        old.price_guard(self.evidence,self.clock,before_dispatch=before_dispatch)
        p.require(datetime.fromisoformat(self.record['authorization']['not_before'])<=self.clock(),'Future authority')
        p.require(len(self.plan['requests'])==self.record['authorization']['max_calls']<=24,'Request scope changed')
        for path,digest in self.plan['import_snapshot']['source_file_sha256'].items():
            p.require(p.digest(p.ROOT/path)==digest,'Frozen original source changed: '+path)
        for job,candidate in zip(self.plan['requests'],self.plan['import_snapshot']['prospective_judges']):
            p.require(job['payload']==candidate['context']['payload']==old.refs.payload(p.ROOT,job['packet']) and
                job['packet']==candidate['context']['packet'] and job['payload_sha256']==p.sha(job['payload'])==candidate['payload_sha256'] and
                job['prospective_request_id']==candidate['prospective_id'] and job['row']==candidate['row'] and
                job['candidate_source_identities']==candidate['candidate_source_identities'] and
                job['proposed_cost']==old.request_cost(job['payload'],self.evidence),'Exact v2 request binding changed')


    def monotonic_ns(self):return time.monotonic_ns()


class Timing(timing.Timing):
    def __init__(self,rt,rid,payload_sha256):
        # Adapt only the exact runtime type. Sampling, capture, binding and
        # deadline calculations are the unchanged proven methods.
        p.require(type(rt) is Runtime and rt.record['timing_protocol']==protocol(),'Exact offline saved timing runtime required')
        self.rt=rt;self.rid=rid;self.payload_sha256=payload_sha256
        self.identity=rt.identity;self.uid=rt.uid;self.points={};self.invalid=False;self.consumed=False
        self.raw_sha256=None;self.status=None


def accepted_timing(rt,row):
    t=row['capture']['prospective_timing'];job=rt.plan['requests'][row['position']]
    # Historical evidence is bound to its admitted registration, not today's
    # source tree. Current-source guards still gate each new result/dispatch.
    frozen=rt.record['timing_protocol']
    p.require(row['failure'] is None and t['integration_version']==VERSION and
        t['integration_sources_sha256']==frozen['sources_sha256'] and t['version']==timing.VERSION and
        t['contract']==frozen['timing_contract'] and t['implementation_sha256']==frozen['timing_sources_sha256'] and
        t['registration_sha256']==rt.identity and t['unit_id']==rt.uid and t['request_id']==row['id'] and
        t['payload_sha256']==job['payload_sha256'] and t['raw_sha256']==row['capture']['raw_sha256'] and
        t['http_status']==row['capture']['status']==200 and row['capture']['complete'] is True and
        t['decision']=='within_limits' and t['clock_evidence_valid'] is True,'Invalid accepted timing binding')
    points=t['points'];p.require(set(points)=={'request_start','capture_complete','validation_end'},'Complete timing points required')
    observations=[]
    for key in ('request_start','capture_complete','validation_end'):
        x=points[key];wall=datetime.fromisoformat(x['wall']);mono=x['monotonic_ns']
        p.require(wall.tzinfo is not None and wall.utcoffset() is not None and
            type(mono) is str and re.fullmatch(r'0|[1-9][0-9]*',mono),'Exact clock metadata required')
        point=(wall,int(mono))
        for before in observations:
            dw=timing._wall_ns(wall-before[0]);dm=point[1]-before[1]
            p.require(dw>=0 and dm>=0 and abs(dw-dm)<=timing.NS,'Stored clocks inconsistent')
        observations.append(point)
    start,capture,end=observations
    p.require(t['transport_ns']==str(capture[1]-start[1]) and
        t['local_validation_ns']==str(end[1]-capture[1]) and
        capture[1]-start[1]<=240*timing.NS and timing._wall_ns(capture[0]-start[0])<=240*timing.NS and
        end[0]<=rt.deadline and end[1]-start[1]<=timing._wall_ns(rt.deadline-start[0]),
        'Stored accepted timing exceeds unchanged limits')


class Unit(e.Unit):
    def transition(self,pos,state,**kwargs):
        if state=='accepted':
            p.require(self.rt.record['timing_protocol']==protocol(),'No new acceptance after implementation drift')
            row={'position':pos,'id':self.m['requests'][pos]['prospective_request_id'],
                'capture':kwargs['capture'],'failure':kwargs.get('failure')}
            accepted_timing(self.rt,row)
        return super().transition(pos,state,**kwargs)

    def snapshot(self):
        value=super().snapshot()
        p.require(value['unit']['registration']['timing_protocol']==self.rt.record['timing_protocol'],
            'Persisted timing protocol changed')
        for row in value['requests']:
            if row['state']=='accepted':accepted_timing(self.rt,row)
        return value


class Registry(e.Registry):
    def __init__(self,unit,trace):super().__init__(unit,trace);self._timing=None

    def complete(self,rid,response,saved):
        row=self.row(rid);rt=self.runtime;job=self.unit.m['requests'][row['position']]
        failure=None;prior.enter(self.trace,'post_response_guard')
        try:rt.fresh(before_dispatch=False)
        except (ValueError,KeyError,TypeError,OSError) as exc:
            prior.fail(self.trace,exc);failure=prior.safe_failure(self.trace,'post_response_integrity_failure')
        prior.enter(self.trace,'output_validation')
        value,bill,issue=old.decode(self.unit.m,job,response['http_status'],response['raw'])
        if failure is None and issue is not None:
            prior.fail(self.trace,category='usage_unresolved' if issue=='unknown_or_unexpected_usage' else 'output_rejected')
            failure=prior.safe_failure(self.trace,issue)
        # Sample AFTER all existing fresh checks AND output decoding. Unit
        # deadline expiry during either remains a rejection, even with timely HTTP.
        try:
            p.require(type(self._timing) is Timing,'No attempt-owned timing evidence')
            evidence,time_issue=self._timing.finish(rt,rid,job,response,saved)
        except (ValueError,TypeError,KeyError,OverflowError,OSError):
            evidence,time_issue=invalid_evidence(),'timing_evidence_unavailable'
        if failure is None and time_issue is not None:failure=timing_failure(time_issue)
        evidence.update(integration_version=VERSION,integration_sources_sha256=sources())
        capture={**transport.normalize_capture(saved),'prospective_timing':evidence}
        prior.enter(self.trace,'result_record')
        return self.unit.transition(row['position'],'accepted' if failure is None else 'rejected',
            capture=capture,value=value,bill=bill,failure=failure)


class HTTPAttempt(timing.HTTPAttempt):
    def __init__(self,unit):
        p.require(type(unit) is Unit and type(unit.rt) is Runtime,'Exact persisted saved-answer timing runtime required')
        transport.HTTPAttempt.__init__(self,Registry(unit,prior.Trace()))
        self.credential_supplier=self._credential

    def _credential(self,profile):
        prior.enter(self.registry.trace,'pre_credential_guard');self.runtime.fresh()
        p.require(profile==self.runtime.record['account'],'Credential destination changed')
        prior.enter(self.registry.trace,'credential_lookup')
        return secure_credential(profile,self.runtime)

    def exchange(self,iid,uid,slot,attempt,ctx):
        # Existing side-effect and fresh-check order. Only request/capture clock
        # observations and the prospective complete() timing decision are new.
        rt=self.runtime;t=self.registry.trace;rid=None;conn=None;key=None;raw=b'';status=None
        primary_failed=False;completed_row=None
        try:
            prior.enter(t,'admission_guard');rt.admit();m=self.registry.get_manifest(iid);rt.admit(m)
            prof=transport.http_core.profile(m,m['rows'][slot]);endpoint=urlsplit(prof['endpoint'])
            p.require(prof=={k:rt.record['account'][k] for k in ('endpoint','auth_style','model')}
                and endpoint.scheme=='https' and endpoint.hostname=='generativelanguage.googleapis.com'
                and endpoint.path=='/v1beta/interactions' and not endpoint.query and not endpoint.fragment
                and not endpoint.username and not endpoint.password and endpoint.port in (None,443),'Exact clean HTTPS endpoint required')
            prior.enter(t,'reservation_guard');rid=self.registry.reserve(iid,uid,slot,attempt,ctx)
            try:
                key=self.credential_supplier(prof)
                p.require(type(key) is str and key and key.isascii() and not any(c.isspace() for c in key),'Invalid credential')
            except BaseException as exc:
                prior.fail(t,exc)
                try:self.registry.not_sent(rid)
                except BaseException:raise ValueError('Failure record unavailable; retained claim, no retry') from None
                raise ValueError('Credential boundary stopped; no resend') from None
            limits=transport.http_core.p.request_limits(m,m['rows'][slot]);limit=limits['max_response_bytes']
            try:
                prior.enter(t,'pre_dispatch_guard');rt.fresh()
                prior.enter(t,'dispatch_record');self.registry.dispatch(rid)
                prior.enter(t,'connection_constructor')
                conn=offline_connection(endpoint.hostname,port=443,timeout=limits['timeout_seconds'])
                prior.enter(t,'post_intent_guard');rt.fresh();rt.time_guard()
                prior.enter(t,'request_serialization');body=p.encoded(ctx['payload']).encode()
                self.registry._timing=Timing(rt,rid,self.registry.row(rid)['payload_sha256'])
                prior.enter(t,'request');self.registry._timing.begin()
                conn.request('POST',endpoint.path,body=body,headers={'Content-Type':'application/json','x-goog-api-key':key})
                prior.enter(t,'getresponse');response=conn.getresponse();status=response.status
                prior.enter(t,'response_read');raw=response.read(limit+1)
                self.registry._timing.capture(raw,status)
                prior.enter(t,'capture_validation')
                p.require(type(raw) is bytes and len(raw)<=limit and getattr(response,'length',None) in (None,0),'Incomplete/oversized response')
                prior.enter(t,'capture_encode');saved={**transport.http_core.capture(raw,status,True),'profile':prof,'limits':limits}
                completed_row=self.registry.complete(rid,{'raw':raw,'http_status':status},saved)
                return completed_row
            except BaseException as exc:
                prior.fail(t,exc)
                if isinstance(exc,http.client.IncompleteRead):raw=exc.partial
                try:
                    row=self.registry.row(rid)
                    if row['state']=='reserved':self.registry.not_sent(rid,'pre_send_guard')
                    elif row['state']=='dispatched':
                        data=raw[:limit] if type(raw) is bytes else b''
                        saved={**transport.http_core.capture(data,status,False),'profile':prof,'limits':limits,
                            'truncated_capture':type(raw) is bytes and len(raw)>limit}
                        self.registry.uncertain(rid,'transport_or_capture_uncertain',saved)
                except BaseException:raise ValueError('Failure record unavailable; retained claim, no retry') from None
                raise ValueError('HTTP attempt stopped; retained identity/cost, no retry') from None
        except BaseException as exc:
            primary_failed=True;prior.fail(t,exc)
            raise ValueError('Prospective timing attempt stopped; preserve records, no retry') from None
        finally:
            key=None
            if conn is not None:
                try:conn.close()
                except OSError:pass
                except BaseException:
                    if not primary_failed and (completed_row is None or completed_row['state']=='accepted'):
                        raise ValueError('Connection cleanup stopped; retained identity/cost, no retry') from None


def run_fixture(identity=None):
    binding=trusted_binding(identity);identity=binding['registration_sha256'];rt=Runtime(identity);writer=Writer(rt)
    with writer.locked():
        rt.fresh();rt.store.prepare();claimed=writer.claim_locked()
        try:
            unit=Unit.create(rt);reason='all_planned_completed'
            for pos,job in enumerate(rt.plan['requests']):
                try:row=HTTPAttempt(unit).exchange(identity,rt.uid,pos,0,{'payload':job['payload']})
                except (ValueError,KeyError,TypeError,OSError):reason='boundary_or_transport_stop';break
                if row['state']!='accepted':reason='rejected_or_unresolved';break
            unit.close(reason);result=unit.snapshot()
            with writer.transaction() as db:
                writer.audit(db);writer._transition(db,claimed,'fixture_completed' if reason=='all_planned_completed' else 'uncertain',
                    'callback_completed' if reason=='all_planned_completed' else 'callback_uncertain');writer.audit(db)
            return {'version':VERSION,'unit_id':rt.uid,'test_only':rt.record['test_only'],'terminal_reason':reason,
                'snapshot':result,'checks':rt.checks,'store_inodes':deepcopy(rt.store.inodes),
                'timing_protocol':deepcopy(rt.record['timing_protocol']),'reconstitution':rt.reconstitution,'no_resume':True,'automatic_successor':False}
        except BaseException:
            try:
                with writer.transaction() as db:
                    _,rows=writer.audit(db)
                    if rows[rt.uid]['state']=='claimed':writer._transition(db,rows[rt.uid],'uncertain','callback_uncertain')
            except BaseException:pass
            raise ValueError('Bounded unit stopped; preserve journal and claims, no retry') from None
        finally:rt.active=False


class ProductionResolver:
    def resolve(self,*args,**kwargs):
        raise PermissionError('Saved-answer timing is offline only; future explicit live binding required')


def run_authorized(*args,**kwargs):return ProductionResolver().resolve(*args,**kwargs)
