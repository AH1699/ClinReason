"""Read representation tests; retain the original strict parser and raw hashes."""
from copy import deepcopy
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from benchmark.partner_beta.exact_journal_bytes import JournalBytes, JournalReadConnection, EVENT_QUERY
from benchmark.partner_beta.journal_prefix_identity import JournalPrefix, PrefixMismatch, c


class ExactJournalTests(unittest.TestCase):
    def test_frozen_parser_and_json_loads_receive_identical_original_bytes(self):
        raw = c.p.encoded({'seq': 1, 'value': '核对记录😀', 'previous': 'genesis'}).encode()
        value = JournalBytes(raw)
        self.assertIs(type(value.encode()), bytes)
        self.assertEqual(value.encode(), raw)
        self.assertEqual(c._load(value), c.strict_json(raw, 32 * 1024 * 1024))
        self.assertEqual(json.loads(value), json.loads(raw))
        self.assertIs(deepcopy(value), value)
        with self.assertRaises(ValueError): value.encode('latin-1')
        with self.assertRaises(ValueError): JournalBytes(raw.decode())
        with self.assertRaises(ValueError): c._load(JournalBytes(b'{"x":1,"x":2}'))

    def test_only_exact_event_query_reads_blob_and_preserves_transaction(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'events.sqlite'
            text = c.p.encoded({'seq': 1, 'previous': 'genesis', 'value': '完整原文'})
            event_hash = c.p.sha(json.loads(text))
            with sqlite3.connect(path) as db:
                db.execute('CREATE TABLE events(seq INTEGER,body TEXT,hash TEXT)')
                db.execute('INSERT INTO events VALUES(1,?,?)', (text, event_hash))
                db.commit(); db.row_factory = sqlite3.Row; db.execute('BEGIN IMMEDIATE')
                proxy = JournalReadConnection(db); rows = list(proxy.execute(EVENT_QUERY))
                self.assertTrue(proxy.in_transaction)
                self.assertIs(type(rows[0]['body']), JournalBytes)
                self.assertEqual(rows[0]['body'].encode(), text.encode())
                self.assertEqual(proxy.execute('SELECT body FROM events').fetchone()[0], text)
                self.assertEqual(c.p.sha(c._load(rows[0]['body'])), event_hash)
                db.rollback()
            witness = JournalPrefix.read(path, c.p.digest(path), 1, event_hash)
            self.assertEqual(witness.check(rows), 1)
            rows[0]['body'] = JournalBytes(text.encode() + b' ')
            with self.assertRaises(PrefixMismatch): witness.check(rows)

    def test_corruption_is_not_repaired_by_representation(self):
        raw = b'{"value":"bad\x00text"}'
        body = JournalBytes(raw)
        self.assertEqual(body.encode(), raw)
        with self.assertRaises(ValueError): c._load(body)
        self.assertNotIn('bad', repr(body))


if __name__ == '__main__': unittest.main()
