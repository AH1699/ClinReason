from copy import deepcopy
from unittest.mock import patch
import unittest
from benchmark.partner_beta import unified_saved_compatibility_v1 as u


class UnifiedSavedCompatibilityTests(unittest.TestCase):
    def test_real_saved_answers_are_verified_without_converting_old_alpha_scores(self):
        with patch('socket.socket',side_effect=AssertionError('Offline')),patch('sqlite3.connect',side_effect=AssertionError('Saved projection only')):
            v=u.build()
        self.assertEqual((v['saved_answers_checked'],v['planned_reviews'],v['accepted_reviews'],v['rejected_reviews']),(8,16,15,1))
        self.assertEqual(v['numeric_unified_compatible_reviews'],0)
        self.assertEqual(v['anchor_inventory']['criteria'],20)
        self.assertEqual(v['anchor_inventory']['anchorability_counts'],{'proposed_five_levels':5,'unresolved':15})
        self.assertFalse(v['anchor_inventory']['all_entries_are_scoring_ready'])
        self.assertEqual(v['preserved_category_anchor_proposal']['criteria'],11)
        self.assertEqual(v['preserved_category_anchor_proposal']['adopted_criteria'],0)
        self.assertEqual(v['preserved_category_anchor_proposal']['boundary_modes']['five_band_proposal'],1)
        self.assertTrue(all(r['new_score'] is None and r['compatible_as_saved_answer_source'] for r in v['candidate_answers']))
        self.assertEqual(len({r['answer_sha256'] for r in v['candidate_answers']}),8)
    def test_changed_answer_or_protocol_is_not_compatible(self):
        base=u.saved.build()
        for mutate in (lambda x:x['records'][0]['result']['data'].update(answer='different'),
                       lambda x:x['records'][1].update(payload_sha256='0'*64)):
            v=deepcopy(base);mutate(v)
            with patch.object(u.saved,'build',return_value=v),self.assertRaises(ValueError):u.build()
