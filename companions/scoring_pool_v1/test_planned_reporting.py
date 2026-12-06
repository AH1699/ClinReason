import unittest
from .planned_reporting import build
from .test_pool import PoolTests
from .report import CATEGORIES
class PlannedTests(unittest.TestCase):
 def setup_data(self):
  rows=PoolTests().rows()
  for r in rows:r['judge']={'g':'google','m':'minimax'}[r['judge']]
  d={'models':['a','b'],'languages':['en','zh-Hans'],'judges':['google','minimax'],'families':{c:[c+'f'] for c in CATEGORIES},'critical_inventory':{},'protocol':'p'}
  return rows,d,{('p',c):'accepted' for c in CATEGORIES}
 def test_whole_missing_family_keeps_planned_denominator(self):
  rows,d,reg=self.setup_data();d['families'][CATEGORIES[0]].append('all-missing');r=build(rows,reg,d);v=r['categories'][CATEGORIES[0]]['a'];self.assertEqual(v['planned_cells'],4);self.assertEqual(v['observed_cells'],2);self.assertEqual(v['family_count'],2);self.assertEqual(r['review_gap_bounds_0_100'][CATEGORIES[0]]['a']['unknown_review_slots'],4)
 def test_one_missing_judge_has_nonzero_uncertainty(self):
  rows,d,reg=self.setup_data();rows[0].update(level=None,state='reviewed_null');r=build(rows,reg,d);v=r['review_gap_bounds_0_100'][CATEGORIES[0]]['a'];self.assertLess(v['lower'],v['upper']);self.assertEqual(v['unknown_review_slots'],1)
 def test_unregistered_case_rejected(self):
  rows,d,reg=self.setup_data();rows[0]['family']='unexpected'
  with self.assertRaises(ValueError):build(rows,reg,d)
