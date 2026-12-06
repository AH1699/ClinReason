import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from benchmark.partner_beta import model_report


class UnifiedCollectorReportingTests(unittest.TestCase):
    def test_export_separates_authored_vectors_real_unscored_answers_and_prior_results(self):
        with (patch('socket.socket',side_effect=AssertionError('No provider')),patch('sqlite3.connect',side_effect=AssertionError('No ledger')),
              patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No keys'))):
            v=model_report.build();w=v['current_workflow']
            self.assertEqual(w['previous_closed_unit_id'],'beta-readiness-v1')
            self.assertEqual(w['previous_grant_registration']['available_usd'],'100.00')
            self.assertEqual(w['previous_unified_closed_unit_id'],'unified-five-level-native-v1')
            self.assertEqual(w['previous_nonce_closed_unit_id'],'unified-natural-native-v1')
            self.assertEqual(w['previous_draft_review_closed_unit_id'],'unified-nonce-native-v1')
            self.assertEqual(w['previous_draft_continuation_closed_unit_id'],'unified-draft-review-v1')
            self.assertEqual(w['latest_closed_unit_id'],'unified-draft-continuation-v2')
            self.assertEqual(w['previous_unified_closed_budget']['available_usd'],'97.50')
            self.assertEqual(w['previous_nonce_budget']['available_usd'],'92.50')
            self.assertEqual(w['previous_draft_review_budget']['available_usd'],'91.50')
            self.assertEqual(w['previous_draft_continuation_budget']['available_usd'],'90.50')
            self.assertEqual(w['current_budget']['available_usd'],'89.50')
            self.assertEqual(w['previous_unified_closed_budget']['combined_retained_exposure_usd'],'151.173258')
            self.assertEqual(w['previous_nonce_budget']['combined_retained_exposure_usd'],'156.173258')
            self.assertEqual(w['previous_draft_review_budget']['combined_retained_exposure_usd'],'157.173258')
            self.assertEqual(w['previous_draft_continuation_budget']['combined_retained_exposure_usd'],'158.173258')
            self.assertEqual(w['current_budget']['combined_retained_exposure_usd'],'159.173258')
            self.assertTrue(w['current_budget']['paid_runner_installed'])
            self.assertFalse(w['previous_grant_registration']['paid_runner_installed'])
            self.assertEqual(w['unified_material_readiness']['anchor_inventory']['finer_source_modes']['unresolved'],15)
            self.assertEqual(w['unified_material_readiness']['real_saved_answer_rehearsal']['new_grades'],0)
            self.assertFalse(w['unified_collector_example']['replay']['result']['measured_model_performance'])
            self.assertEqual(w['cases']['scored_numeric_answers'],5)
            with tempfile.TemporaryDirectory() as d:
                out=Path(d)/'report';model_report.export(v,out)
                self.assertEqual(json.loads((out/'UNIFIED_MATERIAL_READINESS.json').read_text()),w['unified_material_readiness'])
                self.assertEqual(json.loads((out/'UNIFIED_COLLECTOR_EXAMPLE.json').read_text()),w['unified_collector_example'])
