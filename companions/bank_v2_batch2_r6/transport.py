"""One send in a child process; signal deadlines run in its main thread.

No retry, failover, credential logging or top-level network side effects.
"""
import base64
import http.client
import time
from .common import ROOT, require
from .rate_limits import original_request_view
from companions.bank_v2_m5_r2.runtime import FIELDS
from companions.openrouter_candidate_v2 import bridge as router
from companions.ling_candidate_v1 import bridge as ling
from companions.bank_v2_pilot_c2.transport_unknowns import FAILURES


def native_send(request):
    from companions.strict_transport_timeout_v1.native import Transport
    from companions.strict_transport_timeout_v1.deadline import absolute_timeout
    from companions.openrouter_candidate_v1.credentials import read_api_key
    from benchmark.local_settings import read_setting
    selected_router=ling if request['model'].startswith('inclusionai/') else router
    started=time.time(); tick=time.monotonic(); key=None; conn=None
    status=0;raw=b'';complete=False;error=None
    witness={'version':'sent-http-witness-v1',**{k:request[k] for k in FIELDS},
        'request_send_completed':False,'complete_http_response_seen':False,'reason':None,'error_class':None}
    # Wrap the same connection solely to record the post-send boundary. The
    # original transport still validates and sends the exact bytes once.
    def factory(*args,**kwargs):
        underlying=http.client.HTTPSConnection(*args,**kwargs)
        class ObservedConnection:
            def request(self,*args,**kwargs):
                result=underlying.request(*args,**kwargs)
                witness['request_send_completed']=True
                return result
            def getresponse(self):
                response=underlying.getresponse()
                class ObservedResponse:
                    @property
                    def status(self):return response.status
                    def read(self,n):
                        data=response.read(n);length=response.getheader('Content-Length')
                        witness['complete_http_response_seen']=len(data)<n and (length is None or length.isdecimal() and int(length)==len(data))
                        if length is not None and length.isdecimal() and len(data)<int(length) and len(data)<n:
                            witness.update(reason='short_http_body',expected_body_bytes=int(length),
                                received_body_bytes=len(data),within_response_limit=True)
                        return data
                    def getheader(self,k):return response.getheader(k)
                return ObservedResponse()
            def close(self):return underlying.close()
        return ObservedConnection()
    try:
        if request['provider']=='openrouter':
            selected_router.validate_request({k:v for k,v in original_request_view(request).items() if k != "wire_base64"})
            raw_request=base64.b64decode(request['request_bytes_base64'],validate=True)
            require(selected_router.digest(raw_request)==request['payload_sha256'],'Exact authorized wire')
            key=read_api_key()
            require(type(key) is str and key and key.isascii() and not any(c.isspace() for c in key),'Credential unavailable')
            with absolute_timeout(300):
                conn=factory('openrouter.ai',timeout=300)
                conn.request('POST','/api/v1/chat/completions',body=raw_request,headers={
                    'Authorization':'Bearer '+key,'Content-Type':'application/json',
                    'X-OpenRouter-Title':'ClinReason',**request['public_headers']})
                response=conn.getresponse();raw=response.read(selected_router.LIMIT+1)
                length=response.getheader('Content-Length');status=response.status
                complete=len(raw)<=selected_router.LIMIT and (length is None or length.isdecimal() and int(length)==len(raw))
        else:
            def keys(provider):
                return read_setting(ROOT/'.env.local',{'google':'GEMINI_API_KEY','minimax':'MINIMAX_API_KEY'}[provider],environ={},secret=True)
            transport=Transport(factory,keys)
            transport.authorize(request,{k:request[k] for k in FIELDS})
            status,raw,complete=transport(request)
    except BaseException as exc:
        # Exception text may include remote content; persist only its class.
        error=type(exc).__name__;complete=False
        witness['error_class']=error
        if error in FAILURES and witness['request_send_completed']:witness['reason']='transport_exception'
    finally:
        key=None
        if conn is not None:conn.close()
    return {'status':status,'raw_base64':base64.b64encode(raw).decode(),'complete':complete,
        'error_class':error,'transport_evidence':witness,'started_at':started,'finished_at':time.time(),
        'elapsed_seconds':time.monotonic()-tick}
