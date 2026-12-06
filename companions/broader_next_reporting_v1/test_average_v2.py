import unittest
from . import coverage_v2 as c
from companions.evidence_review_v5 import coverage as old
class AverageTests(unittest.TestCase):
 def fixture(self):
  f=[{'id':str(i),'group':str(i//5),'critical_ids':['k']} for i in range(30)]
  rows=[{'model':m,'family':x['id'],'language':l,'judge':j,'state':'numeric','level':2 if j=='google' else 4,'critical':{'k':'absent'}} for m in ['a','b','c'] for x in f for l in c.POLICY['languages'] for j in c.POLICY['judges']]
  return f,rows
 def test_gap_two_averages_and_flags(self):
  f,r=self.fixture();v=c.build(f,['a','b','c'],r)
  self.assertEqual(v['models'][0]['overall_arithmetic'],75)
  self.assertTrue(all(x['large_gap_flag'] for x in v['cells']))
  self.assertIsNone(old.build(f,['a','b','c'],r)['models'][0]['overall_arithmetic'])
 def test_missing_is_not_zero_or_single_judge(self):
  f,r=self.fixture();r[0].update(state='missing',level=None,critical=None,reason='invalid')
  v=c.build(f,['a','b','c'],r);self.assertIsNone(v['cells'][0]['score']);self.assertEqual(v['common_coverage']['0']['coverage'],.8)
 def test_critical_from_excluded_family_withholds(self):
  f,r=self.fixture();r[0].update(state='missing',level=None,critical=None,reason='invalid');r[1]['critical']['k']='present'
  v=c.build(f,['a','b','c'],r);self.assertEqual(v['models'][0]['overall_arithmetic'],75);self.assertIsNone(v['models'][0]['eligible_overall'])
