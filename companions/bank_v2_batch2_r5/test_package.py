import unittest
from collections import Counter
from copy import deepcopy
from .common import *
from . import releases,preflight


class Package(unittest.TestCase):
    def test_exact_scope_byte_identical_candidates_and_seed(self):
        p=read(WORK/'PLAN.json');old=read(PRIOR/'PLAN.json');scope=read(WORK/'SCOPE.json');seed=read(WORK/'SEED_STATE.json')
        self.assertEqual(p['slots'],old['slots']);self.assertEqual(p['forecast_micro'],old['forecast_micro'])
        self.assertEqual((scope['candidate_count'],scope['review_count'],scope['saved_answer_review_count']),(189,413,35))
        self.assertEqual(set(p['sendable_slot_ids']),{s['slot_id'] for s in scope['slots']})
        self.assertEqual({i for i,s in seed['slots'].items() if s['state']=='pending'},set(p['ordinary_sendable_slot_ids']))
        for row in scope['slots']:
            self.assertEqual(row['slot_id'],row['closed_book_slot_id'])
            self.assertEqual(file_hash(local(ROOT,row['pinned_candidate_request_path'])),row['pinned_candidate_request_sha256'])
            if 'candidate_copy' in row:self.assertEqual(local(ROOT,row['candidate_copy']).read_bytes(),local(ROOT,row['pinned_candidate_request_path']).read_bytes())
        for name in ('scoring.py','prices.py','retry.py','journal.py','storage.py','monitor_copy.py','closeout.py'):
            self.assertEqual((ROOT/'companions/bank_v2_batch2_r4'/name).read_bytes(),(ROOT/'companions/bank_v2_batch2_r5'/name).read_bytes())
        for name in ('RULES.json','UNIT_MEMBERSHIP.json','INPUTS.json','EXECUTION_BINDINGS.json'):
            self.assertEqual((WORK/name).read_bytes(),(PRIOR/name).read_bytes())

    def test_permanent_missing_and_all_old_identities_blocked(self):
        p=read(WORK/'PLAN.json');permanent=read(WORK/'PERMANENT_MISSING.json');seed=read(WORK/'SEED_STATE.json')
        self.assertEqual((len(permanent['candidate_dependent_reviews']),len(permanent['unknowns']),len(permanent['residual_rejects'])),(8,4,1))
        for section in ('candidate_dependent_reviews','unknowns','residual_rejects'):
            self.assertFalse({r['slot_id'] for r in permanent[section]} & set(p['sendable_slot_ids']))
        for a in seed['history']:
            for field,value in a['request_identity'].items():self.assertIn(value,p['historical_blocked_identities'][field])

    def test_real_release_proof_only_and_budget(self):
        proposal=releases.proof(ROOT,WORK/'RELEASE_PROPOSAL.json');b=read(WORK/'BUDGET.json')
        self.assertEqual(proposal['amount_micro'],314513257);self.assertEqual(len(proposal['reservations']),1093)
        self.assertEqual(sum(package_minima().values()),292860094)
        self.assertEqual(b['conditional_aggregate_after_admission_micro'],536397532)
        self.assertEqual(b['conditional_uncommitted_micro'],410805846)
        self.assertEqual(file_hash(ROOT/proposal['registry_path']),proposal['registry_before_sha256'])
        self.assertFalse((WORK/'execution').exists());self.assertFalse((WORK/'SEAL.json').exists());self.assertFalse((WORK/'OWNER_GO.json').exists())

    def test_manifest_and_historical_pins(self):
        prep,p,b=preflight.verify_preparation(ROOT,WORK)
        self.assertEqual(prep['confirmed_minimum_micro'],package_minima())
        guard=read(WORK/'HISTORY_GUARD.json')
        for rel,h in guard['source_pins'].items():self.assertEqual(file_hash(local(ROOT,rel)),h,rel)
        self.assertEqual(file_hash(DONOR/'book.sqlite'),DONOR_SHA)

    def test_combiner_prior_inputs_are_hash_bound(self):
        from . import combine
        from unittest.mock import patch
        self.assertTrue(combine.load_prior_readout()['closed'])
        with patch.object(combine,'file_hash',return_value='0'*64),self.assertRaises(ValueError):combine.load_prior_readout()

if __name__=='__main__':unittest.main()
