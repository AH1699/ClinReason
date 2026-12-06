"""One-use free-only freeze behavior, disposable fixtures and saved observations."""
import tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
from .common import *
from . import requote,preflight,freeze_checks,seal
from .test_requote import setup_authority

class FreezePath(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.out=Path(self.tmp.name)
  self.receipt=setup_authority(self.out)
  self.prices,self.profiles=preflight.validate_post_fetch(PRIOR/'requote-02/prices');self.now=time.time();self.prices.update(observed_at=self.now-1,expires_at=self.now+600)
 def run_quote(self,credit=None):
  def observe(path):save(path/'BOUND_PRICES.json',self.prices);return self.prices,self.profiles
  with patch.object(requote,'WORK',self.out),patch.object(requote.releases,'reconcile',return_value=self.receipt),patch.object(requote,'check_credentials'),patch.object(requote,'observe_prices',side_effect=observe),patch.object(requote,'observe_router_credit',side_effect=credit or OSError('Synthetic unavailable')):
   return requote.run()
 def test_unavailable_credit_advisory(self):
  r=self.run_quote();self.assertIn('openrouter_credit_unavailable',r['credit_warnings']);self.assertEqual(r['aggregate_after_admission_micro'],910274641)
 def test_expired_prices_fail_and_no_retry(self):
  self.prices['expires_at']=self.now-1
  with self.assertRaises(ValueError):self.run_quote()
  self.assertEqual(read(self.out/'REQUOTE_FAILED.json')['state'],'STOP_NO_SEAL')
  with patch.object(requote,'WORK',self.out),patch.object(requote,'observe_prices') as obs,self.assertRaises(ValueError):requote.run()
  obs.assert_not_called();self.assertFalse((self.out/'REQUOTED.json').exists())
 def test_candidate_actual_bound_hard(self):
  n=max(p['input_cap'] for p in self.profiles.values())+1
  with patch.object(requote.base64,'b64decode',return_value=b'x'*n),self.assertRaisesRegex(ValueError,'Actual candidate serialized bound'):self.run_quote()
  self.assertTrue((self.out/'REQUOTE_FAILED.json').exists())
 def test_quote_change_hard(self):
  self.prices['rates']['google']['output_rate_per_million_usd']='21.00'
  with self.assertRaises(ValueError):self.run_quote()
  self.assertFalse((self.out/'REQUOTED.json').exists())
 def test_failed_gate_no_network(self):
  p=self.out/'freeze-path-receipts/TEST_GATE.json';d=read(p);d['state']='FAIL';p.write_bytes(canonical(d))
  with patch.object(requote,'WORK',self.out),patch.object(requote,'observe_prices') as obs,self.assertRaises(ValueError):requote.run()
  obs.assert_not_called()
 def test_wrong_owner_binding_no_network(self):
  p=self.out/'OWNER_FREEZE_PATH_INSTRUCTION.json';d=read(p);d['conditional_authorization_sha256']='0'*64;p.write_bytes(canonical(d))
  with patch.object(requote,'WORK',self.out),patch.object(requote,'observe_prices') as obs,self.assertRaises(ValueError):requote.run()
  obs.assert_not_called()
 def test_offline_check_one_write_no_network(self):
  save(self.out/'EXECUTION_PREPARATION.json',{'synthetic':True})
  with patch.object(freeze_checks,'verify_preparation',return_value=({}, {}, {})),patch.object(freeze_checks,'check_frozen_bindings',return_value={'state':'PASS','seal_sha256':'f'*64}):
   result=freeze_checks.check(self.out,self.out)
   self.assertEqual(result['network_calls'],0);self.assertEqual(result['paid_calls'],0)
   with self.assertRaises(ValueError):freeze_checks.check(self.out,self.out)
 def test_go_bindings_authority_null_two_minima(self):
  plan=read(WORK/'PLAN.json');prep={'confirmed_minimum_micro':package_minima()};frozen={'state':'PASS','seal_sha256':'a'*64,'cap_micro':CAP,'retained_after_release_micro':RETAINED}
  go=seal.go_bindings(prep,plan,frozen,{'openrouter_observation':{},'credit_warnings':[],'provider_holds_micro':package_minima()},'b'*64)
  self.assertEqual(go['confirmed_minimum_micro'],{'google':508377220,'minimax':81217286})
  for k in ('owner_go','owner_balance_confirmation','no_competing_spend','claude_check','batch3_recovery_confirmed','owner_evidence','go_message_at','claude_evidence'):self.assertIsNone(go[k])
  self.assertEqual(go['openrouter_information_only']['worst_case_hold_micro'],48865774)

if __name__=='__main__':unittest.main()
