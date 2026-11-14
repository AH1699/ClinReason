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
from scripts import beta


def resolve(value,pointer):
    for part in pointer.split('/')[1:]:value=value[int(part)] if isinstance(value,list) else value[part]
    return value


class ModelReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source=json.loads((report.ROOT/report.legacy.item_diagnostics.SOURCE).read_bytes())
        cls.value=report.build()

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
        self.assertEqual(json.loads((saved/'report.json').read_bytes()),value)
        for lang,name in [('en','REPORT_EN.md'),('zh-Hans','REPORT_ZH.md')]:
            self.assertEqual((saved/name).read_text(),report.render(value,lang))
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
