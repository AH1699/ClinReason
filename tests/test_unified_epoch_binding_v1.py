"""Disposable/read-only source binding checks; never opens a native ledger."""
from copy import deepcopy
from pathlib import Path
import json
import sqlite3
import tempfile
import unittest

from benchmark.partner_beta import unified_epoch_binding_v1 as b
from benchmark.partner_beta.unified_scoring_v1 import sha


class UnifiedEpochBindingTests(unittest.TestCase):
    def setUp(self):
        self.c = sqlite3.connect(':memory:')
        self.l = sqlite3.connect(':memory:')
        self.addCleanup(self.c.close)
        self.addCleanup(self.l.close)
        self.ids = {k: sha({'old': k}) for k in b.FIELDS}
        a = {'parent_sha256': b.PINS[b.LEGACY],
             'owner_retirement_message': 'Sentinel_4dc14c19f23881918eb9f2d10b5d09a6',
             'native_ack_turn': '01a1dd3e-c982-7912-9b5e-e0383cbb82e9',
             'older_liabilities_usd': '81.253258', 'retained_micro': 59760000,
             'envelope_micro': 2660000, 'exclusions': {k: [v] for k, v in self.ids.items()}}
        self.c.executescript('''
            CREATE TABLE authority(id INTEGER, data TEXT);
            CREATE TABLE run(id INTEGER, state TEXT);
            CREATE TABLE audit(id INTEGER);
            CREATE TABLE requests(id TEXT, logical TEXT, semantic TEXT, payload_sha256 TEXT, state TEXT, request TEXT);
            CREATE TABLE cr_finer_v3_units(id TEXT, held_micro INTEGER, state TEXT);
            CREATE TABLE cr_finer_v3_requests(slot INTEGER, id TEXT, state TEXT, request TEXT);
            CREATE TABLE cr_finer_v3_audit(id INTEGER);
        ''')
        self.c.execute('INSERT INTO authority VALUES(1,?)', (json.dumps(a),))
        self.c.execute("INSERT INTO run VALUES(1,'closed')")
        self.c.execute("INSERT INTO cr_finer_v3_units VALUES('finer-clarification-v3',5000000,'closed')")
        self.unknown = {k: sha({'unknown': k}) for k in b.FIELDS}
        self.c.execute("INSERT INTO cr_finer_v3_requests VALUES(20,?,'unknown',?)",
                       (self.unknown['id'], json.dumps(self.unknown)))
        self.c.commit()
        self.l.executescript('CREATE TABLE units(id TEXT,data TEXT); CREATE TABLE requests(id TEXT,data TEXT);')
        for name in b.RETIRED_RUNNING:
            self.l.execute('INSERT INTO units VALUES(?,?)', (name, json.dumps({'id': name, 'state': 'running'})))
        self.l.execute('INSERT INTO requests VALUES(?,?)', (self.ids['id'], json.dumps(self.ids)))
        self.l.commit()
        self.inventory = [
            {'source_table': 'authority', 'source_field': 'retained_micro', 'held_micro': 59760000},
            {'source_table': 'authority', 'source_field': 'envelope_micro', 'held_micro': 2660000},
            {'source_table': 'cr_finer_v3_units', 'unit': 'finer-clarification-v3', 'held_micro': 5000000}]
        self.registry = {'project_history_complete': False, 'records': [
            {'excluded_for_future_dispatch': True, 'real_send_eligible': False,
             'identity': {'canonical_payload_sha256': sha('history-payload'),
                          'semantic_sha256': sha('history-semantic'),
                          'supported_logical_aliases': ['historical-opaque-id']}}]}
        self.screen = {'historical_payload_hashes': [sha('screen-payload')],
                       'historical_semantic_hashes': [sha('screen-semantic')]}

    def collect(self):
        return b.collect(self.c, self.l, self.registry, self.screen, self.inventory)

    def test_timeout_holds_and_retired_states_preserved_without_mutation(self):
        before = list(self.c.iterdump()), list(self.l.iterdump())
        r = self.collect()
        self.assertEqual((list(self.c.iterdump()), list(self.l.iterdump())), before)
        self.assertEqual(r['original_timeout_parent_hold_micro'], 5000000)
        self.assertEqual(r['prior_retained_micro'], 67420000)
        self.assertFalse(r['history_index_complete'])
        self.assertFalse(r['holds_released'])
        self.assertEqual(len(r['retired_legacy_states']), 2)
        for field in b.FIELDS:
            self.assertIn(self.unknown[field], r['blocked'][field])
        self.assertIn(sha('history-payload'), r['blocked']['payload_sha256'])
        self.assertIn(sha('screen-semantic'), r['blocked']['semantic'])

    def test_open_canonical_is_not_mistaken_for_retired_legacy(self):
        self.c.execute("UPDATE cr_finer_v3_units SET state='running'")
        with self.assertRaisesRegex(ValueError, 'Prior unit'): self.collect()

    def test_foreign_or_partial_extension_blocks_binding(self):
        self.c.execute('CREATE TABLE cr_new_requests(id TEXT)')
        with self.assertRaisesRegex(ValueError, 'Unreviewed'): self.collect()

    def test_timeout_or_hold_change_blocks_binding(self):
        self.c.execute("UPDATE cr_finer_v3_requests SET state='accepted'")
        with self.assertRaisesRegex(ValueError, 'Original timeout'): self.collect()
        self.c.execute("UPDATE cr_finer_v3_requests SET state='unknown'")
        self.c.execute('UPDATE cr_finer_v3_units SET held_micro=0')
        with self.assertRaisesRegex(ValueError, 'Prior unit'): self.collect()

    def test_nonterminal_or_malformed_record_blocks_binding(self):
        r = {k: sha({'inflight': k}) for k in b.FIELDS}
        self.c.execute("INSERT INTO cr_finer_v3_requests VALUES(21,?,'intent',?)", (r['id'], json.dumps(r)))
        with self.assertRaisesRegex(ValueError, 'in-flight'): self.collect()
        self.c.execute("UPDATE cr_finer_v3_requests SET state='accepted' WHERE slot=21")
        r['semantic'] = 'bad'
        self.c.execute('UPDATE cr_finer_v3_requests SET request=? WHERE slot=21', (json.dumps(r),))
        with self.assertRaisesRegex(ValueError, 'Malformed'): self.collect()

    def test_cannot_promote_registry_or_ignore_new_legacy_writer(self):
        self.registry['project_history_complete'] = True
        with self.assertRaisesRegex(ValueError, 'incomplete registry'): self.collect()
        self.registry['project_history_complete'] = False
        self.l.execute('INSERT INTO units VALUES(?,?)', ('new-writer', json.dumps({'id': 'new-writer', 'state': 'running'})))
        with self.assertRaisesRegex(ValueError, 'open legacy'): self.collect()

    def test_screen_rejects_old_and_within_plan_duplicates_not_authorization(self):
        binding = self.collect()
        binding['binding_sha256'] = sha(binding)
        new = {k: sha({'new': k}) for k in b.FIELDS}
        clean = b.screen_requests(binding, [new])
        self.assertTrue(clean['known_identity_clear'])
        self.assertFalse(clean['dispatch_authorized'])
        for field in b.FIELDS:
            changed = deepcopy(new); changed[field] = self.unknown[field]
            self.assertEqual(b.screen_requests(binding, [changed])['matches'], [{'position': 0, 'field': field}])
        self.assertEqual(len(b.screen_requests(binding, [new, new])['matches']), 4)
        binding['blocked']['id'] = []
        with self.assertRaisesRegex(ValueError, 'binding changed'): b.screen_requests(binding, [new])

    def test_source_drift_journal_and_path_escape_fail_closed(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); p = root / 'old.sqlite'; p.write_bytes(b'closed fixture')
            pins = {'old.sqlite': b.digest(p)}
            b.verify_files(root, pins)
            journal = root / 'old.sqlite-journal'; journal.touch()
            with self.assertRaisesRegex(ValueError, 'journal'): b.verify_files(root, pins)
            journal.unlink(); p.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'changed'): b.verify_files(root, pins)
            with self.assertRaisesRegex(ValueError, 'escapes'): b.local(root, '../outside')
