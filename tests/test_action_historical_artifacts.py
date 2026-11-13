"""Focused prospective catalogue tests; never edits or activates old evidence."""
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from benchmark.partner_beta import action_historical_artifacts as h
from benchmark.partner_beta import action_observation_binding as b


class HistoricalArtifactTests(unittest.TestCase):
    def test_original_runtime_map_preserved_and_scope_restored(self):
        digest = h.p.digest
        with h.catalogue():
            actual = h.historical_sources()
            expected = b.previous.facts()['registration']['plan']['sources_sha256']
            self.assertEqual(actual, expected)
            self.assertIs(h.p.digest, digest)
            self.assertFalse(h.ALLOWED.intersection(actual))
        self.assertIs(h.historical.sources, h.ORIGINAL_SOURCES)
        self.assertFalse(h._active)
        with self.assertRaisesRegex(ValueError, 'not installed'):
            h.historical_sources()

    def test_artifact_or_original_proof_corruption_is_refused(self):
        items = h.artifacts(); digest = h.p.digest
        for path in [next(iter(items.values()))['artifact_path'], h.historical.PROOF]:
            with self.subTest(path=path), patch.object(h.p, 'digest', side_effect=lambda value:
                    'bad' if value == h.p.ROOT / path else digest(value)):
                with self.assertRaises(ValueError):
                    h.artifacts()

    def test_current_executable_corruption_is_not_projected(self):
        digest = h.p.digest
        path = 'benchmark/partner_beta/source_fidelity_transactions.py'
        with h.catalogue(), patch.object(h.p, 'digest', side_effect=lambda value:
                'bad' if value == h.p.ROOT / path else digest(value)):
            with self.assertRaisesRegex(ValueError, 'proof entry|executable source'):
                h.historical_sources()

    def test_artifacts_cannot_be_runtime_sources_or_loaded_modules(self):
        items = h.artifacts(); name = 'tests/test_beta_workflow.py'
        with self.assertRaisesRegex(ValueError, 'Executable source'):
            h.unloaded_nonruntime(items, {name: items[name]['sha256']})
        with patch.dict(sys.modules, {'inert_artifact_import': SimpleNamespace(__file__=str(h.p.ROOT / name))}):
            with self.assertRaisesRegex(ValueError, 'imported'):
                h.unloaded_nonruntime(items, {})

    def test_current_cli_is_separately_pinned_and_interface_checked(self):
        digest = h.p.digest
        with patch.object(h.p, 'digest', side_effect=lambda value:
                'bad' if value == h.p.ROOT / 'scripts/beta.py' else digest(value)):
            with self.assertRaisesRegex(ValueError, 'Current executable source'):
                h.current_executables()
        with self.assertRaisesRegex(ValueError, 'interface missing'):
            h.cli_history_interface('CLOSEOUT = "incomplete"')

    def test_exception_restores_scope_and_nested_view_is_refused(self):
        with self.assertRaisesRegex(RuntimeError, 'fixture exit'):
            with h.catalogue():
                with self.assertRaisesRegex(ValueError, 'Nested'):
                    with h.catalogue():
                        self.fail('Nested view entered')
                raise RuntimeError('fixture exit')
        self.assertFalse(h._active)
        self.assertIs(h.historical.sources, h.ORIGINAL_SOURCES)


if __name__ == '__main__':
    unittest.main()
