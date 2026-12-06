"""Finite metadata/wire checks. No new execution, installation or send."""
from copy import deepcopy
from datetime import datetime, timezone
import json
import unittest

from benchmark.partner_beta import provider_installation_v6 as seam

CONTEXT = None
RESULTS = {}
READ_ONLY_RUN = 'project-v5-neutral'


class InstallationSeamTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert CONTEXT is not None, 'Use the declared one-shot verifier, not an untracked suite'
        cls.snapshot = deepcopy(CONTEXT['snapshot']); cls.before = CONTEXT['history']
        cls.now = datetime(2026, 11, 9, 12, 0, tzinfo=timezone.utc)
        regdir, folder = seam.canonical.paths(READ_ONLY_RUN)
        cls.record = seam.p.read(regdir / 'generic-registration.json')
        cls.project = seam.p.read(folder / 'project-snapshot.json')
        cls.event = seam.p.read(regdir / 'dispatches/0000.json')
        cls.judge_event = seam.p.read(regdir / 'dispatches/0001.json')
        cls.rid = cls.event['storage']['request_id']
        cls.judge_rid = cls.judge_event['storage']['request_id']
        with seam.canonical.g.archive._readonly(folder / 'archive/execution.sqlite') as db:
            cls.request = json.loads(db.execute('SELECT data FROM requests WHERE id=?', (cls.rid,)).fetchone()[0])
            cls.judge_request = json.loads(db.execute('SELECT data FROM requests WHERE id=?', (cls.judge_rid,)).fetchone()[0])

    def wire(self, record=None, project=None, context=None, wire=None):
        return seam.bind_wire(record or self.record, project or self.project, self.rid,
                              context or self.request['context'], wire or self.event['wire'])

    def test_01_local_plans_are_unactivated_and_have_no_account_secrets(self):
        plans = {provider: seam.prepare_plan(provider, self.snapshot) for provider in seam.PLAN_IDS}
        for provider, plan in plans.items():
            self.assertEqual(plan['plan_id'], seam.PLAN_IDS[provider]); self.assertIsNone(plan['credential_binding'])
            self.assertIsNone(plan['endpoint']); self.assertIsNone(plan['model']); self.assertIsNone(plan['account_ref'])
            self.assertFalse(plan['installation_registered']); self.assertFalse(plan['dispatch_authorized'])
        RESULTS['unactivated_plans'] = plans

    def test_02_unknown_partner_details_are_not_invented(self):
        plan = seam.prepare_plan('partner', self.snapshot); out = seam.plan_blockers(plan, at=self.now)
        self.assertIn('partner_endpoint_model_spec_capabilities_and_data_terms_unavailable', out['blocking_items'])
        self.assertFalse(out['ready_to_install']); RESULTS['partner_blockers'] = out

    def test_03_standing_provider_authority_does_not_activate_this_increment(self):
        for provider in ('google', 'minimax'):
            out = seam.plan_blockers(seam.prepare_plan(provider, self.snapshot), at=self.now)
            self.assertIn('activation_forbidden_in_this_increment', out['blocking_items'])
            self.assertFalse(out['dispatch_authorized'])

    def test_04_clean_endpoint_rejects_inline_secret_and_substitution_shapes(self):
        for url in ('http://example.invalid/v1', 'https://u:p@example.invalid/v1',
                    'https://example.invalid/v1?key=fictional', 'https://example.invalid/v1#x',
                    'https://example.invalid:8443/v1', ' https://example.invalid/v1'):
            with self.subTest(url=url), self.assertRaises(ValueError): seam.clean_endpoint(url)
        self.assertEqual(seam.clean_endpoint('https://example.invalid/v1')['path'], '/v1')

    def test_05_unverified_api_shape_is_not_silently_adopted(self):
        plan = seam.prepare_plan('partner', self.snapshot); plan['api_shape'] = 'anthropic_messages'
        self.assertIn('unsupported_api_shape_requires_codec_decision', seam.plan_blockers(plan, at=self.now)['blocking_items'])
        plan = seam.prepare_plan('google', self.snapshot); plan['api_shape'] = 'google_interactions'
        self.assertIn('native_google_candidate_not_wired_into_canonical_chat_candidate_adapter',
                      seam.plan_blockers(plan, at=self.now)['blocking_items'])

    def test_06_private_data_or_changed_source_is_refused(self):
        plan = seam.prepare_plan('partner', self.snapshot); plan['data_scope'].append('private_clinical_records')
        with self.assertRaises(ValueError): seam.plan_blockers(plan, at=self.now)
        plan = seam.prepare_plan('partner', self.snapshot); plan['source_sha256'] = {}
        with self.assertRaises(ValueError): seam.plan_blockers(plan, at=self.now)

    def test_07_caller_readiness_flags_are_not_authority(self):
        for key in ('current_increment_allows_activation', 'installation_registered', 'credentials_read',
                    'financial_admission', 'dispatch_authorized'):
            plan = seam.prepare_plan('google', self.snapshot); plan[key] = True
            with self.subTest(flag=key), self.assertRaises(ValueError): seam.plan_blockers(plan, at=self.now)

    def test_08_prices_are_scoped_freshness_checks_not_verification_or_invoices(self):
        plan = seam.prepare_plan('minimax', self.snapshot); plan['model'] = 'fictional-price-fixture'
        plan['current_price_evidence'] = {'provider': 'minimax', 'model': plan['model'],
            'source_url': 'https://prices.example.invalid/fixture', 'observed_at': '2026-11-09T00:00:00+00:00',
            'expires_at': '2026-11-10T00:00:00+00:00', 'currency': 'USD', 'input_per_million': '1',
            'output_per_million': '1', 'thought_cache_and_fees_note': 'fictional structural test only'}
        out = seam.plan_blockers(plan, at=self.now)
        self.assertIn('price_contents_and_account_applicability_not_independently_verified', out['blocking_items'])
        self.assertFalse(out['financial_admission'])
        plan['current_price_evidence']['expires_at'] = '2026-11-09T01:00:00+00:00'
        self.assertIn('price_evidence_stale_or_not_yet_valid', seam.plan_blockers(plan, at=self.now)['blocking_items'])
        plan['current_price_evidence']['model'] = 'foreign'
        with self.assertRaises(ValueError): seam.plan_blockers(plan, at=self.now)

    def test_09_exact_ordinary_wire_and_account_claim_join(self):
        prepared = self.wire(); value = prepared.metadata()
        self.assertEqual(value['body_sha256'], self.event['wire']['body_sha256'])
        self.assertEqual(value['account'], self.event['storage']['account'])
        self.assertEqual(value['profile'], self.event['wire']['profile'])
        self.assertEqual(value['method'], 'POST'); self.assertEqual(value['bytes'], len(prepared.body))
        self.assertFalse(value['credential_value_present']); self.assertFalse(value['dispatch_authorized'])
        RESULTS['saved_wire_metadata'] = value
        judge = seam.bind_wire(self.record, self.project, self.judge_rid, self.judge_request['context'], self.judge_event['wire']).metadata()
        self.assertEqual(judge['authentication_header_name'], 'x-goog-api-key')
        self.assertEqual(judge['body_sha256'], self.judge_event['wire']['body_sha256'])
        self.assertFalse(judge['dispatch_authorized']); RESULTS['saved_judge_wire_metadata'] = judge

    def test_10_payload_model_endpoint_or_protocol_tamper_is_refused(self):
        ctx = deepcopy(self.request['context']); ctx['payload'] = {'model': 'foreign'}
        with self.assertRaises(ValueError): self.wire(context=ctx)
        for field in ('model', 'profile', 'protocol', 'body_sha256'):
            wire = deepcopy(self.event['wire'])
            wire[field] = {'endpoint': 'https://foreign.invalid'} if field == 'profile' else 'foreign'
            with self.subTest(field=field), self.assertRaises(ValueError): self.wire(wire=wire)

    def test_11_durable_account_or_plan_tamper_is_refused(self):
        snap = deepcopy(self.project); snap['tables']['requests'][self.rid]['account']['account_id'] = 'foreign'
        with self.assertRaises(ValueError): self.wire(project=snap)
        record = deepcopy(self.record); record['manifest']['config']['adapter']['model'] = 'foreign'
        with self.assertRaises(ValueError): self.wire(record=record)

    def test_12_actual_gate_denies_before_any_storage_credentials_or_transport(self):
        for identity in ('ClinReason', str(seam.p.ROOT / 'work'), seam.PLAN_IDS['google']):
            with self.subTest(identity=identity), self.assertRaises(PermissionError):
                seam.ApplicationInstallationResolver().resolve(identity)
            with self.assertRaises(PermissionError): seam.AccountBoundAttempt().exchange(identity, self.rid)
        with self.assertRaises(TypeError): seam.AccountBoundAttempt().exchange('ClinReason', self.rid, verified=True)
        self.assertEqual(dict(seam._APPLICATION_INSTALLATIONS), {})

    def test_13_saved_origin_reader_does_not_reenroll_or_resend(self):
        out = seam.inspect_saved(READ_ONLY_RUN, self.rid)
        self.assertTrue(out['saved_origin_verified']); self.assertTrue(out['consumed_identity_cannot_be_resent'])
        self.assertFalse(out['reenrollment']); self.assertEqual(out['new_claims'], 0)
        self.assertEqual(out['provider_calls'], 0); RESULTS['saved_origin_inspection'] = out

    def test_14_prepared_or_forged_metadata_cannot_unlock_execution(self):
        prepared = self.wire()
        with self.assertRaises(PermissionError): seam.AccountBoundAttempt().exchange(prepared.binding_json, self.rid)
        with self.assertRaises(PermissionError): seam.ApplicationInstallationResolver().resolve('verified:' + seam.p.sha(prepared.metadata()))
        self.assertFalse(prepared.metadata()['real_financial_admission'])

    def test_15_original_plan_scores_floors_and_historical_snapshot_preserved(self):
        plan = seam.prepare_plan('partner', self.snapshot)
        self.assertEqual((plan['benchmark']['conversations'], plan['benchmark']['stage_rows']), (68, 272))
        self.assertEqual(plan['benchmark']['minimum_each_language'], {'triage': 7, 'medication_safety': 12, 'clinical_reasoning': 13})
        self.assertFalse(plan['benchmark']['missing_is_zero']); self.assertFalse(plan['benchmark']['interval_midpoint_used'])
        self.assertEqual(self.wire().metadata()['claim_state'], 'accepted')
        self.assertEqual(plan['budget_snapshot'], self.snapshot)

    def test_16_preservation_and_zero_new_runtime_authority(self):
        self.assertEqual(self.before, seam.history())
        self.assertEqual(seam.canonical.audit.coordinator._INSTALLATIONS, {})
        self.assertEqual(seam.canonical.audit.CURRENT, {}); self.assertEqual(seam.canonical.g._FIXTURES, {})
        self.assertEqual(self.snapshot['cost']['remaining_usd'], '10.076742')
        RESULTS['actual_budget_unchanged'] = self.snapshot['cost']
