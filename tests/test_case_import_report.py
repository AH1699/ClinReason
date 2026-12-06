"""Offline integration behavior; fixtures do not represent model measurements."""
from contextlib import redirect_stdout
from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from benchmark.partner_beta import case_import_report as attachment
from benchmark.partner_beta import category_fixture_import, category_workflow, model_report, score_display


class CaseImportReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.value = model_report.build()
        cls.fixture = category_fixture_import.build()

    def inputs(self, root, *, origin=None):
        documents = deepcopy(self.fixture['documents'])
        # The maintained fixture supplies the same import documents as the CLI.
        answers, reviews = documents['answers.json'], documents['reviews.json']
        if origin:
            answers['origin'] = reviews['origin'] = origin
        paths = []
        for name, document in (('answers', answers), ('reviews', reviews)):
            path = root / (name + '.json')
            path.write_bytes((json.dumps(document, ensure_ascii=False, indent=2) + '\n').replace('\n', '\r\n').encode())
            paths.append(path)
        return paths

    def test_exact_inputs_and_all_planned_positions_survive(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = self.inputs(Path(directory))
            files, metadata = attachment.prepare(*paths)
            self.assertEqual(files['IMPORTED_ANSWERS.json'], paths[0].read_bytes())
            self.assertEqual(files['IMPORTED_REVIEWS.json'], paths[1].read_bytes())
            report = json.loads(files['CASE_IMPORT_REPORT.json'])
            self.assertEqual(report['origin'], 'authored_fixture')
            self.assertEqual(report['summary']['answer_counts'], {'complete_answer': 16, 'missing_answer': 8})
            self.assertEqual(report['summary']['review_counts'], {'missing_review': 48})
            self.assertEqual(len(report['rows']), 48)
            self.assertIsNone(report['overall_score']); self.assertIsNone(report['category_score'])
            self.assertFalse(metadata['canonical_coverage_changed'])
            self.assertFalse(metadata['provider_provenance_authenticated'])
            self.assertIn(b'not model results', files['CASE_IMPORT_EN.md'])
            self.assertIn('自编示例', files['CASE_IMPORT_ZH.md'].decode())

    def test_integrated_cli_preserves_scores_and_manifest_without_external_access(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); paths = self.inputs(root); dest = root/'combined'
            before = [p.read_bytes() for p in paths]
            with patch('socket.socket', side_effect=AssertionError('No network')), \
                 patch('sqlite3.connect', side_effect=AssertionError('No ledger')), \
                 patch('benchmark.local_settings.read_setting', side_effect=AssertionError('No credentials')), \
                 redirect_stdout(io.StringIO()) as out:
                category_workflow.main(['integrate', '--answers', str(paths[0]), '--reviews', str(paths[1]),
                                        '--output-dir', str(dest)])
            self.assertEqual(json.loads(out.getvalue())['new_paid_calls'], 0)
            manifest = json.loads((dest/'manifest.json').read_bytes())
            self.assertEqual(manifest['case_import']['new_reservation_usd'], '0.00')
            for name, sha in manifest['files'].items():
                self.assertEqual(hashlib.sha256((dest/name).read_bytes()).hexdigest(), sha)
            self.assertEqual((dest/'report.json').read_bytes(),
                             (json.dumps(self.value, ensure_ascii=False, indent=2)+'\n').encode())
            self.assertEqual(json.loads((dest/'SCORE_DISPLAY.json').read_bytes()), score_display.project(self.value))
            self.assertEqual(json.loads((dest/'report.json').read_bytes())['current_workflow']['previous_case_preparation']['collected_answers'], 0)
            self.assertTrue(all(row['answer'] is None for row in json.loads((dest/'answers.json').read_bytes())['answers']))
            self.assertIn('CASE_IMPORT_EN.md', (dest/'REPORT_EN.md').read_text())
            self.assertEqual([p.read_bytes() for p in paths], before)
            old_manifest = (dest/'manifest.json').read_bytes()
            with self.assertRaises(FileExistsError):
                model_report.export(self.value, dest, case_inputs=paths)
            self.assertEqual((dest/'manifest.json').read_bytes(), old_manifest)

    def test_invalid_inputs_fail_before_creating_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); paths=self.inputs(root); original=paths[0].read_bytes()
            invalid=json.loads(original); invalid['answers'][0]['binding']['language']='invalid'
            for content in (b'{"origin":"authored_fixture","origin":"saved_observations"}',
                            b'{"bad":NaN}', json.dumps(invalid).encode()):
                paths[0].write_bytes(content)
                with self.assertRaises(ValueError):
                    model_report.export(self.value, root/'bad', case_inputs=paths)
                self.assertFalse((root/'bad').exists())

    def test_declared_saved_origin_does_not_authenticate_or_promote_results(self):
        # Deliberate synthetic provenance declaration: it must never authenticate itself.
        with tempfile.TemporaryDirectory() as directory:
            files, metadata=attachment.prepare(*self.inputs(Path(directory), origin='saved_observations'))
            self.assertFalse(metadata['provider_provenance_authenticated'])
            self.assertFalse(metadata['historical_scores_changed'] or metadata['canonical_coverage_changed'])
            self.assertIn(b'provider receipts not authenticated', files['CASE_IMPORT_EN.md'])

    def test_empty_inputs_remain_empty_in_combined_view(self):
        documents=category_workflow.export_documents(category_workflow.load_package())
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); paths=[]
            for name in ('answers.json','reviews.json'):
                path=root/name; path.write_text(json.dumps(documents[name])); paths.append(path)
            files, metadata=attachment.prepare(*paths)
            self.assertEqual(metadata['summary']['answer_counts'], {'missing_answer':24})
            self.assertEqual(metadata['summary']['review_counts'], {'missing_review':48})
            self.assertIn(b'Empty template; no measurements', files['CASE_IMPORT_EN.md'])


if __name__ == '__main__':
    unittest.main()
