from decimal import Decimal
import hashlib,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from benchmark.partner_beta import workflow_views as v,model_report
from benchmark.partner_beta.contract_boundary_analysis_v1 import analyze

class ContractBoundaryReportingTests(unittest.TestCase):
 def test_exact_analysis_denominators_and_preserved_coverage(self):
  x=v.build();c=x['contract_boundary'];self.assertEqual(c['analysis'],analyze(c,c['observations']))
  self.assertEqual(c['unit'],'contract-boundary-v1');self.assertEqual(c['planned'],16)
  self.assertEqual(sum(c['counts'].values()),16);self.assertEqual(c['analysis']['category_planned'],4);self.assertEqual(c['analysis']['finer_planned'],12)
  self.assertEqual(x['cases']['scored_numeric_answers'],5);self.assertEqual(x['cases']['observation_only_variants'],4)
  self.assertIsNone(c['analysis']['category_score']);self.assertIsNone(c['analysis']['overall_score'])
 def test_prior_holds_and_current_budget(self):
  x=v.build();b=x['contract_boundary']['budget'];self.assertEqual(b,x['previous_contract_boundary_budget'])
  self.assertEqual(b['inherited_holds_usd'],'55.02');self.assertEqual(b['protected_parent_unknown_hold_usd'],'5.00')
  self.assertFalse(b['holds_released'] or b['old_unknown_resolved']);self.assertEqual(Decimal(b['total_retained_usd'])+Decimal(b['available_usd']),100)
  self.assertEqual(x['mixed_finer']['budget']['total_retained_usd'],'55.02')
 def test_exports_without_provider_or_ledger_and_no_model_attribution(self):
  with patch('socket.socket',side_effect=AssertionError('No network')),patch('sqlite3.connect',side_effect=AssertionError('No authority')):
   value=model_report.build()
   with tempfile.TemporaryDirectory() as d:
    path=Path(d)/'report';m=model_report.export(value,path)
    for name in ('CONTRACT_BOUNDARY_CLOSEOUT.json','CONTRACT_BOUNDARY_MATERIAL.json','CONTRACT_BOUNDARY_READOUT.md'):
     self.assertEqual(hashlib.sha256((path/name).read_bytes()).hexdigest(),m['files'][name])
    c=json.loads((path/'CONTRACT_BOUNDARY_CLOSEOUT.json').read_text())
    self.assertTrue(all(x['candidate_model'] is None for x in c['analysis']['category_probes']))
    self.assertTrue(all(x['warning_gold_level'] is None for x in c['analysis']['warning_comparisons']))
