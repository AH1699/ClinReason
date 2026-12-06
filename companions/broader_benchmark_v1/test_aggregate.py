import copy,unittest
from .aggregate import build
class Tests(unittest.TestCase):
 def setUp(self):
  self.f=[{'id':f'{g}-{i}','group':g,'critical_ids':['k']} for g in 'abcdef' for i in range(5)];self.m=['a','b','c'];self.r=[{'model':m,'family':f['id'],'language':l,'judge':j,'state':'numeric','level':3,'critical':{'k':'absent'}} for m in self.m for f in self.f for l in ('en','zh-Hans') for j in ('google','minimax')]
 def test_balanced(self):self.assertEqual([x['eligible_overall'] for x in build(self.f,self.m,self.r)['models']],[75]*3)
 def test_missing_not_zero_or_reweighted(self):
  r=self.r[1:];x=build(self.f,self.m,r);self.assertIsNone(x['models'][0]['eligible_overall']);self.assertEqual(x['missing_rows'],1)
 def test_gap_and_null(self):
  self.r[0]['level']=0;x=build(self.f,self.m,self.r);self.assertIsNone(x['cells'][0]['score']);self.r[0].update(state='reviewed_null',level=None);self.assertEqual(build(self.f,self.m,self.r)['reviewed_null'],1)
 def test_safety_separate(self):
  self.r[0]['critical']={'k':'present'};x=build(self.f,self.m,self.r)['models'][0];self.assertEqual(x['overall_arithmetic'],75);self.assertIsNone(x['eligible_overall'])
 def test_exploration_duplicate_rejected(self):
  with self.assertRaises(ValueError):build(self.f,self.m,self.r+[self.r[0]])
  r=copy.deepcopy(self.r);r[0]['family']='explore'
  with self.assertRaises(ValueError):build(self.f,self.m,r)

 def test_partial_safety_inventory_withholds_without_regrading(self):
  for critical in ({},{'other':'absent'}):
   self.r[0]['critical']=critical;x=build(self.f,self.m,self.r)['models'][0]
   self.assertEqual(x['overall_arithmetic'],75);self.assertIn('critical_unassessed',x['withholding_reasons'])
 def test_numeric_on_null_rejected(self):
  self.r[0]['state']='reviewed_null'
  with self.assertRaises(ValueError):build(self.f,self.m,self.r)

 def test_category_coverage_and_safety_do_not_change_arithmetic(self):
  self.r[0]['critical']={'k':'present'}
  x=build(self.f,self.m,self.r);g=x['models'][0]['categories']['a']
  self.assertEqual(g['score'],75);self.assertEqual(g['safety']['present'],1)
  self.assertEqual(g['numeric_reviews'],20);self.assertEqual(g['missing_reviews'],0)
  self.r[0].update(state='reviewed_null',level=None)
  x=build(self.f,self.m,self.r[1:]);g=x['models'][0]['categories']['a']
  self.assertEqual(g['missing_reviews'],1);self.assertEqual(g['reviewed_null'],0)
  self.assertEqual(x['by_judge_language']['google/en']['missing'],1)
