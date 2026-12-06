"""Finite safety/controller tests. Mechanical fixture grades are not measurements."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import sqlite3
import fcntl
import os
import json
import unittest
from unittest.mock import patch

from tests.saved_judge_fixtures_v1 import Harness, RecordingHistory, prices, s


class SavedJudgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reader = RecordingHistory()
        cls.anchor, _ = s.history.inspect(cls.reader, lambda:datetime.now(timezone.utc))
        cls.plan = s.compile_plan(prices(datetime.now(timezone.utc)))
        s.history.check_jobs(cls.anchor, cls.plan['requests'])
    @classmethod
    def tearDownClass(cls):
        receipt, pins = s.history.pins(s.history.DiskHistory())
        assert all(s.p.digest(s.p.ROOT/x) == h for x,h in pins.items())
        assert {x:s.p.digest(s.p.ROOT/x) for x in s.history.DiskHistory().ledgers()} == receipt['actual_ledger_inventory_sha256']
    def h(self):
        h = Harness(self.plan,self.reader); h.__enter__(); self.addCleanup(h.__exit__,None,None,None); return h
    def test_default_denies_before_io(self):
        with patch.object(sqlite3,'connect',side_effect=AssertionError('No DB')):
            with self.assertRaises(PermissionError): s.run_authorized('unregistered')
    def test_exact_scope_import_and_no_historical_identity_reuse(self):
        self.assertEqual(len(self.plan['requests']),12)
        self.assertTrue(all(x['row']['kind']=='judge_first' for x in self.plan['requests']))
        self.assertEqual(self.anchor['budget']['estimated_reserved_total_usd'],'35.923258')
        self.assertEqual(len(self.anchor['ledger_inventory']),20)
        jobs=deepcopy(self.plan['requests']); jobs[0]['prospective_request_id']='old-unknown'
        anchor=deepcopy(self.anchor);anchor['identity_tokens'].append(s.p.sha('old-unknown'))
        with self.assertRaises(ValueError):s.history.check_jobs(anchor,jobs)
    def test_twelve_sequential_calls_settle_inside_two_dollars(self):
        h=self.h();result=h.run();snap=result['snapshot']
        self.assertEqual(h.sent,list(range(12)));self.assertEqual(snap['dispatches'],12)
        self.assertTrue(all(x['state']=='accepted' for x in snap['requests']))
        self.assertEqual(snap['estimated_reserved_total_usd'],'37.923258')
        self.assertEqual(snap['remaining_usd'],'12.076742');self.assertFalse(snap['child_counted_twice'])
        self.assertLess(s.ticks(snap['child_estimated_reserved_usd']),s.OUTER)
        self.assertEqual(result['terminal_reason'],'all_twelve_completed')
        with self.assertRaises(ValueError):h.run()
        self.assertEqual(len(h.sent),12)
    def test_constructor_unknown_full_reserve_no_retry(self):
        h=self.h();h.fail[0]='constructor';result=h.run();row=h.rows()[0]
        self.assertEqual(row['state'],'unknown');self.assertEqual(h.sent,[])
        self.assertEqual(row['exposure'],s.ticks(h.plan['requests'][0]['proposed_cost']['proposed_request_reserve_usd']))
        self.assertEqual(s.phases.detail(row['failure'])['phase'],'connection_constructor')
        self.assertEqual(result['snapshot']['outer_retained_reserve_usd'],'2.000000')
    def test_request_and_partial_failure_are_never_resent(self):
        for fault in ('request','partial'):
            with self.subTest(fault=fault),Harness(self.plan,self.reader) as h:
                h.fail[0]=fault;h.run();row=h.rows()[0]
                self.assertEqual(row['state'],'unknown');self.assertEqual(h.sent,[0])
                self.assertNotIn('secret-fixture',row['failure'])
                with self.assertRaises(ValueError):h.run()
                self.assertEqual(h.sent,[0])
    def test_credential_failure_is_not_sent(self):
        h=self.h();h.fail[0]='credential';h.run()
        self.assertEqual(h.rows()[0]['state'],'not_sent');self.assertEqual(h.constructed,[])
    def test_wrong_model_schema_and_usage_stop_missing_not_zero(self):
        for fault in ('wrong_model','schema','usage'):
            with self.subTest(fault=fault),Harness(self.plan,self.reader) as h:
                h.fail[0]=fault;h.run();row=h.rows()[0]
                self.assertEqual(row['state'],'rejected');self.assertEqual(h.sent,[0])
                self.assertIsNotNone(row['capture'])
                if fault=='usage':self.assertIsNone(row['billing'])
    def test_budget_stop_before_first_dispatch_when_next_cannot_fit(self):
        h=self.h();h.plan['price']['input_usd_per_million']='500'
        for row in h.plan['requests']:row['proposed_cost']=s.request_cost(row['payload'],h.plan['price'])
        h.identity=s.p.sha(h.record)
        result=h.run();self.assertEqual(h.sent,[]);self.assertEqual(result['snapshot']['requests'],[])
    def test_local_work_room_checked_before_storage_intent(self):
        h=self.h();h.time+=timedelta(seconds=3300)
        with self.assertRaises(ValueError):h.run()
        self.assertEqual(h.lookups,0);self.assertFalse((h.directory/'claims.sqlite').exists())
    def test_current_new_ledger_or_changed_evidence_denies_before_key(self):
        for change in ('extra','tamper'):
            with self.subTest(change=change),Harness(self.plan,self.reader) as h:
                if change=='extra':h.reader.extra=('work/unexpected.sqlite',)
                else:h.reader.bad=s.history.PRIOR
                with self.assertRaises(ValueError):h.run()
                self.assertEqual(h.lookups,0)
    def test_constructor_boundary_drift_does_not_send(self):
        h=self.h();h.after_constructor=lambda:setattr(h.reader,'bad',s.history.PRIOR)
        h.run();self.assertEqual(h.sent,[]);self.assertEqual(h.rows()[0]['state'],'unknown')
    def test_completed_capture_survives_post_response_expiry(self):
        h=self.h();h.after_response=lambda:setattr(h,'time',h.time+timedelta(hours=3))
        h.run();row=h.rows()[0]
        self.assertEqual(row['state'],'rejected');self.assertTrue(row['capture']['complete'])
        self.assertIsNotNone(row['billing']);self.assertEqual(h.sent,[0])
    def test_cleanup_failure_preserves_accepted_consumed_request(self):
        h=self.h();h.fail[0]='close';h.run()
        self.assertEqual(h.rows()[0]['state'],'accepted');self.assertEqual(h.sent,[0])
    def test_unexpected_cost_retained_and_stops(self):
        h=self.h();h.fail[0]='overspend';result=h.run()
        self.assertEqual(h.sent,[0]);self.assertTrue(h.rows()[0]['billing']['unexpected'])
        self.assertGreater(s.ticks(result['snapshot']['child_excess_usd']),0)
    def test_frozen_payload_drift_denied_before_key(self):
        h=self.h();h.plan['requests'][0]['payload']['input']+='changed';h.identity=s.p.sha(h.record)
        with self.assertRaises(ValueError):h.run()
        self.assertEqual(h.lookups,0)
    def test_shared_lock_contention_allows_at_most_one_execution(self):
        h=self.h();fd=os.open(h.directory/'project.lock',os.O_RDWR)
        try:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            with self.assertRaises(s.atomic.Busy):h.run()
            self.assertEqual((h.lookups,h.sent),(0,[]))
            self.assertFalse((h.directory/'claims.sqlite').exists())
        finally:os.close(fd)
        h.fail[0]='constructor';h.run()
        before=(h.lookups,len(h.constructed))
        with self.assertRaises(ValueError):h.run()
        self.assertEqual((h.lookups,len(h.constructed)),before)
        with sqlite3.connect((h.directory/'claims.sqlite').as_uri()+'?mode=ro',uri=True) as db:
            self.assertEqual(db.execute('SELECT count(*),sum(reserve) FROM claims').fetchone(),(1,s.OUTER))
    def test_commit_success_ack_loss_retains_claim_no_automatic_replay(self):
        h=self.h();connect=sqlite3.connect;lost=[]
        class AckLost:
            def __init__(self,db):self.db=db
            def __getattr__(self,name):return getattr(self.db,name)
            @property
            def row_factory(self):return self.db.row_factory
            @row_factory.setter
            def row_factory(self,value):self.db.row_factory=value
            def commit(self):
                claimed=self.db.execute("SELECT count(*) FROM claims WHERE state='claimed'").fetchone()[0]
                self.db.commit()
                if claimed and not lost:
                    lost.append(True);raise OSError('fictional commit acknowledgement loss')
        def lower(*args,**kwargs):
            db=connect(*args,**kwargs)
            return AckLost(db) if args[0]==(h.directory/'claims.sqlite').as_uri()+'?mode=rw' else db
        with patch.object(sqlite3,'connect',side_effect=lower):
            with self.assertRaises(s.atomic.CommitUncertain):h.run()
        self.assertEqual(lost,[True]);self.assertEqual((h.lookups,h.sent),(0,[]))
        with connect((h.directory/'claims.sqlite').as_uri()+'?mode=ro',uri=True) as db:
            state,amount=db.execute('SELECT state,reserve FROM claims').fetchone()
            self.assertEqual((state,amount),('claimed',s.OUTER))
            self.assertEqual(db.execute('SELECT count(*) FROM events').fetchone()[0],2)
        with self.assertRaises(ValueError):h.run()
        self.assertEqual((h.lookups,h.sent),(0,[]))


if __name__=='__main__':unittest.main()
