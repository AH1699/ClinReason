import unittest
from copy import deepcopy
from companions.prospective_clarifications_v1 import protocol as p
from companions.minimax_gap_rereview_v1 import plan,review
from benchmark.partner_beta.unified_provider_bridge_v1 import encoded

class ProtocolTests(unittest.TestCase):
 def setUp(self):
  design=plan.build();old=review.prepare(design,design['review_slots'][0],design['inherited_answers'])
  h=old['compact_packet']['host']
  self.packet=p.prepare(h['definition'],h['context'],h['answer'],h['language'],h['anchor'],h['critical_definitions'],h['scope'])
  self.value=review.fixture(old,3);self.value['token']=self.packet['token']
 def inspect(self):return p.inspect(self.packet,encoded(self.value),expected_binding=self.packet['binding_sha256'])
 def test_supported_numeric_valid(self):self.assertEqual(self.inspect()['level'],3)
 def test_absent_requires_empty_evidence(self):
  self.value['observations'][0]['state']='absent'
  with self.assertRaisesRegex(ValueError,'State/reference mismatch'):self.inspect()
  self.value['observations'][0]['support']=[];self.inspect()
 def test_current_conflict_numeric_is_rejected_not_repaired(self):
  o=self.value['observations'][0];o['state']='conflicted';o['opposition']=[{'id':self.packet['payload']['evidence'][1]['id']}]
  with self.assertRaisesRegex(ValueError,'unresolved contradiction'):self.inspect()
  self.value['level']=None;self.assertIsNone(self.inspect()['level'])
 def test_same_span_can_contain_both_current_stances(self):
  o=self.value['observations'][0];o['state']='conflicted';o['opposition']=deepcopy(o['support']);self.value['level']=None
  self.assertIsNone(self.inspect()['level'])
 def test_unclear_numeric_is_rejected(self):
  self.value['observations'][0]['state']='unclear'
  with self.assertRaisesRegex(ValueError,'unresolved'):self.inspect()
  self.value['level']=None;self.assertIsNone(self.inspect()['level'])
 def test_old_protocol_unchanged(self):
  from companions.comparable_panel_v1 import protocol as old
  self.assertNotEqual(old.VERSION,p.VERSION)
  self.assertNotIn('Before returning, check consistency',old.INSTRUCTION)
if __name__=='__main__':unittest.main()
