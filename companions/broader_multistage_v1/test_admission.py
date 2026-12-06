import json
import sqlite3
import unittest
from . import native as n
from . import test_native as fixtures


class AdmissionTests(unittest.TestCase):
    setUp=fixtures.NativeTests.setUp
    tearDown=fixtures.NativeTests.tearDown
    fake=fixtures.NativeTests.fake
    execute=fixtures.NativeTests.execute

    def test_cap_does_not_spend_old_holds(self):
        with sqlite3.connect(self.book) as db:
            db.row_factory=sqlite3.Row;db.execute('UPDATE units SET held=95000000')
            fixtures.Baseline(self.book,self.a,clock=lambda:self.now).event(db,'fixture_prior_full_hold')
        before=n.book_snapshot(self.book)
        m=n.assemble(n.FIXED_PLAN,self.prices,before,self.now,{},True);store=n.Store(self.book,m,clock=lambda:self.now)
        with store.lease(),self.assertRaises(ValueError):store.admit(m['spec'],m['requests'])
        self.assertEqual(n.book_snapshot(self.book),before)

    def test_consumed_semantic_rejected_before_transport(self):
        request=n.collection.request(self.m['plan'],self.m['templates'][0],self.m['plan']['inherited_answers'],self.m['prices'],self.m['spec']['started_at'])
        self.a['blocked']['semantic'].append(request['semantic'])
        with sqlite3.connect(self.book) as db:
            db.row_factory=sqlite3.Row;db.execute('UPDATE epoch SET authority=?',(json.dumps(self.a,sort_keys=True),));db.execute('DELETE FROM events')
            fixtures.Baseline(self.book,self.a,clock=lambda:self.now).event(db,'fixture_blocked_semantic')
        self.m=n.assemble(n.FIXED_PLAN,self.prices,n.book_snapshot(self.book),self.now,{},True);self.store=n.Store(self.book,self.m,clock=lambda:self.now)
        self.execute();result=n.replay(self.run,self.book)
        self.assertEqual(self.sent,[]);self.assertEqual(result['request_outcomes'],{'not_dispatched':56})
