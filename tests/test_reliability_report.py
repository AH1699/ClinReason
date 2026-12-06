"""Portable reporting regressions; fixtures are authored, not acceptance records."""
from copy import deepcopy
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from benchmark.partner_beta import reliability_v2 as r


class ReliabilityReportTests(unittest.TestCase):
    def test_changed_saved_source_fails_closed(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'a.json').write_bytes(b'{"grade":4}')
            pins = {'a.json': r.sha((root / 'a.json').read_bytes())}
            self.assertEqual(r.load_pinned(root, pins)['a.json']['grade'], 4)
            (root / 'a.json').write_bytes(b'{"grade":2}')
            with self.assertRaisesRegex(ValueError, 'changed'):
                r.load_pinned(root, pins)

    def test_target_union_includes_agreed_safety_without_duplicate(self):
        row = dict(family='a', language='en', model='m')
        other = dict(row, family='b')
        a = {'development_pairs': [dict(row, gap=2), dict(other, gap=0)],
             'critical_error_observations': [dict(row, state='present'), dict(other, state='present')]}
        self.assertEqual(r.selected_targets(a), {r.identity(row), r.identity(other)})

    def test_partial_pair_not_mistaken_for_agreement(self):
        row = dict(family='a', language='en', model='m', component='x', judge='google', state='not_observed')
        with self.assertRaisesRegex(ValueError, 'Incomplete'):
            r.pair_observations([row], 'component')
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            r.pair_observations([row, row], 'component')
        pair = r.pair_observations([row, dict(row, judge='minimax', state='supported_text')], 'component')
        self.assertFalse(pair[0]['agree'])

    def test_unicode_spans_and_false_quote_rejected(self):
        text = '之前🙂；现在需要复查。'
        span = r.quote_spans(text, ['现在需要复查'])[0]
        self.assertEqual(text[span['start']:span['end']], span['text'])
        self.assertEqual(span['answer_sha256'], r.sha(text.encode()))
        with self.assertRaises(ValueError):
            r.quote_spans(text, ['已经复查'])
        with self.assertRaises(ValueError):
            r.quote_spans('复查复查', ['复查'])

    def test_reporting_preserves_missing_zero_gates_and_denominator(self):
        cells = [dict(family='a', language='en', group='g', reason=None,
                      fitness_withheld=False, structural_flag_withheld=False,
                      provisional_eligible={'score': 0}),
                 dict(family='a', language='zh-Hans', group='g', reason='judge_gap_at_least2',
                      fitness_withheld=True, structural_flag_withheld=False,
                      provisional_eligible={'score': None})]
        card = {'method': 'frozen', 'category_comparisons': [], 'models': [{
            'model': 'm', 'cells': cells, 'provisional_eligible_groups': {'g': {'score': None}},
            'raw_overall': {'score': None}, 'eligible_overall': {'score': None},
            'critical_missing_present_or_unclear': 1}]}
        original = deepcopy(card)
        result = r.reporting_path(card)
        row = result['categories'][0]
        self.assertEqual(row['planned_judgments'], 4)
        self.assertEqual(row['available_provisional_cells'], 1)  # genuine zero is present
        self.assertIsNone(row['saved_provisional_score'])
        self.assertEqual(row['blockers'][0]['reasons'], ['judge_gap_at_least2', 'family_fitness_withheld'])
        self.assertIsNone(result['overall'][0]['official'])
        self.assertEqual(result['replacement_grades'], 0)
        self.assertEqual(card, original)

    def test_export_never_overwrites_and_hashes_output(self):
        with TemporaryDirectory() as directory, patch.object(r, 'render', return_value='fixture report'):
            dest = Path(directory) / 'report'
            manifest = r.export({'official_overall': None}, dest)
            for name, digest in manifest.items():
                self.assertEqual(r.sha((dest / name).read_bytes()), digest)
            before = (dest / 'REPORT.json').read_bytes()
            with self.assertRaises(FileExistsError):
                r.export({'official_overall': 100}, dest)
            self.assertEqual((dest / 'REPORT.json').read_bytes(), before)

    def test_cli_uses_read_only_report_path(self):
        from scripts import beta
        value = {'official_overall': None, 'new_paid_calls': 0}
        out = io.StringIO()
        with patch.object(r, 'build', return_value=value), patch.object(r, 'render', return_value='fixture'), \
             patch.object(beta, 'status', side_effect=AssertionError('No ledger/status lookup')), redirect_stdout(out):
            self.assertIs(beta.main(['reliability', '--json']), value)
        self.assertEqual(json.loads(out.getvalue()), value)

    def test_cli_missing_sources_are_unavailable_not_reconstructed(self):
        from scripts import beta
        from contextlib import redirect_stderr
        error = io.StringIO()
        with patch.object(r, 'build', side_effect=FileNotFoundError('saved V2 source absent')), \
             patch.object(r, 'render', side_effect=AssertionError('Do not invent a report')), \
             redirect_stderr(error), self.assertRaises(SystemExit) as stopped:
            beta.main(['reliability'])
        self.assertEqual(stopped.exception.code, 2)
        self.assertIn('requires intact local V2 saved sources', error.getvalue())


if __name__ == '__main__':
    unittest.main()
