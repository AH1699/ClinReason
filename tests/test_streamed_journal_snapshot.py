"""Original reader behavior and prospective retention boundary, no providers."""
from contextlib import ExitStack
from copy import deepcopy
from dataclasses import FrozenInstanceError
import hashlib
import sqlite3
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from benchmark.partner_beta import streamed_journal_snapshot as s
from benchmark.partner_beta import allowance_enforcement_v1 as epoch
from benchmark.partner_beta.exact_journal_bytes import JournalBytes, JournalReadConnection
from benchmark.partner_beta.journal_prefix_identity import JournalPrefix, PrefixMismatch


class StreamedSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack(); self.addCleanup(self.stack.close)
        for name in ('socket.socket', 'socket.create_connection', 'benchmark.local_settings.read_setting'):
            self.stack.enter_context(patch(name, side_effect=AssertionError('Offline only')))
        self.db = sqlite3.connect(':memory:'); self.addCleanup(self.db.close)
        self.db.row_factory = sqlite3.Row
        self.db.execute('CREATE TABLE meta(key TEXT,value TEXT)')
        self.db.execute('INSERT INTO meta VALUES(?,?)', ('project','{}'))
        for table in ('units','requests','operations'):
            self.db.execute('CREATE TABLE '+table+'(id TEXT,data TEXT)')
        self.db.execute('CREATE TABLE events(seq INTEGER,body TEXT,hash TEXT)')
        prior = 'genesis'; self.events = []
        for seq,state in ((1,'pending_ack'),(2,'acknowledged')):
            value = {'id':'o1','state':state}
            body = {'seq':seq,'previous':prior,'action':'set',
                    'row':{'table':'operations','key':'o1','value':value}}
            text = s.c.p.encoded(body); prior = s.c.p.sha(body)
            self.db.execute('INSERT INTO events VALUES(?,?,?)',(seq,text,prior))
            self.events.append({'seq':seq,'hash':prior,'body':JournalBytes(text.encode())})
        self.db.execute('INSERT INTO operations VALUES(?,?)',('o1',s.c.p.encoded(value)))
        self.db.commit()
        self.witness = JournalPrefix('fixture',tuple((e['seq'],e['hash'],
            hashlib.sha256(e['body']).hexdigest(),len(e['body'])) for e in self.events))
        self.retention = s.Retention(self.witness)
        self.reader = SimpleNamespace(record=SimpleNamespace(metadata_json='{}',plans_json='{}'),
            guard=lambda:None, _baseline=lambda:{'cost':{'estimated_reserved_total_usd':'0.000000'}},
            _transition=s.c.OwnedCoordinator._transition)
        self.stack.enter_context(patch.object(epoch,'project',side_effect=lambda _,snap:snap))
        # SQLite memory databases report memory, whereas the original runtime
        # requires DELETE. Only this tiny read fixture supplies that PRAGMA.
        rawdb = self.db
        class FixtureDB:
            def execute(self,sql,*args):
                if sql=='PRAGMA journal_mode': return SimpleNamespace(fetchone=lambda:('delete',))
                return rawdb.execute(sql,*args)
        self.connection = JournalReadConnection(FixtureDB())

    def read(self):
        return s.projected_reader(self.retention.retain)(self.reader,self.connection)

    def test_original_replay_and_accounting_match_without_retained_bodies(self):
        old = s.ORIGINAL(self.reader,self.connection); new = self.read()
        self.assertEqual({k:v for k,v in old.items() if k!='events'},
                         {k:v for k,v in new.items() if k!='events'})
        self.assertEqual(self.retention.check(new['events']),2)
        self.assertTrue(all(type(e) is s._VerifiedEvent for e in new['events']))
        self.assertFalse(any(hasattr(e,'body') for e in new['events']))
        self.assertEqual(self.retention.check(deepcopy(new['events'])),2)

    def test_changed_prefix_raw_bytes_fail_even_if_semantic_hash_matches(self):
        self.db.execute("UPDATE events SET body=body||' ' WHERE seq=2")
        with self.assertRaises(PrefixMismatch): self.read()

    def test_original_chain_hash_and_transition_checks_still_fail(self):
        for mode in ('chain','hash','transition'):
            self.db.execute('SAVEPOINT mutation')
            raw = s.c._load(self.events[1]['body'])
            if mode=='chain': raw['previous']='wrong'
            if mode=='transition': raw['row']['value']['state']='pending_ack'
            digest = 'wrong' if mode=='hash' else s.c.p.sha(raw)
            self.db.execute('UPDATE events SET body=?,hash=? WHERE seq=2',(s.c.p.encoded(raw),digest))
            with self.subTest(mode=mode),self.assertRaises(ValueError): self.read()
            self.db.execute('ROLLBACK TO mutation');self.db.execute('RELEASE mutation')

    def test_table_corruption_and_original_baseline_failure_are_not_bypassed(self):
        self.db.execute("UPDATE operations SET data='{}'")
        with self.assertRaisesRegex(ValueError,'event/table'): self.read()
        self.reader._baseline=lambda:(_ for _ in ()).throw(ValueError('baseline'))
        with self.assertRaisesRegex(ValueError,'baseline'): self.read()

    def test_foreign_unissued_reordered_truncated_and_expired_identities_fail(self):
        issued=[self.retention.retain(e) for e in self.events]
        foreign=s.Retention(self.witness)
        for value in (issued[:1],list(reversed(issued)),self.events,[foreign.retain(e) for e in self.events]):
            with self.assertRaises(ValueError):self.retention.check(value)
        with self.assertRaises(FrozenInstanceError):issued[0].seq=7
        self.retention.active=False
        with self.assertRaises(ValueError):self.retention.check(issued)

    def test_changed_source_pin_refuses_compilation(self):
        with patch.object(s,'READ_SHA','wrong'),self.assertRaisesRegex(ValueError,'source changed'):
            s.projected_reader(self.retention.retain)

    def test_new_suffix_still_uses_original_transition_and_table_checks(self):
        value={'id':'o2','state':'pending_ack'}
        body={'seq':3,'previous':self.events[-1]['hash'],'action':'set',
              'row':{'table':'operations','key':'o2','value':value}}
        self.db.execute('INSERT INTO events VALUES(?,?,?)',(3,s.c.p.encoded(body),s.c.p.sha(body)))
        self.db.execute('INSERT INTO operations VALUES(?,?)',('o2',s.c.p.encoded(value)))
        snap=self.read();self.assertEqual(len(snap['events']),3)
        self.assertEqual(snap['accounting']['pending_acknowledgements'],['o2'])
        self.assertEqual(self.retention.check(snap['events']),2)


if __name__=='__main__':unittest.main()
