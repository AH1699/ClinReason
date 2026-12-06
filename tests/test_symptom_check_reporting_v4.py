from decimal import Decimal
import hashlib, json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from benchmark.partner_beta import workflow_views as v, model_report, symptom_check_panel_v4 as p
from benchmark.partner_beta.symptom_panel_analysis_v1 import analyze

class SymptomCheckReportingTests(unittest.TestCase):
    def test_bound_analysis_all_denominators_and_historical_coverage(self):
        x=v.build();c=x['symptom_check'];self.assertEqual(c['analysis'],analyze(c,c['observations']))
        self.assertEqual(c['unit'],'symptom-check-v4')
        self.assertEqual(sum(c['counts'].values()),16)
        self.assertEqual(c['analysis']['numeric']+c['analysis']['missing_or_unresolved'],16)
        self.assertEqual(sum(s['planned'] for s in c['analysis']['slices']),16)
        self.assertEqual((x['cases']['scored_numeric_answers'],x['cases']['observation_only_variants']),(5,4))
        self.assertEqual(x['contract_boundary']['analysis']['warning_comparisons'][0]['grades_warning_then_question'],[4,4])
        self.assertTrue(all(r['interpretation_review_required'] for r in c['analysis']['rows'] if r['condition']=='ambiguous'))
    def test_evidence_recomputes_without_historical_regrade(self):
        c=v.checked_view('symptom_check')
        for obs in c['observations']:
            if obs['review'] is None:continue
            s=p.sample(obs['sample_id']);review=dict(obs['review']);bases=review.pop('evidence_bases')
            grade=p.anchors.evaluate(s['criterion_id'],s['language'],s['answer']['text'],review,bases)
            self.assertEqual(grade,obs['component_result'])
            if grade['ambiguity_features']:self.assertIsNone(grade['level'])
    def test_saved_v4_budget_keeps_every_prior_hold(self):
        x=v.build();b=x['symptom_check']['budget'];self.assertEqual(b,x['previous_symptom_budget'])
        self.assertEqual(b['inherited_holds_usd'],'57.82');self.assertEqual(b['protected_parent_unknown_hold_usd'],'5.00')
        self.assertEqual(Decimal(b['total_retained_usd'])+Decimal(b['available_usd']),100)
        self.assertEqual(Decimal(b['total_retained_usd']),Decimal('57.82')+Decimal(b['new_hold_usd']))
        self.assertFalse(b['holds_released'] or b['old_unknown_resolved'])
    def test_portable_exports_without_network_keys_or_ledger(self):
        with patch('socket.socket',side_effect=AssertionError('No network')),patch('sqlite3.connect',side_effect=AssertionError('No ledger')),patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No credentials')):
            value=model_report.build()
            with tempfile.TemporaryDirectory() as d:
                path=Path(d)/'report';m=model_report.export(value,path)
                for name in ('SYMPTOM_CHECK_V4_CLOSEOUT.json','SYMPTOM_CHECK_V4_MATERIAL.json','SYMPTOM_CHECK_V4_READOUT.md'):
                    self.assertEqual(hashlib.sha256((path/name).read_bytes()).hexdigest(),m['files'][name])
                cat=json.loads((path/'CATEGORY_SPAN_CONTRACT.json').read_text())
                self.assertEqual(cat['observed_provider_reliability']['planned'],4)
                self.assertEqual(cat['historical_repairs'],0)
