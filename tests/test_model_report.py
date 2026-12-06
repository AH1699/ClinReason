"""Saved model profiles: source identity, coverage and comparison boundaries."""
from contextlib import redirect_stdout,redirect_stderr
from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from benchmark.partner_beta import model_report as report
from benchmark.partner_beta import score_display
from benchmark.partner_beta import workflow_views
from scripts import beta
from tests.test_broader_preparation import BroaderPreparationTests
from tests.test_broader_response import BroaderResponseTests
from tests.test_broader_live_reporting import BroaderLiveReportingTests
from tests.test_broader_unsent_reporting import BroaderUnsentReportingTests
from tests.test_balanced_controls import BalancedControlTests
from tests.test_balanced_controls_analysis import BalancedAnalysisTests
from tests.test_category_fixture_import import CategoryFixtureImportTests
from tests.test_balanced_controls_reporting import BalancedReportingTests


def resolve(value,pointer):
    for part in pointer.split('/')[1:]:value=value[int(part)] if isinstance(value,list) else value[part]
    return value


class ModelReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source=json.loads((report.ROOT/report.legacy.item_diagnostics.SOURCE).read_bytes())
        cls.value=report.build()

    def test_offline_readiness_never_implies_observed_reviews_or_paid_authority(self):
        v=self.value['current_workflow'];r=v['development_launch_readiness']
        self.assertEqual(r['state'],'offline_verified_not_admitted')
        self.assertEqual(r['native_tests_passed'],26)
        self.assertEqual(r['new_paid_calls'],0);self.assertEqual(r['new_reservations_usd'],'0.00')
        self.assertFalse(r['live_authorized']);self.assertEqual(v['previous_case_preparation']['collected_reviews'],0)
        self.assertEqual(sum(x['observed'] for x in v['development_preparation']['slices']),0)
        self.assertIn('synthetic software rehearsals',workflow_views.render(v))

    def test_original_scores_means_and_overall_eligibility_are_preserved(self):
        v=self.value;original=report.legacy.build()
        for key in ('historical_cohort','broad_study','elicitation_boundary','settings'):
            self.assertEqual(v[key],original[key])
        profiles={r['model']:r for r in v['model_profiles']}
        self.assertEqual(len(profiles),5)
        for name,row in profiles.items():
            self.assertEqual(len(row['category_scores']),12)
            self.assertIsNone(row['overall_eligibility']['sixteen_family_broad_study']['point'])
            self.assertEqual(row['overall_eligibility']['sixteen_family_broad_study']['status'],'not_defined_by_frozen_policy')
        old=lambda name:profiles[name]['overall_eligibility']['nine_family_earlier_cohort']['original']
        self.assertEqual(old('MiniMax-M3.1-Flash')['point'],95.83)
        self.assertIsNone(old('gemini-3.5-flash-lite')['point'])
        self.assertEqual(old('gemini-4-argon')['status'],'not_in_cohort')
        self.assertFalse(v['compatibility']['ninety_percent_preview_applied_retroactively'])
        self.assertIsNone(v['ranking']);self.assertFalse(v['finer_grades_included'])

    def test_every_criterion_label_and_definition_resolves_to_original_evidence(self):
        files={n:json.loads((report.ROOT/n).read_bytes()) for n in self.value['definition_sources_sha256']}
        for row in self.value['criterion_records']:
            cell=resolve(self.source,row['source_pointer'])
            self.assertEqual(cell['canonical_sha256'],row['canonical_sha256'])
            for criterion in row['criteria']:
                self.assertEqual(resolve(self.source,criterion['label_pointer']),
                                 [criterion['stage'],criterion['criterion'],criterion['label']])
                self.assertEqual(resolve(files[criterion['definition_source']],criterion['definition_pointer']),criterion['requirement'])

    def test_gaps_agreement_and_missing_mates_never_conflate(self):
        profiles=self.value['model_profiles']
        self.assertEqual(sum(len(r['missing_conversations']) for r in profiles),27)
        for profile in profiles:
            self.assertEqual(sum(r['planned'] for r in profile['coverage']),64)
            e=profile['evidence'];c=e['coverage']
            self.assertEqual(c['planned_case_language_pairs'],32)
            self.assertEqual(c['both_usable_pairs']+c['pairs_with_missing_score'],32)
            self.assertLessEqual(c['jointly_observed_criterion_positions'],c['planned_criterion_positions'])
            for row in e['criterion_gaps_in_both_judgments']:
                self.assertEqual(set(row['original_labels']),set(report.legacy.JUDGES))
                self.assertTrue(all(x in ('partial','missed') for x in row['original_labels'].values()))
            for row in e['same_answer_label_disagreements']:
                self.assertEqual(len(set(row['original_labels'].values())),2)
            for row in e['unpaired_criterion_gaps']:
                self.assertFalse(row['corroborated']);self.assertTrue(row['mate_missing_reasons'])
            for row in profile['missing_conversations']:
                self.assertIsNone(row['point']);self.assertEqual(row['criteria'],[])
        self.assertEqual(sum(len(r['evidence']['fully_credited_by_both_judges']) for r in profiles),48)

    def test_comparison_orientation_preserves_exact_bounds_and_missing(self):
        for pair in self.value['paired_model_comparisons']['comparisons']:
            left=report.orient(pair,pair['left_model']);right=report.orient(pair,pair['right_model'])
            f=lambda v:report.Fraction(v['numerator'],v['denominator'])
            self.assertEqual(f(left['full_planned_bounds']['lower']),-f(right['full_planned_bounds']['upper']))
            self.assertEqual(f(left['full_planned_bounds']['upper']),-f(right['full_planned_bounds']['lower']))
            if left['common_difference'] is None:self.assertIsNone(right['common_difference'])
            else:self.assertEqual(f(left['common_difference']),-f(right['common_difference']))
            self.assertFalse(left['controlled_model_comparison'])
        pair=deepcopy(self.value['paired_model_comparisons']['comparisons'][0]);pair['common_case_difference']=None
        self.assertIsNone(report.orient(pair,pair['left_model'])['common_difference'])
        with self.assertRaises(ValueError):report.orient(pair,'unknown-model')

    def test_model_focus_keeps_full_json_scope_and_non_overwriting_exports(self):
        before=deepcopy(self.value)
        with redirect_stdout(io.StringIO()) as out:
            value=beta.main(['report','--model','MiniMax-M3','--json'])
        self.assertEqual(value,before);self.assertEqual(json.loads(out.getvalue()),before)
        text=report.render(value,model='MiniMax-M3')
        self.assertIn('## MiniMax-M3\n',text);self.assertNotIn('## gemini-4-argon\n',text)
        self.assertIn('selected model minus peer',text)
        with tempfile.TemporaryDirectory() as root:
            dest=Path(root)/'report';manifest=report.export(value,dest,model='MiniMax-M3')
            self.assertTrue(manifest['json_full_scope']);self.assertEqual(manifest['display_model'],'MiniMax-M3')
            self.assertEqual(json.loads((dest/'report.json').read_bytes()),before)
            self.assertEqual(json.loads((dest/'SCORE_DISPLAY.json').read_bytes()), score_display.project(before))
            rehearsal=json.loads((dest/'UNIFIED_PROVIDER_REHEARSAL.json').read_bytes())
            self.assertEqual(rehearsal['accepted_fixture_reviews'],24)
            self.assertFalse(rehearsal['measured_model_performance'])
            self.assertEqual(rehearsal['actual_new_calls'],0)
            fixed=json.loads((dest/'UNIFIED_FIVE_LEVEL_PANEL.json').read_bytes())
            self.assertEqual((fixed['planned_requests'],fixed['planned_criterion_observations'],fixed['unreviewable_criterion_observations']),(24,84,48))
            self.assertFalse(fixed['mixed_resolution_adopted'])
            natural=json.loads((dest/'UNIFIED_NATURAL_INVENTORY.json').read_bytes())
            self.assertEqual(natural['analysis']['eligible_saved_candidates'],0)
            lab=json.loads((dest/'UNIFIED_ANCHOR_LAB.json').read_bytes())
            self.assertEqual(lab['analysis']['newly_operational_slots'],0)
            self.assertEqual(lab['analysis']['authored_examples'],40)
            self.assertTrue((dest/'UNIFIED_ANCHOR_DRAFTS.md').exists())
            nonce=json.loads((dest/'UNIFIED_NONCE_CLOSEOUT.json').read_bytes())
            self.assertTrue(nonce['independent_replay_equals_closeout'])
            self.assertEqual(nonce['analysis']['planned_criterion_observations'],112)
            self.assertFalse(nonce['analysis']['old_results_merged'])
            latest=json.loads((dest/'UNIFIED_NATURAL_CLOSEOUT.json').read_bytes())
            self.assertTrue(latest['independent_replay_equals_closeout'])
            self.assertEqual(latest['analysis']['planned_criterion_observations'],112)
            self.assertEqual(latest['analysis']['budget']['fresh_available_micro'],92500000)
            catalog=json.loads((dest/'UNIFIED_SIX_GROUP_MATERIAL.json').read_bytes())
            self.assertEqual((catalog['families'],catalog['planned_judge_observations'],catalog['unreviewable_observations']),(9,168,148))
            self.assertTrue(all(p['category_score'] is None and p['overall_score'] is None for p in fixed['plans']))
            for n,sha in manifest['files'].items():self.assertEqual(hashlib.sha256((dest/n).read_bytes()).hexdigest(),sha)
            with self.assertRaises(FileExistsError):report.export(value,dest)
            with self.assertRaises(ValueError):report.export(value,Path(root)/'invalid',model='unknown')
            self.assertFalse((Path(root)/'invalid').exists())
        with redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):beta.main(['scores','--model','MiniMax-M3'])
        self.assertEqual(self.value,before)

    def test_unknown_labels_and_changed_family_evidence_fail(self):
        families,_=report.family_definitions(self.source)
        source=deepcopy(self.source);source['cells'][0]['canonical']['vector']['criteria'][0][2]='invented'
        with self.assertRaises(ValueError):report.evidence_rows(source,families)
        source=deepcopy(self.source);source['cells'][0]['canonical']['vector']['criteria'].pop()
        with self.assertRaisesRegex(ValueError,'denominator'):report.evidence_rows(source,families)
        source=deepcopy(self.source);next(iter(source['family_catalog'].values()))['family_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'identity/content'):report.family_definitions(source)

    def test_supported_findings_resolve_to_saved_scores_without_new_grading(self):
        v=self.value;f=v['supported_findings']
        self.assertEqual(f['comparison_inventory']['complete_pairs'],68)
        self.assertEqual(f['comparison_inventory']['missing_pairs_direction_not_determined'],38)
        self.assertEqual(len(f['all_family_ranges']),64)
        for row in f['all_family_ranges']:
            cells=[resolve(self.source,p)['canonical'] for p in row['source_pointers']]
            points=[r['score']['point_score'] for r in cells if r['score'] is not None]
            self.assertEqual((row['planned'],row['usable'],row['minimum'],row['maximum'],row['perfect']),
                             (5,len(points),min(points),max(points),sum(x==100 for x in points)))
        for row in f['medication_example']:
            pair=v['paired_model_comparisons']['comparisons'][row['comparison_index']]
            self.assertEqual({k:x for k,x in row.items() if k!='comparison_index'},report.orient(pair,'gemini-4-argon'))
        self.assertEqual(f['controls']['summary']['strictly_ordered_triplets'],16)
        self.assertFalse(f['new_study_adopted']);self.assertFalse(f['scores_changed'])
        p=f['prospective_calibration']
        self.assertEqual((p['candidate_stages'],p['stage_reviews'],p['future_request_maximum']),(32,64,96))
        self.assertFalse(p['live_admission'] or p['canonical_scores_affected'])
        self.assertEqual(p['answers_collected_this_increment']+p['reviews_collected_this_increment'],0)
        self.assertIn('20.42',report.render(v));self.assertIn('86.25',report.render(v))
        with patch.object(report,'CONTROL_SHA','0'*64),self.assertRaisesRegex(ValueError,'control baseline changed'):
            report.build()

    def test_no_network_keys_ledger_or_new_grading_and_bilingual_output(self):
        with patch('socket.socket',side_effect=AssertionError('No network')), \
             patch('sqlite3.connect',side_effect=AssertionError('No ledger')), \
             patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No keys')):
            value=report.build()
        self.assertEqual(value['new_paid_calls'],0)
        self.assertFalse(value['historical_scores_changed'] or value['missing_scores_filled'])
        for lang in report.LANGUAGES:
            text=report.render(value,lang)
            self.assertIn('293/320',text)
            self.assertIn('partial' if lang=='en' else '部分',text)
            self.assertIn('not severity' if lang=='en' else '不按严重程度',text)
            self.assertIn('95.83',text)
            self.assertIn('not defined' if lang=='en' else '未定义',text)
        saved=report.ROOT/'reports/model_comparison_beta_v1'
        # The current workflow is a new display projection. Every historical
        # field still equals the preserved artifact; never rewrite that file.
        self.assertEqual(json.loads((saved/'report.json').read_bytes()),
                         {k:v for k,v in value.items() if k!='current_workflow'})
        for lang,name in [('en','REPORT_EN.md'),('zh-Hans','REPORT_ZH.md')]:
            old=(saved/name).read_text();new=report.render(value,lang)
            start='## '+report.legacy.MODELS[0]+'\n'
            self.assertEqual(old[old.index(start):],new[new.index(start):])
        for name,sha in json.loads((saved/'manifest.json').read_bytes())['files'].items():
            self.assertEqual(hashlib.sha256((saved/name).read_bytes()).hexdigest(),sha)

    def test_compact_export_preserves_all_means_nulls_and_missing_pointers(self):
        before=deepcopy(self.value); view=score_display.project(before)
        self.assertEqual(view['broad_coverage'],{'planned':320,'usable':293,'missing':27})
        self.assertEqual(sum(len(p['categories']) for p in view['models']),60)
        for profile in view['models']:
            source=resolve(before,profile['source_pointer'])
            self.assertEqual(profile['overall_by_cohort'],source['overall_eligibility'])
            self.assertIsNone(profile['overall_by_cohort']['sixteen_family_broad_study']['point'])
            for row in profile['categories']:
                original=resolve(before,row['source_pointer'])
                self.assertEqual(row['saved_mean_display'],original['saved']['available_case_mean_display'])
                self.assertEqual(row['coverage']['usable'],original['saved']['usable_denominator'])
            self.assertEqual(len(profile['missing_scores']),len(source['missing_conversations']))
            self.assertTrue(all(r['point'] is None and r['missing_reasons'] for r in profile['missing_scores']))
        self.assertEqual(before,self.value)

    def test_compact_true_zero_and_absent_mean_are_distinct(self):
        row=deepcopy(self.value['model_profiles'][0]['category_scores'][0]);model=row['saved']['candidate_model']
        row['saved']['available_case_mean_display']='0.00'
        self.assertEqual(score_display.category(row,model,'/fixture')['saved_mean_display'],'0.00')
        row['saved'].update(available_case_mean_display=None,usable_denominator=0,complete_scores=0,
                            missing_scores=row['saved']['planned_families'],usable_family_ids=[])
        row['display_kind']='no_usable_point_mean'
        empty=score_display.category(row,model,'/fixture')
        self.assertIsNone(empty['saved_mean_display']);self.assertEqual(empty['coverage']['state'],'no_usable_scores')
        row['saved']['available_case_mean_display']='0.00'
        with self.assertRaisesRegex(ValueError,'null'):score_display.category(row,model,'/fixture')

    def test_category_missing_drilldown_resolves_to_original_records(self):
        from collections import Counter
        before=deepcopy(self.value);view=score_display.project(before)
        total=0
        for model in view['models']:
            for row in model['categories']:
                self.assertEqual(len(row['missing_details']),row['coverage']['missing'])
                total+=len(row['missing_details'])
                expected=Counter()
                for detail in row['missing_details']:
                    original=resolve(self.source,detail['source_pointer'])
                    # Pointers address the original broad-study source, not this
                    # display projection. The profile retains the same pointer.
                    self.assertIsNone(detail['point'])
                    self.assertIn(detail['family_id'],row['planned_family_ids'])
                    self.assertNotIn(detail['family_id'],row['usable_family_ids'])
                    match=next(m for m in model['missing_scores'] if
                        (m['family_id'],m['language'],m['judge']) ==
                        (detail['family_id'],row['language'],row['judge']))
                    self.assertEqual(detail,{k:match[k] for k in detail})
                    self.assertEqual(original['canonical']['family_id'],detail['family_id'])
                    self.assertEqual(original['canonical']['stage_status'],detail['stage_status'])
                    self.assertEqual(original['missing_reasons'],detail['missing_reasons'])
                    expected.update({reason['status'] for reason in detail['missing_reasons']})
                self.assertEqual(row['missing_reason_counts'],dict(sorted(expected.items())))
        self.assertEqual(total,27)
        self.assertTrue(view['policy']['missing_reason_counts_may_overlap'])
        self.assertEqual(before,self.value)

    def test_missing_family_cannot_masquerade_as_usable_or_unplanned(self):
        for replacement in ('unplanned', 'usable'):
            value=deepcopy(self.value)
            profile=next(p for p in value['model_profiles'] if p['missing_conversations'])
            missing=profile['missing_conversations'][0]
            category=next(r['saved'] for r in profile['category_scores'] if
                all(r['saved'][k]==missing[k] for k in ('category','language','judge')))
            missing['family_id']=('invented-family' if replacement=='unplanned' else category['usable_family_ids'][0])
            with self.subTest(replacement=replacement),self.assertRaisesRegex(ValueError,'Missing family'):
                score_display.project(value)

    def test_repeated_reason_is_not_an_extra_missing_family(self):
        value=deepcopy(self.value)
        profile=next(p for p in value['model_profiles'] if p['missing_conversations'])
        missing=profile['missing_conversations'][0]
        before=score_display.project(value)
        missing['missing_reasons']*=2
        after=score_display.project(value)
        for left,right in zip(before['models'],after['models']):
            for a,b in zip(left['categories'],right['categories']):
                self.assertEqual(a['missing_reason_counts'],b['missing_reason_counts'])
                self.assertEqual(a['coverage'],b['coverage'])

    def test_compact_rejects_denominator_group_and_missing_inventory_drift(self):
        for mode in ('duplicate_model','duplicate_group','counts','missing','null','nonfinite'):
            v=deepcopy(self.value);p=v['model_profiles'][0];s=p['category_scores'][0]['saved']
            if mode=='duplicate_model':v['model_profiles'].append(deepcopy(p))
            if mode=='duplicate_group':p['category_scores'][1]=deepcopy(p['category_scores'][0])
            if mode=='counts':s['usable_denominator']=True
            if mode=='missing':p['missing_conversations']=[]
            if mode=='null':s['available_case_mean_display']=None
            if mode=='nonfinite':s['available_case_mean_display']='NaN'
            with self.subTest(mode=mode),self.assertRaises(ValueError):score_display.project(v)

    def test_compact_projection_is_offline_and_does_not_adopt_component_grades(self):
        with patch('socket.socket',side_effect=AssertionError('No network')), \
             patch('sqlite3.connect',side_effect=AssertionError('No ledger')), \
             patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No keys')):
            view=score_display.project(self.value)
        self.assertFalse(view['policy']['new_aggregation'] or view['policy']['historical_scores_changed'])
        self.assertIsNone(view['policy']['ranking'])
        self.assertNotIn('component_report',view)

# Included in the existing portable lane without altering the source-pinned CLI.
from tests.test_category_workflow import CategoryWorkflowTests
from tests.test_case_import_report import CaseImportReportTests
from tests.test_generalization import GeneralizationTests
from tests.test_category_score_bridge import CategoryScoreBridgeTests
from tests.test_category_compatibility import CategoryCompatibilityTests
from tests.test_remaining_analysis import RemainingAnalysisTests


class UnifiedWorkflowTests(unittest.TestCase):
    def test_closed_evidence_and_budget_are_separate_from_scores(self):
        from benchmark.partner_beta import workflow_views as views
        v = views.build(); c = v['compact']; b = v['budget_snapshot']
        self.assertEqual((c['planned'],c['accepted'],c['numeric_levels'],c['unresolved_levels']),(13,13,10,3))
        self.assertEqual((b['retained_usd'],b['available_usd']),('8.520000','41.480000'))
        self.assertFalse(b['fresh_admission_check'] or b['invoice_verified'] or b['holds_released'])
        self.assertIsNone(c['canonical_score']); self.assertIsNone(c['category_scores'])
        self.assertFalse(c['original_position_0_resent'] or c['historical_position_0_merged'])
        self.assertEqual(sum(s['planned_in_this_unit'] for s in c['slices']),13)
        self.assertEqual(sum(s['unresolved'] for s in c['slices']),3)
        self.assertEqual(sum(p['judges_in_this_unit']==2 for p in c['answer_pairs']),6)
        self.assertEqual(sum(p['interpretation']=='matching saved numeric levels' for p in c['answer_pairs']),4)
        self.assertTrue(all(r['judge_settings'] and r['answer_sha256'] for r in c['rows']))

    def test_projection_tampering_and_missing_data_do_not_fall_back(self):
        from benchmark.partner_beta import workflow_views as views
        with tempfile.TemporaryDirectory() as d, patch.object(views,'ROOT',Path(d)):
            with self.assertRaises(FileNotFoundError):views.build()
            p=Path(d)/views.VIEWS['compact'][0];p.parent.mkdir(parents=True);p.write_text('{}')
            with self.assertRaisesRegex(ValueError,'projection changed'):views.build()

    def test_readout_never_uses_network_credentials_or_databases(self):
        from benchmark.partner_beta import workflow_views as views, category_workflow as cases
        with patch('socket.socket',side_effect=AssertionError('No network')), \
             patch('sqlite3.connect',side_effect=AssertionError('No authority access')), \
             patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No credentials')):
            value=views.build();package=cases.load_package();docs=cases.export_documents(package)
            result=cases.validate_documents(package,docs['answers.json'],docs['reviews.json'])
            self.assertEqual(result['summary']['review_counts'],{'missing_review':48})
            self.assertIsNone(result['category_score'])
            for language in ('en','zh-Hans'):
                self.assertIn('41.48',views.render(value,language))

    def test_selected_cases_and_development_identity_stay_explicit(self):
        from benchmark.partner_beta import workflow_views as views, category_workflow as cases
        v=views.build()['previous_case_preparation'];p=cases.load_package()
        self.assertEqual((v['family_count'],v['language_variants'],v['missing_answers'],v['missing_reviews']),(6,12,24,48))
        self.assertFalse(v['live_admitted'] or v['numeric_contract_adopted'])
        know=[r for r in p['variants'] if r['binding']['family_id']=='HC-GC-KNOW-004']
        self.assertEqual(len(know),2)
        self.assertTrue(all('DEV-PERSON-V1' in r['binding']['prepared_case_id'] for r in know))
        adv=[r for r in p['variants'] if r['binding']['family_id']=='HC-GC-ADV-002']
        self.assertTrue(all('DEV-FICTIONAL' not in r['binding']['prepared_case_id'] for r in adv))

    def test_export_contains_all_case_files_and_bilingual_current_evidence(self):
        from benchmark.partner_beta import category_workflow as cases
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'report';manifest=report.export(report.build(),path)
            for name in ('CURRENT_WORKFLOW.json','CURRENT_WORKFLOW_EN.md','CURRENT_WORKFLOW_ZH.md',
                         'CASE_WORKFLOW.md','candidate_prompts.json','review_templates.json','answers.json','reviews.json'):
                self.assertIn(name,manifest['files'])
                self.assertEqual(hashlib.sha256((path/name).read_bytes()).hexdigest(),manifest['files'][name])
            r=cases.validate_documents(cases.load_package(),cases.read_json(path/'answers.json'),cases.read_json(path/'reviews.json'))
            self.assertEqual(r['summary']['answer_counts'],{'missing_answer':24})
            self.assertIsNone(r['overall_score'])

from tests.test_generalization_reporting import GeneralizationReportingTests

from tests.test_measured_category_v2 import MeasuredCategoryTests
from tests.test_finer_clarification_v3 import FinerClarificationTests
from tests.test_category_finer_reporting import CategoryFinerReportingTests
from tests.test_category_contract_prototype import CategoryContractPrototypeTests

from tests.test_finer_unsent_v1 import FinerUnsentAnalysisTests
from tests.test_finer_unsent_reporting_v1 import FinerUnsentReportingTests

from tests.test_category_span_review_v1 import CategorySpanReviewTests
from tests.test_mixed_finer_v1 import MixedFinerTests, MixedAnalysisTests

from tests.test_mixed_finer_reporting_v1 import MixedFinerReportingTests

from tests.test_contract_boundary_v1 import ContractBoundaryTests

from tests.test_contract_boundary_reporting_v1 import ContractBoundaryReportingTests

from tests.test_symptom_check_v4 import SymptomCheckTests
from tests.test_symptom_check_reporting_v4 import SymptomCheckReportingTests

from tests.test_symptom_semantic_review_v1 import SymptomSemanticReviewTests

from tests.test_action_premise_category_v1 import ActionPremiseCategoryTests

from tests.test_new_category_pilot_v1 import NewCategoryPilotTests

from tests.test_new_category_reporting_v1 import NewCategoryReportingTests

from tests.test_beta_readiness_v1 import BetaReadinessTests
from tests.test_evidence_semantics_proposal_v1 import EvidenceSemanticsProposalTests

from tests.test_beta_readiness_reporting_v1 import BetaReadinessReportingTests
from tests.test_unified_scoring_design_v1 import UnifiedScoringDesignTests
from tests.test_unified_reconciliation_v1 import UnifiedReconciliationTests
from tests.test_unified_saved_compatibility_v1 import UnifiedSavedCompatibilityTests

from tests.test_unified_scoring_v1 import UnifiedScoringTests

from tests.test_unified_collector_v1 import UnifiedCollectorTests
from tests.test_unified_material_readiness_v1 import UnifiedMaterialReadinessTests
from tests.test_unified_collector_reporting_v1 import UnifiedCollectorReportingTests
from tests.test_unified_provider_bridge_v1 import UnifiedProviderBridgeTests
from tests.test_unified_five_level_panel_v1 import UnifiedFiveLevelPanelTests
from tests.test_unified_five_level_reporting_v1 import UnifiedFiveLevelReportingTests
from tests.test_unified_natural_reporting_v1 import UnifiedNaturalReportingTests

from tests.test_unified_natural_closeout_v1 import UnifiedNaturalCloseoutTests

from tests.test_unified_nonce_reporting_v1 import NonceReportingTests

from tests.test_unified_anchor_lab_v1 import AnchorLabTests
from tests.test_unified_draft_review_reporting_v1 import DraftReviewReportingTests
from tests.test_unified_draft_continuation_reporting_v2 import DraftContinuationReportingTests
from tests.test_unified_source_fidelity_v2 import SourceFidelityProposalTests
from tests.test_unified_evidence_tasks_v1 import EvidenceTaskTests
