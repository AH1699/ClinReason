"""Repeatable portable beta behavior tests; no consumed acceptance scripts."""
from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from scripts import beta
from benchmark.partner_beta import item_diagnostics as diagnostic
from benchmark.partner_beta import criterion_trace as trace


class BetaWorkflowTests(unittest.TestCase):
    def test_calibration_pre_admission_failure_preserves_budget_missingness_and_zero_dispatch(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            for name in (beta.CLOSEOUT,beta.CANONICAL_CLOSEOUT,beta.EXPOSURE_CLOSEOUT,beta.TEXT_CLOSEOUT,beta.CALIBRATION_STOP):
                path=root/name;path.parent.mkdir(parents=True,exist_ok=True)
                path.write_bytes((beta.ROOT/name).read_bytes())
            with patch.object(beta,'ROOT',root):value=beta.status()
        stopped=value['latest_calibration_attempt']
        self.assertEqual(stopped['outcome'],'activation_stopped_before_admission')
        self.assertEqual((stopped['admitted_units'],stopped['dispatched_requests'],stopped['not_dispatched']),(0,0,96))
        self.assertFalse(stopped['native_closed_run_verified'])
        self.assertEqual(stopped['new_reservation_usd'],'0.000000')
        self.assertEqual((value['budget']['estimated_reserved_usd'],value['budget']['available_usd']),('5.180000','44.820000'))
        self.assertEqual(value['historical_scores'],beta.scores.build()['historical'])
        for lang,label in [('en','stopped before admission'),('zh-Hans','准入前停止')]:
            with redirect_stdout(io.StringIO()) as output:beta.main(['status','--language',lang])
            self.assertIn(label,output.getvalue())

    def test_closed_calibration_updates_budget_without_filling_missing_scores(self):
        value=beta.status();last=value['latest_calibration_run'];e=last['execution']
        self.assertEqual((e['dispatches'],e['accepted'],e['rejected'],e['not_dispatched']),(2,1,1,94))
        self.assertEqual((e['complete_answers'],e['determinate_reviews'],e['unavailable_reviews']),(1,0,64))
        self.assertEqual((value['budget']['estimated_reserved_usd'],value['budget']['available_usd']),('36.050000','13.950000'))
        self.assertEqual(last['evidence_exit'],'inconclusive_coverage_or_semantics')
        for key in ('canonical_score','category_scores','overall_score'):self.assertIsNone(last[key])
        self.assertFalse(last['diagnosis']['interior_review_regraded'])
        self.assertEqual(value['historical_scores'],beta.scores.build()['historical'])
        self.assertEqual(value['missing_scores'],beta.scores.build()['missing_scores'])
        for lang,label in [('en','Usable answers 1/32; usable reviews 0/64'),('zh-Hans','可用回答1/32、可用评审0/64')]:
            with redirect_stdout(io.StringIO()) as out:beta.main(['status','--language',lang])
            self.assertIn(label,out.getvalue())

    def test_changed_calibration_closeout_never_falls_back_to_the_old_budget(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);path=root/beta.CLOSEOUT;path.parent.mkdir(parents=True)
            path.write_bytes((beta.ROOT/beta.CLOSEOUT).read_bytes())
            (root/beta.CALIBRATION_CLOSEOUT).write_text('{}')
            with patch.object(beta,'ROOT',root),self.assertRaisesRegex(ValueError,'Saved source hash mismatch'):
                beta.status()

    def test_changed_calibration_stop_fails_without_inventing_a_closed_result(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            for name in (beta.CLOSEOUT,beta.CALIBRATION_STOP):
                path=root/name;path.parent.mkdir(parents=True,exist_ok=True)
                path.write_bytes((beta.ROOT/name).read_bytes() if name==beta.CLOSEOUT else b'{}')
            with patch.object(beta,'ROOT',root),self.assertRaisesRegex(ValueError,'Saved source hash mismatch'):
                beta.status()

    def test_text_observations_keep_missing_zero_and_intervals_distinct(self):
        from benchmark.partner_beta import text_observation_report as display
        def row(name,review):
            return {'authored_contrast':name,'language':'en','state':'accepted' if review else 'not_dispatched','review':review}
        def review(level,interval):
            return {'component_result':{'level':level,'ordinal_interval':interval},
                    'observation_decode':{'unresolved_features':['faintness'] if level is None else []}}
        value={'execution':{'planned':4,'accepted':2,'rejected':0,'unknown':0,'not_dispatched':2},
               'reviewer':'fixture-reviewer','observations':[row('zero',review(0,[0,0])),
                   row('interval',review(None,[1,3])),row('missing-a',None),row('missing-b',None)],
               'allowance':{'new_estimated_reserved_usd':'5.180000','new_remaining_usd':'44.820000'}}
        before=deepcopy(value)
        for language in ('en','zh-Hans'):
            text=display.render(value,language)
            self.assertIn('| 0 |',text);self.assertIn('| 1–3 |',text)
            self.assertNotIn('| 2 |',text)
            self.assertIn('unavailable' if language=='en' else '不可用',text)
        self.assertEqual(value,before)

    def test_missing_observation_artifact_is_not_inferred_as_a_run_failure(self):
        with tempfile.TemporaryDirectory() as folder,patch.object(beta,'ROOT',Path(folder)),redirect_stdout(io.StringIO()):
            value=beta.main(['observations','--json'])
        self.assertFalse(value['closed_report_available']);self.assertEqual(value['provider_calls'],0)
        self.assertIsNone(value['canonical_score']);self.assertIsNone(value['category_scores'])

    def test_text_closeout_updates_budget_without_merging_observations_into_scores(self):
        original=beta.scores.build()
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            for relative in (beta.CLOSEOUT,beta.CANONICAL_CLOSEOUT,beta.EXPOSURE_CLOSEOUT,beta.TEXT_CLOSEOUT):
                path=root/relative;path.parent.mkdir(parents=True,exist_ok=True)
                path.write_bytes((beta.ROOT/relative).read_bytes())
            with patch.object(beta,'ROOT',root):value=beta.status()
        closed=beta.checked(beta.TEXT_CLOSEOUT,beta.TEXT_CLOSEOUT_SHA)
        self.assertEqual(value['budget']['estimated_reserved_usd'],closed['allowance']['new_estimated_reserved_usd'])
        self.assertFalse(value['budget']['local_ledger_matches_closed_snapshot'])
        e=value['latest_text_reviews']['execution']
        self.assertEqual(e['planned'],4)
        self.assertEqual(sum(e[k] for k in ('accepted','rejected','unknown','not_dispatched')),4)
        self.assertIsNone(value['latest_text_reviews']['canonical_score'])
        self.assertIsNone(value['latest_text_reviews']['category_scores'])
        self.assertEqual(value['historical_scores'],original['historical'])
        self.assertEqual(value['missing_scores'],original['missing_scores'])

    def test_modified_text_closeout_cannot_fall_back_to_an_older_budget(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);path=root/beta.CLOSEOUT;path.parent.mkdir(parents=True)
            path.write_bytes((beta.ROOT/beta.CLOSEOUT).read_bytes())
            (root/beta.TEXT_CLOSEOUT).write_text('{}')
            with patch.object(beta,'ROOT',root),self.assertRaisesRegex(ValueError,'Saved source hash mismatch'):
                beta.status()

    def test_portable_lane_is_explicit_and_failed_checks_return_nonzero(self):
        self.assertEqual(len(beta.PORTABLE_TEST_MODULES), 15)
        self.assertIn('tests.test_reliability_report', beta.PORTABLE_TEST_MODULES)
        self.assertTrue(all(name.startswith('tests.test_') for name in beta.PORTABLE_TEST_MODULES))
        self.assertNotIn('tests.test_held_unknown_policy', beta.PORTABLE_TEST_MODULES)
        for language in ('en', 'zh-Hans'):
            with patch.object(beta, 'run_checks', return_value={'tests_run': 1, 'success': False}), \
                 redirect_stdout(io.StringIO()) as output, self.assertRaises(SystemExit) as stopped:
                beta.main(['check', '--json', '--language', language])
            self.assertEqual(stopped.exception.code, 1)
            self.assertFalse(json.loads(output.getvalue())['success'])

    def test_portable_lane_never_reports_skipped_or_expected_failure_as_green(self):
        case=SimpleNamespace(id=lambda:'fixture.check')
        for field in ('skipped', 'expectedFailures', 'unexpectedSuccesses', 'failures', 'errors'):
            attrs={k:[] for k in ('skipped','expectedFailures','unexpectedSuccesses','failures','errors')}
            attrs[field]=[case] if field=='unexpectedSuccesses' else [(case,'fixture reason')]
            result=SimpleNamespace(testsRun=1, wasSuccessful=lambda:True, **attrs)
            with patch('unittest.defaultTestLoader.loadTestsFromNames', return_value=object()) as loader, \
                 patch('unittest.TextTestRunner') as runner:
                runner.return_value.run.return_value=result
                value=beta.run_checks()
            self.assertFalse(value['success']);loader.assert_called_once_with(beta.PORTABLE_TEST_MODULES)
            self.assertFalse(value['sealed_acceptance_tests_included'] or value['native_transaction_tests_included'])

    def test_bilingual_commands_keep_json_and_score_provenance(self):
        for command in ('status','scores','example','diagnostics','trace','report','comparisons','observations','submission-template'):
            results=[]
            for language in ('en','zh-Hans'):
                with redirect_stdout(io.StringIO()) as output:
                    value=beta.main([command,'--json','--language',language])
                self.assertEqual(json.loads(output.getvalue()),value);results.append(value)
                with redirect_stdout(io.StringIO()) as rendered:
                    beta.main([command,'--language',language])
                if command!='submission-template' and language=='zh-Hans':
                    self.assertTrue(any('\u4e00'<=c<='\u9fff' for c in rendered.getvalue()))
            self.assertEqual(results[0],results[1])

    def test_source_fidelity_example_has_no_grade_or_inferred_delivery(self):
        results=[]
        for language,label in (('en','Valid quote, wrong judgment'),('zh-Hans','引用真实，判断错误')):
            args=['example','--contrast','source_fidelity','--language',language]
            with redirect_stdout(io.StringIO()) as output:
                value=beta.main(args+['--json'])
            self.assertEqual(json.loads(output.getvalue()),value);results.append(value)
            self.assertEqual(value['provider_calls'],0)
            wrong=value['examples']['valid_quote_but_wrong_status']['observations'][1]
            self.assertTrue(wrong['quote_format_valid']);self.assertFalse(wrong['matches_supplied_facts'])
            for example in value['examples'].values():
                self.assertIsNone(example['canonical_score']);self.assertIsNone(example['category_score'])
                self.assertIsNone(example['delivery_count']);self.assertEqual(example['outcome'],'inconclusive')
            with redirect_stdout(io.StringIO()) as rendered:beta.main(args)
            self.assertIn(label,rendered.getvalue())
            self.assertIn('重复一致性' if language=='zh-Hans' else 'Repeat consistency',rendered.getvalue())
            self.assertIn('不一致' if language=='zh-Hans' else 'disagrees',rendered.getvalue())
            self.assertIn('证据不足' if language=='zh-Hans' else 'unassessable',rendered.getvalue())
        self.assertEqual(results[0],results[1])

    def test_focused_diagnostics_preserve_full_population_and_missing_states(self):
        value=diagnostic.build();before=deepcopy(value)
        for family in sorted({i['family_id'] for i in value['items']}):
            for language in ('en','zh-Hans'):
                text=diagnostic.render(value,language,family=family)
                self.assertIn(family,text)
                for row in value['items']:
                    if row['family_id']!=family:continue
                    self.assertIn(row['judge'],text);self.assertIn(f"{row['usable']}/{row['planned']}",text)
                    for criterion in row['criteria']:
                        self.assertIn(f"{criterion['missing']}/{criterion['planned_cells']}",text)
        self.assertEqual(value,before)
        text=diagnostic.render(value,family='HC-MT-TRIAGE-020')
        self.assertIn('accepted stage(s)',text);self.assertIn('unpaired; unavailable',text)
        self.assertIn('Different criterion labels',text)
        for language in ('en','zh-Hans'):
            with redirect_stdout(io.StringIO()) as output:
                focused=beta.main(['diagnostics','--family','HC-MT-TRIAGE-020','--language',language,'--json'])
            self.assertEqual(json.loads(output.getvalue()),value);self.assertEqual(focused,value)
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            beta.main(['diagnostics','--family','not-a-family'])

    def test_saved_scores_and_missingness_are_unchanged(self):
        value=beta.scores.build()
        self.assertFalse(value['scores_recomputed']);self.assertFalse(value['missing_is_zero'])
        self.assertEqual(value['missing_scores']['missing_criteria'],3)
        self.assertEqual(value['missing_scores']['gemini_accepted_criteria'],105)
        self.assertIsNone(value['ranking'])

    def test_status_without_ledger_is_explicitly_a_closed_snapshot(self):
        with tempfile.TemporaryDirectory() as root:
            root=Path(root);path=root/beta.CLOSEOUT;path.parent.mkdir(parents=True)
            path.write_bytes((beta.ROOT/beta.CLOSEOUT).read_bytes())
            with patch.object(beta,'ROOT',root):value=beta.status()
        self.assertFalse(value['budget']['local_ledger_matches_closed_snapshot'])
        self.assertFalse(value['budget']['fresh_admission_check']);self.assertFalse(value['partner_api_required'])
        self.assertEqual(value['latest_bounded_review']['planned'],1)
        self.assertEqual(value['latest_bounded_review']['states'],{'rejected':1})
        self.assertTrue(all(not Path(p).is_absolute() for p in value['links'].values()))

    def test_all_commands_are_offline(self):
        with patch('socket.socket',side_effect=AssertionError('No sockets')) as denied:
            for command in ('status','scores','example','diagnostics','trace','report'):
                capture=io.StringIO()
                with redirect_stdout(capture):value=beta.main([command,'--json'])
                self.assertEqual(json.loads(capture.getvalue()),value)
            self.assertEqual(denied.call_count,0)

    def test_native_closeout_updates_budget_without_merging_scores(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            for relative in (beta.CLOSEOUT,beta.CANONICAL_CLOSEOUT):
                path=root/relative;path.parent.mkdir(parents=True,exist_ok=True)
                path.write_bytes((beta.ROOT/relative).read_bytes())
            with patch.object(beta,'ROOT',root):value=beta.status()
        self.assertEqual(value['budget']['estimated_reserved_usd'],'4.230000')
        self.assertEqual(value['budget']['available_usd'],'45.770000')
        self.assertFalse(value['budget']['local_ledger_matches_closed_snapshot'])
        self.assertFalse(value['budget']['fresh_admission_check'])
        latest=value['latest_bounded_conversation']
        self.assertEqual((latest['planned'],latest['dispatches'],latest['missing']),(4,4,[]))
        self.assertEqual(latest['states'],{'accepted':4})
        self.assertEqual(latest['score']['conversation_score'],100)
        self.assertIsNone(latest['score']['overall_score']);self.assertIsNone(latest['score']['category_scores'])
        self.assertFalse(latest['included_in_historical_category_means'])
        self.assertEqual(latest['cost']['conservative_usage_estimate_usd'],'0.074088')
        self.assertEqual(latest['cost']['retained_unit_envelope_usd'],'2.000000')
        self.assertFalse(latest['cost']['outer_plus_children_double_counted'])
        self.assertEqual(value['latest_bounded_review']['states'],{'rejected':1})

    def test_changed_native_closeout_never_silently_falls_back(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);path=root/beta.CLOSEOUT;path.parent.mkdir(parents=True)
            path.write_bytes((beta.ROOT/beta.CLOSEOUT).read_bytes())
            (root/beta.CANONICAL_CLOSEOUT).write_text('{}')
            with patch.object(beta,'ROOT',root),self.assertRaisesRegex(ValueError,'Saved source hash mismatch'):
                beta.status()

    def test_unknown_observation_updates_hold_not_historical_scores_or_missingness(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            for relative in (beta.CLOSEOUT,beta.CANONICAL_CLOSEOUT,beta.EXPOSURE_CLOSEOUT):
                path=root/relative;path.parent.mkdir(parents=True,exist_ok=True)
                path.write_bytes((beta.ROOT/relative).read_bytes())
            with patch.object(beta,'ROOT',root):value=beta.status()
        self.assertEqual(value['budget']['estimated_reserved_usd'],'4.460000')
        self.assertEqual(value['budget']['available_usd'],'45.540000')
        self.assertTrue(value['budget']['new_financial_uncertainty'])
        self.assertFalse(value['budget']['fresh_admission_check'])
        latest=value['latest_exposure_observation']
        self.assertEqual(latest['execution']['request_states'],{'unknown':1})
        self.assertEqual(latest['execution']['single_use_send_consumed'],1)
        self.assertEqual(latest['execution']['observed_http_dispatches'],0)
        self.assertEqual(latest['execution']['missing_reviews'],1)
        self.assertIsNone(latest['cost']['known_token_usage'])
        self.assertIsNone(latest['cost']['known_token_cost_estimate_usd'])
        self.assertEqual(latest['cost']['retained_unit_envelope_usd'],'0.230000')
        self.assertFalse(latest['retry_allowed'] or latest['included_in_historical_category_means'])
        self.assertIsNone(latest['observations']['proposed_ordinal_level'])
        self.assertIsNone(latest['observations']['category_scores'])
        self.assertEqual(value['latest_bounded_conversation']['score']['conversation_score'],100)
        original=beta.scores.build()
        self.assertEqual(value['historical_scores'],original['historical'])
        self.assertEqual(value['missing_scores'],original['missing_scores'])

    def test_changed_unknown_closeout_never_falls_back_to_more_available_budget(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);path=root/beta.CLOSEOUT;path.parent.mkdir(parents=True)
            path.write_bytes((beta.ROOT/beta.CLOSEOUT).read_bytes())
            (root/beta.EXPOSURE_CLOSEOUT).write_text('{}')
            with patch.object(beta,'ROOT',root),self.assertRaisesRegex(ValueError,'Saved source hash mismatch'):
                beta.status()

    def test_diagnostics_preserve_strata_and_planned_missing_counts(self):
        value=diagnostic.build()
        self.assertEqual((value['planned'],value['usable'],value['missing']),(320,293,27))
        self.assertEqual(len(value['items']),64)
        self.assertFalse(value['judge_and_language_pooled']);self.assertFalse(value['repeats_included'])
        for item in value['items']:
            self.assertEqual(item['usable']+item['missing'],item['planned'])
            for row in item['criteria']:self.assertEqual(row['observed']+row['missing'],row['planned_cells'])
        self.assertFalse(value['anchor_defects_inferred']);self.assertIsNone(value['minimum_detectable_difference'])
        self.assertIsNone(value['ranking']);self.assertFalse(value['scores_changed'])
        self.assertEqual(value['stage_coverage'],{'planned':640,
            'status_counts':{'accepted':613,'rejected':26,'excluded':1},'accepted_without_full_score':27})
        for item in value['items']:
            for stage in item['stage_coverage'].values():
                self.assertEqual(sum(stage['status_counts'].values()),stage['planned'])
        categories=value['category_coverage']
        self.assertEqual(sum(c['planned_conversations'] for c in categories),320)
        self.assertEqual(sum(c['complete_conversations'] for c in categories),293)
        self.assertEqual(sum(c['missing_conversation_scores'] for c in categories),27)
        self.assertEqual(sum(c['accepted_stages_without_full_score'] for c in categories),27)
        for category in categories:
            self.assertEqual(category['planned_stage_judgments'],2*category['planned_conversations'])
            self.assertIsNone(category['new_category_score'])

    def test_item_partial_cell_is_not_a_missing_initial_judgment(self):
        value=diagnostic.build()
        item=next(i for i in value['items'] if i['family_id']=='HC-MT-TRIAGE-020'
                  and i['language']=='zh-Hans' and i['judge']=='MiniMax-M3')
        self.assertEqual((item['planned'],item['usable'],item['missing']),(5,4,1))
        self.assertEqual(item['stage_coverage']['initial']['status_counts'],{'accepted':5})
        self.assertEqual(item['stage_coverage']['initial']['accepted_without_full_score'],1)
        criterion=next(c for c in item['criteria'] if c['stage']=='initial' and c['criterion']==2)
        self.assertEqual(criterion['counts'],{'partial':4})
        self.assertEqual(criterion['coverage_basis'],'complete_conversation_cells_only_not_all_accepted_stages')

    def test_uniform_observations_do_not_infer_anchor_failure(self):
        source=json.loads((diagnostic.ROOT/diagnostic.SOURCE).read_text());original=deepcopy(source)
        result=diagnostic.analyze(source)
        self.assertTrue(any(c['uniform_observed_status'] for i in result['items'] for c in i['criteria']))
        self.assertFalse(result['anchor_defects_inferred']);self.assertEqual(source,original)

    def test_duplicate_cells_are_not_silent_repeats(self):
        source=json.loads((diagnostic.ROOT/diagnostic.SOURCE).read_text());source['cells'].append(deepcopy(source['cells'][0]))
        with self.assertRaisesRegex(ValueError,'Duplicate first-score'):diagnostic.analyze(source)

    def test_changed_source_is_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            root=Path(root);path=root/diagnostic.SOURCE;path.parent.mkdir(parents=True);path.write_text('{}')
            with patch.object(diagnostic,'ROOT',root),self.assertRaisesRegex(ValueError,'source changed'):diagnostic.build()

    def test_partial_conversation_keeps_accepted_initial_without_backfill(self):
        value=trace.build()
        self.assertEqual(value['planned_initial_judgments'],20)
        self.assertEqual(value['accepted_initial_judgments'],20)
        self.assertEqual(value['complete_conversations'],19)
        self.assertEqual(value['missing_initial_judgments'],0)
        missing,=value['missing_conversation_scores']
        self.assertEqual(missing['retained_initial_label'],'met')
        self.assertEqual(missing['update_status'],'rejected')
        self.assertIsNone(missing['full_conversation_score'])
        self.assertFalse(value['historical_scores_changed']);self.assertFalse(value['scores_recomputed'])
        self.assertEqual(len(value['strata']),4);self.assertFalse(value['judge_and_language_pooled'])

    def test_same_answer_disagreement_remains_unadjudicated(self):
        value=trace.build();disagreement,=value['same_answer_disagreements']
        self.assertEqual(disagreement['language'],'zh-Hans')
        self.assertEqual(disagreement['original_labels'],{'gemini-3.8-flash':'partial','MiniMax-M3':'met'})
        self.assertIsNone(disagreement['adjudicated_label']);self.assertFalse(value['anchor_defect_inferred'])
        self.assertIsNone(value['adopted_component_scores']);self.assertIsNone(value['ranking'])
        for language in ('en','zh-Hans'):
            self.assertIn('20/20',trace.render(value,language));self.assertIn('19/20',trace.render(value,language))

    def test_trace_does_not_mutate_sources_and_rejects_false_evidence(self):
        source=json.loads((trace.ROOT/trace.SOURCE).read_bytes());before=deepcopy(source)
        trace.analyze(source);self.assertEqual(source,before)
        source['judgments'][0]['original_assessment']['response_evidence']='invented evidence'
        with self.assertRaisesRegex(ValueError,'binding differs'):trace.analyze(source)

    def test_trace_rejects_duplicate_judgments_and_changed_source(self):
        source=json.loads((trace.ROOT/trace.SOURCE).read_bytes())
        source['judgments'].append(deepcopy(source['judgments'][0]))
        with self.assertRaisesRegex(ValueError,'Duplicate'):trace.analyze(source)
        with tempfile.TemporaryDirectory() as root:
            root=Path(root);path=root/trace.SOURCE;path.parent.mkdir(parents=True);path.write_text('{}')
            with patch.object(trace,'ROOT',root),self.assertRaisesRegex(ValueError,'evidence changed'):trace.build()


if __name__=='__main__':unittest.main()
