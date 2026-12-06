import json,hashlib,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from benchmark.partner_beta import workflow_views as v,model_report
from benchmark.partner_beta.mixed_finer_analysis_v1 import analyze

class MixedFinerReportingTests(unittest.TestCase):
 def test_verified_counts_source_analysis_and_current_holds(self):
  x=v.build();m=x['mixed_finer'];self.assertEqual(m['analysis'],analyze(m));self.assertEqual(m['unit'],'mixed-finer-v1')
  self.assertEqual(m['counts']['accepted'],20);self.assertEqual(m['analysis']['numeric_grades'],20)
  self.assertEqual(m['analysis']['judge_pair_counts'],{'matching':10});self.assertEqual(m['analysis']['boundary_counts'],{'ordered':8})
  self.assertEqual(m['budget']['total_retained_usd'],'55.02');self.assertEqual(m['budget']['available_usd'],'44.98')
  self.assertEqual(m['budget']['protected_parent_unknown_hold_usd'],'5.00');self.assertFalse(m['budget']['holds_released'])
  self.assertEqual(x['cases']['scored_numeric_answers'],5);self.assertEqual(x['cases']['observation_only_variants'],4)
 def test_saved_model_ceiling_separate_from_authored_controls(self):
  m=v.build()['mixed_finer'];pairs=m['analysis']['judge_pairs']
  saved=[x for x in pairs if x['origin']=='saved_model_answer'];self.assertEqual(len(saved),4)
  self.assertTrue(all(x['grades']==[4,4] and x['authored_hypothesis'] is None for x in saved))
  self.assertTrue(all(all(x['matches_authored_hypothesis']) for x in pairs if x['origin']=='authored_boundary'))
  self.assertIsNone(m['analysis']['overall_score']);self.assertIsNone(m['analysis']['category_score'])
 def test_export_is_offline_and_preserves_interpretation_note(self):
  with patch('socket.socket',side_effect=AssertionError('No network')),patch('sqlite3.connect',side_effect=AssertionError('No authority')):
   value=model_report.build()
   with tempfile.TemporaryDirectory() as d:
    path=Path(d)/'report';manifest=model_report.export(value,path)
    for name in ('MIXED_FINER_CLOSEOUT.json','MIXED_FINER_MATERIAL.json','MIXED_FINER_INTERPRETATION.md','CATEGORY_SPAN_CONTRACT.json'):
     self.assertEqual(hashlib.sha256((path/name).read_bytes()).hexdigest(),manifest['files'][name])
    self.assertIn('warning-only', (path/'MIXED_FINER_INTERPRETATION.md').read_text())
    self.assertFalse(json.loads((path/'CATEGORY_SPAN_CONTRACT.json').read_text())['rubric_changed'])
