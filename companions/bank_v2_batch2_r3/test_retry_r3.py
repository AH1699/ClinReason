"""Private launcher fixtures, all free preflight callbacks mocked; no real launch."""
import tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
from .common import *
from . import launcher,preflight,retry
from companions.bank_v2_m5.release_registry import SharedLease

class RetryTests(unittest.TestCase):
 def setUp(self):
  t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name);self.directory=self.root/'package';self.directory.mkdir();self.go=self.directory/'go-fixture.json';save(self.go,{'fixture':'not paid authority'})
  save(self.directory/'EXECUTION_PREPARATION.json',{'fixture':'private only'})
 def fail_once(self):
  with patch.object(preflight,'run_preflight',side_effect=ValueError('Synthetic free failure')) as p,self.assertRaises(ValueError):launcher.launch(self.go,root=self.root,directory=self.directory)
  self.assertEqual(p.call_count,1);return next((self.directory/'launch-preflight').glob('*/PREFLIGHT_FAILED.json'))
 def record(self,failure,**extra):
  r={'owner_authorized':True,'action':'retry_free_preflight_once','owner_evidence':'Synthetic owner retry instruction','message_at':time.time(),'failure_receipt_path':str(failure.relative_to(self.root)),'failure_receipt_sha256':file_hash(failure),'execution_preparation_sha256':file_hash(self.directory/'EXECUTION_PREPARATION.json'),'go_file_sha256':file_hash(self.go)};r.update(extra)
  p=self.directory/('retry-'+str(time.time_ns())+'.json');save(p,r);return p
 def attempt(self,record=None):return launcher.launch(self.go,root=self.root,directory=self.directory,retry_path=record)
 def test_only_one_owner_authorized_additional_attempt(self):
  failure=self.fail_once()
  with patch.object(preflight,'run_preflight') as check,self.assertRaises(ValueError):self.attempt()
  check.assert_not_called();record=self.record(failure)
  with patch.object(preflight,'run_preflight',side_effect=ValueError('Synthetic retry failure')) as check,self.assertRaises(ValueError):self.attempt(record)
  self.assertEqual(check.call_count,1);self.assertFalse((self.directory/'execution/batch2').exists());self.assertEqual(len(list((self.directory/'launch-preflight').glob('*/PREFLIGHT_FAILED.json'))),2)
  used=self.directory/'LAUNCH_RETRY_CONSUMED.json';self.assertTrue(used.is_file())
  for p in (record,self.record(failure),None):
   with patch.object(preflight,'run_preflight') as check,self.assertRaises(ValueError):self.attempt(p)
   check.assert_not_called()
 def test_wrong_hash_scope_owner_or_age_never_consumes_or_checks(self):
  failure=self.fail_once()
  for change in ({'failure_receipt_sha256':'b'*64},{'owner_authorized':False},{'owner_evidence':''},{'execution_preparation_sha256':'c'*64},{'go_file_sha256':'d'*64},{'message_at':time.time()-21601},{'message_at':time.time()+100},{'action':'resend'}):
   p=self.record(failure,**change)
   with self.subTest(change=change),patch.object(preflight,'run_preflight') as check,self.assertRaises(ValueError):self.attempt(p)
   check.assert_not_called();self.assertFalse((self.directory/'LAUNCH_RETRY_CONSUMED.json').exists())
 def test_no_retry_if_run_exists_even_with_zero_send_receipt(self):
  failure=self.fail_once();record=self.record(failure);(self.directory/'execution/batch2').mkdir(parents=True)
  with patch.object(preflight,'run_preflight') as check,self.assertRaises(ValueError):self.attempt(record)
  check.assert_not_called();self.assertFalse((self.directory/'LAUNCH_RETRY_CONSUMED.json').exists())
 def test_no_retry_for_consumed_go_or_nonzero_paid_failure(self):
  failure=self.fail_once();original=read(failure)
  for change in ({'go_consumed':True},{'paid_calls':1}):
   # Only private malformed fixtures are rewritten here.
   failure.write_text(__import__('json').dumps({**original,**change}));record=self.record(failure)
   with self.subTest(change=change),patch.object(preflight,'run_preflight') as check,self.assertRaises(ValueError):self.attempt(record)
   check.assert_not_called()
 def test_retry_is_consumed_before_checks_even_if_process_dies(self):
  failure=self.fail_once();record=self.record(failure)
  with SharedLease(self.root) as lease:retry.consume(self.root,self.directory,self.go,record,lease)
  self.assertEqual(len(list((self.directory/'launch-preflight').glob('*/PREFLIGHT_FAILED.json'))),1)
  with patch.object(preflight,'run_preflight') as check,self.assertRaises(ValueError):self.attempt(record)
  check.assert_not_called()
 def test_same_go_age_is_not_extended_by_retry(self):
  failure=self.fail_once();record=self.record(failure);sentinel=ValueError('Go still expired')
  with patch.object(preflight,'run_preflight',side_effect=sentinel) as check,self.assertRaisesRegex(ValueError,'Go still expired'):self.attempt(record)
  self.assertEqual(check.call_count,1);self.assertTrue((self.directory/'LAUNCH_RETRY_CONSUMED.json').exists())
if __name__=='__main__':unittest.main()
