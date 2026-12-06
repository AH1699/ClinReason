from copy import deepcopy
from pathlib import Path
import hashlib,sqlite3,tempfile,unittest
from benchmark.partner_beta.unified_epoch_store_v1 import EpochStore,FIELDS
from benchmark.partner_beta.unified_scoring_v1 import sha


class UnifiedEpochStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.now=100.
        old=self.root/'old';old.write_text('protected prior holds');self.old=old
        locks=[self.root/'canonical.lock',self.root/'legacy.lock']
        for p in locks:p.touch()
        self.a={'simulation_only':True,'fresh_cap_micro':100000000,'prior_retained_micro':67420000,'older_separate_liabilities_usd':'81.253258',
            'protected_files':{str(old):hashlib.sha256(old.read_bytes()).hexdigest()},'shared_lock_paths':list(map(str,locks)),
            'blocked':{k:[sha({'old':k})] for k in FIELDS}}
        self.store=EpochStore(self.root/'new.sqlite',self.a,clock=lambda:self.now)
        with self.store.lease():self.store.create()
    def tearDown(self):self.tmp.cleanup()
    def plan(self,name='one',hold=2000000,n=2):
        rows=[{**{k:sha({'unit':name,'i':i,'field':k}) for k in FIELDS},'quote_micro':500000} for i in range(n)]
        spec={'unit':name,'hold_micro':hold,'maximum_calls':n,'deadline':200.,'evidence_expires_at':300.,'window_seconds':100.,'plan_sha256':'a'*64,'requests_sha256':sha(rows)}
        return spec,rows
    def test_atomic_rollback_and_closed_run_no_resume_or_duplicate(self):
        spec,rows=self.plan()
        with self.store.lease():
            def fail():raise RuntimeError('injected crash')
            with self.assertRaises(RuntimeError):self.store.admit(spec,rows,before_commit=fail)
            self.assertEqual(self.store.snapshot()['new_held_micro'],0)
            self.store.admit(spec,rows)
            for row in rows:
                self.assertEqual(self.store.claim('one')['id'],row['id']);self.store.settle(row['id'],'accepted',100000,'b'*64)
            self.assertIsNone(self.store.claim('one'))
            with self.assertRaises(ValueError):self.store.claim('one')
            with self.assertRaises(ValueError):self.store.settle(rows[0]['id'],'accepted',100000,'b'*64)
            self.assertEqual(self.store.snapshot()['new_held_micro'],2000000)
    def test_unknown_keeps_full_hold_stops_epoch_and_preserves_unsent(self):
        spec,rows=self.plan()
        with self.store.lease():
            self.store.admit(spec,rows);self.store.claim('one');self.store.settle(rows[0]['id'],'unknown',None,None)
            snap=self.store.snapshot();self.assertEqual(snap['new_held_micro'],2000000)
            self.assertEqual([r['state'] for r in sorted(snap['state']['requests'],key=lambda r:r['position'])],['unknown','not_dispatched'])
            with self.assertRaises(ValueError):self.store.admit(*self.plan('two'))
            self.assertEqual(snap['prior_retained_micro'],67420000);self.assertFalse(snap['old_holds_released'])
    def test_intent_cannot_be_reclaimed_after_interruption(self):
        with self.store.lease():self.store.admit(*self.plan());self.store.claim('one')
        successor=EpochStore(self.store.path,self.a,clock=lambda:self.now)
        with successor.lease():
            with self.assertRaises(ValueError):successor.claim('one')
            with self.assertRaises(ValueError):successor.admit(*self.plan('two'))
    def test_lease_exit_between_settlements_cannot_silently_resume(self):
        with self.store.lease():
            self.store.admit(*self.plan());r=self.store.claim('one');self.store.settle(r['id'],'accepted',100000,'b'*64)
        with self.store.lease(),self.assertRaises(ValueError):self.store.claim('one')
    def test_cap_known_rejection_and_time_stop_do_not_refill(self):
        with self.store.lease():
            spec,rows=self.plan(hold=100000000);self.store.admit(spec,rows)
            r=self.store.claim('one');self.store.settle(r['id'],'rejected',100000,'b'*64)
            self.now=201;self.assertIsNone(self.store.claim('one'))
            spec2,rows2=self.plan('two');spec2.update(deadline=250.)
            with self.assertRaises(ValueError):self.store.admit(spec2,rows2)
            snap=self.store.snapshot();self.assertEqual(snap['fresh_available_micro'],0)
            self.assertEqual(snap['state']['units'][0]['reason'],'time_limit')
    def test_inherited_identity_source_drift_and_nonfinite_time_fail_closed(self):
        with self.store.lease():
            for field in FIELDS:
                spec,rows=self.plan();rows[0][field]=self.a['blocked'][field][0];spec['requests_sha256']=sha(rows)
                with self.assertRaises(ValueError):self.store.admit(spec,rows)
            spec,rows=self.plan();spec.update(deadline=float('inf'),evidence_expires_at=float('inf'),window_seconds=float('inf'))
            with self.assertRaises(ValueError):self.store.admit(spec,rows)
            self.old.write_text('tampered')
            with self.assertRaises(ValueError):self.store.admit(*self.plan())
    def test_uncertain_usage_and_overrun_are_recorded_not_hidden(self):
        with self.store.lease():
            spec,rows=self.plan(hold=100000000);self.store.admit(spec,rows);self.store.claim('one')
            self.store.settle(rows[0]['id'],'accepted',101000000,'b'*64)
            snap=self.store.snapshot();self.assertEqual(snap['fresh_available_micro'],-1000000)
            self.assertEqual(snap['state']['epoch'][0]['blocked_reason'],'recorded_exposure_exceeds_cap')
    def test_inconsistent_usage_retains_exposure_but_is_not_a_known_estimate(self):
        with self.store.lease():
            spec,rows=self.plan();self.store.admit(spec,rows);self.store.claim('one')
            self.store.settle(rows[0]['id'],'accepted',3000000,'b'*64,usage_consistent=False)
            snap=self.store.snapshot();self.assertEqual(snap['state']['units'][0]['known'],0)
            self.assertEqual(snap['new_held_micro'],3000000);self.assertEqual(snap['state']['epoch'][0]['blocked_reason'],'uncertain_delivery_or_accounting')
    def test_lease_audit_tamper_and_native_activation_guards(self):
        with self.assertRaises(ValueError):self.store.admit(*self.plan())
        with self.store.lease():
            self.store.admit(*self.plan())
            other=EpochStore(self.store.path,self.a)
            with self.assertRaises(BlockingIOError):
                with other.lease():pass
        with sqlite3.connect(self.store.path) as db:db.execute('UPDATE units SET held=0')
        with self.store.lease(),self.assertRaises(ValueError):self.store.snapshot()
        native=deepcopy(self.a);native['simulation_only']=False
        with self.assertRaises(ValueError):EpochStore(self.root/'native.sqlite',native).verify()
