"""Conservative carry accounting without old-state rewrites or live transport."""
import json,sqlite3,tempfile,unittest
from pathlib import Path
from benchmark.partner_beta.practical_charge_carry_v1 import CarryEpochStore,retained_exposure,POLICY_SHA,delivery_state
from benchmark.partner_beta.unified_epoch_store_v1 import EpochStore,FIELDS,sha

class CarryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();p=Path(self.tmp.name);self.book=p/'b.sqlite'
        locks=[p/'a',p/'b']
        for x in locks:x.touch()
        self.authority={'simulation_only':True,'fresh_cap_micro':100000000,'prior_retained_micro':67420000,'older_separate_liabilities_usd':'81.253258','protected_files':{},'shared_lock_paths':[str(x) for x in locks],'blocked':{f:[] for f in FIELDS}}
        self.old=EpochStore(self.book,self.authority,clock=lambda:1000)
        with self.old.lease():self.old.create()
    def tearDown(self):self.tmp.cleanup()
    def request(self,name):return {f:sha(name+f) for f in FIELDS}|{'quote_micro':100000}
    def spec(self,name,row,hold=1000000):return {'unit':name,'hold_micro':hold,'maximum_calls':1,'deadline':1100,'evidence_expires_at':1200,'window_seconds':100,'plan_sha256':sha('plan'),'requests_sha256':sha([row]),'charge_carry_policy_sha256':POLICY_SHA}
    def unknown(self,cost=None,consistent=False):
        r=self.request('failed')
        with self.old.lease():
            self.old.admit(self.spec('failed',r),[r]);self.old.claim('failed');self.old.settle(r['id'],'unknown',cost,sha('saved-error'),usage_consistent=consistent)
        return r
    def state(self):
        with sqlite3.connect(self.book) as db:
            db.row_factory=sqlite3.Row;return retained_exposure(db),[dict(r) for r in db.execute('SELECT * FROM events')],db.execute('SELECT blocked_reason FROM epoch').fetchone()[0]
    def test_unknown_charge_allows_distinct_with_full_hold_and_audit_unchanged(self):
        self.unknown();before,events,reason=self.state();store=CarryEpochStore(self.book,self.authority,clock=lambda:1000);r=self.request('distinct')
        with store.lease():store.admit(self.spec('distinct',r),[r])
        after,new,after_reason=self.state()
        self.assertEqual(reason,after_reason);self.assertEqual(events,new[:len(events)])
        self.assertEqual(after['retained_micro'],2000000);self.assertEqual(after['available_micro'],98000000)
        self.assertEqual(after['units'][0]['unresolved_reserve_inside_hold_micro'],100000)
    def test_partial_known_component_is_not_added_twice(self):
        self.unknown(40000,True);result,_,_=self.state();u=result['units'][0]
        self.assertEqual(u['known_estimate_micro'],40000);self.assertEqual(u['unresolved_reserve_inside_hold_micro'],60000)
        self.assertEqual(result['retained_micro'],1000000)
    def test_uncertain_supplied_cost_conservatively_increases_inside_reserve(self):
        self.unknown(200000,False);r,_,_=self.state();self.assertEqual(r['units'][0]['unresolved_reserve_inside_hold_micro'],200000)
    def test_over_cap_still_blocks_without_mutation(self):
        self.unknown();store=CarryEpochStore(self.book,self.authority,clock=lambda:1000);r=self.request('new');before=self.book.read_bytes()
        with store.lease(),self.assertRaisesRegex(ValueError,'allowance exhausted'):store.admit(self.spec('new',r,100000000),[r])
        self.assertEqual(self.book.read_bytes(),before)
    def test_consumed_identity_cannot_be_reinserted(self):
        row=self.unknown();store=CarryEpochStore(self.book,self.authority,clock=lambda:1000);before=self.book.read_bytes()
        with store.lease(),self.assertRaises(sqlite3.IntegrityError):store.admit(self.spec('alias',row),[row])
        self.assertEqual(self.book.read_bytes(),before)
    def test_missing_policy_does_not_activate_carry(self):
        self.unknown();store=CarryEpochStore(self.book,self.authority,clock=lambda:1000);row=self.request('new');s=self.spec('new',row);s.pop('charge_carry_policy_sha256')
        with store.lease(),self.assertRaisesRegex(ValueError,'policy not bound'):store.admit(s,[row])
    def test_failure_delivery_and_unknown_accounting_are_separate(self):
        self.assertEqual(delivery_state(None),'not_dispatched')
        self.assertEqual(delivery_state({'complete':True,'http_status':400}),'failed_with_provider_response')
        self.assertEqual(delivery_state({'complete':False}),'delivery_or_result_uncertain')
        self.assertEqual(delivery_state({'complete':True,'http_status':200,'evaluation':{'review_receipt':{}}}),'review_received')
    def test_unbounded_unresolved_amount_or_hard_block_not_bypassed(self):
        self.unknown()
        with sqlite3.connect(self.book) as db:
            db.row_factory=sqlite3.Row;db.execute('UPDATE requests SET quote=2000000')
            with self.assertRaisesRegex(ValueError,'exceed retained hold'):retained_exposure(db)
