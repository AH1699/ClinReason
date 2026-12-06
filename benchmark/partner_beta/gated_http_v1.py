"""Single HTTP attempt behind the same gate/registry interfaces in all runtimes."""
import base64
import hashlib
import http.client
import json
from urllib.parse import urlsplit

from . import gated_policy_v1 as p
from . import partner_gemini_v2_mock as fixtures
from .budget import require,encoded,sha


def profile(m,row):
    judge=row['kind']=='judge_first'
    return {'endpoint':m['judge_endpoint'] if judge else ('https://fixture-partner.invalid/v1/chat/completions' if m['fixture_only'] else m['config']['adapter']['endpoint']),
            'auth_style':'google_api_key' if judge else 'bearer','model':row['model']}


def capture(data,status,complete):
    return {'http_status':status,'complete':complete,'body_base64':base64.b64encode(data).decode(),
            'body_sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}


class MockHTTPFactory:
    """Fictional responses through the HTTP request/getresponse/read interface."""
    def __init__(self,row,ctx,fault=None):self.row,self.ctx,self.fault=row,ctx,fault;self.calls=[]
    def __call__(self,host,port,timeout):
        self.calls.append({'host':host,'port':port,'timeout':timeout});return MockConnection(self)
    def credential(self,profile):
        if self.fault=='credential':raise ValueError('fictional pre-send credential refusal')
        return 'FIXTURE-NOT-A-CREDENTIAL'


class MockConnection:
    def __init__(self,factory):self.f=factory
    def request(self,method,path,body,headers):
        require(method=='POST' and json.loads(body)==self.f.ctx['payload'],'HTTP payload changed')
        require('FIXTURE-NOT-A-CREDENTIAL' in str(headers),'Fixture must not receive real credentials')
        if self.f.fault=='timeout':raise TimeoutError('fictional send timeout')
        if self.f.fault=='interrupt':raise KeyboardInterrupt()
    def getresponse(self):
        f=self.f
        fault=f.fault if f.fault in p.shared.FAULTS else None
        response=fixtures.MockTransport().exchange(f.row,f.ctx,fault)
        raw=response['raw']
        if f.fault=='fees':
            value=json.loads(raw);value['fees_uncertain']=True;raw=encoded(value).encode()
        return MockResponse(raw,response['http_status'],f.fault)
    def close(self):pass


class MockResponse:
    def __init__(self,raw,status,fault):self.raw,self.status,self.fault=raw,status,fault;self.length=0
    def read(self,limit):
        if self.fault=='partial':raise http.client.IncompleteRead(self.raw[:20],len(self.raw))
        if self.fault=='truncated':self.length=99;return self.raw[:20]
        if self.fault=='oversized':return b'X'*limit
        return self.raw[:limit]


class HTTPAttempt:
    def __init__(self,registry,*,connection_factory=None,credential_supplier=None):
        self.registry=registry;self.runtime=registry.runtime
        self.factory=connection_factory;self.credential_supplier=credential_supplier

    def exchange(self,iid,uid,slot,attempt,ctx):
        # No DB write, credential access or socket before the trusted gate.
        self.runtime.admit();m=self.registry.get_manifest(iid);self.runtime.admit(m);row=m['rows'][slot]
        prof=profile(m,row);endpoint=urlsplit(prof['endpoint'])
        require(endpoint.scheme=='https' and endpoint.hostname and not endpoint.username and not endpoint.password
                and not endpoint.query and not endpoint.fragment,'Clean exact HTTPS endpoint required')
        if self.runtime.mode=='mock_http':
            require(type(self.factory) is MockHTTPFactory and self.credential_supplier is None,'Only concrete mocked HTTP; no credential injection')
            supplier=self.factory.credential;factory=self.factory
        else:
            require(self.factory is None and callable(self.credential_supplier),'Secure runtime credential binding missing')
            supplier=self.credential_supplier;factory=http.client.HTTPSConnection
            # Only the registered maintained shared runtime supplies this hook.
            # No new caller factory/callback parameter exists. Its real binding
            # always returns the unchanged standard HTTPS class; inert factories
            # remain restricted to registered isolated temporary installations.
            from .shared_operator_v1 import Runtime as SharedRuntime
            if type(self.runtime) is SharedRuntime:
                factory=self.runtime.http_connection_factory()
        rid=self.registry.reserve(iid,uid,slot,attempt,ctx)
        # Atomic identity/budget/time claim precedes even a future credential callback.
        try:
            credential=supplier(prof)
            require(type(credential) is str and credential.isascii() and credential and not any(x.isspace() for x in credential),'Invalid runtime credential')
        except BaseException:
            self.registry.not_sent(rid)
            raise ValueError('Known pre-send failure; claim/reserve retained without dispatch or retry') from None
        limits=p.request_limits(m,row)
        conn=None;raw=b'';status=None;limit=limits['max_response_bytes']
        try:
            self.registry.dispatch(rid)
            conn=factory(endpoint.hostname,port=endpoint.port or 443,timeout=limits['timeout_seconds'])
            if self.runtime.mode!='mock_http' and type(self.runtime) is SharedRuntime:
                self.runtime.observe_connection(conn,prof,limits)
            headers={'Content-Type':'application/json'}
            headers['x-goog-api-key' if prof['auth_style']=='google_api_key' else 'Authorization']=credential if prof['auth_style']=='google_api_key' else 'Bearer '+credential
            conn.request('POST',endpoint.path or '/',body=encoded(ctx['payload']).encode(),headers=headers)
            response=conn.getresponse();status=response.status;raw=response.read(limit+1)
            require(len(raw)<=limit and getattr(response,'length',None) in (None,0),'Oversized/incomplete response')
            saved={**capture(raw,status,True),'profile':prof,'limits':limits}
            return self.registry.complete(rid,{'raw':raw,'http_status':status},saved)
        except BaseException as exc:
            if isinstance(exc,http.client.IncompleteRead):raw=exc.partial
            snap=self.registry.snapshot();r=next(x for x in snap['requests'] if x['id']==rid)
            if r['state']=='reserved':
                self.registry.not_sent(rid,'pre_send_deadline_or_dispatch_guard')
            elif r['state']=='dispatched':
                self.registry.uncertain(rid,'interrupted' if isinstance(exc,KeyboardInterrupt) else 'transport_or_capture_uncertain',
                                        {**capture(raw[:limit],status,False),'profile':prof,'limits':limits})
            raise ValueError('Attempt stopped; identity and conservative liability retained; no resend') from None
        finally:
            if conn is not None:
                try:conn.close()
                except OSError:pass
