"""Genuine controller journals in isolated stores; archive reader never enrolls."""
from contextlib import ExitStack, contextmanager
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import http.client
import json
import shutil
import socket
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from benchmark.partner_beta import archived_operator_report_v1 as a
from scripts.atomic_admission_v1 import CachedFixtureEvidence

o=a.operator
REAL_CONNECT=sqlite3.connect


@contextmanager
def emitted_archive(*, fault=None, interrupted=None, model='fixture-archived', timeout=240):
    """Keep copies after enrollment expires; never hand-author request outcomes."""
    reader=CachedFixtureEvidence(); now=datetime(2026,11,7,3,30,tzinfo=timezone.utc)
    cfg=a.p.r.read(a.p.r.ROOT/o.shared.EXAMPLE)
    cfg.update(unit_max_calls=4, unit_cap_usd='8.000000')
    cfg['candidate'].update(model=model,timeout_seconds=timeout)
    with tempfile.TemporaryDirectory(prefix='clinreason-journal-report-') as temporary:
        output=Path(temporary).resolve(); saved=None
        with ExitStack() as stack:
            for obj,name in ((socket,'socket'),(http.client,'HTTPSConnection')):
                stack.enter_context(patch.object(obj,name,side_effect=AssertionError('No network')))
            stack.enter_context(patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No credentials')))
            resolver,rt=stack.enter_context(o.fixture_enrollment(reader,lambda:now,cfg))
            if interrupted=='reserved':
                original=o.Registry.reserve
                def stop_after_reserve(self,*args,**kwargs):
                    original(self,*args,**kwargs)
                    raise KeyboardInterrupt('simulated executor loss after durable reserve')
                stack.enter_context(patch.object(o.Registry,'reserve',stop_after_reserve))
            if interrupted=='dispatched':
                stack.enter_context(patch.object(o.Registry,'uncertain',side_effect=RuntimeError('executor lost before uncertainty capture')))
            if interrupted=='active_unit':
                stack.enter_context(patch.object(o.Registry,'close_unit',side_effect=RuntimeError('executor lost before unit close')))
            try:
                saved=o.run_authorized(rt.digest,'journal-propagation-unit',resolver=resolver,
                    faults=[] if fault is None else [{'slot':0 if fault=='credential' or interrupted=='dispatched' else 1,'attempt':0,'fault':fault}])
            except (KeyboardInterrupt,RuntimeError):
                if interrupted is None:raise
            # Normal evidence capture, not manual SQL/result construction.
            shutil.copyfile(rt.store.path,output/'admission.sqlite')
            shutil.copyfile(rt.path,output/'execution.sqlite')
            a.p.r.write(output/'manifest.json',rt.manifest)
            a.p.r.write(output/'evidence-binding.json',rt.binding)
            if saved is not None:a.p.r.write(output/'report.json',saved)
        # No enrollment exists here; the reader cannot dispatch from this copy.
        files={f.name:a.p.r.digest(f) for f in output.iterdir()}
        ref={'version':a.VERSION,'fixture_only':True,'directory':str(output),'artifact_sha256':files,
             'source_sha256':a.source_hashes(),'origin':{'kind':'genuine_isolated_atomic_operator_fixture'}}
        yield ref,saved


class ArchivedOperatorReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stack=ExitStack();cls.addClassCleanup(cls.stack.close)
        cls.refs={};cls.reports={};cls.saved={}
        for name,opts in (
            ('partial',{}),('unknown',{'fault':'timeout'}),('rejected',{'fault':'provider'}),
            ('not_sent',{'fault':'credential'}),('reserved',{'interrupted':'reserved'}),
            ('dispatched',{'fault':'timeout','interrupted':'dispatched'}),('active',{'interrupted':'active_unit'}),
            ('second',{'model':'fixture-other'}),('settings',{'timeout':120})):
            ref,saved=cls.stack.enter_context(emitted_archive(**opts));cls.refs[name]=ref;cls.saved[name]=saved
            cls.reports[name]=a.report_archive(ref)
        cls.actual=a.report_archive(a.saved_reference())

    def test_reuses_existing_complete_archive_exact_scorecard(self):
        saved=a.p.r.read(Path(a.saved_reference()['directory'])/'report.json')
        self.assertEqual(self.actual['canonical_scorecard'],saved['scorecards'][0]['fixture_scorecard'])
        self.assertEqual(self.actual['complete_conversations'],68)
        self.assertEqual(self.actual['mapping_diagnostic']['coverage']['valid'],446)
        self.assertFalse(self.actual['measured_model_scores']);self.assertTrue(self.actual['fixture_only'])

    def test_genuine_partial_journal_exact_old_scorecard(self):
        v=self.reports['partial']
        self.assertEqual(v['canonical_scorecard'],self.saved['partial']['scorecards'][0]['fixture_scorecard'])
        self.assertEqual(v['complete_conversations'],1)
        self.assertEqual(v['archive']['dispatches'],4)
        self.assertEqual(v['planned_conversations'],68);self.assertEqual(v['mapping_diagnostic']['coverage']['planned'],446)

    def test_actual_configurable_candidate_not_fixed_minimax_template(self):
        v=self.reports['partial'];m=a.p.r.read(Path(self.refs['partial']['directory'])/'manifest.json')
        self.assertEqual(v['protocol']['candidate_model'],'fixture-archived')
        expected=a.p.r.sha({k:x for k,x in m['config']['adapter'].items() if k!='model'})
        self.assertEqual(v['protocol']['candidate_settings_sha256'],expected)
        self.assertEqual(m['config']['adapter']['max_output_tokens'],32768)
        # Exact operator adapter settings, not the baseline MiniMax thinking/
        # reasoning profile. The existing adapter intentionally fixes ceilings.
        self.assertNotEqual(expected,a.p.identities(a.p.r.panel(),'fixture-archived')[3]['candidate_settings_sha256'])

    def test_reserved_dispatched_unknown_remain_distinct_without_resend(self):
        for state in ('reserved','dispatched','unknown'):
            v=self.reports[state]
            self.assertIn(state,v['archive']['original_request_states'])
            found=[x for x in v['request_outcomes'] if x['journal_state']==state]
            self.assertEqual(len(found),1);self.assertEqual(found[0]['state'],'unknown')
            self.assertEqual(v['complete_conversations'],0)

    def test_known_not_sent_distinct_from_tail(self):
        v=self.reports['not_sent'];first=v['request_outcomes'][0]
        self.assertEqual((first['journal_state'],first['state']),('not_sent','not_dispatched'))
        self.assertEqual(v['archive']['dispatches'],0)
        self.assertTrue(any(x['journal_state']=='not_yet_attempted' for x in v['request_outcomes']))
        self.assertTrue(any(x['journal_state']=='dependency_blocked' for x in v['request_outcomes']))

    def test_unsent_tail_proof_not_absent_output_file_guess(self):
        v=self.reports['partial']
        tails=[x for x in v['request_outcomes'] if x['journal_state']=='not_yet_attempted']
        self.assertTrue(tails)
        self.assertTrue(all(x['reason']=='no_claim_in_authenticated_sequential_checkpoint' for x in tails))
        self.assertTrue(all(x['state_evidence'].startswith('complete_manifest_plus_verified_sequential') for x in tails))
        self.assertEqual(v['archive']['process_liveness'],'not_inferred')

    def test_active_checkpoint_never_claims_final_closed_verification(self):
        v=self.reports['active'];self.assertFalse(v['archive']['closed_unit_replay'])
        self.assertEqual(v['complete_conversations'],1)
        self.assertNotIn('report.json',self.refs['active']['artifact_sha256'])
        self.assertTrue(v['archive']['remaining_tail_is_as_of_archived_checkpoint_only'])

    def test_unknown_partial_capture_and_rejected_evidence_retained(self):
        u=next(x for x in self.reports['unknown']['request_outcomes'] if x['journal_state']=='unknown')
        self.assertTrue(u['attempts'][0]['capture_present']);self.assertFalse(u['attempts'][0]['capture_complete'])
        rejected=self.reports['rejected']['rejected_attempts_preserved']
        self.assertTrue(rejected);self.assertTrue(rejected[0]['capture_present'])
        self.assertTrue(rejected[0]['source_pointer'].startswith('execution.sqlite#requests/'))

    def test_unassessed_safety_and_unselected_partial_overall(self):
        for name in ('unknown','rejected','not_sent','reserved','dispatched'):
            v=self.reports[name]
            self.assertIsNone(v['partial_policy_preview']['overall']);self.assertFalse(v['partial_policy_selected'])
            self.assertIsNone(v['canonical_scorecard']['headline']['point'])
            self.assertTrue(all(x['critical_errors'] is None for x in v['stage_safety'] if x['state'].startswith('unassessed')))

    def test_stage_language_topic_denominators_and_no_duplicate_credit(self):
        v=self.reports['unknown']
        self.assertEqual(v['request_coverage']['all/all/initial']['candidate']['planned'],68)
        self.assertEqual(v['request_coverage']['all/en/update']['judge']['planned'],34)
        self.assertEqual(v['mapping_diagnostic']['secondary_credit'],0)
        self.assertEqual(v['mapping_diagnostic']['coverage']['mixed'],102)
        self.assertEqual(v['mapping_diagnostic']['dimensions']['communication']['status'],'unmeasured_no_primary_criteria')

    def test_read_after_enrollment_expiry_without_runtime_or_writes(self):
        seen=[]
        def connect(path,*args,**kwargs):
            seen.append(str(path));self.assertIn('mode=ro&immutable=1',str(path))
            return REAL_CONNECT(path,*args,**kwargs)
        with ExitStack() as stack:
            stack.enter_context(patch.object(sqlite3,'connect',side_effect=connect))
            for obj,name in ((socket,'socket'),(http.client,'HTTPSConnection'),(o,'fixture_enrollment'),
                             (o.FixtureRuntime,'admit'),(o.Registry,'create'),(o,'run_authorized')):
                stack.enter_context(patch.object(obj,name,side_effect=AssertionError('No activation')))
            stack.enter_context(patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No credentials')))
            v=a.report_archive(self.refs['unknown'])
        self.assertTrue(seen);self.assertFalse(v['archive']['runtime_reenrolled'])

    def test_same_context_comparison_uses_archived_inputs(self):
        v=a.compare_archives(self.refs['partial'],self.refs['second'])
        self.assertTrue(v['protocol_comparison']['protocol_compatible'])
        self.assertEqual(v['protocol_comparison']['matched_complete'],1)
        self.assertIsNone(v['ranking']);self.assertFalse(v['comparison_numeric_eligible'])

    def test_changed_settings_cannot_be_silently_imported(self):
        with tempfile.TemporaryDirectory(prefix='clinreason-archive-negative-') as temp:
            ref=deepcopy(self.refs['partial']);directory=Path(temp).resolve()
            for name in ref['artifact_sha256']:shutil.copyfile(Path(ref['directory'])/name,directory/name)
            ref['directory']=str(directory)
            manifest=a.p.r.read(directory/'manifest.json');manifest['config']['adapter']['max_output_tokens']=4096
            (directory/'manifest.json').write_text(json.dumps(manifest))  # Corrupt only the disposable negative fixture.
            ref['artifact_sha256']['manifest.json']=a.p.r.digest(directory/'manifest.json')
            with self.assertRaisesRegex(ValueError,'Manifest/settings/source/schedule'):
                a.report_archive(ref)

    def test_allowed_actual_timeout_difference_blocks_same_protocol_comparison(self):
        self.assertNotEqual(self.reports['partial']['protocol']['candidate_settings_sha256'],
                            self.reports['settings']['protocol']['candidate_settings_sha256'])
        with self.assertRaisesRegex(ValueError,'Exact judge'):
            a.compare_archives(self.refs['partial'],self.refs['settings'])

    def test_changed_hash_or_missing_artifact_refused(self):
        ref=deepcopy(self.refs['partial']);ref['artifact_sha256']['execution.sqlite']='0'*64
        with self.assertRaisesRegex(ValueError,'Archive bytes changed'):a.report_archive(ref)
        ref=deepcopy(self.refs['partial']);ref['artifact_sha256'].pop('execution.sqlite')
        with self.assertRaisesRegex(ValueError,'required archive evidence'):a.report_archive(ref)

    def test_changed_source_refused(self):
        ref=deepcopy(self.refs['partial']);ref['source_sha256'][a.SOURCES[0]]='changed'
        with self.assertRaisesRegex(ValueError,'source drift'):a.report_archive(ref)

    def test_production_not_admitted_and_gates_stay_empty(self):
        ref=deepcopy(self.refs['partial']);ref['fixture_only']=False
        with self.assertRaisesRegex(ValueError,'Fixture archives only'):a.report_archive(ref)
        self.assertFalse(o.PRODUCTION_ENABLED);self.assertFalse(o.PRODUCTION_INTENTS);self.assertFalse(o.SECURE_CREDENTIAL_PROVIDERS)

    def test_event_chain_tamper_detected_even_with_new_file_hash(self):
        with tempfile.TemporaryDirectory(prefix='clinreason-archive-negative-') as temp:
            ref=deepcopy(self.refs['partial']);directory=Path(temp).resolve()
            for name in ref['artifact_sha256']:shutil.copyfile(Path(ref['directory'])/name,directory/name)
            ref['directory']=str(directory)
            with REAL_CONNECT(directory/'execution.sqlite') as db:
                db.execute("UPDATE events SET hash='changed' WHERE seq=1")
            ref['artifact_sha256']['execution.sqlite']=a.p.r.digest(directory/'execution.sqlite')
            with self.assertRaisesRegex(ValueError,'Event chain changed'):a.report_archive(ref)

    def test_record_tamper_detected_even_with_new_file_hash(self):
        with tempfile.TemporaryDirectory(prefix='clinreason-archive-negative-') as temp:
            ref=deepcopy(self.refs['partial']);directory=Path(temp).resolve()
            for name in ref['artifact_sha256']:shutil.copyfile(Path(ref['directory'])/name,directory/name)
            ref['directory']=str(directory)
            with REAL_CONNECT(directory/'execution.sqlite') as db:
                row=db.execute('SELECT id,data FROM requests LIMIT 1').fetchone();record=json.loads(row[1]);record['value']['text']='forged'
                db.execute('UPDATE requests SET data=? WHERE id=?',(json.dumps(record),row[0]))
            ref['artifact_sha256']['execution.sqlite']=a.p.r.digest(directory/'execution.sqlite')
            with self.assertRaisesRegex(ValueError,'Commitment/result changed'):a.report_archive(ref)

    def test_no_changes_to_archives(self):
        for ref in self.refs.values():
            before=a._check(ref)[1];a.report_archive(ref);self.assertEqual(a._check(ref)[1],before)


class ArchiveConsistencyGuardTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='clinreason-archive-consistency-')
        self.addCleanup(self.temp.cleanup)
        self.ref=deepcopy(a.saved_reference());directory=Path(self.temp.name).resolve()
        for name in self.ref['artifact_sha256']:
            shutil.copyfile(Path(self.ref['directory'])/name,directory/name)
        self.ref['directory']=str(directory)

    def test_unresolved_sidecar_refused_before_sqlite_even_with_matching_db_hash(self):
        directory=Path(self.ref['directory']);dbpath=directory/'execution.sqlite'
        self.assertEqual(a.p.r.digest(dbpath),self.ref['artifact_sha256']['execution.sqlite'])
        for suffix in ('-wal','-shm','-journal'):
            with self.subTest(suffix=suffix):
                sidecar=Path(str(dbpath)+suffix);sidecar.write_bytes(b'unresolved disposable fixture')
                with patch.object(sqlite3,'connect',side_effect=AssertionError('No DB open')),self.assertRaisesRegex(ValueError,'sidecar'):
                    a.report_archive(self.ref)
                sidecar.unlink()  # Only the disposable negative-fixture sidecar.

    def test_same_bytes_file_replacement_before_final_consistency_check_refused(self):
        real=a._check;calls=[];directory=Path(self.ref['directory'])
        def checked(ref):
            result=real(ref);calls.append(True)
            if len(calls)==2:
                target=directory/'execution.sqlite';old=directory/'old-execution.sqlite'
                target.rename(old);shutil.copyfile(old,target)
                self.assertEqual(a.p.r.digest(target),ref['artifact_sha256']['execution.sqlite'])
            return result
        with patch.object(a,'_check',side_effect=checked),self.assertRaisesRegex(ValueError,'changed during report construction'):
            a.report_archive(self.ref)
        self.assertEqual(len(calls),3)


if __name__=='__main__':unittest.main()
