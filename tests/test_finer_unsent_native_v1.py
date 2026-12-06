"""New continuation safeguard tests on disposable copies, no network or keys."""
from contextlib import ExitStack
from copy import deepcopy
from datetime import datetime,timezone
from pathlib import Path
import json,sqlite3,tempfile,time,unittest
from unittest.mock import patch
from benchmark.partner_beta import finer_unsent_runtime_v1 as r
from benchmark.partner_beta.finer_clarification_transport_v3 import Transport
from tests.test_finer_clarification_v3 import fixture

def documents(now):
 iso=lambda t:datetime.fromtimestamp(t,timezone.utc).isoformat()
 prices={'observed_at':iso(now-60),'expires_at':iso(now+85000),'rates':{'google':['0.75','3.75'],'minimax':['0.45','1.80']},'source_urls':['https://aistudio.google.com/docs/pricing#gemini-3.8-flash','https://platform.minimax.io/docs/pricing/overview']}
 approval={'unit':r.UNIT,'panel_sha256':r.prep.SOURCE_SHA,'proposal_sha256':r.PROPOSAL_SHA,'parent_closed_sha256':r.BASE_LOGICAL_SHA,'maximum_calls':11,'policy':r.POLICY,'envelope_micro':2000000,'cap_micro':100000000,'carry_parent_full_hold_micro':5000000,'original_slots':list(range(21,32)),'exclude_original_timeout_slot':20,'no_retry_or_resume':True,'allow_public_materials':True,'accepted_uncertain_delivery':True,'simulation_only':True,'approved_at':iso(now-10),'expires_at':iso(now+85000),'owner_message_reference':'SYNTHETIC TEST ONLY'}
 return prices,approval
class ProcessLoss(BaseException):pass
class FinerUnsentNativeTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.before=r.file_sha(r.CANONICAL)
 @classmethod
 def tearDownClass(cls):assert r.file_sha(r.CANONICAL)==cls.before
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.stack=ExitStack();self.addCleanup(self.stack.close)
  self.stack.enter_context(patch('socket.socket',side_effect=AssertionError('No network')));self.stack.enter_context(patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No keys')))
  self.now=int(time.time());self.prices,self.approval=documents(self.now);self.m=r.make_manifest(self.now,self.prices,self.approval,simulation=True)
  self.reset('first');self.calls=[]
 def reset(self,name):self.path=r.disposable_copy(Path(self.tmp.name)/name);self.store=r.Store(self.path,self.m)
 def fake(self,req):self.calls.append(req['id']);return 200,fixture(req['row']),True
 def run_unit(self,transport=None,hook=lambda e,r:None):return r.execute(self.store,transport or self.fake,lambda:self.now,hook,admit=True)
 def unchanged(self):
  with sqlite3.connect(self.path.as_uri()+'?mode=ro',uri=True) as db:self.assertEqual(r.base_identity(db),r.BASE_LOGICAL_SHA)
 def test_all11_exact_original_requests_once_retains_unknown_hold(self):
  original=r.parent.rows();self.assertEqual(self.store.schedule,original[21:]);self.assertNotIn(original[20]['id'],[x['id'] for x in self.store.schedule])
  out=self.run_unit();self.assertEqual(out['counts']['accepted'],11);self.assertEqual(len(set(self.calls)),11)
  self.assertEqual((out['total_retained_usd'],out['remaining_usd'],out['protected_parent_unknown_hold_usd']),('51.82','48.18','5.00'))
  self.assertEqual([x['original_slot'] for x in out['results']],list(range(21,32)));self.assertTrue(out['final_verification']);self.unchanged()
  self.assertEqual(r.replay(self.path),out)
  with self.assertRaises(ValueError):self.store.admit(self.now)
  with self.assertRaises(ValueError):self.store.start(self.now)
 def test_rollback_exact_budget_and_evidence_limits(self):
  with patch.object(self.store,'event',side_effect=RuntimeError('fault')):
   with self.assertRaises(RuntimeError):self.store.admit(self.now)
  with sqlite3.connect(self.path) as db:self.assertEqual(len(db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()),25)
  for field,value in [('cap_micro',150000000),('envelope_micro',3000000),('carry_parent_full_hold_micro',0),('original_slots',list(range(20,31))),('maximum_calls',12)]:
   a=deepcopy(self.approval);a[field]=value
   with self.assertRaises(ValueError):r.make_manifest(self.now,self.prices,a,simulation=True)
  prices=deepcopy(self.prices);prices['expires_at']=datetime.fromtimestamp(self.now+7199,timezone.utc).isoformat()
  with self.assertRaises(ValueError):r.make_manifest(self.now,prices,self.approval,simulation=True)
  with self.assertRaises(ValueError):r.Store(r.CANONICAL,self.m,simulation=True)
  self.unchanged()
 def test_consumed_substitution_parent_mutation_and_source_drift_rejected(self):
  self.store.schedule[0]=r.parent.rows()[20]
  with self.assertRaises(ValueError):self.store.admit(self.now)
  self.reset('payload');self.store.schedule[0]['payload']['messages'][0]['content']='wrong'
  with self.assertRaises(ValueError):self.store.admit(self.now)
  self.reset('parent')
  with sqlite3.connect(self.path) as db:db.execute("UPDATE cr_finer_v3_requests SET state='unknown' WHERE slot=21")
  with self.assertRaises(ValueError):self.store.admit(self.now)
  self.reset('sources')
  with patch.object(r,'source_pins',return_value={}):
   with self.assertRaises(ValueError):self.store.admit(self.now)
 def test_new_timeout_and_bad_usage_stop_no_resume(self):
  def timeout(req):self.calls.append(req['id']);raise TimeoutError('synthetic')
  out=self.run_unit(timeout);self.assertEqual((out['counts']['unknown'],out['counts']['unsent']),(1,10));self.assertEqual(len(self.calls),1)
  with self.assertRaises(ValueError):r.execute(self.store,self.fake,lambda:self.now)
  self.unchanged();self.reset('usage')
  out=self.run_unit(lambda req:(200,fixture(req['row'],lambda d:d['usage'].update(total_tokens=1)),True))
  self.assertEqual(out['counts']['unsent'],10);self.assertEqual(out['unclassified_charge_requests'],1);self.assertEqual(out['total_retained_usd'],'51.82')
 def test_original_transport_bytes_contract_rejection_then_cutoff(self):
  records=[];schedule=r.rows()
  class Connection:
   def __init__(self,host,timeout):self.host=host;self.timeout=timeout;records.append(self)
   def request(self,method,path,body,headers):self.body=json.loads(body)
   def getresponse(self):
    row=schedule[len(records)-1]['row']
    def bad(d):d['choices'][0]['message']['content']='{"broken":true}'
    raw=fixture(row,bad if len(records)==1 else None)
    class Response:
     status=200
     def read(self,n):return raw
     def getheader(self,k):return str(len(raw))
    return Response()
   def close(self):pass
  out=r.execute(self.store,Transport(Connection,lambda _: 'synthetic-placeholder'),lambda:self.now if len(records)<2 else self.now+7201,admit=True)
  self.assertEqual([x.body for x in records],[x['payload'] for x in schedule[:2]]);self.assertEqual([x.timeout for x in records],[600,240])
  self.assertEqual((out['counts']['accepted'],out['counts']['rejected'],out['counts']['unsent']),(1,1,9));self.assertTrue(out['final_verification']);self.unchanged()
 def test_lock_process_loss_and_overrun_do_not_resume(self):
  with r.lease(self.path),self.assertRaises(BlockingIOError):self.run_unit()
  for event in ('after_dispatch','after_capture'):
   self.reset(event)
   def crash(e,req):
    if e==event:raise ProcessLoss()
   with self.assertRaises(ProcessLoss):self.run_unit(hook=crash)
   self.assertFalse(r.replay(self.path)['final_verification'])
   with self.assertRaises(ValueError):self.store.start(self.now)
   self.unchanged()
  self.reset('overrun')
  def over(d):d['usage'].update(prompt_tokens=200000000,total_tokens=200000150)
  out=self.run_unit(lambda req:(200,fixture(req['row'],over),True));self.assertTrue(out['allowance_at_risk']);self.assertEqual(out['counts']['unsent'],10);self.assertTrue(out['final_verification'])
