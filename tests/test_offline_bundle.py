"""Packaging checks over real saved beta material, not a model simulation."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import stat
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from benchmark.partner_beta import offline_bundle as bundle


class OfflineBundleTests(unittest.TestCase):
    def test_manifest_overhead_is_bounded_separately_from_payload(self):
        payload = b'fixture'
        manifest = {'format': 'clinreason-offline-beta-bundle', 'local_only': True,
                    'live_admission': False, 'members': {'fixture.txt': {
                        'bytes': len(payload), 'sha256': bundle.sha(payload)}}}
        raw = json.dumps(manifest).encode()
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / 'fixture.zip'
            with zipfile.ZipFile(path, 'x') as archive:
                for name, data in [('fixture.txt', payload), (bundle.MANIFEST_NAME, raw)]:
                    info = zipfile.ZipInfo(name);info.external_attr = (stat.S_IFREG | 0o644) << 16
                    archive.writestr(info, data)
            with patch.object(bundle, 'MAX_TOTAL_BYTES', len(payload)), \
                 patch.object(bundle, 'MAX_MANIFEST_BYTES', len(raw)):
                self.assertEqual(bundle.verify(path)['uncompressed_bytes'], len(payload) + len(raw))
            with patch.object(bundle, 'MAX_MANIFEST_BYTES', len(raw) - 1), self.assertRaisesRegex(ValueError, 'manifest exceeds'):
                bundle.verify(path)
            with patch.object(bundle, 'MAX_TOTAL_BYTES', len(payload) - 1), self.assertRaisesRegex(ValueError, 'payload limit'):
                bundle.verify(path)

    def test_allowlist_excludes_native_runtime_and_credentials(self):
        selected = bundle.members()
        self.assertIn('scripts/beta.py', selected)
        self.assertIn('reports/beta_handoff/report.json', selected)
        self.assertIn('data/authoring/batch_s_cases.json', selected)
        self.assertEqual(selected['README.md'], 'docs/BETA_BUNDLE_README.md')
        self.assertNotIn('benchmark/partner_beta/runner.py', selected)
        for name in selected:
            bundle.safe_name(name)
            self.assertNotIn('data/fixtures/', name)
            self.assertFalse(name.endswith(('.sqlite', '.sqlite3')))

    def test_private_or_escaping_paths_are_rejected(self):
        for name in ('../secret', '/secret', './script.py', 'a/../b', 'a\\b', '.env.local',
                     'nested/.env', 'work/results.json', '.git/config', 'purchasedAssets/data.json'):
            with self.subTest(name=name), self.assertRaises(ValueError): bundle.safe_name(name)

    def test_linked_changed_or_credential_like_source_is_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve(); source = root/'source.py'
            source.write_text('safe')
            (root/'linked.py').symlink_to(source)
            with patch.object(bundle, 'ROOT', root):
                self.assertEqual(bundle._read_source('source.py'), b'safe')
                with self.assertRaisesRegex(ValueError, 'linked'): bundle._read_source('linked.py')
                source.write_text('key = "' + 'sk-' + 'a'*30 + '"')
                with self.assertRaisesRegex(ValueError, 'credential pattern'): bundle._read_source('source.py')
                source.write_text('safe')
                with patch.object(bundle, 'MAX_FILE_BYTES', 2), self.assertRaisesRegex(ValueError, 'oversized'):
                    bundle._read_source('source.py')

    def test_bundle_is_deterministic_preserves_bytes_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            first = bundle.build(root/'first'); second = bundle.build(root/'second')
            self.assertEqual(first['archive_sha256'], second['archive_sha256'])
            verified = bundle.verify(first['archive'])
            self.assertEqual(first['payload_files'], verified['files'])
            self.assertFalse(verified['manifest']['redistribution_cleared'])
            self.assertFalse(verified['manifest']['provider_provenance_authenticated_by_manifest'])
            self.assertFalse(verified['manifest']['financial_ledgers_included'])
            with zipfile.ZipFile(first['archive']) as archive:
                for name, entry in verified['manifest']['members'].items():
                    self.assertEqual(archive.read(name), (bundle.ROOT/entry['source_path']).read_bytes())
            before = Path(first['archive']).read_bytes()
            with self.assertRaisesRegex(ValueError, 'already exists'): bundle.build(root/'first')
            self.assertEqual(Path(first['archive']).read_bytes(), before)

    def test_modified_archive_fails_integrity(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve(); result = bundle.build(root/'original')
            modified = root/'modified.zip'
            with zipfile.ZipFile(result['archive']) as source, zipfile.ZipFile(modified, 'x') as target:
                for info in source.infolist():
                    raw = source.read(info.filename)
                    if info.filename == 'README.md': raw += b'changed'
                    target.writestr(info, raw)
            with self.assertRaisesRegex(ValueError, 'integrity mismatch'): bundle.verify(modified)

    def test_build_never_calls_network_credentials_or_sql(self):
        # Test is repeatable both natively and inside the self-contained bundle.
        import benchmark.local_settings
        with tempfile.TemporaryDirectory() as temporary, \
             patch('socket.socket', side_effect=AssertionError('No network')) as network, \
             patch('benchmark.local_settings.read_setting', side_effect=AssertionError('No credentials')) as keys, \
             patch('sqlite3.connect', side_effect=AssertionError('No SQL')) as sql:
            value = bundle.build(Path(temporary).resolve()/'offline')
            self.assertEqual(value['new_paid_calls'], 0)
            self.assertEqual((network.call_count, keys.call_count, sql.call_count), (0, 0, 0))

    def test_extracted_package_runs_real_saved_commands_outside_repository(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve(); result = bundle.build(root/'output')
            extracted = root/'extracted'; extracted.mkdir()
            with zipfile.ZipFile(result['archive']) as archive:
                archive.extractall(extracted)  # Builder output was verified: no links/absolute/.. members.
            env = {'PATH': os.defpath, 'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONUTF8': '1'}
            # No inherited API credentials, PYTHONPATH, checkout or native journal dependency.
            def run(*args):
                completed = subprocess.run([sys.executable, '-m', 'scripts.beta', *args, '--json'],
                    cwd=extracted, env=env, capture_output=True, text=True, timeout=30, check=True)
                return json.loads(completed.stdout)
            status = run('status')
            self.assertFalse(status['budget']['local_ledger_matches_closed_snapshot'])
            self.assertFalse(status['budget']['fresh_admission_check'])
            for command in ('scores', 'example', 'diagnostics', 'trace', 'report', 'comparisons'):
                self.assertIsInstance(run(command), dict)
            self.assertEqual(run('comparisons','--model','MiniMax-M3','--peer','gemini-4-argon'),
                             run('comparisons'))
            focused_pair = subprocess.run([sys.executable, '-m', 'scripts.beta', 'comparisons',
                '--model', 'MiniMax-M3', '--peer', 'gemini-4-argon', '--language', 'zh-Hans'],
                cwd=extracted, env=env, capture_output=True, text=True, timeout=30, check=True)
            self.assertIn('MiniMax-M3 − gemini-4-argon', focused_pair.stdout)
            self.assertIn('同型号', focused_pair.stdout)
            for language, label in (('en', 'separate observations before scoring'),
                                    ('zh-Hans', '先区分观察到什么')):
                example = subprocess.run([sys.executable, '-m', 'scripts.beta', 'example', '--language', language],
                    cwd=extracted, env=env, capture_output=True, text=True, timeout=30, check=True)
                self.assertIn(label, example.stdout)
                self.assertIn('hypothesis_and_direct', example.stdout)
                self.assertIn('missing_review', example.stdout)
            self.assertEqual(run('example', '--language', 'zh-Hans'), run('example'))
            fidelity = run('example', '--contrast', 'source_fidelity')
            self.assertEqual(fidelity, run('example', '--contrast', 'source_fidelity', '--language', 'zh-Hans'))
            self.assertEqual(fidelity['provider_calls'], 0)
            self.assertIsNone(fidelity['examples']['missing']['delivery_count'])
            self.assertIsNone(fidelity['examples']['missing']['category_score'])
            actions = run('example', '--contrast', 'action_components')
            self.assertEqual(actions['authored_records'], 8)
            self.assertEqual(actions['received_model_reviews'], 0)
            self.assertEqual(actions, run('example', '--contrast', 'action_components', '--language', 'zh-Hans'))
            coverage = run('example', '--contrast', 'coverage')
            self.assertEqual(coverage['scenarios']['at_each_group_floor']['complete'], 64)
            self.assertIsNone(coverage['scenarios']['one_triage_score_missing']['overall'])
            contrast = run('example', '--contrast', 'ambiguous_faintness', '--language', 'zh-Hans')
            self.assertFalse(contrast['authored_design_example']['model_observation'])
            self.assertEqual(contrast['canonical']['overall']['missing'], 68)
            self.assertEqual(contrast['finer_pilot']['bounded_ordinal'], 1)
            self.assertEqual(run('diagnostics', '--family', 'HC-MT-TRIAGE-020'), run('diagnostics'))
            detail = subprocess.run([sys.executable, '-m', 'scripts.beta', 'diagnostics',
                '--family', 'HC-MT-TRIAGE-020', '--language', 'zh-Hans'],
                cwd=extracted, env=env, capture_output=True, text=True, timeout=30, check=True)
            self.assertIn('缺少配对，无法比较', detail.stdout)
            value = run('submission-template')
            local = root/'submission.json'; local.write_text(json.dumps(value))
            preview = run('submission', '--input', str(local))
            self.assertEqual(preview['overall']['missing'], 68)
            self.assertFalse(preview['measured_model_performance'])
            focused = run('submission', '--input', str(local), '--family', value['records'][0]['family_id'])
            self.assertEqual(focused, preview)  # Display focus cannot change scoring/JSON scope.
            submitted = run('submission-report', '--input', str(local), '--output-dir', str(root/'local-report'))
            self.assertEqual(submitted['canonical'], {k:v for k,v in preview.items() if k!='coverage_preview'})
            self.assertEqual(submitted['coverage_preview'], preview['coverage_preview'])
            self.assertEqual(submitted['finer_pilot']['unavailable'], 10)
            self.assertTrue((root/'local-report/MANIFEST.json').is_file())
            row = next(r for r in value['records'] if r['family_id']=='HC-MT-MEDSAFE-019' and r['language']=='en')
            row['stages']['initial']['answer']={'state':'provided','text':'Offline authored packet fixture.'}
            local.write_text(json.dumps(value))
            finer = run('finer-packet', '--input', str(local), '--criterion', 'HC-MT-MEDSAFE-019/initial/1', '--reviewer', 'fixture')
            self.assertEqual(finer['answer']['text'], 'Offline authored packet fixture.')
            self.assertEqual(finer['new_paid_calls'], 0)
            report = run('report', '--output-dir', str(root/'report'))
            self.assertEqual(report['broad_study']['coverage']['usable'], 293)
            self.assertTrue((root/'report/REPORT_ZH.md').is_file())
            integrated = subprocess.run([sys.executable, '-m', 'benchmark.partner_beta.category_workflow',
                'integrate', '--answers', str(root/'report/answers.json'),
                '--reviews', str(root/'report/reviews.json'), '--output-dir', str(root/'combined')],
                cwd=extracted, env=env, capture_output=True, text=True, timeout=30, check=True)
            attached = json.loads(integrated.stdout)
            self.assertEqual(attached['case_import']['summary']['review_counts'], {'missing_review': 48})
            self.assertEqual((root/'combined/report.json').read_bytes(), (root/'report/report.json').read_bytes())
            self.assertEqual((root/'combined/IMPORTED_ANSWERS.json').read_bytes(), (root/'report/answers.json').read_bytes())
            self.assertTrue((root/'combined/CASE_IMPORT_ZH.md').is_file())
            # Commands do not create credentials, runtime data or cached bytecode.
            self.assertFalse((extracted/'work').exists())
            self.assertFalse((extracted/'.env.local').exists())
            self.assertFalse(list(extracted.rglob('__pycache__')))
            for name, item in bundle.verify(result['archive'])['manifest']['members'].items():
                self.assertEqual(hashlib.sha256((extracted/name).read_bytes()).hexdigest(), item['sha256'])


if __name__ == '__main__': unittest.main()
