import json, unittest
from copy import deepcopy
from . import plan,protocol,review
from companions.semantic_check_v1 import protocol as base
from companions.shared_overcredit_check_v1 import plan as old
class ContractTests(unittest.TestCase):
 def test_exact_saved_bridge_and_separate_tasks(self):
  before={a['id']:a for a in old.material()['answers']}
  for a in plan.material()['answers']:
   src=before[a['id'].replace('qualified','complete').replace('partial','complete')]
   h=a['packets']['google']['parent']['host'];prior=src['packets']['google']['parent']['host']
   self.assertEqual(h['critical_definitions'],prior['critical_definitions'])
   if a['saved_answer_bridge']:
    self.assertEqual(a['text'],src['text']);self.assertEqual(h['context'],prior['context'])
   if a['candidate_task_changed']:self.assertNotEqual(h['context'],prior['context'])
 def test_strict_validation_and_no_grade_repair(self):
  p=plan.build();s=p['review_slots'][0];c=review.prepare(p,s,p['inherited_answers']);v=review.fixture(c,level=3)
  raw=json.dumps(v).encode();r=review.validate(c,raw);self.assertEqual(r['review']['level'],3)
  v['observations'][0]['state']=' supported';r=review.validate(c,json.dumps(v).encode());self.assertEqual(r['review']['level'],3)
  with self.assertRaises(ValueError):review.validate(c,b'{broken')
  v.pop('critical')
  with self.assertRaises(ValueError):review.validate(c,json.dumps(v).encode())
 def test_payload_binding_and_equivalent_schema(self):
  from companions.evidence_review_v6 import protocol as v6
  for a in plan.material()['answers']:
   for p in a['packets'].values():
    self.assertEqual(p,protocol.upgrade(p['parent']))
    self.assertEqual(p['output_schema'],v6.upgrade(p['parent'])['output_schema'])
    q=deepcopy(p);q['instruction']+='drift'
    with self.assertRaises(ValueError):protocol.inspect(q,b'{}',expected_binding=q['binding_sha256'])
