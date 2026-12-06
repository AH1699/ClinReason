"""Multiplex the two preserved native routes and one pinned OpenRouter route."""
from benchmark.partner_beta.actual_answer_native_v4 import Transport as NativeTransport
from companions.ling_candidate_v1.transport import Transport as LingTransport,FIELDS
from companions.openrouter_candidate_v1.transport import Transport as RouterTransport
from companions.openrouter_candidate_v1.bridge import require

class Transport:
 def __init__(self,connection_factory,key_reader):
  self.factory=connection_factory;self.native=NativeTransport(connection_factory,key_reader)
  self.router=RouterTransport(connection_factory,lambda:key_reader('openrouter'));self.ling=LingTransport(connection_factory,lambda:key_reader('openrouter'));self.allowed=None
 def authorize(self,r,claim):
  require(self.allowed is None and claim=={k:r[k] for k in FIELDS},'Exact sole pending claim required')
  if r['provider']=='openrouter':
   inner=r['openrouter_request'];require(all(inner[k]==r[k] for k in FIELDS) and inner['body']==r['body'],'Nested OpenRouter identity mismatch')
   (self.ling if r['model']=='inclusionai/ling-3.1-flash' else self.router).authorize(inner,claim)
  else:self.native.authorize(r,claim)
  self.allowed=r['id']
 def __call__(self,r):
  require(self.allowed==r['id'],'Unclaimed transport');self.allowed=None
  return (self.ling if r['model']=='inclusionai/ling-3.1-flash' else self.router)(r['openrouter_request']) if r['provider']=='openrouter' else self.native(r)
