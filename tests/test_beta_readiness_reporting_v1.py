from copy import deepcopy
from collections import Counter
from pathlib import Path
from unittest.mock import patch
import json,tempfile,unittest
from benchmark.partner_beta import beta_readiness_reporting_v1 as report,beta_readiness_analysis_v1 as analysis,beta_readiness_panel_v1 as p
from tests.test_beta_readiness_v1 import mock_snapshot

def fixture():
    v=mock_snapshot({0});counts=Counter(r['state'] for r in v['records']);v.update(state='closed',simulation_only=False,final_verification=True,result_equality=True,source_identity_preserved=True,material_sha256=p.SOURCE_SHA,planned_calls=28,planned_tasks=28,
      counts={k:counts[k] for k in ('unsent','intent','dispatched','captured','accepted','rejected','unknown','not_dispatched','skipped')},
      budget={'inherited_holds_usd':'63.42','unit_retained_usd':'4','total_retained_usd':'67.42','available_usd':'32.58','old_holds_released':False,'old_unknown_resolved':False,'invoice_verified':False},
      historical_preservation={'category_accepted_reviews':15,'category_attempted_reviews':32,'paired_answers':5,'attempted_answers':16,'observation_only_variants':4,'ambiguous_pairs_adopted':0,'previous_category_pilot_accepted_reviews':15,'previous_category_pilot_planned_reviews':16})
    v['analysis']=analysis.analyze(v);return v

class BetaReadinessReportingTests(unittest.TestCase):
    def test_active_simulated_or_inconsistent_closeout_cannot_be_reported_final(self):
        v=fixture();report.validate(v)
        for change in (lambda x:x.update(state='running'),lambda x:x.update(simulation_only=True),lambda x:x.update(final_verification=False),lambda x:x.update(result_equality=False),lambda x:x['counts'].update(accepted=28),lambda x:x['analysis']['rows'][0].update(level=0)):
            x=deepcopy(v);change(x)
            with self.assertRaises(ValueError):report.validate(x)
    def test_old_holds_history_and_no_numerical_bridge_are_protected(self):
        v=fixture()
        for change in (lambda x:x['budget'].update(unit_retained_usd='0'),lambda x:x['budget'].update(invoice_verified=True),lambda x:x['historical_preservation'].update(ambiguous_pairs_adopted=2),lambda x:x['analysis']['beta_uses'].update(fine_to_category_numerical_bridge='validated')):
            x=deepcopy(v);change(x)
            with self.assertRaises(ValueError):report.validate(x)
    def test_portable_exports_preserve_separate_cohorts_without_network_keys_or_ledger(self):
        from benchmark.partner_beta import model_report,workflow_views
        with patch('socket.socket',side_effect=AssertionError('No network')),patch('sqlite3.connect',side_effect=AssertionError('No ledger')),patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No keys')),patch('benchmark.partner_beta.symptom_check_v4.evaluate',side_effect=AssertionError('No old regrade')):
            v=model_report.build();c=v['current_workflow'];b=report.build()
            self.assertEqual(c['previous_closed_unit_id'],'beta-readiness-v1');self.assertEqual(c['previous_closed_run_budget'],b['budget']);self.assertEqual(c['previous_grant_registration']['available_usd'],'100.00');self.assertEqual(c['current_budget']['preceding_retained_usd'],'67.42')
            self.assertEqual(c['new_category_pilot']['budget']['total_retained_usd'],'63.42');self.assertEqual(c['symptom_check']['budget']['total_retained_usd'],'60.42');self.assertEqual(c['cases']['scored_numeric_answers'],5)
            self.assertFalse(c['evidence_semantics_proposal']['automatic_paid_followup']);self.assertIsNone(c['evidence_semantics_proposal']['new_category_score'])
            with tempfile.TemporaryDirectory() as d:
                out=Path(d)/'report';model_report.export(v,out)
                self.assertEqual(json.loads((out/'BETA_READINESS_CLOSEOUT.json').read_text()),b)
                self.assertEqual(json.loads((out/'BETA_READINESS_ANALYSIS.json').read_text()),b['analysis'])
                adopted=json.loads((out/'UNIFIED_ADOPTED_SCORING_EXAMPLE.json').read_text())
                self.assertTrue(adopted['result']['policy_adopted']);self.assertFalse(adopted['result']['measured_model_performance'])
                self.assertFalse(c['unified_scoring_proposal']['preview']['policy_adopted'])
                self.assertIn('separate closed readiness assessment',workflow_views.render(c));self.assertIn('独立结项评估',workflow_views.render(c,'zh-Hans'))
