from copy import deepcopy
from pathlib import Path
import tempfile,unittest
from . import run as r


class TailProof(unittest.TestCase):
    def test_exact_unsent_source_and_protected_unknown(self):
        closed,original,positions=r.verify_origin()
        self.assertEqual(positions,list(range(36,88)))
        self.assertEqual(r.read(r.WORK/'REQUESTS.json'),[original[i] for i in positions])
        for field in r.FIELDS:
            self.assertFalse({original[i][field] for i in positions}&set(r.read(r.WORK/'AUTHORITY.json')['blocked'][field]))
            self.assertIn(original[35][field],r.read(r.WORK/'AUTHORITY.json')['blocked'][field])
        for position,field,value in ((35,'state','not_dispatched'),(36,'cost',1),(36,'result_hash','0'*64)):
            forged=deepcopy(closed)
            next(x for x in forged['state']['requests'] if x['unit']==r.PARENT_UNIT and x['position']==position)[field]=value
            with self.assertRaises(Exception):r.select_untouched(forged,original)

    def fixture(self,directory):
        a=deepcopy(r.read(r.WORK/'AUTHORITY.json'));a['simulation_only']=True;a['protected_files']={}
        locks=[Path(directory)/'canonical.lock',Path(directory)/'legacy.lock']
        for p in locks:p.touch()
        a['shared_lock_paths']=[str(p) for p in locks]
        return r.Store(Path(directory)/'fixture.sqlite',a,simulation=True,clock=lambda:1000)

    def spec(self,requests,hold=9720000):
        return dict(unit=r.UNIT,maximum_calls=52,hold_micro=hold,plan_sha256='1'*64,requests_sha256=r.sha(requests),
            deadline=1100,window_seconds=100,evidence_expires_at=2000,charge_carry_policy_sha256=r.POLICY_SHA)

    def test_atomic_budget_rollback_and_unknown_stop(self):
        requests=r.read(r.WORK/'REQUESTS.json')
        with tempfile.TemporaryDirectory() as d:
            with self.fixture(d).lease() as store:
                store.create()
                with self.assertRaises(Exception):store.admit(self.spec(requests,273730001),requests)
                self.assertEqual(store.snapshot()['new_held_micro'],0)
                def abort():raise RuntimeError('fixture atomic rollback')
                with self.assertRaises(RuntimeError):store.admit(self.spec(requests),requests,before_commit=abort)
                self.assertEqual(store.snapshot()['state']['requests'],[])
                store.admit(self.spec(requests),requests)
                first=store.claim(r.UNIT);store.settle(first['id'],'accepted',1000,'a'*64)
                second=store.claim(r.UNIT);store.settle(second['id'],'unknown',None,'b'*64,usage_consistent=False)
                snapshot=store.snapshot()
                self.assertEqual(snapshot['new_held_micro'],9720000)
                self.assertEqual(snapshot['fresh_available_micro'],264010000)
                self.assertEqual(26270000+snapshot['new_held_micro'],35990000)
                self.assertEqual(sum(x['state']=='not_dispatched' for x in snapshot['state']['requests']),50)
                with self.assertRaises(Exception):store.claim(r.UNIT)
                with self.assertRaises(Exception):store.settle(second['id'],'accepted',1,'c'*64)

    def test_every_blocked_identity_class_rejected(self):
        original=r.read(r.PARENT/'REQUESTS.json');requests=r.read(r.WORK/'REQUESTS.json')
        with tempfile.TemporaryDirectory() as d:
            with self.fixture(d).lease() as store:
                store.create()
                for field in r.FIELDS:
                    forged=deepcopy(requests);forged[0][field]=original[35][field]
                    with self.assertRaises(Exception):store.admit(self.spec(forged),forged)
                    self.assertEqual(store.snapshot()['new_held_micro'],0)


if __name__=='__main__':unittest.main()
