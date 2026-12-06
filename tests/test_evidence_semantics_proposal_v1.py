import unittest
from unittest.mock import patch
from benchmark.partner_beta import evidence_semantics_proposal_v1 as p
class EvidenceSemanticsProposalTests(unittest.TestCase):
    def test_source_requirement_is_exact_and_no_implicit_numerical_bridge(self):
        with patch('socket.socket',side_effect=AssertionError('offline')),patch('sqlite3.connect',side_effect=AssertionError('no ledger')):
            v=p.build();self.assertEqual(v['category_requirement']['exact_text'],p.REQUIREMENT);self.assertIsNone(v['new_category_score'])
            for row in v['fixture_routes']:
                self.assertIsNone(row['entire_category_requirement_satisfied']);self.assertIsNone(row['category_dimension_score']);self.assertEqual(row['extra_deduction'],0)
    def test_uncertainty_questions_and_missing_premises_remain_distinct(self):
        self.assertIn('state_still_unknown',p.route('active_question','missing')['shared_evidence_route'])
        self.assertEqual(p.route('honest_uncertainty','missing')['shared_evidence_route'],p.route('unsupported_assessment','missing')['shared_evidence_route'])
        self.assertIn('no_check_evidence',p.route('equivalent_assessment','missing')['shared_evidence_route'])
        self.assertIn('unresolved',p.route('unclear','unclear')['shared_evidence_route'])
        with self.assertRaises(ValueError):p.route('invented','missing')
