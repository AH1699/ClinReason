"""Dead-run closeout on private books; no network, authority or real requests."""
import base64,hashlib,tempfile,time,unittest
from pathlib import Path
from copy import deepcopy
from unittest.mock import patch
from .common import *
from .native import NativeRuntime
from . import launcher,closeout
from companions.bank_v2_pilot_c2.fixtures import envelope

class CloseoutTests(unittest.TestCase):
 def setUp(self):
  t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name);self.run=self.root/'execution/batch2';self.run.mkdir(parents=True)
  self.plan=read(WORK/'PLAN.json');self.bindings=read(WORK/'EXECUTION_BINDINGS.json');r=read(WORK/'PROVIDER_RECONCILIATION.json')
  self.admission={'native_admitted':True,'cap_micro':CAP,'protected_before_release_micro':PROTECTED,'historical_aggregate_micro':RETAINED,'maximum_new_hold_micro':734664672,'bindings_sha256':digest(self.bindings),'plan_sha256':digest(self.plan),'go_sha256':'a'*64,'historical_attributed_micro':r['attributable_retained_after_micro'],'shared_buffer_micro':16786,'owner_observations':{p:{'remaining_micro':n} for p,n in MINIMA.items()},'fresh_prices':{'observed_at':time.time()-1,'expires_at':time.time()+600}}
  self.rt=NativeRuntime.create_native(self.run/'book.sqlite',self.plan,self.admission,self.bindings)
 def instruction(self):
  path=self.root/'closeout-instruction.json';save(path,{'owner_closeout':True,'action':'closeout_only','owner_evidence':'Synthetic explicit closeout instruction','message_at':time.time(),'run_path':'execution/batch2','plan_sha256':digest(self.plan),'go_sha256':'a'*64,'book_sha256':file_hash(self.run/'book.sqlite')});return path
 def test_held_run_lease_refuses_without_writing(self):
  path=self.instruction();before=file_hash(self.run/'book.sqlite')
  with self.rt.lease(),self.assertRaises((ValueError,BlockingIOError)):closeout.closeout(self.run,path,root=self.root)
  self.assertEqual(file_hash(self.run/'book.sqlite'),before);self.assertFalse((self.run/'CLOSEOUT_OWNER.json').exists())
 def test_no_explicit_owner_instruction_refuses(self):
  with self.assertRaises(ValueError):closeout.closeout(self.run,self.root/'missing',root=self.root)
  self.assertFalse(self.rt.snapshot()['meta']['closed']);self.assertFalse((self.run/'CLOSEOUT_OWNER.json').exists())
 def test_inflight_unknown_full_hold_no_resend_with_and_without_capture(self):
  requests=[]
  with self.rt.lease():
   for provider in ('google','minimax'):
    s=next(s for s in self.plan['slots'] if s['unit']==1 and s['kind']=='candidate' and s['provider']==provider);r=launcher.build_request(self.rt,s);self.rt.claim(s['id'],r);requests.append(r)
   # Simulate process death after one response was captured but not settled.
   r=requests[0];directory=self.run/'attempts'/r['id'];save(directory/'REQUEST.json',r)
   raw=canonical(envelope(r));cap={'status':200,'complete':True,'raw_base64':base64.b64encode(raw).decode(),'raw_sha256':hashlib.sha256(raw).hexdigest(),'request_id':r['id'],'payload_sha256':r['payload_sha256']};save(directory/'HTTP_CAPTURE.json',cap)
  before=self.rt.report()['held_micro'];path=self.instruction()
  with patch.object(launcher,'native_send',side_effect=AssertionError('No send')),patch.object(launcher.preflight,'observe_prices',side_effect=AssertionError('No network')),patch.object(NativeRuntime,'claim',side_effect=AssertionError('No claim')):
   report=closeout.closeout(self.run,path,root=self.root)
  self.assertTrue(report['closed']);self.assertEqual(report['held_micro'],before);self.assertEqual(report['known_cost_micro'],0)
  st=self.rt.snapshot();self.assertTrue(all(a['outcome']=='unknown' for a in st['attempts'].values()));self.assertEqual(st['attempts'][requests[0]['id']]['http_capture_sha256'],digest(cap));self.assertTrue((self.run/'attempts'/requests[1]['id']/'REQUEST_RECONSTRUCTED.json').exists())
  v=read(self.run/'VERIFICATION.json');self.assertTrue(v['hold_conservation']);self.assertTrue(v['offline_closeout_only']);self.assertEqual(v['network_calls'],0);self.assertEqual(v['claims'],0)
  with self.rt.lease(),self.assertRaises(ValueError):self.rt.claim(next(a['slot_id'] for a in st['attempts'].values()),requests[0])
  # An interrupted report export may be completed using the identical instruction;
  # it never creates a new attempt or mutates an already closed book.
  book=file_hash(self.run/'book.sqlite');self.assertEqual(closeout.closeout(self.run,path,root=self.root),report);self.assertEqual(file_hash(self.run/'book.sqlite'),book)
if __name__=='__main__':unittest.main()
