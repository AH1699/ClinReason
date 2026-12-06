import unittest
from copy import deepcopy
from benchmark.partner_beta import unified_draft_review_contract_v2 as v2

class DraftReviewContractTests(unittest.TestCase):
    def test_all_local_bounds_are_explicit_in_future_schema(self):
        s=v2.schema('rtest');self.assertEqual(s['properties']['whole_packet_reviewed']['enum'],[True])
        for item in s['properties']['examples']['properties'].values():
            p=item['properties'];self.assertEqual(p['quotes']['maxItems'],4);self.assertTrue(p['quotes']['uniqueItems'])
            self.assertEqual(p['quotes']['items']['minLength'],1);self.assertEqual(p['rationale']['maxLength'],1200)
        self.assertIn('at most four distinct',v2.INSTRUCTION)
    def test_original_contract_is_unchanged_and_not_activated(self):
        original=deepcopy(v2.v1.schema('rtest'));v2.schema('rtest')
        self.assertEqual(v2.v1.schema('rtest'),original)
        self.assertNotIn('maxItems',original['properties']['examples']['properties']['e0']['properties']['quotes'])
        d=v2.declaration();self.assertFalse(d['dispatch_ready']);self.assertTrue(d['prior_rejected_request_excluded'])
        self.assertEqual(d['provider_calls'],0);self.assertEqual(d['new_hold_micro'],0)
        for name in ('launch','execute','activate','receipt','capture','replay'):self.assertFalse(hasattr(v2,name))
