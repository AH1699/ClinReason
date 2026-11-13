"""Small transaction-capture fixtures, never actual project startup."""
from pathlib import Path
import sqlite3
import tempfile
import unittest

from scripts.action_start_ack_diagnostic import retain_comparison, failed_event, b
from benchmark.partner_beta.journal_prefix_identity import JournalPrefix, PrefixMismatch


class StartAckCaptureTests(unittest.TestCase):
    def test_snapshot_fault_is_separate_from_same_transaction_text_and_blob(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); saved = root / 'saved.sqlite'; current = root / 'current.sqlite'
            text = b.p.encoded({'seq': 1, 'example': '核对记录'})
            event_hash = b.p.sha({'seq': 1, 'example': '核对记录'})
            for path in (saved, current):
                with sqlite3.connect(path) as db:
                    db.execute('CREATE TABLE events(seq INTEGER, body TEXT, hash TEXT)')
                    db.execute('INSERT INTO events VALUES(1,?,?)', (text, event_hash))
            output = root / 'capture'; output.mkdir()
            with sqlite3.connect(current) as db:
                db.execute('BEGIN IMMEDIATE')
                changed = text[:3] + '\x00' + text[4:]
                result = retain_comparison(output, db, {'seq': 1, 'body': changed, 'hash': event_hash},
                                            changed.encode(), saved)
                self.assertTrue(result['db_in_transaction'])
                self.assertFalse(result['comparisons']['snapshot_checked_raw']['equal_to_archive'])
                self.assertEqual(result['comparisons']['snapshot_checked_raw']['first_differing_byte'], 3)
                for name in ('same_transaction_text', 'same_transaction_blob'):
                    self.assertTrue(result['comparisons'][name]['equal_to_archive'])
                self.assertFalse(result['representations']['snapshot_checked_raw']['strict_json_valid'])
                self.assertNotIn('核对', str(result))
                for mark in result['representations'].values():
                    self.assertTrue((output / mark['local_file']).is_file())
                db.rollback()

    def test_transaction_change_is_captured_without_normalizing_or_committing(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); saved = root / 'saved.sqlite'; current = root / 'current.sqlite'
            text = '{"seq":1}'; event_hash = b.p.sha({'seq': 1})
            for path in (saved, current):
                with sqlite3.connect(path) as db:
                    db.execute('CREATE TABLE events(seq INTEGER, body TEXT, hash TEXT)')
                    db.execute('INSERT INTO events VALUES(1,?,?)', (text, event_hash))
            output = root / 'capture'; output.mkdir()
            with sqlite3.connect(current) as db:
                db.execute('BEGIN IMMEDIATE'); db.execute('UPDATE events SET body=?', (text + ' ',))
                result = retain_comparison(output, db, {'seq': 1, 'body': text, 'hash': event_hash},
                                            text.encode(), saved)
                self.assertTrue(result['comparisons']['snapshot_checked_raw']['equal_to_archive'])
                self.assertFalse(result['comparisons']['same_transaction_blob']['equal_to_archive'])
                self.assertTrue(result['representations']['same_transaction_blob']['strict_json_valid'])
                db.rollback()
                self.assertEqual(db.execute('SELECT body FROM events').fetchone()[0], text)

    def test_exact_prefix_exception_input_is_recovered_from_its_own_trace(self):
        observed = {'seq': 1, 'body': '{}', 'hash': 'changed'}
        witness = JournalPrefix('fixture', ((1, 'expected', 'expected', 2),))
        try: witness.check([observed])
        except PrefixMismatch as exc:
            row, raw = failed_event(exc)
            self.assertIs(row, observed); self.assertEqual(raw, b'{}')
        else: self.fail('Expected mismatch')


if __name__ == '__main__': unittest.main()
