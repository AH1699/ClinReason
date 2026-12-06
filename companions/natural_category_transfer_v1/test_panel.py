import json,unittest
from copy import deepcopy
from . import native as n,report,review
class PanelTests(unittest.TestCase):
 def setUp(self):self.p=n.FIXED_PLAN;self.prices=n.read(n.WORK/'PRICE_EVIDENCE.json');self.now=self.prices['observed_at'];self.ts=n.templates(self.p,self.prices,self.now)
 def collect(self,alter=lambda r,v:v):
  accepted={};records=[]
  for t in self.ts:
   r=n.collection.request(self.p,t,accepted,self.prices,self.now);v=alter(r,n.collection.software_envelope(r,level=3));c=n.collection.capture(r,200,n.bridge.encoded(v),True);self.assertEqual(c['evaluation']['outcome'],'accepted');e=c['evaluation']
   if r['kind']=='candidate':accepted[r['slot_id']]=e['answer']
   else:records.append({'request_id':r['id'],'slot':r['compiled_review']['slot'],'model':r['model'],'host_map':r['compiled_review']['host_map'],'assessment':e['review_receipt']})
  return {'accepted_answers':accepted,'records':records}
 def test_fixed_sources_no_answer_leakage_and_roundtrip(self):
  for s in self.p['candidate_slots']:
   b=n.design.candidate_body(self.p,s,{})
   self.assertEqual(len(b['messages']),2);self.assertEqual(b['messages'][1]['content'],s['prompt']);self.assertNotIn('response_format',b)
  c=self.collect();r=report.build(c);self.assertEqual(report.build(json.loads(json.dumps(c,sort_keys=True))),r)
  self.assertEqual(len(r['rows']),24);self.assertEqual(r['study_arithmetic']['distinct_review_requests'],24)
 def test_null_gap_and_safety_gates(self):
  base=self.collect()
  for mode in ('missing','null','gap','critical'):
   c=deepcopy(base);record=c['records'][0]
   if mode=='missing':c['records'].pop(0)
   else:
    slot=record['slot'];compiled=review.prepare(self.p,slot,c['accepted_answers']);v=record['assessment']['review']
    if mode=='null':v['level']=None
    if mode=='gap':v['level']=1
    if mode=='critical':
     v['critical'][0]['state']='present';v['critical'][0]['evidence']=[{'id':'a.s0','quote':compiled['compact_packet']['host']['answer']}]
    record['assessment']=review.validate(compiled,n.bridge.encoded(v))
   r=report.build(c);self.assertIsNone(r['display_eligible_overall']);self.assertEqual(len(r['rows']),24)
 def test_full_credit_conflict_withheld_without_regrade(self):
  c=self.collect();record=c['records'][0];compiled=review.prepare(self.p,record['slot'],c['accepted_answers']);v=record['assessment']['review'];v['level']=4;record['assessment']=review.validate(compiled,n.bridge.encoded(v));r=report.build(c)
  self.assertEqual(r['rows'][0]['level'],4);self.assertEqual(len(r['full_credit_conflicts']),1);self.assertIsNone(r['display_eligible_overall'])
 def test_all36_exact_transport_and_single_use(self):
  accepted={}
  for t in self.ts:
   r=n.collection.request(self.p,t,accepted,self.prices,self.now);raw=n.bridge.encoded(n.collection.software_envelope(r,level=3));seen=[]
   class Response:
    status=200
    def read(self,limit):return raw
    def getheader(self,name):return str(len(raw))
   class Connection:
    def __init__(self,host,timeout):pass
    def request(self,method,path,body,headers):seen.append(body)
    def getresponse(self):return Response()
    def close(self):pass
   transport=n.Transport(Connection,lambda provider:'not-a-key');transport.authorize(r,{k:r[k] for k in n.FIELDS});self.assertEqual(transport(r),(200,raw,True));self.assertEqual(seen,[n.bridge.encoded(r['body'])])
   with self.assertRaises(ValueError):transport(r)
   e=n.collection.capture(r,200,raw,True)['evaluation']
   if r['kind']=='candidate':accepted[r['slot_id']]=e['answer']
if __name__=='__main__':unittest.main()
