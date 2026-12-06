import unittest
from . import native as n,collection
from .test_native import envelope
from companions.broader_multistage_v1.test_review import fixture_answers


class TransportTests(unittest.TestCase):
    def test_fixed_provider_bodies_and_claim_once(self):
        prices=n.read(n.WORK/'PRICE_EVIDENCE.json');plan=n.FIXED_PLAN
        accepted=fixture_answers(plan);templates=n.templates(plan,prices,prices['observed_at']+20)
        for template in (templates[0],next(t for t in templates if t['provider']=='minimax')):
            bank={k:a for k,a in accepted.items() if k!=template['slot_id']}
            r=collection.request(plan,template,bank,prices,prices['observed_at']+20)
            raw=n.bridge.encoded(envelope(r));seen=[]
            class Response:
                status=200
                def read(self,limit):return raw
                def getheader(self,name):return str(len(raw))
            class Connection:
                def __init__(self,host,timeout):seen.append(('host',host,timeout))
                def request(self,method,path,body,headers):
                    self.assertion=(method,path,body,headers);seen.append(self.assertion)
                def getresponse(self):return Response()
                def close(self):seen.append('closed')
            t=n.Transport(Connection,lambda provider:'not-a-real-credential')
            t.authorize(r,{k:r[k] for k in n.FIELDS});status,body,complete=t(r)
            self.assertEqual((status,body,complete),(200,raw,True))
            self.assertEqual(seen[1][0],'POST');self.assertEqual(seen[1][2],n.bridge.encoded(r['body']))
            self.assertEqual(seen[-1],'closed')
            self.assertEqual(collection.capture(r,status,body,complete)['evaluation']['outcome'],'accepted')
            with self.assertRaises(ValueError):t(r)


if __name__=='__main__':unittest.main()
