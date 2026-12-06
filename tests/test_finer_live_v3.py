"""Exact one-unit live facade under isolated fictional bindings/lower mocks."""
from contextlib import ExitStack,redirect_stdout
from copy import deepcopy
from pathlib import Path
import io
import json
import tempfile
import unittest
from unittest.mock import patch

from benchmark.partner_beta import finer_live_v3 as live
from tests.finer_production_fixtures_v2 import BoundaryHarness
from tests.test_atomic_admission_v1 import saved_fixture_evidence,REAL_CONNECT,claim


class SingleUnitBoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data,_=saved_fixture_evidence()
        # Fictional temporary tests intentionally start from the sealed historical
        # 18-ledger snapshot. Real live preflight uses the actual disk inventory
        # plus its separately pinned own store, never this test-only selection.
        policy=json.loads(cls.data[live.atomic.liability.POLICY][0])
        cls.inventory=tuple(sorted(policy['ledger_inventory_sha256']))
    def harness(self):
        stack=ExitStack();self.addCleanup(stack.close)
        h=stack.enter_context(BoundaryHarness(self.data,self.inventory))
        output=Path(stack.enter_context(tempfile.TemporaryDirectory(prefix='clinreason-live-wrapper-test-'))).resolve()
        h.record['implementation_sha256']=live.source_hashes();h.record['account']['credential_ref']='existing_local_gemini_key'
        self.output=output
        stack.enter_context(patch.object(live,'DIRECTORY',str(output)))
        stack.enter_context(patch.object(live,'preserved',return_value={}))
        stack.enter_context(patch.object(live,'store_binding',side_effect=lambda:deepcopy(h.storage)))
        stack.enter_context(patch.object(live,'record_for_current_bindings',side_effect=lambda:deepcopy(h.record)))
        stack.enter_context(patch.object(live,'now',side_effect=lambda:h.now))
        stack.enter_context(patch.object(live.atomic.liability,'DiskEvidence',return_value=h.reader))
        stack.enter_context(patch.object(live,'credential_identity',return_value={'fixture':True}))
        stack.enter_context(patch.object(live,'checked',return_value={'existing_credential_file':{'fixture':True}}))
        oldread=live.p.read
        ready={'version':live.VERSION,'unit_id':live.UNIT_ID,'implementation_sha256':live.source_hashes(),
            'authority_sha256':live.CONSENT_SHA,'evidence_sha256':live.EVIDENCE_SHA,'enrollment_sha256':live.ENROLLMENT_SHA}
        stack.enter_context(patch.object(live.p,'read',side_effect=lambda path:deepcopy(ready) if path==live.p.ROOT/live.READY else oldread(path)))
        def credential(path,name,**kwargs):
            self.assertEqual(name,'GEMINI_API_KEY');self.assertEqual(kwargs,{'environ':{},'secret':True})
            with REAL_CONNECT(h.directory/'claims.sqlite') as db:
                self.assertEqual(db.execute('SELECT state FROM claims WHERE unit_id=?',(live.UNIT_ID,)).fetchone()[0],'claimed')
            h.trigger('credential',len(h.calls));return 'BOUNDARY-TEST-NOT-A-KEY'
        stack.enter_context(patch('benchmark.local_settings.read_setting',side_effect=credential))
        return h

    def runquiet(self):
        output=io.StringIO()
        with redirect_stdout(output):result=live.run()
        self.transcript=output.getvalue();return result

    def test_complete_fixed_real_facade_under_lower_boundary_mocks(self):
        h=self.harness();v=self.runquiet()
        self.assertEqual(v['snapshot']['dispatches'],16)
        self.assertEqual(h.sent,[r['payload_sha256'] for r in h.plan['requests']])
        self.assertEqual(v['snapshot']['simulated_total_usd'],'35.923258')
        self.assertIn('paid_admission',self.transcript);self.assertIn('request_captured',self.transcript)
        self.assertTrue((self.output/'terminal.json').exists())
        self.assertNotIn('BOUNDARY-TEST-NOT-A-KEY',self.transcript)
        self.assertFalse(v['outer_reserve_released']);self.assertTrue(v['no_successor'])

    def test_failure_closes_once_retains_envelope_no_resume(self):
        h=self.harness();h.fail[0]='malformed';v=self.runquiet()
        self.assertEqual(len(h.sent),1);self.assertEqual(v['snapshot']['requests'][0]['state'],'rejected')
        self.assertEqual(v['snapshot']['outer_retained_reserve_usd'],'7.100000')
        with self.assertRaises(ValueError):self.runquiet()
        self.assertEqual(len(h.sent),1)

    def test_transport_unknown_never_retries(self):
        h=self.harness();h.fail[0]='request';v=self.runquiet()
        self.assertEqual(len(h.sent),1);self.assertEqual(v['snapshot']['requests'][0]['state'],'unknown')
        with self.assertRaises(ValueError):self.runquiet()
        self.assertEqual(len(h.sent),1)

    def test_unbound_default_denies_without_credential_or_http(self):
        with patch.object(live,'ENROLLMENT_SHA',None),self.assertRaises(ValueError):live.store_binding()

    def test_store_replacement_and_source_change_stop(self):
        h=self.harness();h.record['storage']['directory']=str(h.directory/'replacement')
        with self.assertRaises(ValueError):self.runquiet()
        self.assertFalse(h.sent)


if __name__=='__main__':unittest.main()
