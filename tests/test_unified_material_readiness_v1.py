from unittest.mock import patch
import unittest
from benchmark.partner_beta import unified_material_readiness_v1 as m


class UnifiedMaterialReadinessTests(unittest.TestCase):
    def test_twenty_entries_are_not_twenty_numeric_anchors(self):
        v=m.inventory();self.assertEqual(v['finer_source_modes'],{'proposed_five_levels':5,'unresolved':15})
        self.assertEqual(sum(r['five_descriptions_present'] for r in v['finer_rows']),5)
        self.assertEqual(v['category_source_modes'],{'binary_only':4,'gate_only':1,'coarse_only':5,'five_band_proposal':1})
        self.assertEqual(v['new_anchor_adoptions'],0);self.assertFalse(v['fully_ready_six_group_measurement'])
    def test_real_answers_compile_without_network_or_any_new_grades(self):
        with patch('socket.socket',side_effect=AssertionError('No provider')),patch('sqlite3.connect',side_effect=AssertionError('No ledger')):
            v=m.rehearsal()
        self.assertEqual((v['saved_answers'],v['compiled_packets'],v['provider_requests'],v['new_grades']),(4,8,0,0))
        self.assertEqual({x['candidate_model'] for x in v['models']},{'gemini-4-argon','MiniMax-M3.1-Flash'})
        self.assertTrue(all(r['live_admission'] is False and r['projection']['result']['eligible_overall'] is None for r in v['models']))
