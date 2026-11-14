"""Small in-memory journal projection tests; no native installation or call."""
from copy import deepcopy
import sqlite3
import unittest

from benchmark.partner_beta import parent_projection_checkpoint as cp


class ParentProjectionTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.db.execute('CREATE TABLE meta (key TEXT PRIMARY KEY,value TEXT)')
        for table in cp.TABLES:
            self.db.execute('CREATE TABLE '+table+' (id TEXT PRIMARY KEY,data TEXT)')
        self.db.execute('CREATE TABLE events (seq INTEGER PRIMARY KEY,body TEXT,hash TEXT)')
        self.meta = {'project_id': 'offline-structural-fixture'}
        self.db.execute('INSERT INTO meta VALUES (?,?)', ('project', cp.native.p.encoded(self.meta)))
        self.parent = {'id': 'old', 'state': 'closed', 'reserve': 3200000,
                       'plan': {'fixture': True}, 'plan_sha256': 'fixture', 'closure': {'closed': True}}
        self.events = []
        self.append('units', 'old', self.parent)
        self.db.commit(); self.db.execute('BEGIN')
        self.snapshot = {'metadata': self.meta, 'tables': {'units': {'old': self.parent},
                         'requests': {}, 'operations': {}}, 'events': self.events}
        self.cp = cp.ParentProjection.bind_validated(self.db, self.snapshot,
            parent_sha256='fixed-parent', context_sha256='fixed-context', allowed_new_unit='new')

    def append(self, table, key, value, *, write_row=True):
        seq = len(self.events)+1
        previous = self.events[-1]['hash'] if self.events else 'genesis'
        body = {'seq': seq, 'previous': previous, 'action': 'set',
                'row': {'table': table, 'key': key, 'value': deepcopy(value)}}
        encoded = cp.native.p.encoded(body); digest = cp.native.p.sha(body)
        self.db.execute('INSERT INTO events VALUES (?,?,?)', (seq, encoded, digest))
        if write_row:
            self.db.execute('INSERT OR REPLACE INTO '+table+' VALUES (?,?)',
                            (key, cp.native.p.encoded(value)))
        self.events.append({'seq': seq, 'body': encoded, 'hash': digest})

    def read(self, **kwargs):
        return self.cp.read(self.db, parent_sha256='fixed-parent',
                            context_sha256=kwargs.get('context', 'fixed-context'))

    def unit(self):
        return {'id': 'new', 'state': 'admitted', 'reserve': 2660000,
                'plan': {'fixture': True}, 'plan_sha256': 'fixture', 'closure': None}

    def test_parent_projection_matches_and_is_not_native_authority(self):
        value = self.read()
        self.assertEqual(value.tables(), self.snapshot['tables'])
        self.assertEqual(value.tail_count, 0)
        self.assertFalse(hasattr(value, 'accounting'))
        self.assertFalse(hasattr(value, 'permit'))

    def test_context_change_refused(self):
        with self.assertRaisesRegex(ValueError, 'context changed'):
            self.read(context='changed-source-or-installation')

    def test_inherited_row_change_without_event_refused(self):
        row = {**self.parent, 'reserve': 1}
        self.db.execute('UPDATE units SET data=? WHERE id=?', (cp.native.p.encoded(row), 'old'))
        with self.assertRaisesRegex(ValueError, 'journal/table'):
            self.read()

    def test_prefix_bytes_even_with_rehashed_event_refused(self):
        text = self.events[0]['body'] + ' '
        self.db.execute('UPDATE events SET body=?,hash=? WHERE seq=1', (text, cp._sha(text.encode())))
        with self.assertRaisesRegex(ValueError, 'prefix bytes'):
            self.read()

    def test_missing_prefix_refused(self):
        self.db.execute('DELETE FROM events')
        with self.assertRaisesRegex(ValueError, 'Truncated inherited'):
            self.read()

    def test_native_bad_retained_input_not_replaced_by_good_database(self):
        changed = deepcopy(self.snapshot)
        changed['events'][0]['body'] += ' '
        with self.assertRaisesRegex(ValueError, 'Native retained input differs'):
            cp.ParentProjection.bind_validated(self.db, changed,
                parent_sha256='fixed-parent', context_sha256='fixed-context', allowed_new_unit='new')

    def test_complete_new_tail_and_rows(self):
        unit = self.unit(); self.append('units', 'new', unit)
        operation = {'id': 'admit:new', 'state': 'pending_ack', 'action': 'admit'}
        self.append('operations', 'admit:new', operation)
        self.append('operations', 'admit:new', {**operation, 'state': 'acknowledged'})
        running = {**unit, 'state': 'running', 'deadline': '2030-01-01T00:00:00Z'}
        self.append('units', 'new', running)
        got = self.read()
        self.assertEqual(got.tail_count, 4)
        self.assertEqual(got.tables()['units']['old'], self.parent)
        self.assertEqual(got.tables()['units']['new'], running)

    def test_unlogged_row_or_missing_tail_row_refused(self):
        self.append('units', 'new', self.unit(), write_row=False)
        with self.assertRaisesRegex(ValueError, 'journal/table'):
            self.read()

    def test_inherited_change_with_valid_chain_refused(self):
        self.append('units', 'old', {**self.parent, 'reserve': 1})
        with self.assertRaisesRegex(ValueError, 'Inherited row'):
            self.read()

    def test_reordered_or_corrupt_tail_refused(self):
        self.append('units', 'new', self.unit())
        self.db.execute("UPDATE events SET hash='changed' WHERE seq=2")
        with self.assertRaisesRegex(ValueError, 'Mutable event chain'):
            self.read()

    def test_native_transition_forbids_request_retry(self):
        request = {'id': 'request', 'unit': 'new', 'state': 'reserved',
                   'exposure': 100, 'value': None, 'outcome': None}
        self.append('requests', 'request', request)
        self.append('requests', 'request', {**request, 'state': 'unknown'})
        self.assertEqual(self.read().tables()['requests']['request']['state'], 'unknown')
        self.append('requests', 'request', request)
        with self.assertRaisesRegex(ValueError, 'retry/release'):
            self.read()

    def test_foreign_unit_refused(self):
        self.append('units', 'foreign', {**self.unit(), 'id': 'foreign'})
        with self.assertRaisesRegex(ValueError, 'Foreign prospective unit'):
            self.read()

    def test_executable_schema_refused(self):
        self.db.execute('CREATE VIEW injected AS SELECT * FROM events')
        with self.assertRaisesRegex(ValueError, 'schema'):
            self.read()

    def test_projection_is_explicitly_insufficient_for_financial_acceptance(self):
        # Positive reserves are structurally valid transitions. The original
        # plan/envelope, usage and no-resend validators must still be applied.
        self.append('units', 'new', {**self.unit(), 'reserve': 1})
        projected = self.read()
        self.assertEqual(projected.tables()['units']['new']['reserve'], 1)
        self.assertFalse(hasattr(projected, 'accounting'))
        self.assertFalse(hasattr(projected, 'admit'))


if __name__ == '__main__':
    unittest.main()
