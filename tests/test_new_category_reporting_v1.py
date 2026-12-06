from copy import deepcopy
from collections import Counter
import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from benchmark.partner_beta import new_category_reporting_v1 as report,new_category_analysis_v1 as analysis,new_category_pilot_v1 as p
from tests.test_new_category_pilot_v1 import mock_snapshot

# This fixture exists only in memory for behavior tests; never a paid receipt.
def memory_fixture():
    v=mock_snapshot({1});states=Counter(r['state'] for r in v['records'])
    v.update(state='closed',simulation_only=False,final_verification=True,result_equality=True,source_identity_preserved=True,
        material_sha256=p.SOURCE_SHA,planned_calls=24,planned_tasks=24,
        counts={k:states[k] for k in ('unsent','intent','dispatched','captured','accepted','rejected','unknown','not_dispatched','skipped')},
        budget={'inherited_holds_usd':'60.42','unit_retained_usd':'3','total_retained_usd':'63.42','available_usd':'36.58',
            'old_holds_released':False,'invoice_verified':False,'old_unknown_resolved':False},
        historical_preservation={'accepted_category_reviews':15,'attempted_category_reviews':32,'paired_numeric_answers':5,'attempted_numeric_answers':16,'observation_only_variants':4,'ambiguous_pairs_adopted':0,'original_unknown_parent_hold_usd':'5.00'})
    v['analysis']=analysis.analyze(v)
    return v

class NewCategoryReportingTests(unittest.TestCase):
    def test_pending_replay_simulation_and_changed_counts_cannot_be_final(self):
        v=memory_fixture();report.validate(v)
        for mutate in (lambda x:x.update(state='running'),lambda x:x.update(final_verification=False),lambda x:x.update(result_equality=False),
                       lambda x:x.update(simulation_only=True),lambda x:x['counts'].update(accepted=22,rejected=1),
                       lambda x:x['analysis'].update(scored_numeric_answers=8),lambda x:x['historical_preservation'].update(paired_numeric_answers=16)):
            bad=deepcopy(v);mutate(bad)
            with self.assertRaises(ValueError):report.validate(bad)
    def test_hold_release_and_zero_imputation_rejected(self):
        v=memory_fixture()
        self.assertEqual(v['analysis']['scored_numeric_answers'],7)
        for mutate in (lambda x:x['budget'].update(unit_retained_usd='0'),lambda x:x['budget'].update(total_retained_usd='60.42'),
                       lambda x:x['budget'].update(invoice_verified=True),lambda x:x['budget'].update(old_unknown_resolved=True),
                       lambda x:x['analysis']['cases'][0].update(numeric_score=0)):
            bad=deepcopy(v);mutate(bad)
            with self.assertRaises(ValueError):report.validate(bad)
    def test_closed_panel_exports_separately_without_network_ledger_or_regrade(self):
        from benchmark.partner_beta import model_report,workflow_views
        with patch('socket.socket',side_effect=AssertionError('No network')),patch('sqlite3.connect',side_effect=AssertionError('No ledger')),patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No keys')),patch('benchmark.partner_beta.symptom_check_v4.evaluate',side_effect=AssertionError('No historical regrade')):
            v=model_report.build();c=v['current_workflow'];panel=report.build()
            self.assertEqual(c['new_category_pilot']['unit'],'new-category-pilot-v1')
            self.assertEqual(c['new_category_pilot'],panel)
            self.assertEqual(c['previous_category_pilot_budget'],panel['budget'])
            self.assertEqual(c['symptom_check']['budget']['total_retained_usd'],'60.42')
            self.assertEqual(c['cases']['scored_numeric_answers'],5)
            self.assertEqual(c['semantic_review']['counts']['ambiguous_pairs'],2)
            with tempfile.TemporaryDirectory() as d:
                out=Path(d)/'report';model_report.export(v,out)
                self.assertEqual(json.loads((out/'NEW_CATEGORY_PILOT_CLOSEOUT.json').read_text()),panel)
                self.assertEqual(json.loads((out/'NEW_CATEGORY_PILOT_ANALYSIS.json').read_text()),panel['analysis'])
                self.assertIn('separate verified closeout',workflow_views.render(c))
                self.assertIn('独立结项',workflow_views.render(c,'zh-Hans'))
