"""Focused corrected-entry binding tests; temporary storage, no provider/key calls."""
from contextlib import contextmanager
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from benchmark.partner_beta import calibration_recovery as r
from tests import test_calibration_transactions as prior

n=r.n


class RecoveryBindingTests(unittest.TestCase):
    def test_fixed_science_and_old_origin_are_not_changed_by_attempt_binding(self):
        old,pins=r.evidence()
        with r.binding():
            plan=n.build(n.c._utc())
            self.assertEqual(plan['manifest']['rows'],old['manifest']['rows'])
            self.assertEqual(plan['manifest']['operator_config'],old['manifest']['operator_config'])
            self.assertEqual(plan['run_id'],r.UID)
            self.assertEqual(plan['new_grant']['parent'],old['new_grant']['parent'])
            self.assertIn('benchmark/partner_beta/calibration_transactions.py',plan['sources_sha256'])
            n.ensure(plan)
        self.assertEqual(n.UID,r.OLD_UID)
        for name,sha in pins.items():self.assertEqual(n.p.digest(n.p.ROOT/name),sha)

    def test_actual_activation_installs_corrected_transaction_binding_on_copy(self):
        # Exercise native.activate -> corrected installed() -> original public
        # op.run/_execute -> original writer construction -> atomic admission.
        # Only the base storage installation is replaced with the verified copy.
        with r.binding():
            at=n.c._utc();plan=n.build(at)
            with tempfile.TemporaryDirectory() as td:
                registration=Path(td).resolve()/'registration.json';registration.write_text(json.dumps({'plan':plan}))
                with patch.object(prior,'PLAN_PATH',registration),prior.operator_copy() as (scope,_,root):
                    preparation=scope['store'];seen=[]
                    @contextmanager
                    def copied_install(p,*,live=False,replay=False):
                        self.assertEqual(p,plan);self.assertTrue(live);self.assertFalse(replay)
                        yield scope
                    def drive(reg,iid,uid,**kwargs):
                        self.assertIsNot(reg.store,preparation)
                        reg.start_unit(iid,uid)
                        snapshot=reg.store.snapshot()
                        self.assertEqual(snapshot['tables']['units'][r.UID]['reserve'],n.ENVELOPE)
                        self.assertEqual(snapshot['accounting']['allowance_epoch']['new_remaining_usd'],'13.950000')
                        seen.append(uid)
                        raise prior.OfflineTestBoundary('corrected entry admitted on copy; stop before any claim/supplier')
                    with patch.object(r,'_installed',copied_install),patch.object(n.c,'_utc',return_value=at), \
                         patch.object(n.op.controller,'execute_unit',drive),self.assertRaises(prior.OfflineTestBoundary):
                        n.activate()
                    self.assertEqual(seen,[r.UID]);self.assertIs(scope['store'],preparation)
                    self.assertEqual((n.op.BASE/r.UID/'exchange-events.jsonl').read_bytes(),b'')


if __name__=='__main__':unittest.main()
