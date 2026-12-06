"""Transactions on disposable donor/registry copies ONLY; production is read-only."""
import json,shutil,sqlite3,tempfile,unittest
from pathlib import Path
from copy import deepcopy
from .common import ROOT,WORK,read,save,file_hash,digest
from . import releases,protection
from companions.bank_v2_m5 import release_registry as reg
class ReleaseTests(unittest.TestCase):
 def setUp(self):
  t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name);self.receipt=self.root/'receipt.json'
  for name in ('release-round3.json','release-measurement-1.json','release-measurement-2.json'):
   shutil.copyfile(WORK/name,self.root/name);p=read(self.root/name)
   for rel in p['proof_sources']:
    dest=self.root/rel;dest.parent.mkdir(parents=True,exist_ok=True)
    if not dest.exists():shutil.copyfile(ROOT/rel,dest)
  with sqlite3.connect(self.root/reg.REGISTRY) as db:
   for (raw,) in db.execute('select receipt from claims'):
    r=json.loads(raw);dest=self.root/r['intent_path'];dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/r['intent_path'],dest)
  (self.root/'review.txt').write_text('Disposable test authority. No production application.')
  p=self.root/'release-round3.json'
  with reg.SharedLease(self.root) as lease:reg.apply_release(self.root,p,self.auth(p,lease),self.root/'round3-receipt.json',lease)
 def auth(self,p,lease):return {'release_application_authorized':True,'paid_calls_authorized':False,'disposition':'release','proposal_sha256':file_hash(p),'shared_lock_paths':lease.paths,'registry_before_sha256':file_hash(self.root/reg.REGISTRY),'review_source_hashes':{'review.txt':file_hash(self.root/'review.txt')}}
 def apply(self,n=1,fault=lambda stage:None):
  p=self.root/f'release-measurement-{n}.json'
  with reg.SharedLease(self.root) as lease:return releases.apply(self.root,p,self.auth(p,lease),self.root/f'receipt{n}.json',lease,fault)
 def test_exact_route_no_sent_margins_and_prior_rows_preserved(self):
  before=reg.inspect_registry(self.root);one=self.apply();two=self.apply(2);after=reg.inspect_registry(self.root)
  self.assertEqual(one['amount_micro'],1646882);self.assertEqual(two['amount_micro'],1473526);self.assertEqual(two['budget_micro']['protected_after'],212538706)
  self.assertEqual(one['retained_full_measurement_protection_micro'],2513662);self.assertEqual(two['retained_full_measurement_protection_micro'],2687018)
  for table,rows in before['snapshot'].items():self.assertEqual(rows,[r for r in after['snapshot'][table] if r['claim_id'] in before['claim_amounts']])
  self.assertEqual(after['total_released_micro'],39244548+71425506)
 def test_duplicate_and_wrong_order_refuse(self):
  with self.assertRaises(ValueError):self.apply(2)
  self.apply();h=file_hash(self.root/reg.REGISTRY)
  with self.assertRaises(ValueError):self.apply()
  self.assertEqual(file_hash(self.root/reg.REGISTRY),h)
 def test_sent_duplicate_or_margin_unit_refused_before_intent(self):
  path=self.root/'release-measurement-1.json';p=read(path)
  variants=[];q=deepcopy(p);q['reservations'][0]['reservation_kind']='first';variants.append(q)
  q=deepcopy(p);q['reservations'][0]['amount_micro']-=1;variants.append(q)
  q=deepcopy(p);q['reservations'].append(q['reservations'][0]);variants.append(q)
  for i,q in enumerate(variants):
   dest=self.root/f'bad{i}.json';save(dest,q)
   with self.assertRaises(ValueError):releases.proof(self.root,dest)
 def test_crash_before_commit_is_zero_credit_and_no_retry(self):
  before=reg.inspect_registry(self.root)['total_released_micro']
  def fault(stage):
   if stage=='before_commit':raise OSError('fixture')
  with self.assertRaises(OSError):self.apply(fault=fault)
  self.assertEqual(releases.reconcile(self.root,self.root/'release-measurement-1.json')['amount_micro'],0)
  self.assertEqual(reg.inspect_registry(self.root)['total_released_micro'],before)
  with self.assertRaises(ValueError):self.apply()
 def test_uncertain_commit_reconciles_once_without_receipt_or_retry(self):
  def fault(stage):
   if stage=='after_commit':raise OSError('fixture')
  with self.assertRaises(OSError):self.apply(fault=fault)
  self.assertFalse((self.root/'receipt1.json').exists());r=releases.reconcile(self.root,self.root/'release-measurement-1.json');self.assertEqual(r['amount_micro'],1646882)
  h=file_hash(self.root/reg.REGISTRY)
  with self.assertRaises(ValueError):self.apply()
  self.assertEqual(h,file_hash(self.root/reg.REGISTRY))
 def test_provider_reconciliation_matches_authoritative_base(self):
  p=protection.reconcile();self.assertEqual(p['protected_before_micro'],283964212);self.assertEqual(p['aggregate_retained_after_micro'],212538706);self.assertEqual(p['unallocated_historical_rounding_buffer_micro'],16786)
  self.assertEqual(p['confirmed_minimum_micro'],{'google':727767734,'minimax':145683939,'openrouter':73785277})
if __name__=='__main__':unittest.main()
