"""Offline binding tests with private synthetic seal/go fixtures, no live seal."""
import shutil,tempfile,time,unittest
from pathlib import Path
from copy import deepcopy
from unittest.mock import patch
from .common import *
from . import preflight,freeze_checks

class FreezeBindingTests(unittest.TestCase):
 def setUp(self):
  t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name);self.directory=self.root/'package';self.directory.mkdir()
  self.plan=read(WORK/'PLAN.json');self.bindings=read(WORK/'EXECUTION_BINDINGS.json')
  self.prior=read(ROOT/'work/broader-bank-v2/m5-batch2-native-r2/EXECUTION_PREPARATION.json')['protection_sources']
  for rel in (PRIOR_ACTIVATION,self.prior['readout_path'],self.prior['verification_path']):
   path=self.root/rel;path.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/rel,path)
  self.receipts=preflight.applied_route(ROOT,WORK);self.hashes={k:digest(r) for k,r in self.receipts.items()}
  self.prep={'state':'PREPARED_NOT_AUTHORIZED','phase':PHASE,'source_pins':{},'confirmed_minimum_micro':MINIMA,'protection_sources':self.prior,'plan_sha256':digest(self.plan),'bindings_sha256':digest(self.bindings)}
  save(self.directory/'EXECUTION_PREPARATION.json',self.prep);save(self.directory/'PROVIDER_RECONCILIATION.json',read(WORK/'PROVIDER_RECONCILIATION.json'))
  self.activation={'owner_authorized':True,'owner_evidence':'Synthetic owner rebinding fixture','cap_micro':CAP,'retained_after_release_micro':RETAINED,'execution_preparation_sha256':file_hash(self.directory/'EXECUTION_PREPARATION.json'),'release_receipt_hashes':self.hashes,'prior_cap_activation_path':PRIOR_ACTIVATION,'prior_cap_activation_sha256':PRIOR_ACTIVATION_SHA,'new_release_applied':False,'cap_changed':False,'paid_calls_authorized':False}
  save(self.directory/'CAP_ACTIVATION.json',self.activation)
  self.seal={'state':'FROZEN','execution_preparation_sha256':file_hash(self.directory/'EXECUTION_PREPARATION.json'),'source_pins':{},'cap_activation_sha256':file_hash(self.directory/'CAP_ACTIVATION.json'),'release_receipt_hashes':self.hashes}
  save(self.directory/'SEAL.json',self.seal);save(self.root/'synthetic-review.json',{'fixture':True})
 def check(self):
  with patch.object(preflight,'applied_route',return_value=self.receipts):return preflight.check_frozen_bindings(self.prep,self.plan,self.bindings,self.root,self.directory)
 def test_every_static_seal_cap_and_receipt_binding_rejects_drift(self):
  self.assertEqual(self.check()['state'],'PASS')
  for name,original,changes in [('SEAL.json',self.seal,[{'state':'NOT_FROZEN'},{'execution_preparation_sha256':'f'*64},{'source_pins':{'wrong':'a'*64}},{'cap_activation_sha256':'a'*64},{'release_receipt_hashes':{}}]),('CAP_ACTIVATION.json',self.activation,[{'owner_authorized':False},{'owner_evidence':''},{'cap_micro':300000000},{'retained_after_release_micro':RETAINED+1},{'execution_preparation_sha256':'b'*64},{'prior_cap_activation_sha256':'c'*64},{'prior_cap_activation_path':'wrong'},{'release_receipt_hashes':{}},{'new_release_applied':True},{'cap_changed':True},{'paid_calls_authorized':True}])]:
   for change in changes:
    (self.directory/name).write_bytes(canonical({**original,**change}))
    with self.subTest(name=name,change=change),self.assertRaises((ValueError,FileNotFoundError)):self.check()
   (self.directory/name).write_bytes(canonical(original)+b'\n')
  self.assertEqual(self.check()['state'],'PASS')
 def test_offline_seal_receipt_same_checks_and_write_once_no_network(self):
  with patch.object(preflight,'verify_preparation',return_value=(self.prep,self.plan,self.bindings)) as verify,patch.object(preflight,'applied_route',return_value=self.receipts) as reconcile,patch.object(preflight,'observe_prices',side_effect=AssertionError('No network')),patch.object(preflight,'check_credentials',side_effect=AssertionError('No credentials')):
   r=freeze_checks.check(self.root,self.directory)
  verify.assert_called_once();reconcile.assert_called_once();self.assertFalse((self.directory/'OWNER_GO.json').exists());self.assertFalse((self.directory/'execution').exists());self.assertEqual(read(self.directory/'OFFLINE_SEAL_CHECK.json'),r);self.assertFalse(r['go_required']);self.assertEqual(r['network_calls'],0)
  with patch.object(preflight,'verify_preparation',return_value=(self.prep,self.plan,self.bindings)),patch.object(preflight,'applied_route',return_value=self.receipts),self.assertRaises(ValueError):freeze_checks.check(self.root,self.directory)
 def test_launch_authorization_requires_matching_saved_offline_check(self):
  go={'owner_go':True,'phase':PHASE,'contract_version':'source-evidence-flat-output-v1','execution_preparation_sha256':file_hash(self.directory/'EXECUTION_PREPARATION.json'),'plan_sha256':digest(self.plan),'rules_sha256':self.plan['rules_sha256'],'unit_membership_sha256':self.plan['unit_membership_sha256'],'cap_micro':CAP,'protected_before_release_micro':PROTECTED,'retained_after_release_micro':RETAINED,'maximum_new_hold_micro':self.plan['maximum_hold_micro'],'owner_balance_confirmation':True,'no_competing_spend':True,'confirmed_minimum_micro':MINIMA,'go_message_at':time.time(),'owner_evidence':'Synthetic private go fixture only','claude_check':True,'claude_evidence':{'path':'synthetic-review.json','sha256':file_hash(self.root/'synthetic-review.json')},'seal_sha256':file_hash(self.directory/'SEAL.json'),'cap_activation_sha256':file_hash(self.directory/'CAP_ACTIVATION.json'),'release_receipt_hashes':self.hashes,'prior_readout_sha256':self.prior['readout_sha256'],'prior_verification_sha256':self.prior['verification_sha256']}
  def authorize(g=go):
   with patch.object(preflight,'applied_route',return_value=self.receipts):return preflight.authorize(g,self.prep,self.plan,self.bindings,self.root,self.directory,time.time())
  with self.assertRaises(FileNotFoundError):authorize()
  save(self.directory/'OFFLINE_SEAL_CHECK.json',{**self.check(),'checked_at':time.time()})
  a=authorize();self.assertEqual(a['owner_observations']['google']['remaining_micro'],590433120)
  for change in ({'seal_sha256':'a'*64},{'cap_activation_sha256':'a'*64},{'release_receipt_hashes':{}},{'go_message_at':time.time()-21601}):
   with self.subTest(change=change),self.assertRaises(ValueError):authorize({**go,**change})
  saved=read(self.directory/'OFFLINE_SEAL_CHECK.json');saved['seal_sha256']='c'*64;(self.directory/'OFFLINE_SEAL_CHECK.json').write_bytes(canonical(saved))
  with self.assertRaises(ValueError):authorize()
if __name__=='__main__':unittest.main()
