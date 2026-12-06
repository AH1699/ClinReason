"""Finite isolated admission/storage acceptance; no real financial authority."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
import sqlite3
import subprocess
import sys
import unittest
from unittest.mock import patch

from benchmark.partner_beta import canonical_runtime_v3 as c
from scripts import canonical_runtime_v3 as cli

NAMES = ('storage-v3-neutral', 'storage-v3-unknown', 'storage-v3-outer-ack', 'storage-v3-request-ack')
RESULTS = {}


class StorageIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = c.audit.history(); cls.views = {}
        assert not c.BASE.exists()

    def test_01_shared_atomic_lifecycle_and_concurrent_claims(self):
        s = c.audit; outer_admit = s.BoundWriter.admit; request_reserve = s.BoundRegistry.reserve
        observed = {'outer_busy': 0, 'outer_duplicate': 0, 'request_busy': 0, 'request_duplicate': 0}
        def admit(writer, binding, plan, fault=None):
            with writer.locked():
                with self.assertRaises(s.atomic.Busy): outer_admit(writer, binding, plan)
                observed['outer_busy'] += 1
            row = outer_admit(writer, binding, plan, fault=fault)
            with self.assertRaisesRegex(ValueError, 'permanently consumed'): outer_admit(writer, binding, plan)
            observed['outer_duplicate'] += 1
            return row
        def reserve(registry, iid, uid, slot, attempt, ctx):
            if slot == 0:
                with registry.connection(True):
                    with self.assertRaises(sqlite3.OperationalError):
                        with registry.connection(True): self.fail('Concurrent writer acquired occupied SQLite transaction')
                observed['request_busy'] += 1
            rid = request_reserve(registry, iid, uid, slot, attempt, ctx)
            if slot == 0:
                with self.assertRaisesRegex(ValueError, 'permanently consumed'):
                    request_reserve(registry, iid, uid, slot, attempt, ctx)
                observed['request_duplicate'] += 1
            return rid
        with patch.object(s.BoundWriter, 'admit', admit), patch.object(s.BoundRegistry, 'reserve', reserve):
            value = c.execute(NAMES[0], maximum_requests=4)
        self.views[NAMES[0]] = value; RESULTS['neutral'] = value; RESULTS['atomic_probes'] = observed
        self.assertEqual(observed, dict.fromkeys(observed, 1))
        self.assertEqual((value['dispatches'], value['aggregation']['complete'], value['aggregation']['planned']), (4, 1, 68))
        self.assertEqual(value['storage_binding']['outer_claim_state'], 'fixture_completed')
        self.assertIsNone(value['aggregation']['overall'])

    def test_02_unknown_dispatch_is_closed_missing_not_resent(self):
        value = c.execute(NAMES[1], c.InertTransport('interval-unknown'), maximum_requests=6)
        self.views[NAMES[1]] = value; RESULTS['interval_unknown'] = value
        self.assertEqual((value['dispatches'], value['request_states']['unknown'], value['aggregation']['complete']), (6, 1, 1))
        self.assertEqual(value['aggregation']['units'][0]['score']['criterion_score_interval'], [45.0, 55.0])
        self.assertIsNone(value['aggregation']['units'][0]['score']['point_score'])
        self.assertIsNone(value['aggregation']['overall']); self.assertFalse(value['resume_supported'])
        self.assertEqual(value['storage_binding']['outer_claim_state'], 'uncertain')

    def test_03_outer_commit_ack_loss_preserves_claim_and_interrupts(self):
        with self.assertRaisesRegex(c.audit.atomic.CommitUncertain, 'outer commit'):
            c.execute(NAMES[2], c.InertTransport('outer-commit-ack'), maximum_requests=1)
        reg, folder = c.paths(NAMES[2]); marker = c.p.read(reg / 'interrupted.json')
        self.assertEqual(marker['observed_inert_requests'], 0); self.assertFalse(marker['closed_published'])
        with c.g.archive._readonly(folder / 'interrupted-admission.sqlite') as db:
            rows = [json.loads(x[0]) for x in db.execute('SELECT data FROM claims')]
            contracts = [json.loads(x[0]) for x in db.execute('SELECT data FROM transport_contracts')]
        self.assertEqual(len(rows), 1); self.assertEqual(rows[0]['state'], 'reserved')
        self.assertEqual(rows[0]['unit_id'], NAMES[2]); self.assertEqual(contracts[0]['run_id'], NAMES[2])
        self.assertEqual(rows[0]['reserve'], c.audit.atomic.ticks(contracts[0]['outer_reserve_usd']))
        with self.assertRaises(ValueError): c.report(NAMES[2])
        RESULTS['outer_ack_interruption'] = {'marker': marker, 'retained_claim_state': rows[0]['state'],
            'original_account_contract_preserved': True, 'real_financial_event': False}

    def test_04_request_commit_ack_loss_consumes_identity_without_send(self):
        value = c.execute(NAMES[3], c.InertTransport('request-commit-ack'), maximum_requests=1)
        self.views[NAMES[3]] = value; RESULTS['request_ack'] = value
        self.assertEqual((value['dispatches'], value['aggregation']['complete'], value['aggregation']['missing']), (0, 0, 68))
        self.assertEqual(value['request_states'], {'reserved': 1})
        self.assertEqual(len(value['storage_binding']['request_claims']), 1)
        self.assertEqual(value['commit_acknowledgement_uncertainty']['phase'], 'request_claim_commit')
        self.assertIsNone(value['wire_outcomes'][0]['wire']); self.assertIsNone(value['aggregation']['overall'])
        self.assertFalse(value['wire_outcomes'][0]['retry_permitted'])

    def test_05_all_consumed_run_ids_denied_before_enrollment(self):
        with patch.object(c.g, 'fixture_enrollment', side_effect=AssertionError('No duplicate enrollment')) as enroll:
            for name in NAMES:
                with self.assertRaisesRegex(ValueError, 'Consumed/uncertain'): c.execute(name)
            self.assertEqual(enroll.call_count, 0)

    def test_06_fresh_process_reopening_no_enrollment_or_refresh(self):
        child = subprocess.run([sys.executable, '-B', '-m', 'scripts.verify_canonical_runtime_v3', '--child-read', NAMES[0]],
                               cwd=c.p.ROOT, capture_output=True, text=True, timeout=180)
        self.assertEqual(child.returncode, 0, child.stderr)
        value = json.loads(child.stdout); self.assertEqual(value['analysis_sha256'], c.p.sha(self.views[NAMES[0]]))
        self.assertFalse(any(value['forbidden_callbacks'].values())); RESULTS['independent_reader'] = value

    def binding(self, name=NAMES[0]):
        reg, folder = c.paths(name)
        return c.p.read(reg / 'binding.json'), c.p.read(reg / 'generic-registration.json'), folder

    def test_07_outer_and_child_claims_share_exact_account_contract(self):
        value = self.views[NAMES[0]]; s = value['storage_binding']; digest = c.p.sha(s['contract'])
        self.assertEqual(len(s['request_claims']), 4)
        for claim in s['request_claims']:
            self.assertEqual(claim['outer_contract_sha256'], digest)
            role = 'candidate' if claim['job_id'].startswith('candidate__') else 'judge_first'
            self.assertEqual(claim['account'], c.audit.ACCOUNTS[role])
        binding, _, _ = self.binding()
        self.assertEqual(s['contract']['original_budget_snapshot_sha256'], binding['actual_budget_anchor']['snapshot_sha256'])
        self.assertEqual(s['contract']['source_sha256'], binding['producer_sources'])

    def test_08_pure_cap_and_envelope_no_double_count(self):
        material = self.views[NAMES[0]]['storage_binding']['contract']; ticks = c.audit.atomic.ticks
        result = c.audit.project_projection(material, [ticks('8.000000')], ticks('1.000000'))
        self.assertEqual(result['fictional_total_usd'], '47.923258'); self.assertFalse(result['child_counted_twice'])
        with self.assertRaisesRegex(ValueError, 'cap'): c.audit.project_projection(material, [ticks('11.000000')])
        with self.assertRaisesRegex(ValueError, 'cap'): c.audit.project_projection(material, [ticks('8.000000'), ticks('3.000000')])
        RESULTS['budget_mechanics'] = {'kind': 'pure_contract_not_real_accounting', 'within_cap_projection': result,
                                     'over_cap_and_multiple_envelope_rejections': True}

    def test_09_account_transport_or_snapshot_substitution_refused(self):
        binding, record, _ = self.binding()
        for field in ('account_id', 'transport'):
            bad = deepcopy(binding); bad['transport']['accounts']['candidate'][field] = 'another-account-or-transport'
            with self.subTest(field=field), self.assertRaises(ValueError): c.audit.contract(bad, record)
        bad = deepcopy(binding); bad['actual_budget_anchor']['cost']['remaining_usd'] = '50.000000'
        with self.assertRaises(ValueError): c.audit.contract(bad, record)
        bad = deepcopy(binding); bad['transport']['network'] = True
        with self.assertRaises(ValueError): c.audit.contract(bad, record)

    def test_10_retained_binding_tamper_rejected_at_saved_storage_join(self):
        binding, record, folder = self.binding()
        events = [c.p.read(x) for x in sorted((c.paths(NAMES[0])[0] / 'dispatches').glob('*.json'))]
        events[0]['storage']['account']['account_id'] = 'foreign'
        with c.proven.offline(folder / 'archive'), self.assertRaisesRegex(ValueError, 'another account'):
            c.audit.saved_storage(binding, record, folder, events)
        bad = deepcopy(binding); bad['runtime_identity']['store_key'] = 'foreign'
        with self.assertRaises(ValueError): c._check_binding(bad, record)

    def test_11_concurrent_operator_is_denied_before_storage(self):
        with c.locked(writer=True):
            with self.assertRaisesRegex(ValueError, 'busy'): c.execute('storage-v3-denied-concurrent')
            with self.assertRaisesRegex(ValueError, 'busy'): c.report(NAMES[0])
        self.assertFalse(c.paths('storage-v3-denied-concurrent')[0].exists())

    def test_12_historical_report_never_refreshes_current_budget(self):
        with (patch.object(c.audit, 'current_snapshot', side_effect=AssertionError('No historical refresh')) as current,
              patch.object(c.audit, 'history', side_effect=AssertionError('No current inventory equality')) as history):
            self.assertEqual(c.report(NAMES[0]), self.views[NAMES[0]])
            self.assertEqual(current.call_count + history.call_count, 0)

    def test_13_reserved_and_unknown_conversations_are_missing_not_zero(self):
        for name in (NAMES[1], NAMES[3]):
            value = self.views[name]
            self.assertTrue(all(x['score'] is None for x in value['aggregation']['units'] if not x['complete']))
            self.assertTrue(all(x['value'] is None for x in value['aggregation']['categories'].values()))

    def test_14_same_scope_partial_comparison_withheld(self):
        result = c.compare(NAMES[0], NAMES[1]); RESULTS['comparison'] = result
        self.assertEqual((result['common_complete'], result['planned']), (1, 68))
        self.assertFalse(result['comparison_eligible']); self.assertIsNone(result['overall_difference'])

    def test_15_settings_policy_sources_or_judge_incompatibility(self):
        for field in ('candidate_settings_sha256', 'judge_settings_sha256', 'judge', 'scorer_sha256', 'version'):
            a, ar, _ = self.binding(); b, br, _ = self.binding(NAMES[1])
            a['registration'] = ar; b['registration'] = br; b['registration']['policy_binding']['protocol'][field] = 'foreign'
            with self.subTest(field=field), self.assertRaises(ValueError): c.compatible_bindings(a, b)
        a, ar, _ = self.binding(); a['producer_sources'] = {}
        with self.assertRaises(ValueError): c._check_binding(a, ar)

    def test_16_no_caller_or_real_storage_authority(self):
        with self.assertRaises(TypeError): c.report(NAMES[0], verified=True)
        with self.assertRaises(TypeError): c.execute('caller-budget', actual_budget_anchor={})
        with self.assertRaises(ValueError): c.execute('foreign-transport', object())
        with self.assertRaises(PermissionError): c.audit.deny_live(verified=True)
        with self.assertRaises(PermissionError): c.g.operator.ProductionResolver().resolve('fake')
        with self.assertRaises(PermissionError): c.audit.atomic.ProductionRuntime().resolve()
        with self.assertRaises(ValueError): c.audit.resolve(c.audit.atomic.FixtureStore(c.p.ROOT / 'work', 'caller'))
        self.assertFalse(c.paths('foreign-transport')[0].exists())

    def test_17_fresh_actual_snapshot_and_unreviewed_inventory_refusal(self):
        actual = c.audit.current_snapshot()
        self.assertEqual(actual['cost']['estimated_reserved_total_usd'], '39.923258')
        self.assertEqual(len(actual['actual_ledger_file_sha256']), 24)
        with patch.object(c.audit.old.audit.DiskEvidence, 'ledgers', return_value=()):
            with self.assertRaisesRegex(ValueError, 'Current actual liabilities changed'): c.audit.current_snapshot()

    def test_18_pure_original_floors_weights_and_interval_preserved(self):
        old = c.audit.old.audit.old
        units = c.p.read(old.PACKAGES / 'canonical-a/analysis.json')['aggregation']['units']
        config = c.p.read(old.REGISTRY / 'canonical-a/generic-registration.json')['policy_binding']['config']
        for category, missing, eligible in (('triage', 1, False), ('medication_safety', 1, True),
                ('medication_safety', 2, False), ('clinical_reasoning', 1, True), ('clinical_reasoning', 2, False)):
            rows = deepcopy(units)
            for row in [r for r in rows if r['category'] == category and r['language'] == 'en'][:missing]:
                row.update(complete=False, score=None, reasons=['pure_contract_not_executed'])
            value = c.g.policy.aggregate(rows, config)
            self.assertEqual(value['planned'], 68); self.assertEqual(value['overall_eligible'], eligible)
        for row in units:
            value = {'triage': 100, 'medication_safety': 40, 'clinical_reasoning': 10}[row['category']]
            if row['language'] == 'zh-Hans': value -= 10
            row['score']['point_score'] = value; row['score']['criterion_score_interval'] = [value, value]
        self.assertEqual(c.g.policy.m.unpack(c.g.policy.aggregate(units, config)['overall']), (45, 45, True))
        RESULTS['coverage_mechanics'] = {'kind': 'pure_copied_full_plan_not_execution', 'original_floors_preserved': True,
                                         'equal_category_and_language_weighting_preserved': True}

    def test_19_exact_wire_raw_capture_and_claim_identity(self):
        view = self.views[NAMES[0]]
        self.assertEqual(len(view['wire_outcomes']), len(view['storage_binding']['request_claims']))
        claims = {r['request_id']: r for r in view['storage_binding']['request_claims']}
        for outcome in view['wire_outcomes']:
            self.assertEqual(outcome['wire']['model'], claims[outcome['request_id']]['model'])
            self.assertEqual(outcome['wire']['stage_origin'], claims[outcome['request_id']]['stage_origin'])
            self.assertTrue(outcome['raw_capture']['complete']); self.assertTrue(outcome['raw_provider_usage'])

    def test_20_public_cli_and_original_budget_bilingual_reports(self):
        stream = io.StringIO()
        with redirect_stdout(stream): cli.main(['report', '--name', NAMES[0], '--language', 'json'])
        self.assertEqual(json.loads(stream.getvalue()), self.views[NAMES[0]])
        for language in ('en', 'zh'):
            self.assertEqual((c.paths(NAMES[0])[1] / ('ANALYSIS_' + language.upper() + '.md')).read_text(),
                             c.render(self.views[NAMES[0]], language))

    def test_21_unchanged_actual_history_and_finite_request_count(self):
        self.assertEqual(self.before, c.audit.history())
        self.assertEqual(sum(len(list((c.paths(n)[0] / 'dispatches').glob('*.json'))) for n in NAMES), 10)
        self.assertEqual(len(self.before['ledgers']), 24)

    def test_22_private_capabilities_and_core_replacements_cleaned_up(self):
        self.assertEqual(c.audit.ACTIVE, {}); self.assertEqual(c.g._FIXTURES, {})
        self.assertEqual(c.g.operator._EXECUTING, {}); self.assertEqual(c.g.operator._ENROLLED, {})
        self.assertIs(c.audit.atomic.AdmissionWriter, c.audit.CoreWriter)
        self.assertIs(c.g.operator.Registry, c.audit.CoreRegistry)
