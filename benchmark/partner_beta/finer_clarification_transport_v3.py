"""One-request transport capability, constructed only by an approved native entry.

No retries, redirects, fallback, SDK initialization or account preflight. The
absolute POSIX alarm is for the dedicated foreground CLI, not a shared worker.
"""
from contextlib import contextmanager
import signal, threading
from urllib.parse import urlsplit
from . import finer_clarification_runtime_v3 as runtime

ENDPOINTS={'google':'https://generativelanguage.googleapis.com/v1beta/interactions',
           'minimax':'https://api.minimax.io/v1/chat/completions'}

@contextmanager
def absolute_timeout(seconds):
    runtime.require(threading.current_thread() is threading.main_thread(),'Dedicated main-thread transport required')
    runtime.require(signal.getitimer(signal.ITIMER_REAL)==(0.0,0.0),'Existing alarm must not be replaced')
    old=signal.getsignal(signal.SIGALRM)
    def expired(signum,frame):raise TimeoutError('Absolute request timeout')
    signal.signal(signal.SIGALRM,expired);signal.setitimer(signal.ITIMER_REAL,seconds)
    try:yield
    finally:signal.setitimer(signal.ITIMER_REAL,0);signal.signal(signal.SIGALRM,old)


class Transport:
    def __init__(self,connection_factory,key_reader):self.connection_factory=connection_factory;self.key_reader=key_reader
    def __call__(self,request):
        expected=next(x for x in runtime.rows() if x['original_slot']==request['original_slot'])
        runtime.require(request==expected,'Transport payload/identity changed')
        provider=request['row']['judge'];url=urlsplit(ENDPOINTS[provider]);body=runtime.encoded(request['payload']).encode()
        headers={'Content-Type':'application/json'}
        if provider=='google':headers['Api-Revision']='2026-05-20'
        # Never persist, log or include authentication values in an error.
        key=self.key_reader(provider);runtime.require(type(key) is str and bool(key),'Credential unavailable')
        headers['x-goog-api-key' if provider=='google' else 'Authorization']=key if provider=='google' else 'Bearer '+key
        connection=None
        timeout=runtime.POLICY['timeout_seconds'][provider]
        with absolute_timeout(timeout):
            try:
                connection=self.connection_factory(url.hostname,timeout=timeout)
                connection.request('POST',url.path,body=body,headers=headers)
                response=connection.getresponse();raw=response.read(2097153)
                length=response.getheader('Content-Length')
                complete=len(raw)<=2097152 and (length is None or (length.isdecimal() and int(length)==len(raw)))
                return response.status,raw,complete
            finally:
                if connection is not None:connection.close()
