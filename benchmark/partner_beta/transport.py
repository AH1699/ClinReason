"""Single-attempt HTTPS capture primitive; independent of any SDK retry behavior.

No credential discovery or persistent configuration. Live dispatch requires the
closed-by-default ledger to have separately admitted the verified billing policy.
"""
import http.client
import json
from pathlib import Path
from urllib.parse import urlsplit
from .budget import require,sha,encoded
from . import bounds,runner


class PreSendRefusal(ValueError):
    """No reservation/dispatch occurred in this invocation; no paid attempt."""


class HTTPSAttempt:
    def __init__(self,ledger,*,connection_factory=None):
        self.ledger=ledger
        self.factory=connection_factory or http.client.HTTPSConnection
        self.fixture=connection_factory is not None

    def exchange(self,request_id,bucket,payload,profile,directory,*,credential,timeout=240,max_bytes=2097152):
        # Preflight and atomic reservation precede creating an attempt directory.
        # Refusals leave the logical job unconsumed, with zero socket calls.
        try:
            setup=self._reserve(request_id,bucket,payload,profile,directory,credential,timeout,max_bytes)
        except (ValueError,KeyError,TypeError):
            raise PreSendRefusal('Pre-send configuration or reservation refused; no request sent') from None
        endpoint,quote,directory=setup
        conn=None
        try:
            directory.mkdir(mode=0o700,parents=True)
            runner.write(directory/'request.json',{'request_id':request_id,'payload':payload,'quote':quote,
                                                 'simulation_only':self.fixture,'endpoint':profile['endpoint']})
            runner.write(directory/'reservation.json',{'request_id':request_id,'reserved_maximum_usd':quote['maximum_usd']})
            self.ledger.dispatched(request_id)
            conn=self.factory(endpoint.hostname,port=endpoint.port or 443,timeout=timeout)
            headers={'Content-Type':'application/json','Authorization':'Bearer '+credential}
            if profile['auth_style']=='google_api_key':
                headers.pop('Authorization');headers['x-goog-api-key']=credential
            conn.request('POST',endpoint.path or '/',body=encoded(payload).encode(),headers=headers)
            response=conn.getresponse();data=response.read(max_bytes+1)
            require(len(data)<=max_bytes,'Response exceeds capture limit')
            require(getattr(response,'length',None) in (None,0),'Incomplete HTTP response body')
            from benchmark.run_guard_s37 import _write_exclusive
            _write_exclusive(directory/'raw.bin',data)
            runner.write(directory/'capture.json',{'request_id':request_id,'http_status':response.status,
                'raw_sha256':runner.digest(directory/'raw.bin'),'response_bytes':len(data),'complete_body':True,
                'simulation_only':self.fixture,'billing_settlement':'pending_verified_usage_or_invoice'})
            self.ledger.unknown(request_id,'captured_response_awaiting_billing_reconciliation')
            return {'http_status':response.status,'raw':data,'capture_directory':str(directory),'billing_reserve_retained':True}
        except BaseException as exc:
            current={r['id']:r for r in self.ledger.snapshot()['requests']}.get(request_id)
            not_sent=current is not None and current['state']=='reserved'
            if current and current['state'] in ('reserved','dispatched'):
                self.ledger.unknown(request_id,'reserved_not_sent' if not_sent else 'transport_or_capture_failure')
            if directory.exists() and not (directory/'capture.json').exists():
                runner.write(directory/'interruption.json',{'request_id':request_id,
                    'category':'interrupted' if isinstance(exc,KeyboardInterrupt) else 'transport_or_capture_failure',
                    'delivery':'not_sent' if not_sent else 'unknown','full_bound_retained':True,'automatic_retry':False})
            if isinstance(exc,KeyboardInterrupt):raise
            raise ValueError('Transport/capture failed; delivery/charge unresolved, full bound retained, no retry') from None
        finally:
            if conn is not None:
                try:conn.close()
                except OSError:pass

    def _reserve(self,request_id,bucket,payload,profile,directory,credential,timeout,max_bytes):
        require(isinstance(credential,str) and credential and '\r' not in credential and '\n' not in credential,'Credential missing/invalid')
        require(type(timeout) is int and 1<=timeout<=600,'Invalid transport timeout')
        require(type(max_bytes) is int and 1<=max_bytes<=8*1024*1024,'Invalid capture limit')
        endpoint=urlsplit(profile['endpoint'])
        require(endpoint.scheme=='https' and endpoint.hostname and not endpoint.username and not endpoint.password
                and not endpoint.query and not endpoint.fragment,'Authorized clean HTTPS endpoint required')
        require(profile.get('auth_style') in ('bearer','google_api_key'),'Unadmitted auth style')
        quote=bounds.quote(payload,profile)
        state=self.ledger.snapshot()
        require(state['simulation']==self.fixture,'Simulated HTTP must use an isolated simulation ledger')
        if self.fixture:quote['simulation']=True
        directory=Path(directory).absolute();runner.safe(directory/'request.json')
        require(not directory.exists(),'Fresh capture directory required')
        self.ledger.reserve(request_id,bucket,sha(payload),quote)
        return endpoint,quote,directory
