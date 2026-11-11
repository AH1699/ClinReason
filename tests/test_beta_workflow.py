"""Repeatable portable beta behavior tests; no consumed acceptance scripts."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import beta
from benchmark.partner_beta import item_diagnostics as diagnostic


class BetaWorkflowTests(unittest.TestCase):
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
            for command in ('status','scores','example','diagnostics'):
                capture=io.StringIO()
                with redirect_stdout(capture):value=beta.main([command,'--json'])
                self.assertEqual(json.loads(capture.getvalue()),value)
            self.assertEqual(denied.call_count,0)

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


if __name__=='__main__':unittest.main()
