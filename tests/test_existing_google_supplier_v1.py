"""New no-network supplier checks; never read the project's real key."""
from copy import deepcopy
from pathlib import Path
import os
import tempfile
import unittest
from unittest.mock import patch

from benchmark.partner_beta import existing_google_supplier_v1 as s


class ExistingSupplierTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='clinreason-supplier-')
        self.path = Path(self.temp.name).resolve() / 'fake.env'
        self.path.write_text('GEMINI_API_KEY=FAKE-ONLY-NOT-A-CREDENTIAL\n')
        os.chmod(self.path, 0o600)
        self.metadata = s.exact.pack(s.exact.existing.credential_identity(self.path))
        self.guard_calls = 0
        self.socket = patch('socket.socket', side_effect=AssertionError('No network'))
        self.socket_mock = self.socket.start()

    def tearDown(self):
        self.socket_mock.assert_not_called()
        self.socket.stop(); self.temp.cleanup()

    def guard(self):
        self.guard_calls += 1

    def read(self, profile=None, guard=None):
        return s._read_claimed_source(self.path, self.metadata, profile or s.PROFILE, guard or self.guard)

    def test_literal_fake_file_no_environment_fallback(self):
        with patch.dict(os.environ, {'GEMINI_API_KEY':'MUST-NOT-USE'}):
            self.assertEqual(self.read(), 'FAKE-ONLY-NOT-A-CREDENTIAL')
        self.assertEqual(self.guard_calls, 2)

    def test_profile_change_denied_before_read(self):
        for field in ('endpoint', 'model', 'auth_style'):
            profile = {**s.PROFILE, field:'different'}
            with patch('benchmark.local_settings.read_setting') as reader:
                with self.assertRaises(ValueError):self.read(profile=profile)
                reader.assert_not_called()

    def test_unclaimed_supplier_cannot_read(self):
        supplier=s.ExistingGoogleSupplier('uninstalled', 'uninstalled',
            {'metadata':self.metadata}, {})
        with patch('benchmark.local_settings.read_setting') as reader:
            with self.assertRaisesRegex(ValueError, 'active application-owned'):supplier(s.PROFILE)
            reader.assert_not_called()

    def test_exact_metadata_change_denies_before_read(self):
        self.path.write_text('GEMINI_API_KEY=DIFFERENT-FAKE\n')
        with patch('benchmark.local_settings.read_setting') as reader:
            with self.assertRaisesRegex(ValueError, 'metadata mismatch'):self.read()
            reader.assert_not_called()

    def test_mutation_during_read_denied(self):
        def changed(*args, **kwargs):
            self.path.write_text('GEMINI_API_KEY=CHANGED-FAKE\n')
            return 'FAKE'
        with patch('benchmark.local_settings.read_setting', side_effect=changed):
            with self.assertRaisesRegex(ValueError, 'metadata mismatch'):self.read()

    def test_guard_failure_before_or_after_read(self):
        for failure in (1,2):
            calls=[]
            def guard():
                calls.append(1)
                if len(calls)==failure:raise ValueError('Lost claim')
            with patch('benchmark.local_settings.read_setting', return_value='FAKE') as reader:
                with self.assertRaisesRegex(ValueError,'Lost claim'):self.read(guard=guard)
                self.assertEqual(reader.call_count,failure-1)

    def test_reader_errors_and_malformed_values_never_echo_secret(self):
        with patch('benchmark.local_settings.read_setting',side_effect=ValueError('PRIVATE-CONTENT')):
            with self.assertRaises(ValueError) as caught:self.read()
            self.assertNotIn('PRIVATE-CONTENT',str(caught.exception))
        for value in ('', 'FAKE WITH SPACE', None, '非ASCII'):
            with patch('benchmark.local_settings.read_setting',return_value=value):
                with self.assertRaises(ValueError):self.read()

    def test_lossless_nanosecond_transport(self):
        metadata=deepcopy(self.metadata)
        self.assertIsInstance(metadata['stat_decimal']['mtime_ns'],str)
        self.assertEqual(s.exact.unpack(metadata)['mtime_ns'],self.path.stat().st_mtime_ns)
        metadata['stat_decimal']['mtime_ns']=int(metadata['stat_decimal']['mtime_ns'])
        with self.assertRaises(ValueError):s.exact.unpack(metadata)


if __name__=='__main__':unittest.main()
