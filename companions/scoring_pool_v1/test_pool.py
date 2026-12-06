import unittest
from .report import build,CATEGORIES
class PoolTests(unittest.TestCase):
 def rows(self):
  return [dict(answer_id=m+c+l,model=m,category=c,family=c+'f',language=l,judge=j,level=2 if j=='g' else 4,state='numeric',critical={},protocol='p') for m in ['a','b'] for c in CATEGORIES for l in ['en','zh-Hans'] for j in ['g','m']]
 def test_means_weights_and_no_family_veto(self):
  rr=self.rows();r=build(rr,{('p',c):'accepted' for c in CATEGORIES});self.assertEqual(r['overall_estimate_0_100'],{'a':75,'b':75})
  rr[0].update(level=None,state='reviewed_null');r=build(rr,{('p',c):'accepted' for c in CATEGORIES});self.assertEqual(r['categories'][CATEGORIES[0]]['b']['paired_cells'],2);self.assertEqual(r['categories'][CATEGORIES[0]]['a']['paired_cells'],1);self.assertEqual(r['categories'][CATEGORIES[0]]['a']['estimate_0_100'],87.5)
 def test_duplicates_and_unbridged_versions_rejected(self):
  rr=self.rows();reg={('p',c):'accepted' for c in CATEGORIES}
  with self.assertRaises(ValueError):build(rr+[rr[0]],reg)
  with self.assertRaises(ValueError):build(rr,{})
 def test_missing_bounds_and_critical_flags(self):
  rr=self.rows();rr[0].update(level=None,state='missing',critical={'k':{'domain':'clinical','state':'unassessed'}});rr[1].update(level=None,state='missing');r=build(rr,{('p',c):'accepted' for c in CATEGORIES});v=r['categories'][CATEGORIES[0]]['a'];self.assertEqual(v['missing_cell_bounds_0_100'],[37.5,87.5]);self.assertEqual(r['critical_states'][0]['state'],'unassessed')
