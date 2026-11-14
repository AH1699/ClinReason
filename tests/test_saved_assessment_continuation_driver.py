"""Local one-shot/ownership checks; provider calls are forbidden."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import run_saved_assessment_continuation as driver


class ContinuationDriverTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='clinreason-driver-test-')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        (self.root/'data/audit').mkdir(parents=True)
        (self.root/driver.LEASE).parent.mkdir(parents=True)
        root = patch.object(driver, 'ROOT', self.root)
        root.start(); self.addCleanup(root.stop)
        for name in ('socket.socket', 'socket.create_connection', 'benchmark.local_settings.read_setting'):
            denied = patch(name, side_effect=AssertionError('No network/key in driver checks'))
            denied.start(); self.addCleanup(denied.stop)

    def test_any_consumed_marker_refuses_before_source_install_or_sender(self):
        with patch.object(driver.b, 'sources', side_effect=AssertionError('No installation')), \
             patch.object(driver.b.op, 'run', side_effect=AssertionError('No sender')):
            for name in (driver.START, driver.RESULT, driver.CLOSEOUT, driver.ERROR):
                path = self.root/name; path.write_text('{}')
                with self.subTest(marker=name), self.assertRaisesRegex(ValueError, 'Consumed driver'):
                    driver.readiness()
                path.unlink()

    def test_missing_native_proof_never_admits_or_installs_supplier(self):
        with patch.object(driver.b, 'installed', side_effect=AssertionError('No installation')), \
             patch.object(driver.b.op, 'run', side_effect=AssertionError('No sender')):
            with self.assertRaises(FileNotFoundError): driver.run()
        self.assertFalse((self.root/driver.START).exists())

    def test_exclusive_process_lease_refuses_second_owner(self):
        with driver.exclusive_owner():
            with self.assertRaises(BlockingIOError):
                with driver.exclusive_owner(): self.fail('Second owner acquired')
        with driver.exclusive_owner(): pass

    def test_linked_lease_is_refused(self):
        target = self.root/'foreign'; target.write_text('')
        (self.root/driver.LEASE).symlink_to(target)
        with self.assertRaises(OSError):
            with driver.exclusive_owner(): self.fail('Linked lease acquired')

    def test_receipts_cannot_overwrite_consumed_history(self):
        driver.save(driver.START, {'old': 'preserve'})
        with self.assertRaises(FileExistsError): driver.save(driver.START, {'new': 'replace'})
        self.assertEqual(driver.b.p.read(self.root/driver.START), {'old': 'preserve'})


if __name__ == '__main__': unittest.main()
