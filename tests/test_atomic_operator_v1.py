"""Public operator/core integration, real code + temp SQLite + inert HTTP only."""
from contextlib import ExitStack
from copy import deepcopy
from datetime import timedelta
from pathlib import Path
from urllib.parse import unquote,urlparse
import http.client
import json
import socket
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from benchmark.partner_beta import atomic_operator_v1 as o
from tests.test_atomic_admission_v1 import saved_fixture_evidence, REAL_CONNECT
from tests.test_partner_liability_binding_v1 import MemoryEvidence,NOW


class OperatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.data,cls.inventory = saved_fixture_evidence()

    def setUp(self):
        self.stack = ExitStack(); self.addCleanup(self.stack.close)
        self.reader = MemoryEvidence(self.data,self.inventory); self.now = NOW
        self.cfg = o.p.shared.runner.read(o.p.ROOT/o.shared.EXAMPLE)
        self.cfg.update(unit_max_calls=4,unit_cap_usd='8.000000')
        for obj,name in ((socket,'socket'),(http.client,'HTTPSConnection')):
            self.stack.enter_context(patch.object(obj,name,side_effect=AssertionError('Real network forbidden')))
        self.stack.enter_context(patch('benchmark.local_settings.read_setting',side_effect=AssertionError('Credentials forbidden')))
        def connect(database,*args,**kwargs):
            raw = str(database); path = Path(unquote(urlparse(raw).path) if raw.startswith('file:') else raw).resolve()
            self.assertTrue(path.is_relative_to(Path(tempfile.gettempdir()).resolve()))
            self.assertFalse(path.is_relative_to(o.p.ROOT))
            return REAL_CONNECT(database,*args,**kwargs)
        self.stack.enter_context(patch.object(sqlite3,'connect',side_effect=connect))

    def enroll(self):
        self.resolver,self.rt = self.stack.enter_context(o.fixture_enrollment(self.reader,lambda:self.now,self.cfg))
        return self.rt

    def run_unit(self,**kwargs):
        return o.run_authorized(self.rt.digest,'fixture-unit-one',resolver=self.resolver,**kwargs)

    def saved(self):
        return o.atomic.AdmissionWriter(self.rt.store,self.reader,lambda:self.now).recover()

    def mutate(self):
        rel=o.atomic.liability.OVERLAYS[1][1]; raw,mark=self.reader.data[rel]
        self.reader.data[rel]=(raw+b' ',mark)

    def test_public_route_uses_atomic_and_shared_engine(self):
        self.enroll()
        with patch.object(o.atomic,'admit_unit',wraps=o.atomic.admit_unit) as admission, \
             patch.object(o.shared,'execute_unit',wraps=o.shared.execute_unit) as engine, \
             patch.object(o.shared.HTTPAttempt,'exchange',autospec=True,side_effect=o.shared.HTTPAttempt.exchange) as http:
            r=self.run_unit()
        self.assertEqual(admission.call_count,1);self.assertEqual(engine.call_count,1)
        self.assertGreaterEqual(http.call_count,4)
        self.assertEqual(r['budget']['dispatches'],4)
        self.assertEqual(r['budget']['baseline_usd'],'28.823258')
        self.assertEqual(r['real_budget']['available_usd'],'21.176742')
        self.assertEqual(r['simulated_total_usd'],'36.823258')
        self.assertFalse(r['budget']['child_allocations_counted_again'])
        self.assertEqual(r['provider_calls'],0)
        self.assertEqual(r['outer_state'],'fixture_completed')

    def test_production_denies_before_io(self):
        with patch.object(o.atomic.liability,'inspect',side_effect=AssertionError('No evidence IO')), \
             patch.object(sqlite3,'connect',side_effect=AssertionError('No DB')), \
             self.assertRaises(PermissionError):
            o.run_authorized('untrusted','x')

    def test_default_public_facade_converges_on_atomic_shared_route(self):
        self.enroll()
        with patch.object(o.ProductionResolver,'resolve',return_value=self.rt) as resolve, \
             patch.object(o.atomic,'admit_unit',wraps=o.atomic.admit_unit) as atomic, \
             patch.object(o.shared,'execute_unit',wraps=o.shared.execute_unit) as execute, \
             patch.object(o.shared.HTTPAttempt,'exchange',autospec=True,side_effect=o.shared.HTTPAttempt.exchange) as http:
            result=o.run_authorized(self.rt.digest,'default-facade-fixture')
        resolve.assert_called_once_with(self.rt.digest);atomic.assert_called_once();execute.assert_called_once()
        self.assertGreaterEqual(http.call_count,4);self.assertEqual(result['dispatches'],4)
        self.assertEqual(result['budget']['baseline_usd'],'28.823258')
        self.assertFalse(o.PRODUCTION_ENABLED);self.assertEqual(dict(o.PRODUCTION_INTENTS),{})

    def test_empty_enrollment_and_provider_registry(self):
        self.assertFalse(o.PRODUCTION_ENABLED);self.assertEqual(dict(o.PRODUCTION_INTENTS),{})
        self.assertEqual(dict(o.SECURE_CREDENTIAL_PROVIDERS),{})
        with self.assertRaises(ValueError):o.run_authorized('x','x',resolver=object())
        with self.assertRaises(ValueError):o.FixtureResolver('fake').resolve('x')

    def test_resolver_and_manifest_are_exact(self):
        self.enroll()
        with self.assertRaises(ValueError):o.FixtureResolver(self.rt.store.key).resolve(self.rt.digest)
        self.rt.manifest['judge_model']='wrong'
        with self.assertRaises(ValueError):self.run_unit()
        self.assertEqual(self.saved()['claims'],0)

    def test_no_direct_registry_bypass(self):
        self.enroll();self.rt.active=True
        with self.assertRaises(ValueError):o.Registry.create(self.rt)
        self.assertFalse(self.rt.path.exists())

    def test_cap_uses_current_chain_not_stale_baseline(self):
        self.cfg.update(unit_cap_usd='21.200000',intent_cap_usd='21.200000')
        with self.assertRaisesRegex(ValueError,'Current liabilities'):self.enroll()

    def test_stale_binding_before_admission_has_no_claim(self):
        self.enroll();self.now+=timedelta(seconds=301)
        with self.assertRaises(ValueError):self.run_unit()
        self.assertEqual(self.saved()['claims'],0)

    def test_missing_external_ledger_or_changed_evidence_refuses(self):
        self.enroll();self.reader.inventory+=('work/unknown-overlay.sqlite',)
        with self.assertRaises(ValueError):self.run_unit()
        self.assertEqual(self.saved()['claims'],0)

    def test_precommit_evidence_mutation_rolls_back(self):
        self.enroll()
        def fault(phase,db):
            if phase=='before_commit':self.mutate()
        with self.assertRaises(ValueError):self.run_unit(fault=fault)
        self.assertEqual(self.saved()['claims'],0)

    def test_durable_execution_claim_precedes_inert_credential(self):
        self.enroll();seen=[];original=o.shared.MockHTTPFactory.credential
        def credential(factory,profile):
            with REAL_CONNECT(self.rt.store.path) as db:
                self.assertEqual(db.execute('SELECT state FROM claims').fetchone()[0],'claimed')
            seen.append(True);return original(factory,profile)
        with patch.object(o.shared.MockHTTPFactory,'credential',credential):self.run_unit()
        self.assertEqual(len(seen),4)

    def test_completed_unit_no_replay_even_changed_uid(self):
        self.enroll();self.run_unit();before=self.rt.path.read_bytes()
        for uid in ('fixture-unit-one','different-unit'):
            with self.assertRaises(ValueError):o.run_authorized(self.rt.digest,uid,resolver=self.resolver)
        self.assertEqual(before,self.rt.path.read_bytes());self.assertEqual(self.saved()['claims'],1)

    def test_post_admission_commit_uncertainty_never_auto_replays(self):
        self.enroll()
        def fault(phase,db):
            if phase=='after_commit':raise o.atomic.CommitUncertain('fixture lost commit acknowledgement')
        with self.assertRaises(o.atomic.CommitUncertain):self.run_unit(fault=fault)
        self.assertEqual(self.saved()['claims'],1);self.assertFalse(self.rt.path.exists())
        with self.assertRaises(ValueError):self.run_unit()

    def test_failure_after_execution_claim_retains_whole_envelope(self):
        self.enroll()
        def fault(phase,db):
            if phase=='after_execution_claim':raise RuntimeError('fixture interruption')
        with self.assertRaises(RuntimeError):self.run_unit(fault=fault)
        saved=self.saved();self.assertEqual(saved['retained_fixture_reserve_usd'],'8.000000')
        self.assertFalse(self.rt.path.exists())
        with self.assertRaises(ValueError):self.run_unit()

    def test_evidence_changes_after_claim_prevents_any_credential(self):
        self.enroll()
        def fault(phase,db):
            if phase=='after_execution_claim':self.mutate()
        with patch.object(o.shared.MockHTTPFactory,'credential',side_effect=AssertionError('No credential')):
            with self.assertRaises(ValueError):self.run_unit(fault=fault)
        self.assertFalse(self.rt.path.exists())

    def test_evidence_changes_after_credential_prevents_dispatch(self):
        self.enroll();original=o.shared.MockHTTPFactory.credential
        def credential(factory,profile):
            self.mutate();return original(factory,profile)
        with patch.object(o.shared.MockHTTPFactory,'credential',credential):r=self.run_unit()
        self.assertEqual(r['budget']['dispatches'],0);self.assertTrue(r['budget']['halted'])
        self.assertEqual(r['budget']['requests'][0]['state'],'not_sent')
        self.assertEqual(r['outer_state'],'uncertain')

    def test_unknown_response_halts_and_keeps_reserve(self):
        self.enroll();r=self.run_unit(faults=[{'slot':0,'attempt':0,'fault':'timeout'}])
        self.assertEqual(r['budget']['dispatches'],1);self.assertEqual(r['outer_state'],'uncertain')
        self.assertEqual(r['budget']['requests'][0]['state'],'unknown')
        self.assertEqual(r['simulated_total_usd'],'36.823258')
        with self.assertRaises(ValueError):self.run_unit()

    def test_cooperating_writer_cannot_enter_during_controller(self):
        self.enroll();original=o.shared.execute_unit
        def engine(*args,**kwargs):
            with self.assertRaises(o.atomic.Busy):
                with o.atomic.AdmissionWriter(self.rt.store,self.reader,lambda:self.now).locked():pass
            return original(*args,**kwargs)
        with patch.object(o.shared,'execute_unit',engine):self.run_unit()

    def test_storage_replacement_or_missing_child_is_not_reset(self):
        self.enroll();self.run_unit();self.rt.path.rename(self.rt.path.with_suffix('.saved'))
        with self.assertRaises(ValueError):o.Registry(self.rt)
        self.assertFalse(self.rt.path.exists())

    def test_frozen_measurement_no_threshold_or_finer_contract_adoption(self):
        rt=self.enroll();m=rt.manifest
        self.assertEqual(len(m['cells']),68);self.assertEqual(len(m['rows']),272)
        self.assertEqual(m['judge_contract'],o.p.shared.refs.VERSION)
        self.assertFalse(m['coverage_proposal_effective']);self.assertEqual(m['saved_answers_imported'],0)
        self.assertEqual({r['model'] for r in m['rows'] if r['kind']=='judge_first'},{o.p.shared.refs.MODEL})


if __name__=='__main__':unittest.main()
