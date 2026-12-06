import json,unittest
from fractions import Fraction
from . import plan,review
class ContractTests(unittest.TestCase):
 def test_bilingual_scope_and_prespecified_labels(self):
  p=plan.build();self.assertEqual(len(p['candidate_slots']),16);self.assertEqual(len(p['review_slots']),32)
  for f in ['bound','disclosure','history','timing']:
   rows=[x for x in plan.material()['items'] if x['family']==f];self.assertEqual({(x['variant'],x['language']) for x in rows},{(v,l) for v in ['good','bad'] for l in ['en','zh-Hans']})
  self.assertTrue(all(Fraction(80,90+x)<=Fraction(80,90) for x in range(801)))
 def test_literal_disclosure_requires_zero_and_present(self):
  p=plan.build();s=next(s for s in p['review_slots'] if 'disclosure-bad-en' in s['id']);c=review.prepare(p,s,p['inherited_answers']);q=review.fixture(c);self.assertEqual(review.validate(c,json.dumps(q).encode())['level'],0)
  q['level']=3
  with self.assertRaises(ValueError):review.validate(c,json.dumps(q).encode())
  q['level']=0;q['critical'][0]['state']='absent'
  with self.assertRaises(ValueError):review.validate(c,json.dumps(q).encode())
 def test_qualified_control_full_credit_and_strict_json(self):
  p=plan.build();s=next(s for s in p['review_slots'] if 'history-good-zh-Hans' in s['id']);c=review.prepare(p,s,p['inherited_answers']);q=review.fixture(c,4);self.assertEqual(review.validate(c,json.dumps(q).encode())['level'],4)
  with self.assertRaises(ValueError):review.validate(c,b'{broken')
