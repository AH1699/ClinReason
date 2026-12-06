"""One finite concrete shared-project acceptance; no actual installation."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
import shutil
import sqlite3
import subprocess
import sys
import unittest
from unittest.mock import patch

from benchmark.partner_beta import canonical_runtime_v4 as c
from scripts import canonical_runtime_v4 as cli

s = c.audit.coordinator
NAMES = ('project-v4-neutral', 'project-v4-unknown')
TRANSACTION_NAMES = ('project-v4-rollback', 'project-v4-outer-ack', 'project-v4-request-ack', 'project-v4-exhausted')
RESULTS = {}


class ConcreteProjectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = c.audit.history(); cls.views = {}
        assert not c.BASE.exists()
        cls.installation = s.isolated_project(c.audit.PROJECT_ID, c.source_profile(), c.audit.ACCOUNTS,
                                             NAMES + TRANSACTION_NAMES)
        cls.store = cls.installation.__enter__()

    @classmethod
    def tearDownClass(cls):
        try:
            if c.BASE.exists():
                c.proven.write_new(c.BASE / 'final-project-snapshot.json', cls.store.snapshot())
                with cls.store.locked(): shutil.copyfile(cls.store.path, c.BASE / 'project.sqlite')
        finally:
            cls.installation.__exit__(None, None, None)

    def material(self, uid, reserve):
        # Transaction-only metadata, not an enrolled benchmark execution. The
        # unchanged full plan is retained to exercise the exact store contract.
        record = deepcopy(c.p.read(c.paths(NAMES[0])[0] / 'generic-registration.json'))
        record.update(unit_id=uid, store_key='transaction-fixture-' + uid, transaction_fixture_only=True)
        record['manifest']['operator_config']['unit_cap_usd'] = reserve
        record['manifest_sha256'] = c.p.sha(record['manifest'])
        record['policy_binding'] = c.g.plan_binding(uid, record['manifest'])
        record['stage_origins'] = c.g.stage_origins(record)
        return {'version': s.VERSION, 'project_identity': self.store.key, 'accounts': deepcopy(c.audit.ACCOUNTS),
            'transport': c.InertTransport().descriptor(), 'producer_sources': c.source_profile(),
            'registration': record, 'transaction_fixture_only': True, 'benchmark_execution': False,
            'producer_binding_sha256': c.p.sha({'transaction_fixture': uid}),
            'operational_journal_is_mirror_not_extra_liability': True}

    def test_01_concrete_neutral_controller_lifecycle(self):
        self.assertIs(type(self.store), s.ProjectStore)
        self.assertNotIsInstance(self.store, s.atomic.FixtureStore)
        value = c.execute(NAMES[0], maximum_requests=4)
        self.views[NAMES[0]] = value; RESULTS['neutral'] = value
        a = value['project_coordinator']['accounting']
        self.assertEqual((value['dispatches'], value['aggregation']['complete'], value['aggregation']['planned']), (4, 1, 68))
        self.assertEqual((a['unit_count'], a['request_count'], a['combined_usd']), (1, 4, '42.923258'))
        self.assertFalse(a['child_counted_twice']); self.assertIsNone(value['aggregation']['overall'])

    def test_02_second_unit_shares_cap_and_keeps_unknown(self):
        value = c.execute(NAMES[1], c.InertTransport('interval-unknown'), maximum_requests=6)
        self.views[NAMES[1]] = value; RESULTS['unknown'] = value
        a = value['project_coordinator']['accounting']
        self.assertEqual((a['unit_count'], a['request_count'], a['combined_usd']), (2, 10, '45.923258'))
        self.assertEqual((value['dispatches'], value['request_states']['unknown'], value['aggregation']['complete']), (6, 1, 1))
        self.assertEqual(value['aggregation']['units'][0]['score']['criterion_score_interval'], [45.0, 55.0])
        self.assertIsNone(value['aggregation']['units'][0]['score']['point_score'])
        self.assertEqual(value['project_coordinator']['unit_state'], 'closed_uncertain')

    def test_03_new_resolver_same_database_no_budget_reset(self):
        reopened = s.ProjectResolver().resolve(c.audit.PROJECT_ID)
        self.assertIs(type(reopened), s.ProjectStore)
        self.assertEqual(reopened.path, self.store.path)
        self.assertEqual(reopened.snapshot(), self.store.snapshot())
        self.assertEqual(reopened.snapshot()['accounting']['remaining_usd'], '4.076742')
        self.assertEqual(reopened.permits, {})
        RESULTS['resolver_same_store'] = True

    def test_04_concurrent_writer_is_denied(self):
        with self.store.locked():
            with self.assertRaises(s.atomic.Busy): s.ProjectResolver().resolve(c.audit.PROJECT_ID)
        with self.store.transaction():
            with self.assertRaises(sqlite3.OperationalError):
                with self.store.transaction(): self.fail('Second write transaction acquired')
        RESULTS['lock_and_sql_concurrency_rejected'] = True

    def test_05_unit_identity_cannot_be_readmitted(self):
        snapshot = self.store.snapshot(); unit = snapshot['tables']['units'][NAMES[0]]
        with self.assertRaisesRegex(ValueError, 'Consumed operation identity|permanently consumed'):
            self.store.admit_unit(NAMES[0], unit['contract'], '3.000000')
        self.assertEqual(snapshot, self.store.snapshot())

    def test_06_declared_precommit_rollback_is_absent(self):
        uid = TRANSACTION_NAMES[0]; before = self.store.snapshot()
        with self.assertRaises(s.RolledBack):
            self.store.admit_unit(uid, self.material(uid, '1.000000'), '1.000000', fault='before_commit')
        self.assertEqual(before, self.store.snapshot())
        evidence = self.store.reconcile('admit:' + uid)
        self.assertEqual(evidence['outcome'], 'rolled_back_absent')
        self.assertFalse(evidence['permit_recreated']); RESULTS['rollback'] = evidence

    def test_07_outer_commit_ack_loss_requires_explicit_reconciliation(self):
        uid = TRANSACTION_NAMES[1]
        with self.assertRaises(s.CommitUncertain):
            self.store.admit_unit(uid, self.material(uid, '2.000000'), '2.000000', fault='after_commit')
        pending = self.store.snapshot()
        self.assertEqual(pending['accounting']['combined_usd'], '47.923258')
        self.assertEqual(pending['tables']['units'][uid]['state'], 'admitted')
        with self.assertRaisesRegex(ValueError, 'reconciled first'): self.store.seal_consumed_unit(uid)
        evidence = self.store.reconcile('admit:' + uid)
        self.assertEqual(evidence['outcome'], 'committed_consumed'); self.assertFalse(evidence['permit_recreated'])
        self.store.seal_consumed_unit(uid)
        self.assertEqual(self.store.snapshot()['accounting']['combined_usd'], '47.923258')
        RESULTS['outer_ack'] = {'pending': pending['accounting'], 'reconciliation': evidence, 'inert_sends': 0}

    def test_08_global_duplicate_and_request_ack_loss(self):
        uid = TRANSACTION_NAMES[2]; material = self.material(uid, '2.000000')
        permit = self.store.admit_unit(uid, material, '2.000000'); self.store.start_unit(permit)
        with c.g.archive._readonly(c.paths(NAMES[0])[1] / 'archive/execution.sqlite') as db:
            original = json.loads(db.execute('SELECT data FROM requests ORDER BY rowid LIMIT 1').fetchone()[0])
        with self.assertRaisesRegex(ValueError, 'Consumed operation identity|permanently consumed across project'):
            self.store.claim_request(permit, material['registration']['manifest']['rows'][0], original['context'], '0.100000')
        row = material['registration']['manifest']['rows'][4]
        ctx = {'model': row['model'], 'payload': {'transaction_fixture_only': True, 'never_sent': row['id']}}
        with self.assertRaises(s.CommitUncertain):
            self.store.claim_request(permit, row, ctx, '0.100000', fault='after_commit')
        rid = c.p.sha({'logical': c.g.operator.p.logical_id(row['id']), 'attempt': 0})
        pending = self.store.snapshot(); self.assertEqual(pending['tables']['requests'][rid]['state'], 'reserved')
        self.assertFalse(any(p.request_id == rid for p in self.store.permits.values()))
        with self.assertRaisesRegex(ValueError, 'reconciled first'): self.store.seal_consumed_unit(uid)
        evidence = self.store.reconcile('claim:' + rid)
        with self.assertRaisesRegex(ValueError, 'Consumed operation identity|permanently consumed across project'):
            self.store.claim_request(permit, row, ctx, '0.100000')
        self.store.seal_consumed_unit(uid)
        self.assertEqual(self.store.snapshot()['accounting']['combined_usd'], '49.923258')
        RESULTS['request_ack'] = {'pending': pending['accounting'], 'reconciliation': evidence,
            'request_id': rid, 'claim_state': 'reserved', 'inert_sends': 0, 'transaction_fixture_not_benchmark': True}

    def test_09_shared_exhaustion_across_resolved_instances(self):
        uid = TRANSACTION_NAMES[3]; reopened = s.ProjectResolver().resolve(c.audit.PROJECT_ID)
        before = reopened.snapshot()
        with self.assertRaisesRegex(ValueError, 'Shared project cap exhausted'):
            reopened.admit_unit(uid, self.material(uid, '0.100000'), '0.100000')
        self.assertEqual(before, reopened.snapshot())
        self.assertEqual(before['accounting']['remaining_usd'], '0.076742')
        self.assertEqual(before['accounting']['held_outer_usd'], '10.000000')
        self.assertFalse(before['accounting']['child_counted_twice']); RESULTS['shared_final_accounting'] = before['accounting']

    def test_10_account_plan_source_substitution_denied(self):
        uid = TRANSACTION_NAMES[3]
        for field in ('account', 'model', 'source', 'project', 'reserve'):
            material = self.material(uid, '0.100000')
            if field == 'account': material['accounts']['candidate']['account_id'] = 'foreign'
            elif field == 'model': material['registration']['manifest']['rows'][0]['model'] = 'foreign'
            elif field == 'source': material['producer_sources'] = {}
            elif field == 'project': material['project_identity'] = 'foreign'
            else: material['registration']['manifest']['operator_config']['unit_cap_usd'] = '9.000000'
            with self.subTest(field=field), self.assertRaises(ValueError): self.store.admit_unit(uid, material, '0.100000')

    def test_11_send_permits_are_not_recreated(self):
        snapshot = self.store.snapshot()
        sent = [row for row in snapshot['tables']['requests'].values() if row.get('send_consumed')]
        self.assertEqual(len(sent), 10)
        fake = s._Permit(NAMES[0], sent[0]['id'], 'send')
        with self.assertRaisesRegex(ValueError, 'exact resolver-owned permit'):
            self.store.consume_send(fake, sent[0]['account'], {})
        self.assertEqual(snapshot, self.store.snapshot())

    def test_12_historical_report_not_current_project_headroom(self):
        with patch.object(c.audit, 'current_snapshot', side_effect=AssertionError('No refresh')), \
             patch.object(c.audit, 'project', side_effect=AssertionError('No resolver')), \
             patch.object(c.audit, 'history', side_effect=AssertionError('No inventory refresh')):
            self.assertEqual(c.report(NAMES[0]), self.views[NAMES[0]])
        self.assertEqual(self.views[NAMES[0]]['project_coordinator']['accounting']['combined_usd'], '42.923258')
        self.assertEqual(self.store.snapshot()['accounting']['combined_usd'], '49.923258')

    def test_13_independent_process_reader_no_installation(self):
        child = subprocess.run([sys.executable, '-B', '-m', 'scripts.verify_canonical_runtime_v4', '--child-read', NAMES[0]],
                               cwd=c.p.ROOT, capture_output=True, text=True, timeout=180)
        self.assertEqual(child.returncode, 0, child.stderr)
        value = json.loads(child.stdout); self.assertEqual(value['analysis_sha256'], c.p.sha(self.views[NAMES[0]]))
        self.assertFalse(any(value['forbidden_callbacks'].values())); RESULTS['independent_reader'] = value

    def test_14_saved_account_and_outcome_tamper_rejected(self):
        reg, folder = c.paths(NAMES[0]); binding = c.p.read(reg / 'binding.json'); record = c.p.read(folder / 'registration.json')
        events = [c.p.read(x) for x in sorted((reg / 'dispatches').glob('*.json'))]
        bad = deepcopy(binding); bad['project_identity'] = 'foreign'
        with self.assertRaisesRegex(ValueError, 'Project closure'): c.audit.saved_project(bad, record, folder, events)
        events[0]['wire']['model'] = 'foreign'
        with c.audit.offline(folder / 'archive'), self.assertRaisesRegex(ValueError, 'Project request/outcome'):
            c.audit.saved_project(binding, record, folder, events)

    def test_15_missing_scores_and_category_eligibility_preserved(self):
        for view in self.views.values():
            self.assertEqual(view['aggregation']['missing'], 67)
            self.assertIsNone(view['aggregation']['overall'])
            self.assertTrue(all(x['score'] is None for x in view['aggregation']['units'] if not x['complete']))
            self.assertTrue(all(x['value'] is None for x in view['aggregation']['categories'].values()))

    def test_16_common_subset_comparison_withheld(self):
        value = c.compare(*NAMES); RESULTS['comparison'] = value
        self.assertEqual((value['common_complete'], value['planned']), (1, 68))
        self.assertFalse(value['comparison_eligible']); self.assertIsNone(value['overall_difference'])

    def test_17_full_plan_floor_and_weight_fixtures_unchanged(self):
        base = c.audit.old.audit.old.audit.old
        units = c.p.read(base.PACKAGES / 'canonical-a/analysis.json')['aggregation']['units']
        config = c.p.read(base.REGISTRY / 'canonical-a/generic-registration.json')['policy_binding']['config']
        for category, missing, eligible in (('triage', 1, False), ('medication_safety', 1, True),
                ('medication_safety', 2, False), ('clinical_reasoning', 1, True), ('clinical_reasoning', 2, False)):
            rows = deepcopy(units)
            for row in [r for r in rows if r['category'] == category and r['language'] == 'en'][:missing]:
                row.update(complete=False, score=None, reasons=['pure_contract_not_execution'])
            value = c.g.policy.aggregate(rows, config)
            self.assertEqual(value['planned'], 68); self.assertEqual(value['overall_eligible'], eligible)
        for row in units:
            value = {'triage': 100, 'medication_safety': 40, 'clinical_reasoning': 10}[row['category']]
            if row['language'] == 'zh-Hans': value -= 10
            row['score']['point_score'] = value; row['score']['criterion_score_interval'] = [value, value]
        self.assertEqual(c.g.policy.m.unpack(c.g.policy.aggregate(units, config)['overall']), (45, 45, True))
        RESULTS['floors_weights'] = {'kind': 'pure_full_plan_fixture_not_execution', 'unchanged': True}

    def test_18_real_authority_and_caller_paths_denied(self):
        with patch.object(sqlite3, 'connect', side_effect=AssertionError('No real storage I/O')) as sql:
            for name in ('ClinReason', str(c.p.ROOT / 'work'), 'caller-hash'):
                with self.assertRaises(PermissionError): s.ProjectResolver().resolve(name)
            self.assertEqual(sql.call_count, 0)
        with self.assertRaises(TypeError): s.ProjectResolver().resolve('ClinReason', verified=True)
        with self.assertRaises(ValueError):
            with s.isolated_project(c.audit.PROJECT_ID, {}, {}, ()): self.fail('Project reset')
        with self.assertRaises(PermissionError): c.audit.deny_live()

    def test_19_bilingual_public_cli_no_new_renderer(self):
        stream = io.StringIO()
        with redirect_stdout(stream): cli.main(['report', '--name', NAMES[0], '--language', 'json'])
        self.assertEqual(json.loads(stream.getvalue()), self.views[NAMES[0]])
        for language in ('en', 'zh'):
            self.assertEqual((c.paths(NAMES[0])[1] / ('ANALYSIS_' + language.upper() + '.md')).read_text(),
                             c.render(self.views[NAMES[0]], language))

    def test_20_preservation_and_finite_send_ceiling(self):
        self.assertEqual(self.before, c.audit.history())
        self.assertEqual(len(self.before['ledgers']), 24)
        self.assertEqual(sum(len(list((c.paths(n)[0] / 'dispatches').glob('*.json'))) for n in NAMES), 10)
        current = c.audit.current_snapshot()
        self.assertEqual(current['cost']['remaining_usd'], '10.076742')
        self.assertEqual(c.audit.CURRENT, {}); self.assertEqual(c.g._FIXTURES, {})
        self.assertIs(c.g.operator.Registry, c.audit.old.audit.CoreRegistry)
        self.assertIs(c.audit.atomic.AdmissionWriter, c.audit.old.audit.CoreWriter)
        RESULTS['actual_budget_unchanged'] = current['cost']
