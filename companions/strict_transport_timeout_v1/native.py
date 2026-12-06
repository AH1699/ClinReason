"""Original native single-send transport with a non-OSError deadline exception."""
import base64
from urllib.parse import urlsplit
from benchmark.partner_beta.actual_answer_native_v4 import old,bridge,sha,require,FIELDS
from .deadline import absolute_timeout

class Transport:
    def __init__(self,connection_factory,key_reader):
        self.factory=connection_factory;self.keys=key_reader;self.used=set();self.allowed=None

    def authorize(self,request,claimed):
        require(self.allowed is None and claimed=={k:request[k] for k in FIELDS},'Exact claimed identity required')
        self.allowed=sha(request)

    def __call__(self,request):
        require(self.allowed==sha(request) and request['id'] not in self.used,'Unclaimed or duplicate dispatch')
        self.allowed=None;self.used.add(request['id']);provider=request['provider']
        url=urlsplit(bridge.ENDPOINTS[provider]);raw=base64.b64decode(request['request_bytes_base64'],validate=True)
        require(request['endpoint']==bridge.ENDPOINTS[provider] and raw==bridge.encoded(request['body']) and bridge.digest(raw)==request['payload_sha256'],'Exact body/endpoint required')
        key=self.keys(provider);require(type(key) is str and key and key.isascii() and not any(c.isspace() for c in key),'Credential unavailable')
        headers={'Content-Type':'application/json','x-goog-api-key' if provider=='google' else 'Authorization':key if provider=='google' else 'Bearer '+key}
        if provider=='google':headers['Api-Revision']='2026-05-20'
        conn=None
        try:
            with absolute_timeout(old.TIMEOUTS[provider]):
                conn=self.factory(url.hostname,timeout=old.TIMEOUTS[provider]);conn.request('POST',url.path,body=raw,headers=headers)
                response=conn.getresponse();data=response.read(bridge.LIMIT+1);length=response.getheader('Content-Length')
                complete=len(data)<=bridge.LIMIT and (length is None or length.isdecimal() and int(length)==len(data))
                return response.status,data,complete
        finally:
            key=None
            if conn is not None:conn.close()
