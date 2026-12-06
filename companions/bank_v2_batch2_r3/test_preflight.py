import json,tempfile,time,unittest
from pathlib import Path
from copy import deepcopy
from unittest.mock import patch
from .common import *
from . import preflight,launcher
class PreflightTests(unittest.TestCase):
 def setUp(self):
  t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name);self.directory=self.root/'package';self.directory.mkdir()
  self.plan=read(WORK/'PLAN.json');self.bindings=read(WORK/'EXECUTION_BINDINGS.json');self.recon=read(WORK/'PROVIDER_RECONCILIATION.json');self.now=time.time()
  self.prior={'readout_path':'prior-readout.json','verification_path':'prior-verification.json','readout_sha256':'b'*64,'verification_sha256':'c'*64}
  save(self.root/'prior-readout.json',{'aggregate_protected_micro':PROTECTED});save(self.root/'prior-verification.json',{'aggregate_maximum_protection_micro':PROTECTED})
  self.prep={'phase':PHASE,'state':'PREPARED_NOT_AUTHORIZED','confirmed_minimum_micro':MINIMA,'source_pins':{},'protection_sources':self.prior}
  save(self.directory/'EXECUTION_PREPARATION.json',self.prep);save(self.directory/'PROVIDER_RECONCILIATION.json',self.recon)
  save(self.root/'review.json',{'fixture':'Synthetic future review'});self.receipts={'r3':{'amount_micro':68305098},'m1':{'amount_micro':1646882},'m2':{'amount_micro':1473526}};hashes={k:digest(v) for k,v in self.receipts.items()}
  activation={'owner_authorized':True,'owner_evidence':'Synthetic freeze authority','cap_micro':CAP,'retained_after_release_micro':RETAINED,'execution_preparation_sha256':file_hash(self.directory/'EXECUTION_PREPARATION.json'),'release_receipt_hashes':hashes};save(self.directory/'CAP_ACTIVATION.json',activation)
  seal={'state':'FROZEN','execution_preparation_sha256':file_hash(self.directory/'EXECUTION_PREPARATION.json'),'source_pins':{},'release_receipt_hashes':hashes,'cap_activation_sha256':file_hash(self.directory/'CAP_ACTIVATION.json')};save(self.directory/'SEAL.json',seal)
  self.go={'owner_go':True,'phase':PHASE,'contract_version':'source-evidence-flat-output-v1','execution_preparation_sha256':file_hash(self.directory/'EXECUTION_PREPARATION.json'),'plan_sha256':digest(self.plan),'rules_sha256':self.plan['rules_sha256'],'unit_membership_sha256':self.plan['unit_membership_sha256'],'cap_micro':CAP,'protected_before_release_micro':PROTECTED,'retained_after_release_micro':RETAINED,'maximum_new_hold_micro':self.plan['maximum_hold_micro'],'owner_balance_confirmation':True,'no_competing_spend':True,'confirmed_minimum_micro':MINIMA,'go_message_at':self.now,'owner_evidence':'Synthetic fixture only','claude_check':True,'claude_evidence':{'path':'review.json','sha256':file_hash(self.root/'review.json')},'seal_sha256':file_hash(self.directory/'SEAL.json'),'cap_activation_sha256':file_hash(self.directory/'CAP_ACTIVATION.json'),'release_receipt_hashes':hashes,'prior_readout_sha256':'b'*64,'prior_verification_sha256':'c'*64}
  self.go_path=self.directory/'go.json';save(self.go_path,self.go)
 def authorize(self,go=None,now=None):
  with patch.object(preflight,'applied_route',return_value=self.receipts):return preflight.authorize(go or self.go,self.prep,self.plan,self.bindings,self.root,self.directory,now or self.now)
 def revision3_cap_lineage_fixture(self):
  """Upgrade only these two tests' private fixtures; no production-file edits."""
  import shutil
  parent=self.root/PRIOR_ACTIVATION;parent.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/PRIOR_ACTIVATION,parent)
  self.receipts={claim:read(ROOT/row['path']) for claim,row in read(WORK/'APPLIED_RELEASES.json')['receipts'].items()};hashes={k:digest(v) for k,v in self.receipts.items()}
  self.prior.update(readout_sha256=file_hash(self.root/'prior-readout.json'),verification_sha256=file_hash(self.root/'prior-verification.json'))
  self.prep.update(plan_sha256=digest(self.plan),bindings_sha256=digest(self.bindings),protection_sources=self.prior)
  (self.directory/'EXECUTION_PREPARATION.json').write_bytes(canonical(self.prep)+b'\n')
  activation=read(self.directory/'CAP_ACTIVATION.json');activation.update(execution_preparation_sha256=file_hash(self.directory/'EXECUTION_PREPARATION.json'),release_receipt_hashes=hashes,prior_cap_activation_path=PRIOR_ACTIVATION,prior_cap_activation_sha256=PRIOR_ACTIVATION_SHA,new_release_applied=False,cap_changed=False,paid_calls_authorized=False)
  (self.directory/'CAP_ACTIVATION.json').write_bytes(canonical(activation)+b'\n')
  seal=read(self.directory/'SEAL.json');seal.update(execution_preparation_sha256=file_hash(self.directory/'EXECUTION_PREPARATION.json'),cap_activation_sha256=file_hash(self.directory/'CAP_ACTIVATION.json'),release_receipt_hashes=hashes)
  (self.directory/'SEAL.json').write_bytes(canonical(seal)+b'\n')
  self.go.update(execution_preparation_sha256=file_hash(self.directory/'EXECUTION_PREPARATION.json'),cap_activation_sha256=file_hash(self.directory/'CAP_ACTIVATION.json'),seal_sha256=file_hash(self.directory/'SEAL.json'),release_receipt_hashes=hashes,prior_readout_sha256=self.prior['readout_sha256'],prior_verification_sha256=self.prior['verification_sha256'])
  self.go_path.write_bytes(canonical(self.go)+b'\n')
  with patch.object(preflight,'applied_route',return_value=self.receipts):checked=preflight.check_frozen_bindings(self.prep,self.plan,self.bindings,self.root,self.directory)
  save(self.directory/'OFFLINE_SEAL_CHECK.json',{**checked,'checked_at':self.now})
 def test_go_exact_minima_bindings_and_six_hour_age(self):
  self.revision3_cap_lineage_fixture()
  a=self.authorize();self.assertEqual(a['owner_observations']['google']['remaining_micro'],590433120)
  for key,value in [('owner_go',False),('phase','remeasure'),('cap_micro',300000000),('rules_sha256','d'*64),('no_competing_spend',False),('release_receipt_hashes',{}),('confirmed_minimum_micro',{'google':590433120}),('go_message_at',self.now-21601),('go_message_at',self.now+1)]:
   with self.subTest(key=key),self.assertRaises(ValueError):self.authorize({**self.go,key:value})
 def test_all_free_checks_before_return_without_consumption(self):
  self.revision3_cap_lineage_fixture()
  events=[];fresh=deepcopy(self.bindings['reference_prices']);fresh.update(observed_at=self.now-1,expires_at=self.now+600)
  def credentials(root):events.append('credentials')
  def observe(path):events.append('prices');return fresh,self.bindings['profiles']
  def credit():events.append('credit');return {'provider':'openrouter','state':'observed','remaining_micro':50619312,'observed_at':self.now,'expires_at':self.now+600}
  with patch.object(preflight,'verify_preparation',return_value=(self.prep,self.plan,self.bindings)),patch.object(preflight,'applied_route',return_value=self.receipts):
   result=preflight.run_preflight(self.root,self.directory,self.go_path,self.directory/'evidence',observe=observe,credit=credit,credentials=credentials)
  self.assertEqual(events,['credentials','prices','credit']);self.assertEqual(result[3]['openrouter_observation']['remaining_micro'],50619312);self.assertFalse((self.directory/'execution').exists());self.assertFalse(read(self.directory/'evidence/PREFLIGHT_PASSED.json')['go_consumed'])
 def test_low_router_credit_and_expired_price_fail_free(self):
  for label in ('credit','price'):
   fresh=deepcopy(self.bindings['reference_prices']);fresh.update(observed_at=self.now-10,expires_at=self.now-1 if label=='price' else self.now+600)
   credit=lambda:{'provider':'openrouter','state':'observed','remaining_micro':0,'observed_at':self.now,'expires_at':self.now+600}
   with patch.object(preflight,'verify_preparation',return_value=(self.prep,self.plan,self.bindings)),patch.object(preflight,'applied_route',return_value=self.receipts),self.assertRaises(ValueError):
    preflight.run_preflight(self.root,self.directory,self.go_path,self.directory/label,observe=lambda p:(fresh,self.bindings['profiles']),credit=credit,credentials=lambda root:None)
   self.assertFalse((self.directory/'execution').exists())
 def test_native_launcher_records_free_failure_and_refuses_relaunch(self):
  with patch.object(preflight,'run_preflight',side_effect=ValueError('fixture free failure')) as network,self.assertRaises(ValueError):launcher.launch(self.go_path,root=self.root,directory=self.directory)
  failures=list((self.directory/'launch-preflight').glob('*/PREFLIGHT_FAILED.json'));self.assertEqual(len(failures),1);self.assertFalse(read(failures[0])['go_consumed']);self.assertFalse((self.directory/'execution').exists())
  with patch.object(preflight,'run_preflight') as network,self.assertRaises(ValueError):launcher.launch(self.go_path,root=self.root,directory=self.directory)
  network.assert_not_called()
 def test_detached_cli_records_actual_pid_log_before_gated_launch(self):
  import io,os,sys
  log=self.directory/'detached/batch2.log';log.parent.mkdir();log.touch()
  argv=['launcher','--go',str(self.go_path),'--log-path',str(log)]
  with patch.object(launcher,'WORK',self.directory),patch.object(sys,'argv',argv),patch.object(sys,'stdin',io.StringIO()),patch.object(sys,'stdout',io.StringIO()),patch.object(sys,'stderr',io.StringIO()),patch.object(launcher,'launch',return_value={'fixture':True}) as launch:
   launcher.main()
  launch.assert_called_once_with(self.go_path)
  records=list(log.parent.glob('PROCESS-*.json'));self.assertEqual(len(records),1);record=read(records[0]);self.assertEqual(record['pid'],os.getpid());self.assertEqual(record['log_path'],str(log.resolve()));self.assertEqual(record['paid_calls_at_record'],0)
 def test_failed_public_fetch_retains_raw_bytes_and_receipt(self):
  from types import SimpleNamespace
  def fake_curl(args,**kw):
   return SimpleNamespace(returncode=22 if 'aistudio.google.com' in args[-1] else 0,stdout=b'{}',stderr=b'Synthetic public failure')
  directory=self.directory/'failed-public'
  with patch.object(preflight.subprocess,'run',side_effect=fake_curl),self.assertRaises(ValueError):preflight.observe_prices(directory)
  self.assertEqual((directory/'google-pricing.txt').read_bytes(),b'{}');self.assertEqual(read(directory/'google-pricing.txt.fetch.json')['exit_code'],22)
  self.assertFalse((directory/'BOUND_PRICES.json').exists())
if __name__=='__main__':unittest.main()
