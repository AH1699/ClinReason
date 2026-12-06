"""Saved real catalogs and synthetic mutations only; never fetch prices."""
import unittest
from copy import deepcopy
from unittest.mock import patch
from .common import *
from . import preflight

class ObserverTests(unittest.TestCase):
 directories=(ROOT/'work/broader-bank-v2/m5-batch2-freeze-v1/prices/observation-001',ROOT/'work/broader-bank-v2/m5-batch2-native-r2/freeze/prices')
 def test_both_real_saved_evidence_directories(self):
  bindings=read(WORK/'EXECUTION_BINDINGS.json')
  with patch.object(preflight.subprocess,'run',side_effect=AssertionError('No network')):
   for directory in self.directories:
    with self.subTest(directory=str(directory)):
     before={p.name:file_hash(p) for p in directory.iterdir() if p.is_file()}
     price,profiles=preflight.validate_post_fetch(directory)
     # Replay at observation time; this is not fresh price admission.
     self.assertTrue(preflight.check_prices(price,profiles,bindings,price['observed_at']+1))
     self.assertIsNone(profiles['inclusionai/ling-3.1-flash']['supported_efforts'])
     self.assertEqual(before,{p.name:file_hash(p) for p in directory.iterdir() if p.is_file()})
 def run_value(self,pinned,reasoning):
  profiles={'model':{'supported_efforts':pinned}};catalog={'data':[{'id':'model','reasoning':reasoning}]}
  with patch.object(preflight,'bind',return_value=({},profiles)),patch.object(preflight,'read',return_value=catalog):return preflight.validate_post_fetch(Path('/synthetic'))
 def test_null_allows_only_absent_or_null(self):
  self.run_value(None,{});self.run_value(None,{'supported_efforts':None})
  for actual in ([],['high'],False,0,'null',{}):
   with self.subTest(actual=actual),self.assertRaises(ValueError):self.run_value(None,{'supported_efforts':actual})
 def test_nonnull_requires_exact_ordered_value(self):
  self.run_value(['high','low'],{'supported_efforts':['high','low']})
  for reasoning in ({},{'supported_efforts':None},{'supported_efforts':['low','high']},{'supported_efforts':['high']},{'supported_efforts':'high,low'}):
   with self.subTest(reasoning=reasoning),self.assertRaises(ValueError):self.run_value(['high','low'],reasoning)
if __name__=='__main__':unittest.main()
