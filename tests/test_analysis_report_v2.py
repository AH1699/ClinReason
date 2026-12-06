"""Finite offline integration regressions; no simulations, provider or ledger writes."""
from contextlib import ExitStack,redirect_stdout
from copy import deepcopy
from fractions import Fraction
import io
import json
import unittest
from unittest.mock import patch

from scripts import analysis_report_v2 as cli
a=cli.a


class IntegratedAnalysisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before=a.preservation()
        # One fresh actual local replay, not a mocked measured result.
        with ExitStack() as stack:
            for target in ('socket.socket','http.client.HTTPSConnection','benchmark.local_settings.read_setting'):
                stack.enter_context(patch(target,side_effect=AssertionError('No provider or credential access')))
            cls.report=a.build()
        cls.baseline=a.old.build_saved()
        cls.view=a.r.read(a.r.ROOT/a.READOUT)

    def compile_bad(self,change,which='view'):
        baseline,view,guards=deepcopy(self.baseline),deepcopy(self.view),deepcopy(self.before)
        change({'baseline':baseline,'view':view,'guards':guards}[which])
        with self.assertRaises((ValueError,KeyError,TypeError)):
            a._compile(baseline,view,guards)

    def test_original_full_baseline_is_unchanged(self):
        self.assertEqual(self.report['baseline']['canonical'],self.baseline['canonical'])
        self.assertEqual(self.report['baseline']['case_inventory'],self.baseline['case_inventory'])
        self.assertEqual(self.report['baseline']['canonical']['headline']['point_display'],'96.65')
        expected={'triage':'98.21','medication_safety':'96.96','clinical_reasoning':'94.79'}
        self.assertEqual({k:v['bilingual']['point_display'] for k,v in self.report['baseline']['canonical']['categories'].items()},expected)

    def test_denominators_are_not_merged(self):
        m=self.report['matched']; b=self.report['baseline']
        self.assertEqual((b['planned_conversations'],b['planned_criterion_language_units']),(68,446))
        self.assertEqual((m['coverage']['families'],m['coverage']['complete_conversations']),(3,6))
        self.assertIsNone(m['full_panel_scorecard']['headline']['point'])
        self.assertEqual(m['full_panel_scorecard']['headline']['missing_cells'],62)
        self.assertEqual(m['mapping']['coverage']['valid'],36)
        self.assertEqual(m['mapping']['coverage']['missing_judgments'],410)

    def test_exact_matched_arithmetic_and_topics(self):
        m=self.report['matched']
        self.assertEqual(m['overall']['new']['point_exact'],{'numerator':'53333','denominator':'600'})
        self.assertEqual(m['overall']['baseline']['point_exact'],{'numerator':'28583','denominator':'300'})
        self.assertEqual({cat:(x['baseline']['point_display'],x['new']['point_display']) for cat,x in m['categories'].items()},
            {'medication_safety':('97.50','90.00'),'clinical_reasoning':('88.33','94.17'),'triage':('100.00','82.50')})
        self.assertEqual(m['records'],self.view['slice_records'])

    def test_baseline_slice_membership_and_exact_original_scores(self):
        by={(x['family_id'],x['language']):x for x in self.baseline['case_inventory']}
        for item in self.report['matched']['records']:
            base=by[item['family_id'],item['language']]['score']
            self.assertEqual({k:item['baseline_v2_score'][k] for k in base},base)
        self.compile_bad(lambda v:v['slice_records'].append(deepcopy(v['slice_records'][0])))

    def test_candidate_specific_settings_not_identical_protocol_preserved(self):
        d=self.report
        self.assertEqual(d['protocols']['baseline'],self.baseline['protocol'])
        self.assertEqual(d['protocols']['matched_candidate'],self.view['protocol'])
        self.assertNotEqual(d['model_specific_candidate_settings']['baseline'],d['model_specific_candidate_settings']['matched_candidate'])
        self.assertEqual(d['frozen_design_conditions'],self.view['comparison_conditions'])
        self.assertFalse(d['frozen_design_conditions']['numeric_comparison_eligible'])
        self.assertTrue(d['matched']['paired_evidence_status']['complete_slice_measured_comparison_available'])

    def test_english_and_chinese_reconcile_old_claims(self):
        for lang in ('en','zh'):
            text=a.render(self.report,lang)
            for value in ('96.65','95.28','88.89','97.50','90.00','94.17','82.50','37.923258','12.076742'):
                self.assertIn(value,text)
            self.assertNotIn('28.823258',text);self.assertNotIn('21.176742',text)
            self.assertNotIn('There is only one complete same-protocol measured reference',text)
            self.assertNotIn('当前只有一份完整同协议实测参考',text)
            self.assertIn('Gemini 3.8 Flash',text)
            for name in ('MEDSAFE-015','REASON-019','TRIAGE-024','en','zh-Hans'):
                self.assertIn(name,text)
            self.assertIn(']('+str(a.r.ROOT/a.RECEIPT)+')',text)
            self.assertIn(']('+str(a.r.ROOT/a.READOUT)+')',text)
        self.assertIn('unavailable, not zero',a.render(self.report))
        self.assertIn('全量总分仍不可用，不是零分',a.render(self.report,'zh'))

    def test_canonical_json_persistence_keeps_en_zh_display_identical(self):
        persisted=json.loads(json.dumps(self.report,ensure_ascii=False,sort_keys=True))
        self.assertEqual(persisted,self.report)
        before=deepcopy(self.report)
        for lang in ('en','zh'):
            self.assertEqual(a.render(self.report,lang),a.render(persisted,lang))
        self.assertEqual(self.report,before)

    def test_possible_judging_bias_not_established(self):
        self.assertIsNone(self.report['same_provider_judging']['measured_bias'])
        self.assertFalse(self.report['same_provider_judging']['advantage_established'])
        self.assertIn('judge for BOTH candidates',a.render(self.report))
        self.assertIn('不是已经测得偏倚',a.render(self.report,'zh'))
        self.assertFalse(self.report['expert_review_blocks_engineering_beta'])

    def test_fixture_historical_and_protocol_inputs_refused(self):
        for key,value in (('fixture_only',True),('historical_s99_used_as_v2',True),('measured_model_scores',False)):
            with self.subTest(key=key):self.compile_bad(lambda v:v.update({key:value}))
        self.compile_bad(lambda b:b.update(fixture_only=True),'baseline')
        self.compile_bad(lambda v:v['protocol'].update(version='old-S99'))

    def test_settings_source_and_baseline_tamper_refused(self):
        for key in ('candidate_settings_sha256','judge_settings_sha256','scorer_sha256'):
            with self.subTest(key=key):self.compile_bad(lambda v:v['protocol'].update({key:'0'*64}))
        self.compile_bad(lambda v:v['comparison_conditions'].update(source_sha256='0'*64))
        self.compile_bad(lambda v:v['slice_records'][0]['baseline_v2_score'].update(point_score=1))

    def test_receipt_source_and_capture_file_tamper_fail_before_replay(self):
        targets=[a.RECEIPT,a.READOUT,'config/saved_answer_import_v1_sources.json',
                 next(iter(self.before['ledger_sha256']))]
        target_capture=next(x for x in self.before['file_sha256'] if x.endswith('raw.bin'))
        targets.append(target_capture)
        digest=a.r.digest
        for target in targets:
            with self.subTest(path=target),patch.object(a.r,'digest',side_effect=lambda p: '0'*64 if str(p)==str(a.r.ROOT/target) else digest(p)),patch.object(a,'_replay',side_effect=AssertionError('Must reject before replay')):
                with self.assertRaises(ValueError):a.build()

    def test_incomplete_or_unaccepted_evidence_cannot_render_complete(self):
        self.compile_bad(lambda v:v.update(terminal_reason='boundary_or_transport_stop'))
        for state in ('unknown','rejected','unreached','not_sent'):
            with self.subTest(state=state):
                self.compile_bad(lambda v:v['execution_counts'].update({state:1,'accepted':11}))
        self.compile_bad(lambda v:v['paired_evidence_status'].update(complete_pairs=5))
        self.compile_bad(lambda v:v['stage_safety'][0].update(state='unknown'))
        self.compile_bad(lambda v:v['stage_safety'][0]['provenance'].update(raw_sha256=None))

    def test_arithmetic_and_full_panel_fabrication_refused(self):
        self.compile_bad(lambda v:v['slice_overall']['new'].update(point_display='80.00'))
        self.compile_bad(lambda v:v['slice_records'][0]['new_v2_score'].update(point_score=80))
        self.compile_bad(lambda v:v['new_full_panel_scorecard']['headline'].update(point=0))
        self.compile_bad(lambda v:v.update(coverage_cutoff_adopted=True))

    def test_current_finances_no_child_double_count_or_hold_release(self):
        c=self.report['current_finances']
        self.assertEqual((c['estimated_reserved_total_usd'],c['remaining_usd']),('37.923258','12.076742'))
        self.assertEqual(c['new_cushioned_estimate_usd'],'0.747003')
        self.assertEqual(c['unit_outer_retained_usd'],'2.000000')
        self.assertFalse(c['child_counted_twice']);self.assertFalse(c['historical_holds_released'])
        self.assertEqual(self.report['historical_baseline_receipt_budget_not_current'],self.baseline['budget'])
        self.compile_bad(lambda v:v['budget'].update(estimated_reserved_total_usd='35.923258'))

    def test_new_ledger_rejects_stale_financial_status(self):
        original=a.history.DiskHistory.ledgers
        with patch.object(a.history.DiskHistory,'ledgers',lambda self:list(original(self))+['work/unexpected.sqlite']):
            with self.assertRaisesRegex(ValueError,'stale current finances'):a.preservation()

    def test_safety_review_mapping_missing_and_interval_distinctions(self):
        b=self.report['baseline'];m=self.report['matched']
        self.assertEqual(b['stage_safety'],self.baseline['stage_safety'])
        self.assertEqual(m['mapping'],self.view['mapping_diagnostic'])
        self.assertEqual(len(m['criterion_evidence']),446)
        self.assertTrue(all(x['evidence'].get('raw_sha256') for x in m['stage_safety']))
        self.assertFalse(self.report['clinical_validation']);self.assertFalse(self.report['bilingual_signoff'])
        self.assertEqual(self.report['partial_policy'],'unselected');self.assertIsNone(self.report['ranking'])
        prior=a.r.read(a.r.ROOT/'data/audit/coverage_sensitivity_v1_readout.json')
        score=prior['mechanical_examples']['interval_scenario']['original_source']['canonical_reference_unchanged']['headline']
        for lang in ('en','zh'):
            shown=a.old._score(score,lang=='zh')
            self.assertIn(score['scoring_interval']['lower_display'],shown)
            self.assertIn(score['scoring_interval']['upper_display'],shown)

    def test_display_has_no_raw_captures_or_credentials(self):
        text=json.dumps(self.report)
        for key in ('"raw_base64"','"api_key"','"payload"','"rationale"','"system_instruction"'):
            self.assertNotIn(key,text)
        hostile='<script>bad</script> | [x](https://evil.test)'
        self.assertNotIn(hostile,a.old.safe(hostile))

    def test_display_mutation_and_replay_mismatch_refused(self):
        bad=deepcopy(self.report);bad['matched']['overall']['new']['point_display']='80'
        with self.assertRaises(ValueError):a.render(bad)
        bad=deepcopy(self.view);bad['execution_counts']['accepted']=11
        with patch.object(a,'_replay',return_value=bad):
            with self.assertRaisesRegex(ValueError,'Replay does not equal'):a.build()

    def test_cli_languages_json_and_read_only_behavior(self):
        # Actual replay was exercised once in setup. CLI formatting is finite and
        # uses that exact authenticated output, with activity seams forbidden.
        with ExitStack() as stack:
            stack.enter_context(patch.object(a,'build',return_value=self.report))
            for target in ('socket.socket','http.client.HTTPSConnection','benchmark.local_settings.read_setting',
                           'pathlib.Path.write_text','pathlib.Path.write_bytes','sqlite3.connect'):
                stack.enter_context(patch(target,side_effect=AssertionError('CLI must only print')))
            for lang in ('en','zh','json'):
                out=io.StringIO()
                with redirect_stdout(out):cli.main(['--language',lang])
                if lang=='json':self.assertEqual(json.loads(out.getvalue()),self.report)
                else:self.assertEqual(out.getvalue(),a.render(self.report,lang))
        self.assertEqual(a.preservation(),self.before)

    def test_cli_refuses_generic_inputs_before_build(self):
        with patch.object(a,'build',side_effect=AssertionError('No caller evidence')),patch('sys.stderr',io.StringIO()):
            with self.assertRaises(SystemExit):cli.main(['--source','arbitrary.json'])

    def test_replay_subprocess_is_exact_local_read_only_command(self):
        completed=type('Result',(),{'returncode':0,'stdout':json.dumps(self.view).encode()})()
        with patch.object(a.subprocess,'run',return_value=completed) as run:
            self.assertEqual(a._replay(),self.view)
        args,kwargs=run.call_args
        self.assertEqual(args[0],[a.sys.executable,'-B','-m',a.REPLAY,'replay'])
        self.assertEqual(kwargs['cwd'],a.r.ROOT);self.assertEqual(kwargs['env']['PYTHONDONTWRITEBYTECODE'],'1')


if __name__=='__main__':unittest.main()
