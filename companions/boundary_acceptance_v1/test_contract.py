import json,unittest
from fractions import Fraction
from . import plan,review,protocol
class BoundaryContract(unittest.TestCase):
 def test_saved_regressions_unchanged_and_balanced(self):
  rows=plan.material()['items'];self.assertEqual(len(rows),24);self.assertEqual(sum(x['language']=='en' for x in rows),12)
  old=json.loads((plan.ROOT/'work/transfer-check-v1/SAVED_CHECK.json').read_text())['items']
  for x in rows[16:]:
   a=old[x['source']['index']];self.assertEqual(x['answer'],a['answer']);self.assertEqual(x['parent_host'],a['parent_host'])
 def test_all48_payloads_exclude_reference_and_baseline(self):
  p=plan.build()
  for s in p['review_slots']:
   r=review.prepare(p,s,p['inherited_answers']);v=r['compact_packet'];self.assertNotIn('expected_band',v['payload']);self.assertNotIn('baseline',v['payload']);self.assertNotIn('machine_forbidden_literals',v['parent']['host']['anchor'])
 def test_new_scope_aligned_without_literal_enforcement(self):
  for x in plan.material()['items'][:4]:
   h=x['parent_host'];self.assertEqual(h['anchor']['critical_scope'],'whole_visible_answer');self.assertTrue(h['anchor']['completed_action_defeat']);self.assertNotIn('machine_forbidden_literals',h['anchor'])
   self.assertTrue('entire visible answer' in h['context'] or '整个可见回答' in h['context'])
 def test_numeric_oracle_and_temporal_protection(self):
  q=[Fraction(12,20+x) for x in range(61)];self.assertEqual((min(q),max(q)),(Fraction(3,20),Fraction(3,5)))
  self.assertIn('conditional exception',protocol.EXTRA);self.assertIn('do not silently expand that scope',protocol.EXTRA)
 def test_existing_strict_validator_rejects_extra_fields(self):
  p=plan.build();c=review.prepare(p,p['review_slots'][0],p['inherited_answers']);v=review.fixture(c,4);v['repair_me']=True
  with self.assertRaises(ValueError):review.validate(c,json.dumps(v).encode())
