"""Single-send byte-bound transport; native admission must commit first."""
import base64,http.client
from companions.openrouter_candidate_v1 import bridge as b
from .deadline import absolute_timeout
FIELDS=('id','logical','semantic','payload_sha256')
class Transport:
 def __init__(self,connection_factory,key_reader):self.factory=connection_factory;self.key_reader=key_reader;self.allowed=None;self.used=set()
 def authorize(self,r,committed_claim):
  b.validate_request(r);b.require(self.allowed is None and committed_claim=={k:r[k] for k in FIELDS},'Committed exact request identity required');self.allowed=b.sha(r)
 def __call__(self,r):
  b.require(self.allowed==b.sha(r) and r['id'] not in self.used,'Unclaimed or consumed request');self.allowed=None;self.used.add(r['id']);b.validate_request(r)
  raw=base64.b64decode(r['request_bytes_base64'],validate=True);b.require(raw==b.encoded(r['body']) and b.digest(raw)==r['payload_sha256'],'Byte mismatch')
  key=self.key_reader();b.require(type(key) is str and key.isascii() and key and not any(c.isspace() for c in key),'OpenRouter credential unavailable')
  conn=None
  try:
   with absolute_timeout(300):
    conn=self.factory('openrouter.ai',timeout=300);conn.request('POST','/api/v1/chat/completions',body=raw,headers={'Authorization':'Bearer '+key,'Content-Type':'application/json','X-OpenRouter-Title':'ClinReason',**r['public_headers']})
    response=conn.getresponse();data=response.read(b.LIMIT+1);length=response.getheader('Content-Length');complete=len(data)<=b.LIMIT and (length is None or length.isdecimal() and int(length)==len(data));return response.status,data,complete
  finally:
   key=None
   if conn is not None:conn.close()
