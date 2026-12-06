"""One send in a child process; signal deadlines run in its main thread.

No retry, failover, credential logging or top-level network side effects.
"""
import base64
import http.client
import time
from .common import ROOT, FIELDS, require
from . import requests


def native_send(request):
    from companions.strict_transport_timeout_v1.native import Transport
    from companions.strict_transport_timeout_v1.deadline import absolute_timeout
    from companions.openrouter_candidate_v1.credentials import read_api_key
    from benchmark.local_settings import read_setting
    started=time.time(); tick=time.monotonic(); key=None; conn=None
    status=0;raw=b'';complete=False;error=None
    try:
        if request['provider']=='openrouter':
            requests.router.validate_request(request)
            raw_request=base64.b64decode(request['request_bytes_base64'],validate=True)
            require(requests.router.digest(raw_request)==request['payload_sha256'],'Exact authorized wire')
            key=read_api_key()
            require(type(key) is str and key and key.isascii() and not any(c.isspace() for c in key),'Credential unavailable')
            with absolute_timeout(300):
                conn=http.client.HTTPSConnection('openrouter.ai',timeout=300)
                conn.request('POST','/api/v1/chat/completions',body=raw_request,headers={
                    'Authorization':'Bearer '+key,'Content-Type':'application/json',
                    'X-OpenRouter-Title':'ClinReason',**request['public_headers']})
                response=conn.getresponse();raw=response.read(requests.router.LIMIT+1)
                length=response.getheader('Content-Length');status=response.status
                complete=len(raw)<=requests.router.LIMIT and (length is None or length.isdecimal() and int(length)==len(raw))
        else:
            def keys(provider):
                return read_setting(ROOT/'.env.local',{'google':'GEMINI_API_KEY','minimax':'MINIMAX_API_KEY'}[provider],environ={},secret=True)
            transport=Transport(http.client.HTTPSConnection,keys)
            transport.authorize(request,{k:request[k] for k in FIELDS})
            status,raw,complete=transport(request)
    except BaseException as exc:
        # Exception text may include remote content; persist only its class.
        error=type(exc).__name__;complete=False
    finally:
        key=None
        if conn is not None:conn.close()
    return {'status':status,'raw_base64':base64.b64encode(raw).decode(),'complete':complete,
        'error_class':error,'started_at':started,'finished_at':time.time(),
        'elapsed_seconds':time.monotonic()-tick}
