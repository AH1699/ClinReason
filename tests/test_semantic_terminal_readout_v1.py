from copy import deepcopy
import unittest
from unittest.mock import patch

from benchmark.partner_beta import semantic_terminal_readout_v1 as r


class TerminalReadoutTests(unittest.TestCase):
    def test_exact_historical_data_preserved_and_roles_explicit(self):
        original = r.source(); before = deepcopy(original)
        projected = r.project(original)
        self.assertEqual(original, before)
        self.assertEqual(projected['historical'], original['historical'])
        self.assertEqual(projected['missing_scores'], original['missing_scores'])
        self.assertEqual(projected['review_states']['review_minimax'], 'not_dispatched')
        self.assertIsNone(projected['canonical_score'])
        self.assertEqual(projected['review_coverage']['unresolved_or_missing'], 2)

    def test_wrong_terminal_state_fails(self):
        changed = r.source()
        changed['experimental']['observation']['comparison']['reviews']['review_minimax']['record_state'] = 'accepted'
        with self.assertRaisesRegex(ValueError, 'exact closed'): r.project(changed)

    def test_bilingual_no_calls_or_current_ledger_dependency(self):
        with patch('socket.socket', side_effect=AssertionError('No calls')), patch('sqlite3.connect', side_effect=AssertionError('No ledger')):
            value = r.project(r.source()); en = r.render(value); zh = r.render(value, 'zh-Hans')
        self.assertIn('Usable reviews 0/2', en)
        self.assertIn('MiniMax review was not dispatched', en)
        self.assertIn('Google review | Gemini 3.8 Flash | Rejected', en)
        self.assertIn('MiniMax 评审未发送', zh)
        self.assertIn('可用评审 0/2', zh)
        self.assertIn('48.000000', en)
        self.assertIn('Withheld', en)
        self.assertIn('暂不显示', zh)

    def test_diagnostic_never_promotes_a_counterfactual(self):
        with patch('benchmark.partner_beta.semantic_unit_v1.anchors.evaluate', side_effect=ValueError('Citation does not match this answer')):
            result = r.diagnose('```json\n{}\n```', {})
        self.assertEqual(result['strict_json_error'], 'Invalid response JSON')
        self.assertEqual(result['counterfactual_envelope_test']['validation_error'], 'Citation does not match this answer')
        self.assertFalse(result['review_accepted']); self.assertIsNone(result['grade'])
        self.assertFalse(result['original_response_modified'])

    def test_plain_json_is_still_only_a_diagnostic(self):
        result = r.diagnose('{}', {})
        self.assertIsNone(result['strict_json_error'])
        self.assertIsNone(result['counterfactual_envelope_test'])
        self.assertFalse(result['review_accepted'])


if __name__ == '__main__': unittest.main()
