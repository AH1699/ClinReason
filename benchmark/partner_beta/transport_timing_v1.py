"""Prospective offline transport clock, separate from local validation.

No production binding or activation. Only fictional temporary enrollments may
exercise this additive adapter. Sealed timing rules/results are not changed.
"""
from copy import deepcopy
from datetime import datetime,timedelta
import hashlib,http.client,time
from urllib.parse import urlsplit
from . import failure_phase_v1 as prior

base=prior.base;old=prior.old;p=prior.p
HTTP_BASE=old.HTTPAttempt  # Stable class, not the fixture-replaced module slot.
VERSION='transport-timing-v1-offline'
SOURCE='benchmark/partner_beta/transport_timing_v1.py'
PRODUCTION_ENABLED=False
NS=1_000_000_000
CONTRACT={'version':VERSION,'transport_limit_seconds':240,'clock_agreement_tolerance_ns':str(NS),
    'start':'immediately_before_request','capture':'immediately_after_bounded_response_read',
    'validation_end':'after_fresh_integrity_and_output_validation_before_result_write',
    'unit_deadline':'unchanged_and_checked_after_validation','caller_duration_accepted':False,
    'historical_timestamps_inferred':False,'production_enabled':False}


def sources():return {**prior.sources(),SOURCE:p.digest(p.ROOT/SOURCE)}


class Runtime(prior.Runtime):
    def __init__(self,record,*args,**kwargs):
        if record.get('test_only') is not True:
            raise PermissionError('Prospective timing is offline only; no production runtime')
        self.timing_sources=sources();self.timing_contract=deepcopy(CONTRACT)
        super().__init__(record,*args,**kwargs)
    def admit(self,manifest=None):
        super().admit(manifest)
        p.require(self.record['test_only'] is True and self.timing_sources==sources() and
            self.timing_contract==CONTRACT,'Prospective timing version/source changed')
    def monotonic_ns(self):return time.monotonic_ns()


def _wall_ns(delta):
    return ((delta.days*86400+delta.seconds)*1_000_000+delta.microseconds)*1000


class Timing:
    """Attempt-owned observations, never caller-supplied elapsed durations."""
    def __init__(self,rt,rid,payload_sha256):
        p.require(type(rt) is Runtime,'Exact offline timing runtime required')
        self.rt=rt;self.rid=rid;self.payload_sha256=payload_sha256
        self.identity=rt.identity;self.uid=rt.uid;self.points={};self.invalid=False;self.consumed=False
        self.raw_sha256=None;self.status=None

    def _sample(self):
        wall=self.rt.clock();mono=self.rt.monotonic_ns()
        p.require(type(wall) is datetime and wall.tzinfo is not None and wall.utcoffset() is not None and
            type(mono) is int and mono>=0,'Unavailable or invalid clock evidence')
        for previous in self.points.values():
            dw=_wall_ns(wall-previous[0]);dm=mono-previous[1]
            p.require(dw>=0 and dm>=0 and abs(dw-dm)<=NS,'Reversed or inconsistent clocks')
        return wall,mono

    def begin(self):
        p.require(not self.points and not self.consumed,'Single request clock only')
        self.points['request_start']=self._sample()

    def capture(self,raw,status):
        p.require(set(self.points)=={'request_start'} and not self.consumed and type(raw) is bytes,
            'Single original capture clock only')
        self.raw_sha256=hashlib.sha256(raw).hexdigest();self.status=status
        try:self.points['capture_complete']=self._sample()
        except Exception:self.invalid=True  # No exception text or invented time.

    def finish(self,rt,rid,job,response,saved):
        p.require(not self.consumed,'Timing observation already consumed');self.consumed=True
        bound=(rt is self.rt and rt.identity==self.identity and rt.uid==self.uid and rid==self.rid and
            job['payload_sha256']==self.payload_sha256 and self.raw_sha256==hashlib.sha256(response['raw']).hexdigest()
            ==saved['body_sha256'] and self.status==response['http_status']==saved['http_status'] and
            saved['complete'] is True and saved['bytes']==len(response['raw']) and
            old.normalize_capture(saved)['raw_sha256']==self.raw_sha256)
        p.require(bound,'Timing does not belong to this request and capture')
        try:self.points['validation_end']=self._sample()
        except Exception:self.invalid=True
        valid=not self.invalid and set(self.points)=={'request_start','capture_complete','validation_end'}
        transport=validation=None;decision='timing_evidence_unavailable'
        if valid:
            start,capture,end=(self.points[k] for k in ('request_start','capture_complete','validation_end'))
            transport=capture[1]-start[1];validation=end[1]-capture[1]
            deadline=rt.deadline
            p.require(type(deadline) is datetime and deadline.tzinfo is not None and deadline.utcoffset() is not None,
                'Unavailable whole-unit deadline')
            # Both clocks enforce the same unchanged limit; skew tolerance is
            # for evidence consistency, never an extension of either deadline.
            unit_expired=end[0]>deadline or end[1]-start[1]>_wall_ns(deadline-start[0])
            decision=('unit_deadline_exceeded' if unit_expired else 'transport_time_exceeded'
                if transport>240*NS or _wall_ns(capture[0]-start[0])>240*NS else 'within_limits')
        evidence={'version':VERSION,'contract':deepcopy(CONTRACT),'implementation_sha256':sources(),
            'registration_sha256':self.identity,'unit_id':self.uid,'request_id':self.rid,
            'payload_sha256':self.payload_sha256,'raw_sha256':self.raw_sha256,'http_status':self.status,
            'points':{key:{'wall':point[0].isoformat(),'monotonic_ns':str(point[1])} for key,point in self.points.items()},
            'transport_ns':None if transport is None else str(transport),
            'local_validation_ns':None if validation is None else str(validation),
            'decision':decision,'clock_evidence_valid':valid,'pure_provider_latency':False,
            'historical_reclassification':False,'post_record_write_time_included':False}
        return evidence, None if decision=='within_limits' else decision


def invalid_evidence():
    return {'version':VERSION,'contract':deepcopy(CONTRACT),'decision':'timing_evidence_unavailable',
        'clock_evidence_valid':False,'caller_duration_accepted':False,'historical_reclassification':False}


def timing_failure(reason):
    p.require(reason in ('timing_evidence_unavailable','unit_deadline_exceeded','transport_time_exceeded'),
        'Fixed prospective timing failure only')
    return p.encoded({'version':VERSION,'phase':'prospective_timing_guard','category':reason,
        'retry_permitted':False,'historical_reclassification':False})


class Registry(prior.Registry):
    def __init__(self,unit,trace):super().__init__(unit,trace);self._timing=None

    def complete(self,rid,response,saved):
        row=self.row(rid);rt=self.runtime;job=self.unit.m['requests'][row['position']]
        failure=None;prior.enter(self.trace,'post_response_guard')
        try:rt.fresh(before_dispatch=False)
        except (ValueError,KeyError,TypeError,OSError) as exc:
            prior.fail(self.trace,exc);failure=prior.safe_failure(self.trace,'post_response_integrity_failure')
        prior.enter(self.trace,'output_validation')
        value,bill,issue=base.prior.decode(self.unit.m,job,response['http_status'],response['raw'])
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
        capture={**old.normalize_capture(saved),'prospective_timing':evidence}
        prior.enter(self.trace,'result_record')
        return self.unit.transition(row['position'],'accepted' if failure is None else 'rejected',
            capture=capture,value=value,bill=bill,failure=failure)


class HTTPAttempt(prior.HTTPAttempt):
    def __init__(self,registry):
        p.require(type(registry.runtime) is Runtime and registry.runtime.record['test_only'] is True,
            'Offline prospective timing runtime required')
        HTTP_BASE.__init__(self,Registry(registry.unit,prior.Trace()))
        self.credential_supplier=self._credential

    def exchange(self,iid,uid,slot,attempt,ctx):
        # Existing side-effect and fresh-check order. Only request/capture clock
        # observations and the prospective complete() timing decision are new.
        rt=self.runtime;t=self.registry.trace;rid=None;conn=None;key=None;raw=b'';status=None
        primary_failed=False;completed_row=None
        try:
            prior.enter(t,'admission_guard');rt.admit();m=self.registry.get_manifest(iid);rt.admit(m)
            prof=old.http_core.profile(m,m['rows'][slot]);endpoint=urlsplit(prof['endpoint'])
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
            limits=old.http_core.p.request_limits(m,m['rows'][slot]);limit=limits['max_response_bytes']
            try:
                prior.enter(t,'pre_dispatch_guard');rt.fresh()
                prior.enter(t,'dispatch_record');self.registry.dispatch(rid)
                prior.enter(t,'connection_constructor')
                conn=http.client.HTTPSConnection(endpoint.hostname,port=443,timeout=limits['timeout_seconds'])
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
                prior.enter(t,'capture_encode');saved={**old.http_core.capture(raw,status,True),'profile':prof,'limits':limits}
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
                        saved={**old.http_core.capture(data,status,False),'profile':prof,'limits':limits,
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


class ProductionResolver:
    def resolve(self,*args,**kwargs):
        raise PermissionError('Prospective timing stays offline; future explicit binding required')


def run_authorized(*args,**kwargs):return ProductionResolver().resolve(*args,**kwargs)
