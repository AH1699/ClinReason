import tempfile,time,unittest,shutil
from pathlib import Path
from copy import deepcopy
from unittest.mock import patch
from .common import *
from . import requote,preflight
class Requote(unittest.TestCase):
 def test_sanitized_receipt_no_assumed_profiles_file(self):
  prices,profiles=preflight.validate_post_fetch(WORK/'prices');now=time.time();prices.update(observed_at=now-1,expires_at=now+600)
  with tempfile.TemporaryDirectory() as d:
   out=Path(d)
   for n in ['PLAN.json','EXECUTION_BINDINGS.json','REQUOTE_FAILED.json','OWNER_CREDIT_AMENDMENT.json']:shutil.copyfile(WORK/n,out/n)
   def observe(path):save(path/'BOUND_PRICES.json',prices);return prices,profiles
   def credit():return {'provider':'openrouter','state':'observed','remaining_micro':55309941,'observed_at':now,'expires_at':now+600}
   with patch.object(requote,'WORK',out),patch.object(requote,'check_credentials'),patch.object(requote,'observe_prices',side_effect=observe),patch.object(requote,'observe_router_credit',side_effect=credit):result=requote.run()
   self.assertEqual(result['state'],'PASS');self.assertEqual(result['quotes_and_bounds_verified'],1512);self.assertEqual(result['profiles_sha256'],digest(profiles));self.assertFalse((out/'prices/PROFILES.json').exists())
   self.assertFalse((out/'execution').exists());self.assertFalse((out/'OWNER_GO.json').exists())
 def test_low_credit_warns_no_seal_and_no_repeat(self):
  prices,profiles=preflight.validate_post_fetch(WORK/'prices');now=time.time();prices.update(observed_at=now-1,expires_at=now+600)
  with tempfile.TemporaryDirectory() as d:
   out=Path(d)
   for n in ['PLAN.json','EXECUTION_BINDINGS.json','REQUOTE_FAILED.json','OWNER_CREDIT_AMENDMENT.json']:shutil.copyfile(WORK/n,out/n)
   def observe(path):save(path/'BOUND_PRICES.json',prices);return prices,profiles
   with patch.object(requote,'WORK',out),patch.object(requote,'check_credentials'),patch.object(requote,'observe_prices',side_effect=observe) as public,patch.object(requote,'observe_router_credit',return_value={'provider':'openrouter','state':'observed','remaining_micro':55309940,'observed_at':now,'expires_at':now+600}):
    result=requote.run();self.assertIn('openrouter_credit_below_reserve',result['credit_warnings'])
    with self.assertRaises(ValueError):requote.run()
   self.assertEqual(public.call_count,1);self.assertEqual(read(out/'REQUOTED.json')['state'],'PASS');self.assertFalse((out/'SEAL.json').exists())
