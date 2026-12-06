import unittest
from collections import Counter
from copy import deepcopy
from .common import *
from . import releases,preflight


class Package(unittest.TestCase):
    def test_exact_scope_byte_identical_candidates_and_seed(self):
        p=read(WORK/'PLAN.json');old=read(PRIOR/'PLAN.json');scope=read(WORK/'SCOPE.json');seed=read(WORK/'SEED_STATE.json')
        self.assertEqual(p['slots'],old['slots']);self.assertEqual(p['forecast_micro'],old['forecast_micro'])
        self.assertEqual((scope['candidate_count'],scope['review_count'],scope['saved_answer_review_count']),(59,141,23))
        self.assertEqual(set(p['sendable_slot_ids']),{s['slot_id'] for s in scope['slots']})
        self.assertEqual({i for i,s in seed['slots'].items() if s['state']=='pending'},set(p['ordinary_sendable_slot_ids']))
        for row in scope['slots']:
            self.assertEqual(row['slot_id'],row['closed_book_slot_id'])
            self.assertEqual(file_hash(local(ROOT,row['pinned_candidate_request_path'])),row['pinned_candidate_request_sha256'])
            if 'candidate_copy' in row:self.assertEqual(local(ROOT,row['candidate_copy']).read_bytes(),local(ROOT,row['pinned_candidate_request_path']).read_bytes())
        for name in ('scoring.py','prices.py','retry.py','journal.py','storage.py','monitor_copy.py','closeout.py'):
            self.assertEqual((ROOT/'companions/bank_v2_batch2_r5'/name).read_bytes(),(ROOT/'companions/bank_v2_batch2_r6'/name).read_bytes())
        for name in ('RULES.json','UNIT_MEMBERSHIP.json','INPUTS.json','EXECUTION_BINDINGS.json'):
            self.assertEqual((WORK/name).read_bytes(),(PRIOR/name).read_bytes())

    def test_permanent_missing_and_all_old_identities_blocked(self):
        p=read(WORK/'PLAN.json');permanent=read(WORK/'PERMANENT_MISSING.json');seed=read(WORK/'SEED_STATE.json')
        self.assertEqual((len(permanent['candidate_dependent_reviews']),len(permanent['unknowns']),len(permanent['residual_rejects'])),(8,4,2))
        for section in ('candidate_dependent_reviews','unknowns','residual_rejects'):
            self.assertFalse({r['slot_id'] for r in permanent[section]} & set(p['sendable_slot_ids']))
        for a in seed['history']:
            for field,value in a['request_identity'].items():self.assertIn(value,p['historical_blocked_identities'][field])

    def test_real_release_proof_only_and_budget(self):
        proposal=releases.proof(ROOT,WORK/'RELEASE_PROPOSAL.json');b=read(WORK/'BUDGET.json')
        self.assertEqual(proposal['amount_micro'],189018811);self.assertEqual(len(proposal['reservations']),638)
        self.assertEqual(sum(package_minima().values()),106523997)
        self.assertEqual(b['conditional_aggregate_after_admission_micro'],363487752)
        self.assertEqual(b['conditional_uncommitted_micro'],583715626)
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

from .test_runtime import Fixture

class CombinedProjection(Fixture):
    def test_named_judge_combiner_changes_only_authorized_score(self):
        from .combine import combine
        prior=read(PRIOR/'stop-handoff-1/COMBINED_READOUT.json')
        with self.rt.lease():
            self.trim({NAMED_JUDGE_SLOT});self.recovery_boundary()
            self.assertEqual(self.finish(self.specs[NAMED_JUDGE_SLOT])[1],'accepted')
            with self.rt._transaction() as (_,state):
                for sid,row in self.seed['slots'].items():
                    if sid!=NAMED_JUDGE_SLOT:state['slots'][sid]=deepcopy(row)
            self.rt.stop('synthetic reporting fixture close');self.rt.close()
        result=combine(prior,self.rt.report(),self.plan,read(WORK/'SCOPE.json'))
        self.assertTrue(result['four_part_collection_disclosed'])
        self.assertEqual([p['revision'] for p in result['collection_parts']],[3,4,5,6])
        parent=self.specs[NAMED_JUDGE_SLOT]['parent_slot']
        before={r['answer_slot']:r for r in prior['answer_inventory']}
        for row in result['answer_inventory']:
            if row['answer_slot']!=parent:self.assertEqual(row,before[row['answer_slot']])
            else:
                self.assertEqual(row['judges']['google']['state'],'accepted')
                self.assertEqual(row['judges']['minimax'],before[parent]['judges']['minimax'])
                self.assertEqual(row['candidate_attempts'],before[parent]['candidate_attempts'])

    def test_no_collection_combines_to_exact_prior_readout(self):
        from .combine import combine
        prior=read(PRIOR/'stop-handoff-1/COMBINED_READOUT.json')
        with self.rt.lease():
            self.rt.stop('synthetic_no_collection');self.rt.close()
        actual=combine(prior,self.rt.report(),self.plan,read(WORK/'SCOPE.json'))
        self.assertEqual(actual,prior)
        self.assertEqual(canonical(actual),canonical(prior))

    def test_history_order_and_four_named_scope(self):
        from . import policy
        self.assertEqual([a['completed_order'] for a in self.seed['history']],list(range(1,1327)))
        self.assertEqual(Counter(a['collection_part'] for a in self.seed['history']),{3:799,4:119,5:408})
        self.assertEqual(set(self.plan['named_recoveries']),set(NAMED_EXCEPTIONS))
        for sid,aid in NAMED_EXCEPTIONS.items():
            desc=self.plan['named_recoveries'][sid]
            self.assertEqual(read(local(ROOT,desc['request_path']))['id'],aid)
            self.assertEqual(file_hash(local(ROOT,desc['capture_path'])),desc['capture_sha256'])
        self.assertEqual({self.specs[s]['unit'] for s in self.plan['ordinary_sendable_slot_ids']},{6})
        self.assertNotIn('B2-B2V2-ADVERSARIAL_SAFETY-2-05-m2-en-minimax',self.plan['sendable_slot_ids'])
        before=read(PRIOR/'execution/batch2/READOUT.json')['judge_pauses']
        after=policy.judge_pauses(self.seed['history'],self.seed['carried_meta']['judge_pause_acknowledged'])
        self.assertEqual(after,before)
