from copy import deepcopy
import unittest
from . import evidence as e
class EvidenceTests(unittest.TestCase):
 def setUp(self):
  self.sources={'e0':'A😀。乙','e1':'Other answer'};self.c=e.build(self.sources,{'e0':[(0,4),(1,2)],'e1':[(0,12)]});self.h=e.digest(self.c)
 def test_short_aliases_preserve_unicode_and_full_provenance(self):
  row=e.resolve(self.c,self.h,self.sources,'e0',['e0.s1'])[0]
  self.assertEqual(row['text'],'😀');self.assertEqual(len(row['provenance_sha256']),64);self.assertEqual(row['source_sha256'],e.digest(self.sources['e0']))
 def test_unknown_cross_example_duplicate_and_old_hash_rejected(self):
  for refs in (['e0.s99'],['e1.s0'],['e0.s0','e0.s0'],['ev-'+self.c['entries'][0]['provenance_sha256']]):
   with self.assertRaises(ValueError):e.resolve(self.c,self.h,self.sources,'e0',refs)
 def test_changed_source_or_alias_map_rejected_even_with_recomputed_digest(self):
  for field,value in [('text','fabricated'),('id','e0.s99'),('provenance_sha256','0'*64)]:
   c=deepcopy(self.c);c['entries'][0][field]=value
   with self.assertRaises(ValueError):e.resolve(c,e.digest(c),self.sources,'e0',['e0.s0'])
  s=dict(self.sources,e0='Changed')
  with self.assertRaises(ValueError):e.resolve(self.c,self.h,s,'e0',['e0.s0'])
 def test_prior_catalogue_not_silently_converted(self):
  old=e.prior.build(self.sources,{'e0':[(0,4)],'e1':[(0,12)]})
  with self.assertRaises(ValueError):e.resolve(old,e.digest(old),self.sources,'e0',[old['entries'][0]['id']])
if __name__=='__main__':unittest.main()
