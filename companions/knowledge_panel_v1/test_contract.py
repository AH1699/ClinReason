import unittest,json,math
from pathlib import Path
from . import plan,review,native as n
from .test_panel import fixture_answers
from companions.corrected_original_batch_5 import plan as oldplan
from companions.contract_clarity_v1 import protocol
class ContractTests(unittest.TestCase):
 def test_unchanged_global_and_candidate_settings(self):
  self.assertIs(review.compact,protocol)
  self.assertEqual(plan.material()['candidate_system_instruction'],oldplan.material()['candidate_system_instruction'])
  for m in plan.MODELS:self.assertEqual(plan.candidate_settings(m),oldplan.candidate_settings(m))
 def test_all_bilingual_atoms_and_fixed_families(self):
  p=plan.build();self.assertEqual((len(p['candidate_slots']),len(p['review_slots']),p['maximum_new_calls']),(30,60,90))
  m=plan.material();self.assertEqual(m['paired_languages'],['en','zh-Hans'])
  for c in m['cases']:
   self.assertEqual(c['positive_prerequisites'],oldplan.material()['cases'][0]['positive_prerequisites'] if oldplan.material()['cases'][0]['group']=='clinical_knowledge' else next(x for x in oldplan.material()['cases'] if x['group']=='clinical_knowledge')['positive_prerequisites'])
   self.assertEqual(c['critical_claims'],[])
   self.assertEqual(len(c['descriptive_obligations']),4)
   for oo in c['descriptive_obligations'].values():
    self.assertEqual(len(oo),2)
    for o in oo:self.assertTrue(all(o['definition'][l].strip() for l in ['en','zh-Hans']))
 def test_numerical_keys(self):
  self.assertAlmostEqual(54/90,45/75);self.assertAlmostEqual(54/100-70/100,-.16);self.assertAlmostEqual(64/100-45/100,.19)
  self.assertAlmostEqual(1-.95**20,.6415140776);self.assertAlmostEqual(80/890,.08988764045)
  self.assertAlmostEqual(1/(.2-.1),10);self.assertAlmostEqual(1/(.04-.02),50)
 def test_strict_reject_not_grade_salvage(self):
  p=plan.build();a=fixture_answers();s=p['review_slots'][0];c=review.prepare(p,s,a);r=review.fixture(c,4)
  del r['observations'][0]['opposition']
  with self.assertRaises(ValueError):review.validate(c,json.dumps(r).encode())
 def test_enum_trim_does_not_change_numeric_mean(self):
  p=plan.build();c=review.prepare(p,p['review_slots'][0],fixture_answers());r=review.fixture(c,4);r['observations'][0]['state']=' supported '
  v=review.validate(c,json.dumps(r).encode());self.assertEqual(v['level'],4);self.assertTrue(v['enum_cleanup']['changes'])
if __name__=='__main__':unittest.main()
