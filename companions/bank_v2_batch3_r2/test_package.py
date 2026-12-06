import socket,unittest
from unittest.mock import patch
from .common import *
from . import rate_limits,preflight
from companions.bank_v2_batch3_m8 import rate_limits as original
import inspect

class Package(unittest.TestCase):
 def setUp(self):
  p=patch('socket.socket',side_effect=AssertionError('Sockets blocked'));p.start();self.addCleanup(p.stop)
 def test_closed_inputs_and_rules_unchanged(self):
  for p,h in read(WORK/'PRESERVED_INPUT_HASHES.json').items():self.assertEqual(file_hash(local(ROOT,p)),h,p)
  for name in ('RULES.json','UNIT_MEMBERSHIP.json','EXECUTION_BINDINGS.json','CAP_ACTIVATION.json','OWNER_CREDIT_AMENDMENT.json'):self.assertEqual(file_hash(WORK/name),file_hash(PRIOR/name))
  self.assertEqual(file_hash(DONOR/'book.sqlite'),DONOR_SHA)
 def test_classifier_wire_wrapper_and_scoring_unchanged(self):
  for name in ('evidence','recovery_request','original_request_view','router_capture'):self.assertEqual(inspect.getsource(getattr(rate_limits,name)),inspect.getsource(getattr(original,name)))
  for name in ('storage.py','scoring.py','transport.py','credit.py','monitor_copy.py','prices.py'):
   self.assertEqual(file_hash(ROOT/'companions/bank_v2_batch3_r2'/name),file_hash(ROOT/'companions/bank_v2_batch3_m8'/name))
 def test_scope_identity_and_never_sendable_final_missing(self):
  scope=read(WORK/'SCOPE.json');plan=read(WORK/'PLAN.json');ids=set(plan['sendable_slot_ids'])
  self.assertEqual(len(scope['slots']),1294)
  for s in scope['slots']:
   self.assertEqual(s['slot_id'],s['closed_book_slot_id']);self.assertEqual(file_hash(local(ROOT,s['candidate_request_path'])),s['candidate_request_file_sha256'])
  for row in read(WORK/'PERMANENT_MISSING.json')['candidates']:self.assertNotIn(row['slot_id'],ids)
  self.assertFalse(any((WORK/n).exists() for n in ('OWNER_GO.json','SEAL.json','execution','REQUOTED.json','RELEASE_RECEIPT.json')))
 def test_unsealed_authorization_refuses_without_network(self):
  with self.assertRaises((ValueError,FileNotFoundError)):
   preflight.check_frozen_bindings({},read(WORK/'PLAN.json'),read(WORK/'EXECUTION_BINDINGS.json'),ROOT,WORK)

if __name__=='__main__':unittest.main()
