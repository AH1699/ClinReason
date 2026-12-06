"""Real prepared files and applied receipts, read-only; no seal/go/launch."""
import unittest
from .common import *
from . import preflight
from .prepare import UNCHANGED
from companions.bank_v2_m5 import release_registry as registry

class PackageTests(unittest.TestCase):
 def test_real_preparation_and_exact_allowed_source_diff(self):
  prep,plan,bindings=preflight.verify_preparation(ROOT,WORK)
  self.assertEqual(len(plan['slots']),1512);self.assertEqual(prep['confirmed_minimum_micro'],MINIMA)
  old=ROOT/'work/broader-bank-v2/m5-batch2-native-r2'
  for n in UNCHANGED:self.assertEqual((WORK/n).read_bytes(),(old/n).read_bytes(),n)
  a=ROOT/'companions/bank_v2_batch2_r2';b=ROOT/'companions/bank_v2_batch2_r3'
  changed={p.name for p in a.glob('*.py') if p.read_bytes()!=(b/p.name).read_bytes()}
  self.assertEqual(changed,{'common.py','preflight.py','launcher.py','prepare.py','test_preflight.py'})
 def test_existing_receipts_and_same_cap_rebinding_real_files(self):
  prep,plan,bindings=preflight.verify_preparation(ROOT,WORK);before=file_hash(ROOT/registry.REGISTRY)
  result=preflight.check_cap_receipts(prep,ROOT,WORK);old=read(ROOT/PRIOR_ACTIVATION)
  self.assertEqual(result['release_receipt_hashes'],old['release_receipt_hashes']);self.assertEqual(result['cap_micro'],old['cap_micro']);self.assertEqual(result['retained_after_release_micro'],old['retained_after_release_micro']);self.assertEqual(result['prior_cap_activation_sha256'],PRIOR_ACTIVATION_SHA)
  self.assertEqual(file_hash(ROOT/registry.REGISTRY),before)
  self.assertEqual(before,read(WORK/'APPLIED_RELEASES.json')['registry_sha256'])
 def test_preserved_revision2_freeze_and_no_future_authority(self):
  for rel,h in read(WORK/'HISTORY_GUARD.json')['sha256'].items():self.assertEqual(file_hash(ROOT/rel),h,rel)
  for n in ('SEAL.json','OFFLINE_SEAL_CHECK.json','OWNER_GO.json','OWNER_LAUNCH_RETRY.json','LAUNCH_RETRY_CONSUMED.json','execution','launch-preflight'):
   self.assertFalse((WORK/n).exists(),n)
if __name__=='__main__':unittest.main()
