import unittest
from . import native as n
from .test_native import envelope
from companions.broader_multistage_v1.test_review import fixture_answers
class Transport(unittest.TestCase):
 def test_all96_exact_body_single_use_transport_and_capture(self):
  p=n.FIXED_PLAN;prices=n.read(n.WORK/'PRICE_EVIDENCE.json');now=prices['observed_at']+100;answers=fixture_answers(p);count=0
  for t in n.templates(p,prices,now):
   r=n.collection.request(p,t,{} if t['kind']=='candidate' else answers,prices,now)
   raw=n.bridge.encoded(envelope(r));seen=[]
   class Response:
    status=200
    def read(self,limit):return raw
    def getheader(self,name):return str(len(raw))
   class Connection:
    def __init__(self,host,timeout):seen.append(('host',host,timeout))
    def request(self,method,path,body,headers):seen.append((method,path,body))
    def getresponse(self):return Response()
    def close(self):seen.append('closed')
   transport=n.Transport(Connection,lambda provider:'software-fixture-not-a-credential')
   transport.authorize(r,{k:r[k] for k in n.FIELDS});self.assertEqual(transport(r),(200,raw,True));self.assertEqual(seen[1][2],n.bridge.encoded(r['body']))
   self.assertEqual(n.collection.capture(r,200,raw,True)['evaluation']['outcome'],'accepted');self.assertEqual(seen[-1],'closed')
   with self.assertRaises(ValueError):transport(r)
   count+=1
  self.assertEqual(count,96)
if __name__=='__main__':unittest.main()
