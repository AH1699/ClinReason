"""Behavior checks for the portable saved-evidence report, never live calls."""
from copy import deepcopy
import json
from pathlib import Path
import socket
import tempfile
import unittest
from unittest.mock import patch

from benchmark.partner_beta import evidence_report as report


class EvidenceReportTests(unittest.TestCase):
    def setUp(self):
        self.source=json.loads((report.ROOT/report.item_diagnostics.SOURCE).read_bytes())

    def test_category_values_and_denominators_are_exact_saved_copies(self):
        before=deepcopy(self.source)
        rows=report.category_rows(self.source)
        self.assertEqual(len(rows),60)
        self.assertEqual([r['saved'] for r in rows],self.source['language_slices'])
        self.assertEqual(self.source,before)
        partial=[r for r in rows if r['display_kind']=='partial_available_case_mean']
        self.assertTrue(partial)
        for row in partial:self.assertLess(row['saved']['usable_denominator'],row['saved']['planned_families'])

    def test_no_snapshot_merging_or_missing_score_promotion(self):
        value=report.build();broad=value['broad_study'];historical=value['historical_cohort']
        self.assertFalse(value['cohorts_merged']);self.assertFalse(value['scores_recomputed'])
        self.assertFalse(value['new_category_aggregation']);self.assertFalse(value['missing_is_zero'])
        self.assertIsNone(value['ranking']);self.assertIsNone(broad['overall_score'])
        self.assertEqual(historical,report.saved_scores.build())
        overall=historical['historical']['score_cards'][0]
        self.assertIsNone(overall['gemini']['point']);self.assertEqual(overall['baseline']['point'],95.83)
        self.assertEqual(value['elicitation_boundary']['disagreements'][0]['original_labels'],
                         {'gemini-3.8-flash':'partial','MiniMax-M3':'met'})
        self.assertIsNone(value['elicitation_boundary']['adjudicated_label'])

    def test_paired_counts_and_equal_total_disagreement(self):
        before=deepcopy(self.source)
        value=report.paired_judgments(self.source['cells'])
        self.assertEqual(value['counts'],{'planned':160,'both_usable':133,'unavailable':27,
            'different_totals':36,'different_criteria':37,'equal_total_different_criteria':1})
        hidden=[r for r in value['records'] if r['totals_equal'] and r['criteria_equal'] is False]
        row,=hidden
        self.assertEqual(row['cell_id'],'HC-MT-MEDSAFE-019__zh-Hans__gemini-3.5-flash-lite')
        self.assertEqual(set(row['original_points'].values()),{77.5})
        self.assertEqual([(d['stage'],d['criterion']) for d in row['criterion_differences']],[('update',3),('update',4)])
        self.assertEqual(self.source,before);self.assertIsNone(value['reliability_estimate'])
        self.assertTrue(all('candidate_model' in s and 'language' in s and 'historical_split' in s for s in value['strata']))
        for pair in value['records']:
            for judge,pointer in pair['portable_source_pointers'].items():
                index=int(pointer.split('/')[2]);canonical=self.source['cells'][index]['canonical']
                self.assertEqual((canonical['cell_id'],canonical['judge']),(pair['cell_id'],judge))

    def test_missing_pair_is_not_agreement_or_zero(self):
        value=report.paired_judgments(self.source['cells'])
        missing=[r for r in value['records'] if not r['both_usable']]
        self.assertEqual(len(missing),27)
        for row in missing:
            self.assertIsNone(row['totals_equal']);self.assertIsNone(row['criteria_equal'])
            self.assertIsNone(row['criterion_differences'])
            self.assertIn(None,row['original_points'].values())

    def test_changed_identity_denominator_and_duplicates_are_rejected(self):
        cells=deepcopy(self.source['cells']);cells.append(deepcopy(cells[0]))
        with self.assertRaisesRegex(ValueError,'duplicate'):report.paired_judgments(cells)
        cells=deepcopy(self.source['cells']);cells[0]['canonical']['language']='wrong'
        with self.assertRaisesRegex(ValueError,'identity'):report.paired_judgments(cells)
        cells=deepcopy(self.source['cells']);cells[0]['canonical']['vector']['criteria'].pop()
        with self.assertRaisesRegex(ValueError,'denominators'):report.paired_judgments(cells)
        self.source['language_slices'][0]['planned_families']+=1
        with self.assertRaisesRegex(ValueError,'coverage'):report.category_rows(self.source)

    def test_source_hash_and_offline_operation(self):
        with patch.object(socket,'socket',side_effect=AssertionError('No network')) as denied:
            value=report.build();self.assertEqual(value['new_paid_calls'],0)
            self.assertEqual(denied.call_count,0)
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);path=root/report.item_diagnostics.SOURCE
            path.parent.mkdir(parents=True);path.write_text('{}')
            with patch.object(report,'ROOT',root),self.assertRaisesRegex(ValueError,'source changed'):report.build()

    def test_bilingual_report_and_non_overwriting_export(self):
        value=report.build()
        en=report.render(value);zh=report.render(value,'zh-Hans')
        self.assertIn('(partial)',en);self.assertIn('（部分）',zh)
        self.assertIn('133/160',en);self.assertIn('133/160',zh)
        self.assertIn('77.5',en);self.assertIn('77.5',zh)
        self.assertIn('100.00 · 3/5 (partial)',en)
        self.assertIn('100.00 · 3/5（部分）',zh)
        self.assertIn('Withheld',en);self.assertIn('暂不显示',zh)
        for model in report.MODELS:self.assertIn(model,en)
        with tempfile.TemporaryDirectory() as temporary:
            target=Path(temporary)/'handoff';hashes=report.export(value,target)
            self.assertEqual(set(hashes),{'report.json','REPORT_EN.md','REPORT_ZH.md'})
            self.assertEqual(json.loads((target/'report.json').read_bytes()),value)
            self.assertEqual((target/'REPORT_ZH.md').read_text(),zh)
            with self.assertRaises(FileExistsError):report.export(value,target)
            self.assertEqual((target/'REPORT_EN.md').read_text(),en)

    def test_delivered_report_matches_current_saved_sources(self):
        value=report.build();directory=report.ROOT/'reports/beta_handoff'
        self.assertEqual(json.loads((directory/'report.json').read_bytes()),value)
        self.assertEqual((directory/'REPORT_EN.md').read_text(),report.render(value))
        self.assertEqual((directory/'REPORT_ZH.md').read_text(),report.render(value,'zh-Hans'))


if __name__=='__main__':unittest.main()
