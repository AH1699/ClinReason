import unittest
from .common import *
from . import preflight,releases
from .prepare import UNCHANGED
from companions.bank_v2_m5 import release_registry as registry
class PackageTests(unittest.TestCase):
 def test_final_manifest_real_bindings_rules_and_unit_membership(self):
  prep,plan,bindings=preflight.verify_preparation(ROOT,WORK)
  self.assertEqual(len(bindings['candidate_request_paths']),504);self.assertEqual(len(plan['slots']),1512)
  rules=read(WORK/'RULES.json');self.assertEqual(rules['judge_pause']['E7_residual_at'],7);self.assertEqual(rules['judge_pause']['additional_proposed_all_cause_unscored_at'],7)
  self.assertEqual(prep['confirmed_minimum_micro'],MINIMA)
  prior=ROOT/'work/broader-bank-v2/m5-batch2-native-r1'
  for n in UNCHANGED:self.assertEqual((WORK/n).read_bytes(),(prior/n).read_bytes(),n)
  for n in ('policy.py','scoring.py','releases.py'):self.assertEqual((ROOT/'companions/bank_v2_batch2_r2'/n).read_bytes(),(ROOT/'companions/bank_v2_batch2_r1'/n).read_bytes(),n)
  self.assertFalse(read(WORK/'PROVIDER_RECONCILIATION.json')['account_minima_authoritative'])
 def test_preserved_histories_registry_and_unapplied_selected_route(self):
  for p,h in read(WORK/'HISTORY_GUARD.json')['sha256'].items():self.assertEqual(file_hash(ROOT/p),h,p)
  route=read(WORK/'RELEASE_ROUTE.json');self.assertEqual(file_hash(ROOT/registry.REGISTRY),route['registry_before_sha256'])
  self.assertEqual(registry.proof(ROOT,WORK/'release-round3.json',admission=True)['proposal']['amount_micro'],68305098)
  self.assertEqual(sum(releases.proof(ROOT,WORK/f'release-measurement-{i}.json')['amount_micro'] for i in (1,2)),3120408)
  for name in ('OWNER_GO.json','SEAL.json','CAP_ACTIVATION.json','execution'):self.assertFalse((WORK/name).exists())
if __name__=='__main__':unittest.main()
