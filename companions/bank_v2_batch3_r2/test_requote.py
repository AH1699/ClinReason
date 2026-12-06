import tempfile,time,unittest,shutil
from pathlib import Path
from unittest.mock import patch
from .common import *
from . import requote,preflight

def setup_authority(out):
 for n in ['PLAN.json','EXECUTION_BINDINGS.json','OWNER_CONDITIONAL_FREEZE_AUTHORIZATION.json','OWNER_FREEZE_PATH_INSTRUCTION.json','OWNER_CREDIT_AMENDMENT.json']:
  shutil.copyfile(WORK/n,out/n)
 save(out/'freeze-path-receipts/TEST_GATE.json',{'state':'PASS','sockets_blocked':True,'failures':[],'errors':[],'skipped':[],'source_hashes':{str(p.relative_to(ROOT)):file_hash(p) for p in (ROOT/'companions/bank_v2_batch3_r2').glob('*.py')}})
 receipt={'state':'APPLIED','amount_micro':RELEASE,'retained_donor_protection_micro':DONOR_RETAINED,'synthetic_only':True}
 save(out/'RELEASE_RECEIPT.json',receipt);return receipt

class Requote(unittest.TestCase):
 def test_sanitized_receipt_no_assumed_profiles_file(self):
  prices,profiles=preflight.validate_post_fetch(PRIOR/'requote-02/prices');now=time.time();prices.update(observed_at=now-1,expires_at=now+600)
  with tempfile.TemporaryDirectory() as d:
   out=Path(d);receipt=setup_authority(out)
   def observe(path):save(path/'BOUND_PRICES.json',prices);return prices,profiles
   def credit():return {'provider':'openrouter','state':'observed','remaining_micro':48865774,'observed_at':now,'expires_at':now+600}
   with patch.object(requote,'WORK',out),patch.object(requote.releases,'reconcile',return_value=receipt),patch.object(requote,'check_credentials'),patch.object(requote,'observe_prices',side_effect=observe),patch.object(requote,'observe_router_credit',side_effect=credit):result=requote.run()
   self.assertEqual(result['state'],'PASS');self.assertEqual(result['quotes_and_bounds_verified'],1512);self.assertEqual(result['profiles_sha256'],digest(profiles));self.assertFalse((out/'requote-01/prices/PROFILES.json').exists())
   self.assertFalse((out/'execution').exists());self.assertFalse((out/'OWNER_GO.json').exists())
 def test_low_credit_warns_no_seal_and_no_repeat(self):
  prices,profiles=preflight.validate_post_fetch(PRIOR/'requote-02/prices');now=time.time();prices.update(observed_at=now-1,expires_at=now+600)
  with tempfile.TemporaryDirectory() as d:
   out=Path(d);receipt=setup_authority(out)
   def observe(path):save(path/'BOUND_PRICES.json',prices);return prices,profiles
   with patch.object(requote,'WORK',out),patch.object(requote.releases,'reconcile',return_value=receipt),patch.object(requote,'check_credentials'),patch.object(requote,'observe_prices',side_effect=observe) as public,patch.object(requote,'observe_router_credit',return_value={'provider':'openrouter','state':'observed','remaining_micro':48865773,'observed_at':now,'expires_at':now+600}):
    result=requote.run();self.assertIn('openrouter_credit_below_reserve',result['credit_warnings'])
    with self.assertRaises(ValueError):requote.run()
   self.assertEqual(public.call_count,1);self.assertEqual(read(out/'REQUOTED.json')['state'],'PASS');self.assertFalse((out/'SEAL.json').exists())
