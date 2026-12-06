"""Dedicated one-shot HTTP transport. No redirects, retries or preflight."""
from urllib.parse import urlsplit
from . import measured_category_runtime_v2 as r
from .generalization_transport import absolute_timeout,ENDPOINTS
class Transport:
    def __init__(self,connection_factory,key_reader):self.connection_factory=connection_factory;self.key_reader=key_reader
    def __call__(self,request):
        r.require(request==r.p.request(request['row'],request['answer']),'Payload substitution')
        provider=request['row']['provider'];url=urlsplit(ENDPOINTS[provider]);timeout=240 if provider=='google' else 600
        key=self.key_reader(provider);r.require(type(key) is str and bool(key),'Credential unavailable')
        headers={'Content-Type':'application/json','x-goog-api-key' if provider=='google' else 'Authorization':key if provider=='google' else 'Bearer '+key}
        if provider=='google':headers['Api-Revision']='2026-05-20'
        connection=None
        with absolute_timeout(timeout):
            try:
                connection=self.connection_factory(url.hostname,timeout=timeout)
                connection.request('POST',url.path,body=r.encoded(request['payload']).encode(),headers=headers)
                reply=connection.getresponse();raw=reply.read(2097153);length=reply.getheader('Content-Length')
                complete=len(raw)<=2097152 and (length is None or (length.isdecimal() and int(length)==len(raw)))
                return reply.status,raw,complete
            finally:
                if connection is not None:connection.close()
