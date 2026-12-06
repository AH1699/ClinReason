from pathlib import Path
import hashlib,json,tempfile,unittest
from unittest.mock import patch
from benchmark.partner_beta import workflow_views as v,model_report,score_display
from benchmark.partner_beta import finer_unsent_analysis_v1 as a

class FinerUnsentReportingTests(unittest.TestCase):
 def test_new_cap_all_holds_unknown_and_old_budget_are_explicit(self):
  x=v.build();b=x['finer_unsent']['budget'];self.assertEqual(x['finer_unsent']['unit'],'finer-unsent-v1')
  self.assertEqual(b['allowance_usd'],'100.00');self.assertEqual(b['protected_parent_unknown_hold_usd'],'5.00')
  self.assertEqual(b['inherited_holds_usd'],'49.82');self.assertFalse(b['holds_released'] or b['old_unknown_resolved'])
  from decimal import Decimal
  self.assertEqual(Decimal(b['total_retained_usd'])+Decimal(b['available_usd']),100)
  self.assertEqual(x['previous_finer_budget']['allowance_usd'],'50.00');self.assertEqual(x['previous_finer_budget']['available_usd'],'0.18')
 def test_union_preserves_historical_results_categories_and_denominators(self):
  x=model_report.build();w=x['current_workflow'];parent=w['finer_clarification'];new=w['finer_unsent'];union=new['combined']
  self.assertEqual(a.analyze(parent,new),union);self.assertEqual(union['original_planned'],32)
  self.assertEqual(union['union_results'][:21],parent['results'][:21]);self.assertEqual(union['union_results'][20]['state'],'unknown')
  self.assertEqual(w['cases']['scored_numeric_answers'],5);self.assertEqual(w['cases']['observation_only_variants'],4)
  old=json.loads((model_report.ROOT/'reports/model_comparison_beta_v1/report.json').read_text())
  self.assertEqual(x['model_profiles'],old['model_profiles']);self.assertNotIn('finer_unsent',score_display.project(x))
 def test_export_offline_no_authority_or_keys_and_manifest_binding(self):
  with patch('socket.socket',side_effect=AssertionError('No network')),patch('sqlite3.connect',side_effect=AssertionError('No ledger')),patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No keys')):
   x=model_report.build()
   with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)/'report';m=model_report.export(x,d)
    for n in ('FINER_UNSENT_CLOSEOUT.json','FINER_UNSENT_COMBINED_ANALYSIS.json','FINER_UNSENT_MATERIAL.json'):
     self.assertEqual(hashlib.sha256((d/n).read_bytes()).hexdigest(),m['files'][n])
   for lang in ('en','zh-Hans'):
    text=v.render(x['current_workflow'],lang);self.assertIn('51.82',text);self.assertIn('48.18',text)
