"""Disposable native authority checks; never calls a provider or reads a key."""
from contextlib import ExitStack
from copy import deepcopy
from datetime import datetime,timezone
from pathlib import Path
import json,sqlite3,tempfile,time,unittest
from unittest.mock import patch
from benchmark.partner_beta import contract_boundary_runtime_v1 as r
from tests.test_contract_boundary_v1 import fixture

def documents(now):
 iso=lambda t:datetime.fromtimestamp(t,timezone.utc).isoformat()
 prices={'observed_at':iso(now-60),'expires_at':iso(now+85000),'rates':{'google':['0.75','3.75'],'minimax':['0.45','1.80']},'source_urls':['https://aistudio.google.com/docs/pricing#gemini-3.8-flash','https://platform.minimax.io/docs/pricing/overview']}
 approval={'unit':r.UNIT,'panel_sha256':r.prep.SOURCE_SHA,'maximum_calls':16,'policy':r.POLICY,'envelope_micro':2800000,'cap_micro':100000000,'inherited_retained_micro':55020000,'carry_parent_full_hold_micro':5000000,'no_retry_or_resume':True,'allow_public_materials':True,'simulation_only':True,'approved_at':iso(now-10),'expires_at':iso(now+85000),'owner_message_reference':'SYNTHETIC ONLY'}
 return prices,approval
class ProcessLoss(BaseException):pass
class ContractBoundaryNativeTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.before=r.file_sha(r.CANONICAL)
 @classmethod
 def tearDownClass(cls):assert r.file_sha(r.CANONICAL)==cls.before
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.stack=ExitStack();self.addCleanup(self.stack.close)
  self.stack.enter_context(patch('socket.socket',side_effect=AssertionError('No network')));self.stack.enter_context(patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No keys')))
  self.now=int(time.time());self.prices,self.approval=documents(self.now);self.m=r.make_manifest(self.now,self.prices,self.approval,simulation=True);self.calls=[];self.reset('first')
 def reset(self,name):self.path=r.disposable_copy(Path(self.tmp.name)/name);self.store=r.Store(self.path,self.m)
 def fake(self,req):self.calls.append(req['id']);return 200,fixture(req['row']),True
 def run_unit(self,transport=None,hook=lambda e,r:None):return r.execute(self.store,transport or self.fake,lambda:self.now,hook,admit=True)
 def test_complete16_preserves31_tables_and_all_holds(self):
  out=self.run_unit();self.assertEqual(out['counts']['accepted'],16);self.assertEqual(len(set(self.calls)),16)
  self.assertEqual((out['total_retained_usd'],out['remaining_usd']),('57.82','42.18'));self.assertTrue(out['final_verification']);self.assertEqual(r.replay(self.path),out)
  with self.assertRaises(ValueError):self.store.admit(self.now)
  with self.assertRaises(ValueError):self.store.start(self.now)
 def test_atomic_rollback_scope_budget_and_expiry(self):
  with patch.object(self.store,'event',side_effect=RuntimeError('fault')):
   with self.assertRaises(RuntimeError):self.store.admit(self.now)
  with sqlite3.connect(self.path) as db:self.assertEqual(len(db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()),31)
  for field,value in [('cap_micro',101000000),('envelope_micro',100000),('carry_parent_full_hold_micro',0),('maximum_calls',17)]:
   a=deepcopy(self.approval);a[field]=value
   with self.assertRaises(ValueError):r.make_manifest(self.now,self.prices,a,simulation=True)
  prices=deepcopy(self.prices);prices['expires_at']=datetime.fromtimestamp(self.now+7199,timezone.utc).isoformat()
  with self.assertRaises(ValueError):r.make_manifest(self.now,prices,self.approval,simulation=True)
  with self.assertRaises(ValueError):r.Store(r.CANONICAL,self.m,simulation=True)
 def test_source_payload_and_inherited_mutation_fail(self):
  self.store.schedule[0]['payload']['model']='wrong'
  with self.assertRaises(ValueError):self.store.admit(self.now)
  self.reset('inherited')
  with sqlite3.connect(self.path) as db:db.execute("UPDATE cr_finer_v3_requests SET state='unsent' WHERE slot=20")
  with self.assertRaises(ValueError):self.store.admit(self.now)
  self.reset('source')
  with patch.object(r,'source_pins',return_value={}):
   with self.assertRaises(ValueError):self.store.admit(self.now)
 def test_timeout_and_unknown_usage_stop_without_resend(self):
  def fail(req):self.calls.append(req['id']);raise TimeoutError('fixture')
  out=self.run_unit(fail);self.assertEqual((out['counts']['unknown'],out['counts']['unsent']),(1,15));self.assertEqual(len(self.calls),1)
  with self.assertRaises(ValueError):r.execute(self.store,self.fake,lambda:self.now)
  self.reset('usage');out=self.run_unit(lambda req:(200,fixture(req['row'],lambda d:d['usage'].update(total_tokens=1)),True))
  self.assertEqual(out['counts']['unsent'],15);self.assertEqual(out['unclassified_charge_requests'],1)
 def test_contract_rejection_and_pre_send_cutoff(self):
  out=self.run_unit(lambda req:(200,fixture(req['row'],lambda d:d.update(model='wrong')),True))
  self.assertEqual((out['counts']['rejected'],out['counts']['unsent']),(1,15))
  self.reset('cutoff');self.store.admit(self.now);self.store.start(self.now);req=self.store.intent(0,self.now)
  self.assertFalse(self.store.mark_dispatch(req['id'],self.now+7201));self.store.close();out=r.replay(self.path);self.assertEqual(out['counts']['not_dispatched'],1)
 def test_lock_and_process_loss_are_not_resumable(self):
  with r.lease(self.path),self.assertRaises(BlockingIOError):self.run_unit()
  for phase in ('after_dispatch','after_capture'):
   self.reset(phase)
   def crash(event,request):
    if event==phase:raise ProcessLoss()
   with self.assertRaises(ProcessLoss):self.run_unit(hook=crash)
   self.assertFalse(r.replay(self.path)['final_verification'])
   with self.assertRaises(ValueError):r.execute(self.store,self.fake,lambda:self.now)
