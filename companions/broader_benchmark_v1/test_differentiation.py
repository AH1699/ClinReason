import unittest
from .differentiation import describe
class Tests(unittest.TestCase):
 def test_missing_and_disagreement_not_claimed_as_difficulty(self):
  rows=[{'family':'x','state':'numeric','level':4}]*10+[{'family':'x','state':'reviewed_null','level':None}]
  cells=[{'family':'x','language':l,'arithmetic_score':100 if j else None,'judge_gap':None if not j else 0} for l in ('en','zh-Hans') for j in range(3)]
  d=describe(rows,cells);x=d['families'][0];self.assertEqual(x['missing_reviews'],1);self.assertEqual(x['reviewed_null'],1);self.assertEqual(x['level4_denominator_numeric'],10);self.assertTrue(all(s['max_minus_min'] is None for s in x['matched_language_spread']));self.assertFalse(d['causal_improvement_claim'])
