"""Finite read-only discovery acceptance, no old suite or project runtime imports."""
from contextlib import redirect_stdout, redirect_stderr
import hashlib
import io
import json
from pathlib import Path
import re
import unittest
from unittest.mock import patch

M = VIEW = PINS = PAGE = None
CLI_CAPTURE = None
NEGATIVES = []


class BetaEntryTests(unittest.TestCase):
    def test_01_saved_links_and_authority(self):
        for name,digest in M.RECEIPTS.items():
            self.assertEqual(hashlib.sha256((M.ROOT/name).read_bytes()).hexdigest(),digest)
        for p in VIEW['links'].values(): self.assertTrue(Path(p).is_file())
        report=json.loads((M.ROOT/'reports/score_gap_v2/verification.json').read_bytes())
        for name in ('MEASURED_EN.md','MEASURED_ZH.md','measured.json'):
            self.assertEqual(hashlib.sha256((M.ROOT/'reports/score_gap_v2'/name).read_bytes()).hexdigest(),report['artifact_sha256'][name])

    def test_02_missingness(self):
        v=VIEW['domains']['saved_measured']; c=v['counts']
        self.assertEqual((c['planned_conversations'],c['gemini_complete'],c['baseline_complete']),(18,17,18))
        self.assertEqual((c['planned_criterion_positions'],c['gemini_accepted_criteria'],c['missing_criterion_positions']),(108,105,3))
        self.assertEqual(v['unavailable_update']['reason'],'original_post_response_time_guard_rejection')
        self.assertEqual(v['unavailable_update']['language'],'zh-Hans')
        self.assertIsNone(v['overall']['gemini']['point'])
        self.assertIsNone(v['categories']['triage']['gemini']['point'])
        self.assertFalse(v['missing_is_zero'])

    def test_03_model_conditions(self):
        v=VIEW['domains']['saved_measured']
        self.assertEqual(v['models'],{'baseline':'MiniMax-M3.1-Flash','candidate':'gemini-3.5-flash-lite','judge':'gemini-3.8-flash'})
        self.assertFalse(v['candidate_settings_identical']); self.assertFalse(v['eligible_ranking'])
        self.assertIn('design_only',v['compatibility']); self.assertIsNone(v['same_provider_bias_measured'])
        self.assertFalse(v['clinical_validation']); self.assertFalse(v['bilingual_signoff'])

    def test_04_prospective_policy(self):
        v=VIEW['domains']['prospective_adopted_policy']; policy=v['policy']
        self.assertEqual(policy['version'],'future-coverage-90-v1')
        self.assertTrue(policy['adopted_for_future_runs']); self.assertFalse(policy['historical_activation'])
        self.assertEqual(policy['threshold'],{'numerator':9,'denominator':10,'rounding':'ceiling'})
        self.assertFalse(v['applied_to_saved_comparison']); self.assertFalse(v['execution_authority'])

    def test_05_demo_separate(self):
        v=VIEW['domains']['synthetic_demonstration']
        self.assertFalse(v['measured_performance']); self.assertFalse(v['feeds_scorer'])
        self.assertEqual((v['pairs'],v['examples']),(14,24))
        for key in ('english','chinese','verification'): self.assertTrue(Path(v[key]).is_file())

    def test_06_recorded_budget(self):
        v=VIEW['recorded_budget']
        self.assertEqual(v['observed_at'],'2026-11-10T03:28:26.806922+00:00')
        self.assertEqual((v['estimated_reserved_usd'],v['remaining_usd'],v['same_cap_usd']),('39.923258','10.076742','50.000000'))
        for k in ('fresh','spending_permission','invoice_verified','provider_balance_verified'): self.assertFalse(v[k])
        self.assertTrue(v['original_five_dollar_hold_retained']); self.assertTrue(v['all_holds_retained'])
        self.assertIn('checkpoint',VIEW['historical_checkpoint_warning'])

    def test_07_production_closed(self):
        v=VIEW['production']
        self.assertEqual(v['activation'],'closed'); self.assertFalse(v['spending_permission'])
        self.assertEqual(len(v['prerequisites']),5)
        self.assertIn('complete history',' '.join(v['prerequisites']))
        self.assertIn('outside the existing',' '.join(v['prerequisites']))
        with self.assertRaises(ValueError): M._empty_catalogue(b'_X=MappingProxyType({"run": 1})',('_X',))
        self.assertTrue(VIEW['read_only']); self.assertFalse(VIEW['partner_api_required'])

    def test_08_entry_page(self):
        targets=re.findall(r'\]\(([^)]+)\)',PAGE)
        self.assertGreaterEqual(len(targets),12)
        for target in targets:
            self.assertFalse(Path(target).is_absolute())
            self.assertTrue((M.ROOT/target).is_file(),target)
        for phrase in ('2026-11-10T03:28:26.806922+00:00','39.923258','10.076742','same $50',
                       'three unavailable positions','post-response timing','numeric_comparison_eligible=false',
                       'prospective coverage','Synthetic demonstration','Production execution remains closed',
                       '中文使用说明','不能补零'):
            self.assertIn(phrase,PAGE)

    def test_09_public_command(self):
        global CLI_CAPTURE
        out,err=io.StringIO(),io.StringIO()
        with redirect_stdout(out),redirect_stderr(err): result=M.main([])
        self.assertEqual(result,0); self.assertEqual(err.getvalue(),'')
        CLI_CAPTURE=out.getvalue()
        self.assertEqual(json.loads(CLI_CAPTURE),VIEW)

    def test_10_missing_modified_evidence(self):
        original=Path.read_bytes
        names=[
            ('reports/score_gap_v2/verification.json','missing'),
            ('reports/score_gap_v2/measured.json','modified'),
            ('data/audit/coverage_policy_v1_verified.json','modified'),
            ('reports/offline_component_contrasts_v1/verification.json','modified'),
            ('data/audit/s54_s57_format_mapping_v1_verified.json','modified'),
            ('benchmark/partner_beta/shared_operator_v1.py','modified')]
        for name,mode in names:
            target=M.ROOT/name
            def fake(path):
                if path==target:
                    if mode=='missing': raise FileNotFoundError('Synthetic negative')
                    return original(path)+b'\n'
                return original(path)
            out,err=io.StringIO(),io.StringIO()
            with patch.object(Path,'read_bytes',fake),redirect_stdout(out),redirect_stderr(err): result=M.main([])
            self.assertEqual(result,2); self.assertEqual(out.getvalue(),'')
            self.assertIn('failed verification',err.getvalue())
            NEGATIVES.append({'case':name,'mode':mode,'denied':True})

    def test_11_caller_inputs(self):
        for args in (['--input','arbitrary.json'],['--root','/tmp'],['--allow-live'],['run'],['--budget','50']):
            out,err=io.StringIO(),io.StringIO()
            with redirect_stdout(out),redirect_stderr(err):
                with self.assertRaises(SystemExit) as result: M.main(args)
            self.assertEqual(result.exception.code,2); self.assertEqual(out.getvalue(),'')
            NEGATIVES.append({'case':' '.join(args),'denied':True})

    def test_12_preservation(self):
        for name,expected in PINS.items():
            self.assertEqual(hashlib.sha256((M.ROOT/name).read_bytes()).hexdigest(),expected,name)
        self.assertEqual(VIEW['new_calls'],0); self.assertEqual(VIEW['new_cost_usd'],'0.000000')
        self.assertEqual(VIEW['new_reservations_usd'],'0.000000'); self.assertFalse(VIEW['holds_released'])
        self.assertFalse((M.ROOT/'data/audit/saved_report_readonly_diagnosis_v1_closeout.json').exists())
