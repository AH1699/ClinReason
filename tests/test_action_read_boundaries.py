"""Focused byte-identity and temporary-producer predicates; no lifecycle run."""
from contextlib import ExitStack
from copy import deepcopy
from pathlib import Path
import sqlite3
import tempfile
from types import MappingProxyType, SimpleNamespace
import unittest
from unittest.mock import patch

from benchmark.partner_beta.journal_prefix_identity import JournalPrefix, PrefixMismatch
from tests.action_native_support import b, producer_for_copy


class JournalIdentityTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack(); self.addCleanup(self.stack.close)
        self.path = Path(self.stack.enter_context(tempfile.TemporaryDirectory())) / 'journal.sqlite'
        self.events = []; previous = 'genesis'
        with sqlite3.connect(self.path) as db:
            db.execute('CREATE TABLE events(seq INTEGER, body TEXT, hash TEXT)')
            for seq, text in enumerate(('Verify BP\\log', '核对既有记录，不作假设。'), 1):
                body = {'seq': seq, 'previous': previous, 'row': {'value': text}}
                encoded = b.p.encoded(body); previous = b.p.sha(body)
                self.events.append({'seq': seq, 'body': encoded, 'hash': previous})
                db.execute('INSERT INTO events VALUES(?,?,?)', (seq, encoded, previous))
        self.digest = b.p.digest(self.path)
        self.witness = JournalPrefix.read(self.path, self.digest, 2, previous)

    def test_original_encoded_bytes_and_deepcopy_pass_with_later_events(self):
        self.assertEqual(self.witness.check(self.events), 2)
        self.assertEqual(self.witness.check(deepcopy(self.events) + [{'later': True}]), 2)
        self.assertEqual(b.p.digest(self.path), self.digest)

    def test_raw_or_identity_change_reports_exact_event_without_exposing_text(self):
        for mutation in (
            lambda row: row.update(body=row['body'] + ' '),
            lambda row: row.update(body=row['body'][:8] + '\x00' + row['body'][9:]),
            lambda row: row.update(hash='changed'),
            lambda row: row.update(seq=99),
        ):
            changed = deepcopy(self.events); mutation(changed[1])
            with self.assertRaises(PrefixMismatch) as caught: self.witness.check(changed)
            self.assertEqual(caught.exception.details['seq'], 2)
            self.assertNotIn('body', caught.exception.details)
            self.assertIn('observed_raw_sha256', str(caught.exception))
            self.assertNotIn('核对', str(caught.exception))
        with self.assertRaises(ValueError): self.witness.check(self.events[:1])

    def test_archive_digest_count_and_chain_cannot_be_substituted(self):
        for digest, count, tail in [('other', 2, self.events[-1]['hash']),
                                   (self.digest, 1, self.events[-1]['hash']),
                                   (self.digest, 2, 'other')]:
            with self.assertRaises(ValueError): JournalPrefix.read(self.path, digest, count, tail)
        with sqlite3.connect(self.path) as db: db.execute("UPDATE events SET body='{}' WHERE seq=2")
        with self.assertRaises(ValueError):
            JournalPrefix.read(self.path, b.p.digest(self.path), 2, self.events[-1]['hash'])


class TemporaryProducerTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack(); self.addCleanup(self.stack.close)
        for name in ('socket.socket', 'socket.create_connection', 'benchmark.local_settings.read_setting'):
            self.stack.enter_context(patch(name, side_effect=AssertionError('Pure identity fixture')))
        self.original_root = b.p.ROOT; self.original_installations = b.c._APPLICATION_INSTALLATIONS
        root = Path(self.stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        accounts = {'review_google': {'supplier_handle': 'denied-fixture'}}
        plan = {'accounts': accounts}; handles = MappingProxyType({'denied-fixture': b.denied})
        self.record = SimpleNamespace(root=root, project_id='pure-identity-fixture', owner=501,
            domain='real-project', metadata_json='{}', plans_json=b.p.encoded({b.UID: plan}),
            source_json='{}', marks_json='{}', handles=handles)
        self.entry = b.op._Entry(b.UID, self.record)
        self.transport = b.op._TransportAuthority(self.record.project_id, b.UID,
            b.p.encoded(accounts), handles, '{}')
        key = (self.record.project_id, b.UID)
        self.stack.enter_context(patch.object(b.c, '_ISOLATED_INSTALLATIONS', {key[0]: self.record}))
        self.stack.enter_context(patch.object(b.op, '_PRODUCTION_OPERATORS', MappingProxyType({key: self.entry})))
        self.stack.enter_context(patch.object(b.op, '_PRODUCTION_TRANSPORTS', MappingProxyType({key: self.transport})))
        # This tiny fixture tests delegation to the original full-history check.
        # Native tests use its real implementation, not this mock.
        self.history = self.stack.enter_context(patch.object(b.c, '_history'))
        self.registration = {'domain': 'real-project', 'run_id': b.UID, 'root': str(root),
            'fixture_transport_only': False, 'project_id': key[0], 'owner': 501,
            'metadata_json': '{}', 'plans_json': self.record.plans_json, 'source_json': '{}',
            'installation_marks': {}, 'plan': plan,
            'transport_binding': {'project_id': key[0], 'run_id': b.UID,
                'accounts_json': self.transport.accounts_json, 'source_json': '{}'}}
        self.verify = producer_for_copy(self.record, self.entry, self.transport)

    def test_original_predicate_runs_locally_without_claiming_actual_installation(self):
        self.assertFalse(self.verify(self.registration))
        self.history.assert_called_once_with(self.record)
        self.assertIs(b.c._APPLICATION_INSTALLATIONS, self.original_installations)
        self.assertEqual(b.p.ROOT, self.original_root)
        with self.assertRaises(ValueError): b.archive.producer_domain(self.registration)

    def test_original_source_account_plan_marks_and_history_checks_remain(self):
        mutations = [lambda r, key=key: r.update({key: 'changed'})
                     for key in ('owner', 'metadata_json', 'plans_json', 'source_json', 'root')]
        mutations += [lambda r: r.update(installation_marks={'changed': []}),
                      lambda r: r['plan'].update(extra=True),
                      lambda r: r['transport_binding'].update(accounts_json='{}')]
        for mutate in mutations:
            saved = deepcopy(self.registration); mutate(saved)
            with self.assertRaises(ValueError): self.verify(saved)
        self.history.side_effect = ValueError('Original history gate refused')
        with self.assertRaisesRegex(ValueError, 'Original history gate refused'):
            self.verify(self.registration)

    def test_real_root_unregistered_copy_and_live_handle_are_refused(self):
        old = self.record.root; self.record.root = b.p.ROOT
        with self.assertRaises(ValueError): self.verify(self.registration)
        self.record.root = old
        with patch.object(b.c, '_ISOLATED_INSTALLATIONS', {}):
            with self.assertRaises(ValueError): self.verify(self.registration)
        self.record.handles = MappingProxyType({'denied-fixture': lambda *a: 'not-authorized'})
        with self.assertRaises(ValueError): self.verify(self.registration)


if __name__ == '__main__': unittest.main()
