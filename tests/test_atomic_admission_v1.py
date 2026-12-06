"""Same admission facade/core, memory evidence and isolated temporary SQLite.

POSIX process-exit tests exercise rollback/committed recovery without any provider
or credential implementation. All SQLite connections are restricted to temp.
"""
from contextlib import contextmanager
from copy import deepcopy
from datetime import timedelta
import json
import multiprocessing
import os
from pathlib import Path
import socket
import sqlite3
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch
from urllib.parse import unquote, urlparse

from benchmark.partner_beta import atomic_admission_v1 as a
from benchmark.partner_beta import gated_policy_v1 as old_gate, gated_controller_v3 as old_controller
from tests.test_partner_liability_binding_v1 import MemoryEvidence, NOW

REAL_CONNECT=sqlite3.connect


def saved_fixture_evidence():
    disk=a.liability.DiskEvidence()
    policy=json.loads(disk.read(a.liability.POLICY)[0])
    previous=json.loads(disk.read(a.PRIOR)[0])
    paths=set(policy['evidence_sha256'])|set(previous['artifact_sha256'])|{a.liability.POLICY,a.PRIOR,a.EXCLUDED}
    return {rel:disk.read(rel) for rel in paths},disk.ledgers()


def claim(name='one',reserve='1.000000'):
    return {'unit_id':'fixture-unit-'+name,'request_id':'fixture-request-'+name,
            'logical_id':'fixture-logical-'+name,'payload_sha256':a.p.sha({'fixture':name}),'reserve_usd':reserve}


class AtomicAdmissionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.data,cls.inventory=saved_fixture_evidence()

    def setUp(self):
        self.reader=MemoryEvidence(self.data,self.inventory)
        self.binding=a.liability.inspect(self.reader,NOW)
        self.context=a.temporary_store();self.store=self.context.__enter__()
        self.addCleanup(self.context.__exit__,None,None,None)
        self.runtime=a.FixtureRuntime(self.store,self.reader,lambda:NOW)
        self.writer=self.runtime.resolve()
        for obj,name in ((socket,'socket'),):
            guard=patch.object(obj,name,side_effect=AssertionError('No network'))
            guard.start();self.addCleanup(guard.stop)
        guard=patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No credentials'))
        guard.start();self.addCleanup(guard.stop)
        def connect(database,*args,**kwargs):
            raw=str(database);path=Path(unquote(urlparse(raw).path) if raw.startswith('file:') else raw).resolve()
            self.assertTrue(path.is_relative_to(Path(tempfile.gettempdir()).resolve()))
            self.assertFalse(path.is_relative_to(a.p.ROOT))
            return REAL_CONNECT(database,*args,**kwargs)
        guard=patch.object(sqlite3,'connect',side_effect=connect);guard.start();self.addCleanup(guard.stop)

    def admit(self,name='one',reserve='1.000000',**kwargs):
        return a.admit_unit(self.binding,claim(name,reserve),runtime=self.runtime,**kwargs)

    def mutate(self,rel=None):
        rel=rel or a.liability.OVERLAYS[1][1]
        raw,mark=self.reader.data[rel];self.reader.data[rel]=(raw+b' ',mark)

    def test_public_facade_calls_shared_core_and_preflight_inside_transaction(self):
        connections=[]
        def hook(phase,db):
            if phase=='transaction_started':connections.append(db)
        real=a.liability.verify_binding
        def checked(*args,**kwargs):
            self.assertTrue(connections[-1].in_transaction)
            return real(*args,**kwargs)
        with patch.object(a.liability,'verify_binding',side_effect=checked) as check:
            row=self.admit(fault=hook)
        self.assertEqual(check.call_count,2);self.assertEqual(row['state'],'reserved')
        self.assertEqual(row['inspection_sha256'],a.p.sha(self.binding))
        self.assertEqual(row['admission_checked_at'],NOW.isoformat())
        self.assertEqual(row['inspection_expires_at'],self.binding['expires_at'])
        saved=self.writer.recover(row['unit_id'])
        self.assertEqual(saved['reviewed_base_usd'],'28.823258')
        self.assertEqual(saved['simulated_total_usd'],'29.823258')
        self.assertEqual(saved['retained_fixture_reserve_usd'],'1.000000')

    def test_callbacks_follow_durable_claim_and_execute_once(self):
        row=self.admit();callbacks=a.FixtureCallbacks()
        phases=[]
        def hook(phase,db):
            phases.append(phase)
            if phase=='after_execution_claim':
                with sqlite3.connect(self.store.path) as conn:
                    self.assertEqual(conn.execute('SELECT state FROM claims').fetchone()[0],'claimed')
                self.assertEqual(callbacks.events,[])
        result=a.exercise_callbacks(self.binding,row['unit_id'],callbacks,runtime=self.runtime,fault=hook)
        self.assertEqual(result,{'fixture_only':True,'provider_calls':0})
        self.assertEqual(callbacks.events,['fixture_credential','fixture_dispatch'])
        self.assertEqual(self.writer.recover(row['unit_id'])['unit']['state'],'fixture_completed')
        with self.assertRaises(a.AdmissionError):a.exercise_callbacks(self.binding,row['unit_id'],callbacks,runtime=self.runtime)
        self.assertEqual(len(callbacks.events),2)

    def test_production_denies_before_io_or_callback(self):
        callbacks=Mock()
        with patch.object(a,'AdmissionWriter',side_effect=AssertionError('No writer')), \
             patch.object(a.liability,'collect',side_effect=AssertionError('No evidence IO')):
            with self.assertRaises(PermissionError):a.admit_unit({},claim())
            with self.assertRaises(PermissionError):a.exercise_callbacks({},'x',callbacks)
        callbacks.assert_not_called()
        self.assertFalse(a.PRODUCTION_ENABLED);self.assertFalse(a.PRODUCTION_INTENTS);self.assertFalse(a.SECURE_CREDENTIAL_PROVIDERS)
        self.assertFalse(old_gate.PRODUCTION_INTENTS);self.assertFalse(old_controller.SECURE_CREDENTIAL_PROVIDERS)
        self.assertFalse(old_gate.PRODUCTION_LEDGER.exists())

    def test_unregistered_or_project_storage_refused(self):
        for path in (a.p.ROOT/'work',Path(tempfile.gettempdir()).resolve()):
            with self.assertRaises(a.AdmissionError):a.FixtureStore(path,'fake').guard()
        with self.assertRaises(a.AdmissionError):a.admit_unit(self.binding,claim(),runtime=Mock())
        for unsafe in (str(a.p.ROOT), '/'):
            with patch.object(tempfile,'gettempdir',return_value=unsafe), patch.object(tempfile,'TemporaryDirectory') as create:
                with self.assertRaises(a.AdmissionError):
                    with a.temporary_store():pass
                create.assert_not_called()

    def test_missing_ledger_never_recreated(self):
        self.store.path.rename(self.store.directory/'saved.sqlite')
        with self.assertRaises(a.AdmissionError):self.admit()
        self.assertFalse(self.store.path.exists())

    def test_replaced_lock_inode_refused(self):
        self.store.lock_path.rename(self.store.directory/'old-lock')
        fd=os.open(self.store.lock_path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
        with self.assertRaises(a.AdmissionError):self.admit()

    def test_prior_evidence_tamper_refuses_before_claim(self):
        for rel in (a.PRIOR,a.EXCLUDED,'benchmark/partner_beta/partner_liability_binding_v1.py',a.liability.OVERLAYS[1][1]):
            before=self.reader.data[rel];self.mutate(rel)
            with self.subTest(path=rel),self.assertRaises((a.AdmissionError,a.liability.LiabilityError)):self.admit()
            self.reader.data[rel]=before
            self.assertEqual(self.writer.recover()['claims'],0)

    def test_missing_liability_evidence_refuses(self):
        self.reader.data.pop(a.liability.OVERLAYS[1][1])
        with self.assertRaises(a.liability.LiabilityError):self.admit()
        self.assertEqual(self.writer.recover()['claims'],0)

    def test_stale_binding_and_old_fixture_base_refused(self):
        self.runtime.clock=lambda:NOW+timedelta(seconds=301)
        with self.assertRaises(a.liability.LiabilityError):self.admit()
        self.runtime.clock=lambda:NOW
        self.binding['inspection']['liabilities']['estimated_reserved_usd']='28.708905'
        self.binding['integrity_sha256']=a.p.sha({k:v for k,v in self.binding.items() if k!='integrity_sha256'})
        with self.assertRaises(a.liability.LiabilityError):self.admit()
        self.assertEqual(self.writer.recover()['claims'],0)

    def test_preflight_to_commit_mutation_rolls_back_entire_claim(self):
        for phase in ('after_preflight','before_final_revalidation','before_commit'):
            old=deepcopy(self.reader.data)
            def hook(at,db):
                if at==phase:self.mutate()
            with self.subTest(phase=phase),self.assertRaises((a.AdmissionError,a.liability.LiabilityError)):self.admit(fault=hook)
            self.reader.data=old
            with sqlite3.connect(self.store.path) as db:
                self.assertEqual(db.execute('SELECT COUNT(*) FROM claims').fetchone()[0],0)
                self.assertEqual(db.execute('SELECT COUNT(*) FROM events').fetchone()[0],0)
                self.assertIsNone(db.execute("SELECT value FROM meta WHERE key='anchor'").fetchone())

    def test_expiry_between_preflight_and_commit_rolls_back(self):
        now=[NOW];self.runtime.clock=lambda:now[0]
        def hook(phase,db):
            if phase=='after_preflight':now[0]+=timedelta(seconds=301)
        with self.assertRaises(a.liability.LiabilityError):self.admit(fault=hook)
        self.assertEqual(self.writer.recover()['claims'],0)

    def test_unit_id_replay_with_changed_plan_refused(self):
        self.admit()
        altered=claim('two');altered['unit_id']=claim()['unit_id']
        with self.assertRaises(a.AdmissionError):a.admit_unit(self.binding,altered,runtime=self.runtime)
        with self.assertRaises(a.AdmissionError):self.admit()
        self.assertEqual(self.writer.recover()['retained_fixture_reserve_usd'],'1.000000')

    def test_cross_unit_request_logical_and_payload_replay_refused(self):
        self.admit()
        for key in ('request_id','logical_id','payload_sha256'):
            altered=claim('two');altered[key]=claim()[key]
            with self.subTest(key=key),self.assertRaises(a.AdmissionError):a.admit_unit(self.binding,altered,runtime=self.runtime)
        self.assertEqual(self.writer.recover()['claims'],1)

    def test_historical_completed_uncertain_and_frozen_pilot_ids_refused(self):
        for rel in (a.liability.BASE_TERMINAL,a.liability.OVERLAYS[1][1]):
            record=json.loads(self.reader.data[rel][0]);rows=record['budget']['requests'] if rel==a.liability.BASE_TERMINAL else record['requests']
            x=claim();x['request_id']=rows[0]['id']
            with self.assertRaises(a.AdmissionError):a.admit_unit(self.binding,x,runtime=self.runtime)
        excluded=json.loads(self.reader.data[a.EXCLUDED][0])['excluded_unknown'][0]['job_id']
        x=claim();x['logical_id']=excluded
        with self.assertRaises(a.AdmissionError):a.admit_unit(self.binding,x,runtime=self.runtime)
        pilot=json.loads(self.reader.data[a.PILOT_MANIFESTS[1]][0])['requests'][-1]
        x=claim();x['request_id']=pilot['request_id']
        with self.assertRaises(a.AdmissionError):a.admit_unit(self.binding,x,runtime=self.runtime)

    def test_consecutive_units_count_base_once_and_every_hold(self):
        self.admit('one','10.000000');self.admit('two','11.176742')
        s=self.writer.recover();self.assertEqual(s['simulated_total_usd'],'50.000000')
        self.assertEqual(s['retained_fixture_reserve_usd'],'21.176742')
        with self.assertRaises(a.AdmissionError):self.admit('three','0.000001')
        with sqlite3.connect(self.store.path) as db:
            anchor=json.loads(db.execute("SELECT value FROM meta WHERE key='anchor'").fetchone()[0])
        self.assertEqual(anchor['inspection']['liabilities']['historical_holds_usd'],'23.000000')
        self.assertTrue(anchor['inspection']['liabilities']['original_5_hold_preserved'])

    def test_thread_lock_refuses_second_admission_without_retry(self):
        held=threading.Event();release=threading.Event();result=[]
        def hook(phase,db):
            if phase=='after_preflight':held.set();self.assertTrue(release.wait(5))
        def first():
            try:result.append(self.admit('one',fault=hook))
            except BaseException as exc:result.append(exc)
        thread=threading.Thread(target=first);thread.start()
        try:
            self.assertTrue(held.wait(5))
            with self.assertRaises(a.Busy):self.admit('two')
        finally:release.set();thread.join(5)
        self.assertFalse(thread.is_alive());self.assertIsInstance(result[0],dict)
        self.assertEqual(self.writer.recover()['claims'],1)

    def test_sqlite_write_lock_refuses_before_preflight_or_claim(self):
        db=sqlite3.connect(self.store.path);db.execute('BEGIN IMMEDIATE')
        try:
            with patch.object(a,'evidence',side_effect=AssertionError('Must not preflight before SQLite lock')):
                with self.assertRaises(sqlite3.OperationalError):self.admit()
        finally:db.rollback();db.close()
        self.assertEqual(self.writer.recover()['claims'],0)

    def test_two_process_admissions_cannot_oversubscribe(self):
        ctx=multiprocessing.get_context('fork');start=ctx.Event();out=ctx.Queue()
        def worker(name):
            start.wait(5)
            try:self.admit(name,'15.000000');out.put('admitted')
            except a.AdmissionError:out.put('refused')
        children=[ctx.Process(target=worker,args=(name,)) for name in ('one','two')]
        for child in children:child.start()
        start.set()
        for child in children:child.join(10);self.assertEqual(child.exitcode,0)
        self.assertEqual(sorted([out.get(timeout=2),out.get(timeout=2)]),['admitted','refused'])
        self.assertEqual(self.writer.recover()['simulated_total_usd'],'43.823258')
        out.close();out.join_thread()

    def _crash_admission(self,phase):
        ctx=multiprocessing.get_context('fork')
        def child():
            def fault(at,db):
                if at==phase:os._exit(73)
            self.admit(fault=fault)
        process=ctx.Process(target=child);process.start();process.join(10)
        self.assertEqual(process.exitcode,73)

    def test_process_death_before_commit_recovers_absent_without_auto_retry(self):
        self._crash_admission('before_commit')
        s=self.writer.recover(claim()['unit_id'])
        self.assertEqual(s['claims'],0);self.assertIsNone(s['unit']);self.assertFalse(s['automatic_retry'])
        # Explicit fixture-only retry is safe here: durable state proves no claim
        # existed and callbacks cannot precede commit. No automatic path does it.
        self.admit();self.assertEqual(self.writer.recover()['claims'],1)

    def test_process_death_after_commit_preserves_consumed_unit_and_reserve(self):
        self._crash_admission('after_commit')
        s=self.writer.recover(claim()['unit_id'])
        self.assertEqual(s['unit']['state'],'reserved');self.assertEqual(s['retained_fixture_reserve_usd'],'1.000000')
        with self.assertRaises(a.AdmissionError):self.admit()

    def test_process_death_after_execution_claim_never_resends(self):
        self.admit();ctx=multiprocessing.get_context('fork')
        def child():
            def fault(at,db):
                if at=='after_execution_claim':os._exit(74)
            a.exercise_callbacks(self.binding,claim()['unit_id'],a.FixtureCallbacks(),runtime=self.runtime,fault=fault)
        process=ctx.Process(target=child);process.start();process.join(10);self.assertEqual(process.exitcode,74)
        s=self.writer.recover(claim()['unit_id']);self.assertEqual(s['unit']['state'],'claimed')
        callbacks=a.FixtureCallbacks()
        with self.assertRaises(a.AdmissionError):a.exercise_callbacks(self.binding,claim()['unit_id'],callbacks,runtime=self.runtime)
        self.assertEqual(callbacks.events,[])
        with self.assertRaises(a.AdmissionError):self.admit('two')

    def test_commit_error_before_or_after_actual_commit_is_reconciled_not_replayed(self):
        connect=sqlite3.connect
        for committed in (False,True):
            name='after' if committed else 'before'
            class Proxy:
                def __init__(self,db):object.__setattr__(self,'db',db)
                def __getattr__(self,key):return getattr(self.db,key)
                def __setattr__(self,key,value):setattr(self.db,key,value)
                def commit(self):
                    if committed:self.db.commit()
                    raise sqlite3.OperationalError('Injected commit acknowledgement loss')
            with patch.object(sqlite3,'connect',side_effect=lambda *args,**kwargs:Proxy(connect(*args,**kwargs))):
                with self.assertRaises(a.CommitUncertain):self.admit(name)
            state=self.writer.recover(claim(name)['unit_id'])
            self.assertEqual(state['unit'] is not None,committed)
            if committed:
                with self.assertRaises(a.AdmissionError):self.admit(name)

    def test_credentials_and_dispatch_fixture_failures_retain_full_claim(self):
        for fail in ('credential','dispatch'):
            with a.temporary_store() as store:
                runtime=a.FixtureRuntime(store,self.reader,lambda:NOW);writer=runtime.resolve()
                row=a.admit_unit(self.binding,claim(fail),runtime=runtime);callbacks=a.FixtureCallbacks(fail)
                with self.assertRaises(RuntimeError):a.exercise_callbacks(self.binding,row['unit_id'],callbacks,runtime=runtime)
                state=writer.recover(row['unit_id']);self.assertEqual(state['unit']['state'],'uncertain')
                self.assertEqual(state['retained_fixture_reserve_usd'],'1.000000')
                count=len(callbacks.events)
                with self.assertRaises(a.AdmissionError):a.exercise_callbacks(self.binding,row['unit_id'],callbacks,runtime=runtime)
                self.assertEqual(len(callbacks.events),count)

    def test_invalid_evidence_before_callback_claim_never_touches_callbacks(self):
        self.admit();self.mutate();callbacks=a.FixtureCallbacks()
        with self.assertRaises(a.liability.LiabilityError):a.exercise_callbacks(self.binding,claim()['unit_id'],callbacks,runtime=self.runtime)
        self.assertEqual(callbacks.events,[])
        self.assertEqual(self.writer.recover(claim()['unit_id'])['unit']['state'],'reserved')

    def test_change_after_execution_commit_blocks_callbacks_and_retains_claim(self):
        self.admit();callbacks=a.FixtureCallbacks()
        def fault(phase,db):
            if phase=='after_execution_claim':self.mutate()
        with self.assertRaises(a.liability.LiabilityError):a.exercise_callbacks(self.binding,claim()['unit_id'],callbacks,runtime=self.runtime,fault=fault)
        self.assertEqual(callbacks.events,[])
        self.assertEqual(self.writer.recover(claim()['unit_id'])['unit']['state'],'uncertain')

    def test_change_after_fixture_credential_blocks_dispatch(self):
        self.admit();callbacks=a.FixtureCallbacks()
        def fault(phase,db):
            if phase=='after_fixture_credential':self.mutate()
        with self.assertRaises(a.liability.LiabilityError):a.exercise_callbacks(self.binding,claim()['unit_id'],callbacks,runtime=self.runtime,fault=fault)
        self.assertEqual(callbacks.events,['fixture_credential'])
        self.assertEqual(self.writer.recover()['retained_fixture_reserve_usd'],'1.000000')

    def test_row_tamper_refused_before_later_reservation(self):
        self.admit()
        with sqlite3.connect(self.store.path) as db:db.execute('UPDATE claims SET reserve=1')
        with self.assertRaises(a.AdmissionError):self.admit('two')

    def test_event_tamper_refused_before_callbacks(self):
        self.admit()
        with sqlite3.connect(self.store.path) as db:db.execute("UPDATE events SET hash='wrong'")
        callbacks=a.FixtureCallbacks()
        with self.assertRaises(a.AdmissionError):a.exercise_callbacks(self.binding,claim()['unit_id'],callbacks,runtime=self.runtime)
        self.assertEqual(callbacks.events,[])

    def test_arbitrary_callbacks_are_not_accepted(self):
        self.admit();callback=Mock()
        with self.assertRaises(a.AdmissionError):a.exercise_callbacks(self.binding,claim()['unit_id'],callback,runtime=self.runtime)
        callback.assert_not_called()


if __name__=='__main__':unittest.main()
