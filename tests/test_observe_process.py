"""Exactly two finite local dummy processes; no provider or ledger access."""
import json
from pathlib import Path
import signal
import sys
import tempfile
import unittest
from scripts.observe_process import observe


class ProcessObservationTests(unittest.TestCase):
    def test_normal_dummy(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'normal.jsonl'
            self.assertEqual(observe([sys.executable, '-c', 'import time; time.sleep(.08)'],
                                     path, heartbeat_seconds=.02), 0)
            rows = [json.loads(x) for x in path.read_text().splitlines()]
            self.assertEqual(rows[-1]['event'], 'child_exited')
            self.assertEqual(rows[-1]['returncode'], 0)
            self.assertIsNone(rows[-1]['signal'])
            self.assertTrue(any(x['event']=='child_observed_alive' for x in rows))
            self.assertTrue(all(x['at'] and x['observability_only'] for x in rows))
            # Reusing a destination refuses before another child can be created.
            with self.assertRaises(FileExistsError):
                observe([sys.executable, '-c', 'raise AssertionError'], path)

    def test_terminated_dummy(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'terminated.jsonl'
            code = observe([sys.executable, '-c',
                'import os,signal; os.kill(os.getpid(),signal.SIGTERM)'], path)
            rows = [json.loads(x) for x in path.read_text().splitlines()]
            self.assertEqual(code, -signal.SIGTERM)
            self.assertEqual(rows[-1]['returncode'], -signal.SIGTERM)
            self.assertEqual(rows[-1]['signal_name'], 'SIGTERM')
            self.assertEqual(sum(x['event']=='child_started' for x in rows), 1)
            self.assertFalse(rows[0]['automatic_restart'])
