"""Future-only fixed-vocabulary failure evidence; production stays disabled.

The frozen adapter has no observation hooks at its lower HTTP boundaries. This
small versioned adapter retains that operation order and all guards, using the
same registry/state machine and failure field instead of a new logging store.
"""
from datetime import timedelta
import http.client
from urllib.parse import urlsplit

from . import finer_boundary_v1 as boundary

base=boundary.base; old=base.old; p=base.p
VERSION='failure-phase-v1-disabled'
SOURCE='benchmark/partner_beta/failure_phase_v1.py'
PRODUCTION_ENABLED=False
PHASES=frozenset(('unknown','admission_guard','reservation_guard','pre_credential_guard',
    'credential_lookup','pre_dispatch_guard','dispatch_record','connection_constructor',
    'post_intent_guard','request_serialization','request','getresponse','response_read',
    'capture_validation','capture_encode','post_response_guard','post_response_time_guard',
    'output_validation','result_record'))
CATEGORIES=frozenset(('unknown','local_guard_failed','timeout','incomplete_read',
    'connection_error','os_error','other_exception','time_limit','output_rejected','usage_unresolved'))
LEGACY=frozenset(('credential_unavailable','pre_send_guard','transport_or_capture_uncertain',
    'post_response_integrity_failure','post_response_time_overrun','format_identity_or_provider',
    'unknown_or_unexpected_usage'))


def sources(): return {**boundary.sources(),SOURCE:p.digest(p.ROOT/SOURCE)}


class Runtime(boundary.Runtime):
    def __init__(self,*args,**kwargs):
        self.failure_phase_sources=sources()
        super().__init__(*args,**kwargs)
    def admit(self,manifest=None):
        super().admit(manifest)
        p.require(self.failure_phase_sources==sources(),'Failure-phase source changed')


class Trace:
    """One attempt only; contains no external text, identity, body or credential."""
    def __init__(self): self.phase='unknown';self.failure=None
    def enter(self,phase):
        p.require(phase in PHASES,'Unknown fixed phase');self.phase=phase
    def fail(self,exc=None,*,category=None):
        if self.failure is not None:return
        if category is None:
            if self.phase.endswith('_guard'):category='local_guard_failed'
            elif isinstance(exc,http.client.IncompleteRead):category='incomplete_read'
            elif isinstance(exc,TimeoutError):category='timeout'
            elif isinstance(exc,ConnectionError):category='connection_error'
            elif isinstance(exc,OSError):category='os_error'
            else:category='other_exception'
        p.require(category in CATEGORIES,'Unknown fixed category')
        self.failure={'phase':self.phase,'category':category}


def enter(trace,phase):
    if type(trace) is Trace:trace.enter(phase)


def fail(trace,exc=None,category=None):
    if type(trace) is Trace:trace.fail(exc,category=category)


def encode(trace,legacy):
    p.require(legacy in LEGACY,'Unknown legacy failure')
    detail=trace.failure if type(trace) is Trace else None
    if detail is None:return legacy
    p.require(detail['phase'] in PHASES and detail['category'] in CATEGORIES,'Invalid diagnostic vocabulary')
    return p.encoded({'version':VERSION,'legacy_failure':legacy,**detail})


def safe_failure(trace,legacy):
    # Failure preparing optional metadata has not attempted a journal write.
    # Fall back BEFORE the one existing transition, never retry a failed write.
    p.require(legacy in LEGACY,'Unknown legacy failure')
    try:return encode(trace,legacy)
    except BaseException:return legacy


def detail(value):
    """No inference or echo of unknown legacy text, including historical errors."""
    empty={'availability':'unavailable','phase':'unknown','category':'unknown',
           'legacy_failure':value if type(value) is str and value in LEGACY else 'unknown',
           'delivery_inferred':False,'retry_permitted':False,'release_permitted':False}
    if type(value) is not str:return empty
    try:
        d=base.prior.strict_json(value.encode(),1024)
        p.require(type(d) is dict and set(d)=={'version','legacy_failure','phase','category'}
            and d['version']==VERSION and d['legacy_failure'] in LEGACY
            and d['phase'] in PHASES and d['category'] in CATEGORIES,'Invalid diagnostic')
        return {**empty,**{k:d[k] for k in ('legacy_failure','phase','category')},'availability':'recorded'}
    except (ValueError,TypeError,KeyError):return empty


class Registry(old.HTTPRegistry):
    def __init__(self,unit,trace):super().__init__(unit);self.trace=trace
    def not_sent(self,rid,reason='credential_unavailable'):
        return super().not_sent(rid,safe_failure(self.trace,reason))
    def uncertain(self,rid,reason,saved):
        return super().uncertain(rid,safe_failure(self.trace,reason),saved)
    def complete(self,rid,response,saved,dispatched_at):
        # Same post-response checks, decoder and accounting as the sealed method.
        row=self.row(rid);rt=self.runtime;job=self.unit.m['requests'][row['position']]
        failure=None;enter(self.trace,'post_response_guard')
        try:rt.fresh(before_dispatch=False)
        except (ValueError,KeyError,TypeError,OSError) as exc:
            fail(self.trace,exc);failure='post_response_integrity_failure'
        if rt.clock()-dispatched_at>timedelta(seconds=240) or rt.clock()>rt.deadline:
            if failure is None:
                enter(self.trace,'post_response_time_guard');fail(self.trace,category='time_limit')
            failure=failure or 'post_response_time_overrun'
        enter(self.trace,'output_validation')
        value,bill,decode_failure=base.prior.decode(self.unit.m,job,response['http_status'],response['raw'])
        if failure is None and decode_failure is not None:
            fail(self.trace,category='usage_unresolved' if decode_failure=='unknown_or_unexpected_usage' else 'output_rejected')
        failure=failure or decode_failure
        enter(self.trace,'result_record')
        return self.unit.transition(row['position'],'accepted' if failure is None else 'rejected',
            capture=old.normalize_capture(saved),value=value,bill=bill,
            failure=None if failure is None else safe_failure(self.trace,failure))


class HTTPAttempt(old.HTTPAttempt):
    def __init__(self,registry):
        p.require(isinstance(registry.runtime,Runtime),'Versioned disabled-runtime binding required')
        # A private registry/trace per attempt prevents shared phase contamination.
        super().__init__(Registry(registry.unit,Trace()))
        self.credential_supplier=self._credential

    def _credential(self,profile):
        # Identical v2 credential checks and enrolled lookup, with fixed markers.
        rt=self.runtime;enter(self.registry.trace,'pre_credential_guard');rt.fresh()
        account=rt.record['account']
        p.require(profile=={k:account[k] for k in ('endpoint','auth_style','model')},'Credential destination mismatch')
        enter(self.registry.trace,'credential_lookup')
        return base.secure_credential(account['credential_ref'],profile)

    def exchange(self,iid,uid,slot,attempt,ctx):
        rt=self.runtime;t=self.registry.trace;rid=None;conn=None;key=None;raw=b'';status=None
        primary_failed=False;completed_row=None
        try:
            enter(t,'admission_guard');rt.admit();m=self.registry.get_manifest(iid);rt.admit(m)
            prof=old.http_core.profile(m,m['rows'][slot]);endpoint=urlsplit(prof['endpoint'])
            p.require(prof=={k:rt.record['account'][k] for k in ('endpoint','auth_style','model')}
                and endpoint.scheme=='https' and endpoint.hostname=='generativelanguage.googleapis.com'
                and endpoint.path=='/v1beta/interactions' and not endpoint.query and not endpoint.fragment
                and not endpoint.username and not endpoint.password and endpoint.port in (None,443),'Exact clean HTTPS endpoint required')
            enter(t,'reservation_guard');rid=self.registry.reserve(iid,uid,slot,attempt,ctx)
            try:
                key=self.credential_supplier(prof)
                p.require(type(key) is str and key and key.isascii() and not any(c.isspace() for c in key),'Invalid credential')
            except BaseException as exc:
                fail(t,exc)
                try:self.registry.not_sent(rid)
                except BaseException:raise ValueError('Failure record unavailable; retained claim, no retry') from None
                raise ValueError('Credential boundary stopped; no resend') from None
            limits=old.http_core.p.request_limits(m,m['rows'][slot]);limit=limits['max_response_bytes']
            try:
                enter(t,'pre_dispatch_guard');rt.fresh()
                enter(t,'dispatch_record');self.registry.dispatch(rid)
                enter(t,'connection_constructor')
                conn=http.client.HTTPSConnection(endpoint.hostname,port=443,timeout=limits['timeout_seconds'])
                enter(t,'post_intent_guard');rt.fresh();dispatched_at=rt.time_guard()
                enter(t,'request_serialization');body=p.encoded(ctx['payload']).encode()
                enter(t,'request');conn.request('POST',endpoint.path,body=body,
                    headers={'Content-Type':'application/json','x-goog-api-key':key})
                enter(t,'getresponse');response=conn.getresponse();status=response.status
                enter(t,'response_read');raw=response.read(limit+1)
                enter(t,'capture_validation')
                p.require(type(raw) is bytes and len(raw)<=limit and getattr(response,'length',None) in (None,0),'Incomplete/oversized response')
                enter(t,'capture_encode');saved={**old.http_core.capture(raw,status,True),'profile':prof,'limits':limits}
                completed_row=self.registry.complete(rid,{'raw':raw,'http_status':status},saved,dispatched_at)
                return completed_row
            except BaseException as exc:
                fail(t,exc)
                if isinstance(exc,http.client.IncompleteRead):raw=exc.partial
                try:
                    row=self.registry.row(rid)
                    if row['state']=='reserved':self.registry.not_sent(rid,'pre_send_guard')
                    elif row['state']=='dispatched':
                        data=raw[:limit] if type(raw) is bytes else b''
                        saved={**old.http_core.capture(data,status,False),'profile':prof,'limits':limits,
                               'truncated_capture':type(raw) is bytes and len(raw)>limit}
                        self.registry.uncertain(rid,'transport_or_capture_uncertain',saved)
                except BaseException:
                    # State persistence may have failed before OR after commit.
                    # Do not attempt a second transition or diagnose delivery.
                    raise ValueError('Failure record unavailable; retained claim, no retry') from None
                raise ValueError('HTTP attempt stopped; retained identity/cost, no retry') from None
        except BaseException as exc:
            primary_failed=True
            fail(t,exc)
            # No raw exception, custom type name, repr or context crosses this seam.
            raise ValueError('Versioned attempt stopped; inspect durable state, no retry') from None
        finally:
            key=None
            if conn is not None:
                try:conn.close()
                except OSError:pass
                except BaseException:
                    # Never expose cleanup exception text/types or replace a
                    # primary persisted failure. A completed accepted request
                    # stays accepted and consumed, but cleanup still stops the loop.
                    if not primary_failed and (completed_row is None or completed_row['state']=='accepted'):
                        raise ValueError('Connection cleanup stopped; retained identity/cost, no retry') from None


class ProductionResolver:
    def resolve(self,*args,**kwargs):
        raise PermissionError('Offline failure-phase implementation only; no production enrollment or activation')


def run_authorized(*args,**kwargs):return ProductionResolver().resolve(*args,**kwargs)
