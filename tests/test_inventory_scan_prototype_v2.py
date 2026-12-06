"""Isolated directory mechanics only; never creates a store or calls a model."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from benchmark.partner_beta import inventory_scan_prototype_v2 as scan


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='clinreason-inventory-mechanics-')
        self.root = Path(self.tmp.name); (self.root/'work').mkdir()

    def tearDown(self): self.tmp.cleanup()

    def touch(self, rel):
        path = self.root/'work'/rel; path.parent.mkdir(parents=True, exist_ok=True); path.touch()
        return path

    def test_complete_membership_matches_original_including_hidden_and_sidecars(self):
        for name in ('a/aggregate.sqlite', '.hidden/x/ledger.sqlite', 'a/aggregate.sqlite-wal',
                     'a/aggregate.sqlite-shm', 'a/aggregate.sqlite-journal', 'b/plain.json',
                     'many/deep/parts/another.sqlite', 'a/not-a-ledger.txt'):
            self.touch(name)
        self.assertEqual(scan.inventory(self.root), scan.original._inventory(self.root))
        self.assertGreater(len(scan.inventory(self.root)), 1)

    def test_empty_tree_and_missing_root(self):
        self.assertEqual(scan.inventory(self.root), ())
        with self.assertRaises(ValueError): scan.inventory(self.root/'absent')

    def test_directory_symlink_refused_by_both_scanners(self):
        (self.root/'outside').mkdir(); (self.root/'work'/'link').symlink_to(self.root/'outside', target_is_directory=True)
        for fn in (scan.inventory, scan.original._inventory):
            with self.assertRaises(ValueError): fn(self.root)

    def test_ledger_symlink_refused_early_not_hidden(self):
        target = self.root/'outside.sqlite'; target.touch()
        (self.root/'work'/'aggregate.sqlite').symlink_to(target)
        with self.assertRaises(ValueError): scan.inventory(self.root)

    def test_permission_or_disappearing_directory_fails_closed(self):
        with patch.object(scan.os, 'open', side_effect=PermissionError('isolated simulated access failure')):
            with self.assertRaisesRegex(ValueError, 'Cannot enumerate'): scan.inventory(self.root)

    def test_no_memoization_new_and_removed_ledger_are_visible(self):
        before = scan.inventory(self.root)
        path = self.touch('new/aggregate.sqlite-journal')
        after = scan.inventory(self.root)
        self.assertNotEqual(before, after)
        path.unlink(); self.assertEqual(scan.inventory(self.root), before)

    def test_descriptor_is_closed_when_scan_raises(self):
        real_close = scan.os.close
        with patch.object(scan.os, 'scandir', side_effect=PermissionError('isolated failure')) as mocked, \
                patch.object(scan.os, 'supports_fd', {mocked}), patch.object(scan.os, 'close', wraps=real_close) as close:
            with self.assertRaises(ValueError): scan.inventory(self.root)
            self.assertEqual(close.call_count, 1)


if __name__ == '__main__': unittest.main()
