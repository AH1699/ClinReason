"""Focused current handoff verification. No execution or new measurements."""
from contextlib import ExitStack,redirect_stdout
from copy import deepcopy
import http.client,io,json,socket,sqlite3,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from benchmark import local_settings
from benchmark.partner_beta import saved_extension_live_v1 as live
from scripts import partner_beta_handoff_summary_v2 as s


class HandoffTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.guards=s.preservation();cls.inputs={k:s.p.read(s.p.ROOT/f) for k,f in s.INPUTS.items()}
        cls.proof=s.p.read(s.p.ROOT/next(iter(s.RECEIPTS)))
        cls.timing=s.p.read(s.p.ROOT/'data/audit/transport_timing_v1_verified.json')
        cls.view=s.compile_view(cls.inputs,cls.proof,cls.timing,cls.guards)
    @classmethod
    def tearDownClass(cls):assert s.preservation()==cls.guards
    def build(self,inputs):return s.compile_view(inputs,self.proof,self.timing,self.guards)

    def test_exact_scores_scopes_protocols_and_settings(self):
        v=self.view;i=self.inputs
        self.assertEqual(v['baseline']['canonical'],i['integrated']['baseline']['canonical'])
        self.assertEqual(v['previous_six']['overall'],i['previous']['slice_overall'])
        self.assertEqual(v['previous_six']['categories'],i['previous']['slice_categories'])
        self.assertEqual(v['broader']['scope'],i['expanded']['cumulative'])
        self.assertEqual(v['broader']['coverage'],i['expanded']['coverage'])
        self.assertEqual(v['protocols'],i['integrated']['protocols'])
        self.assertEqual(v['candidate_settings'],i['integrated']['model_specific_candidate_settings'])
        self.assertEqual(s.p.sha(v['judge_settings']),v['protocols']['baseline']['judge_settings_sha256'])
        self.assertEqual(v['baseline']['canonical']['headline']['point_display'],'96.65')
        self.assertEqual(v['budget']['estimated_reserved_total_usd'],'39.923258')
        self.assertEqual(v['budget']['remaining_usd'],'10.076742')

    def test_missing_coverage_readiness_and_budget_remain_explicit(self):
        v=self.view
        self.assertEqual((v['missing']['family_id'],v['missing']['language'],v['missing']['stage']),
            ('HC-MT-TRIAGE-018','zh-Hans','update'))
        self.assertIsNone(v['broader']['scope']['overall']['gemini']['point'])
        self.assertFalse(v['partner_live_tested']);self.assertFalse(v['clinical_signoff'])
        self.assertFalse(v['engineering']['timing_production_enabled'])
        self.assertEqual(v['new_provider_calls'],0);self.assertEqual(v['new_reservations_usd'],'0.000000')
        for lang in ('en','zh'):
            out=s.render(v,lang)
            for token in ('96.65','98.21','96.96','94.79','95.28','88.89','92.50','98.33','17/18','105/446',
                          '39.923258','10.076742','HC-MT-TRIAGE-018 / zh-Hans / update','2026','0.747003','1.636413'):
                self.assertIn(token,out)

    def test_receipt_source_or_ledger_drift_fails_closed(self):
        original=s.p.digest
        for target in (next(iter(s.RECEIPTS)),s.INPUTS['expanded']):
            with self.subTest(target=target),patch.object(s.p,'digest',side_effect=lambda path: '0'*64 if str(path)==str(s.p.ROOT/target) else original(path)):
                with self.assertRaises(ValueError):s.load()
        with patch.object(s.production.atomic.liability.DiskEvidence,'ledgers',return_value=[]):
            with self.assertRaises(ValueError):s.load()

    def test_active_fixture_contradictory_and_identity_states_rejected(self):
        for fault in ('active','fixture','failure','identity','settings','budget'):
            values=deepcopy(self.inputs)
            if fault=='active':values['terminal']['snapshot']['unit']['closed']=False
            elif fault=='fixture':values['expanded']['fixture_only']=True
            elif fault=='failure':values['terminal']['snapshot']['requests'][0]['failure']='contradiction'
            elif fault=='identity':values['expanded']['protocol']['candidate_model']='invented'
            elif fault=='settings':values['integrated']['model_specific_candidate_settings']['baseline']['generation']['max_completion_tokens']=1
            else:values['expanded']['cost']['remaining_usd']='50.000000'
            with self.subTest(fault=fault),self.assertRaises(ValueError):self.build(values)

    def test_unavailable_scores_or_policy_cannot_be_promoted(self):
        for fault in ('overall','triage','full','policy','tuning'):
            values=deepcopy(self.inputs);v=values['expanded']
            if fault=='overall':v['cumulative']['overall']['gemini']['point']=0
            elif fault=='triage':v['cumulative']['categories']['triage']['gemini']['point']=80
            elif fault=='full':v['full_panel']['headline']['point']=90
            elif fault=='policy':v['coverage_policy_adopted']=True
            else:v['tuning']=True
            with self.subTest(fault=fault),self.assertRaises(ValueError):self.build(values)

    def test_persisted_json_renders_both_languages_in_catalog_order(self):
        before=deepcopy(self.view)
        with tempfile.TemporaryDirectory(prefix='clinreason-handoff-v2-') as tmp:
            path=Path(tmp)/'handoff.json';path.write_text(json.dumps(before,ensure_ascii=False,sort_keys=True))
            saved=json.loads(path.read_text())
            for lang in ('en','zh'):
                output=s.render(saved,lang);self.assertEqual(output,s.render(before,lang))
                indices=[output.index('| '+s.report.prior.display.TOPICS[c][int(lang=='zh')]+' |') for c in s.report.CATEGORY_ORDER]
                self.assertEqual(indices,sorted(indices))
        self.assertEqual(self.view,before)

    def test_actual_load_has_zero_key_network_provider_enrollment_callbacks(self):
        mocks=[]
        with ExitStack() as stack:
            for obj,name in ((socket,'socket'),(socket,'create_connection'),(http.client,'HTTPSConnection'),
                             (sqlite3,'connect'),(local_settings,'read_setting'),(s.report.e,'secure_credential')):
                mocks.append(stack.enter_context(patch.object(obj,name,side_effect=AssertionError('Forbidden offline callback'))))
            for name in ('prepare','seal','preflight','configure','run'):
                mocks.append(stack.enter_context(patch.object(live,name,side_effect=AssertionError('No enrollment/execution'))))
            self.assertEqual(s.load(),self.view)
        self.assertTrue(all(m.call_count==0 for m in mocks))

    def test_cli_uses_same_builder_and_renderer(self):
        for lang in ('en','zh','json'):
            out=io.StringIO()
            with patch.object(s,'load',return_value=self.view) as loader,redirect_stdout(out):s.main(['--language',lang])
            loader.assert_called_once_with()
            if lang=='json':self.assertEqual(json.loads(out.getvalue()),self.view)
            else:self.assertEqual(out.getvalue(),s.render(self.view,lang))

    def test_tampered_display_and_invalid_language_are_rejected(self):
        view=deepcopy(self.view);view['baseline']['canonical']['headline']['point_display']='80.00'
        with self.assertRaises(ValueError):s.render(view)
        with self.assertRaises(ValueError):s.render(self.view,'invalid')


if __name__=='__main__':unittest.main()
