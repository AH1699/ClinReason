import unittest
from . import native as n
class TransportTests(unittest.TestCase):
 def test_all16_exact_bodies_and_claim_once(self):
  for r in n.bundles()[0]['requests']:
   raw=n.bridge.encoded(n.bridge.software_envelope(r));seen=[]
   class Response:
    status=200
    def read(self,limit):return raw
    def getheader(self,name):return str(len(raw))
   class Connection:
    def __init__(self,host,timeout):seen.append(('host',host,timeout))
    def request(self,method,path,body,headers):seen.append((method,path,body))
    def getresponse(self):return Response()
    def close(self):seen.append('closed')
   t=n.Transport(Connection,lambda provider:'not-a-real-credential');t.authorize(r,{k:r[k] for k in n.FIELDS})
   self.assertEqual(t(r),(200,raw,True));self.assertEqual(seen[1][2],n.bridge.encoded(r['body']));self.assertEqual(seen[-1],'closed')
   with self.assertRaises(ValueError):t(r)
if __name__=='__main__':unittest.main()
