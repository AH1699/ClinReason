import unittest
from unittest.mock import patch
from scripts import beta_saved_scores_v1 as score


class SavedScoresTests(unittest.TestCase):
    def test_snapshot_does_not_need_runtime_ledger_keys_or_network(self):
        with patch('socket.socket',side_effect=AssertionError('Offline')),patch('sqlite3.connect',side_effect=AssertionError('No current ledger dependency')):
            value=score.build()
        self.assertTrue(value['historical_snapshot_only']);self.assertIsNone(value['current_run_status'])
        self.assertIsNone(value['current_budget']);self.assertIsNone(value['ranking'])
        cards=value['historical']['score_cards']
        self.assertEqual(float(cards[0]['baseline']['point_display']),95.83)
        self.assertIsNone(cards[0]['gemini']['point_display'])
        self.assertIsNone(cards[1]['gemini']['point_display'])
        self.assertEqual(value['missing_scores']['gemini_accepted_criteria'],105)
        self.assertEqual(value['missing_scores']['criterion_denominator'],108)

    def test_bilingual_rendering_does_not_fill_missing(self):
        value=score.build()
        self.assertIn('Withheld',score.render(value));self.assertIn('暂不显示',score.render(value,'zh-Hans'))
        self.assertIn('105/108',score.render(value));self.assertFalse(value['scores_recomputed'])

    def test_changed_source_refused(self):
        with patch.object(score,'SOURCE_SHA','0'*64),self.assertRaisesRegex(ValueError,'source changed'):score.build()


if __name__=='__main__':unittest.main()
