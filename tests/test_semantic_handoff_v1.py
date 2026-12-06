"""New offline handoff tests, not a repeat of prior integration suites."""
from contextlib import ExitStack
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
import hashlib
import json
from types import MappingProxyType
import unittest
from unittest.mock import patch

from benchmark.partner_beta import semantic_handoff_v1 as h
from tests.test_semantic_unit_integration_v1 import Environment

op, s, c, p = h.op, h.semantic, h.op.owned, h.op.policy


def project_into_isolated(env, value):
    """Explicit domain projection, never live authority or account verification.

    Real frozen task/settings/model names/prices and complete actual exclusions;
    fictional .invalid routes, inert handles, old synthetic parent/aliases and
    test clock. Runtime.admit/history/no_resend/carry_guard are NOT replaced.
    """
    plan = deepcopy(env.plan); m = plan['manifest']
    freeze = h.p.read(h.p.ROOT/h.prep.FREEZE)
    prices = h.p.read(h.p.ROOT/h.prep.PRICES)
    actual_accounts = h.p.read(h.p.ROOT/'data/audit/semantic_development_supplier_sources_v1.json')
    # The older fixture intentionally shared one MiniMax account dictionary;
    # this projection has different requested models, so split those objects.
    plan['accounts'] = {r: deepcopy(a) for r, a in plan['accounts'].items()}
    for role, a in plan['accounts'].items():
        a['model'] = actual_accounts[role]['model']
        plan['model_identities'][role] = c._load(env.record.metadata_json)['model_aliases'].get(
            a['provider']+'::'+a['model'], a['provider']+'::'+a['model'])
    m['semantic_accounts'] = plan['accounts']
    m['semantic_task'] = deepcopy(freeze['task']); m['semantic_settings'] = deepcopy(value['runtime_settings'])
    for path, digest in c.experiments.google_billed_basis()['source_files_sha256'].items():
        raw = (h.p.ROOT/path).read_bytes(); assert hashlib.sha256(raw).hexdigest() == digest
        out = env.root/path; out.parent.mkdir(parents=True, exist_ok=True); out.write_bytes(raw)
    at = p.timestamp(prices['observed_at'])+timedelta(seconds=1)
    env.base.base.at[0] = at
    m['created_at'] = at.isoformat(); m['deadline'] = (at+timedelta(hours=1)).isoformat()
    m['prices'] = {k: prices[k] for k in ('observed_at', 'reserve_multiplier', 'reserve_fee_usd', 'usage_fee_usd')}
    m['prices'].update(expires_at=m['deadline'], fees_uncertainty_addressed=True,
        roles={r: [prices['quotes'][r]['input_per_million'], prices['quotes'][r]['output_per_million']] for r in s.ROLES})
    m['rows'] = []
    for role in s.ROLES:
        row = {'kind': role}; row['id'] = 'semantic__'+s.identity(plan, row)
        row.update(stage=freeze['task']['definition']['stage'], cell_id=freeze['task']['criterion_id'],
                   model=plan['accounts'][role]['model'], dependencies=[] if role == 'candidate' else [m['rows'][0]['id']])
        m['rows'].append(row)
    handoff = env.write('data/audit/copied-semantic-handoff.json', value)
    history = h.p.read(env.root/plan['new_grant']['history_source']['path'])
    history['sources_sha256'][handoff['path']] = handoff['sha256']
    for key in h.BLOCK_KEYS:
        history[key] = sorted(set(history[key]) | set(value['retained_exclusions'][key]))
    history['scope'].update(task_sha256=p.sha(freeze['task']), model_identities=plan['model_identities'])
    # The existing synthetic domain assertion remains synthetic. This is not a
    # real scope_complete certificate, not a new application grant.
    plan['new_grant']['history_source'] = env.write('data/audit/projected-history.json', history)
    facts = h.p.read(env.root/plan['new_grant']['role_source']['path'])
    facts.update(accounts=plan['accounts'], model_identities=plan['model_identities'])
    route = env.write('data/audit/projected-route-fixture.json', {
        'fixture_only': True, 'not_real_identity_evidence': True, 'accounts': plan['accounts'],
        'model_identities': plan['model_identities'], 'copied_handoff': handoff,
        'real_requested_names_but_fictional_accounts_routes_and_google_alias': True})
    supplier_path = next(iter(facts['binding_evidence'].values()))['account_supplier']
    facts['sources_sha256'] = {route['path']: route['sha256'], supplier_path: facts['sources_sha256'][supplier_path]}
    facts['binding_evidence'] = {r: {'model_route': route['path'], 'account_supplier': supplier_path} for r in s.ROLES}
    plan['new_grant']['role_source'] = env.write('data/audit/projected-role-fixture.json', facts)
    plan['published_price_evidence'] = env.write('data/audit/projected-prices.json', {
        'domain': env.record.domain, 'account_sha256': p.sha(plan['accounts']), 'prices': m['prices'],
        'settings_sha256': p.sha(m['semantic_settings'])})
    plan['binding'] = {'manifest_sha256': p.sha(m), 'valid_until': m['deadline']}
    plan['new_grant']['authority_source'] = env.write('data/audit/projected-authority-fixture.json', {
        'version': s.VERSION, 'binding_sha256': s.binding(plan), 'domain': env.record.domain,
        'scope': 'one_distinct_unit_no_resume_no_score_adoption'})
    env.plan = plan
    def inert_supplier(profile):
        assert profile in [s.profile(m, r) for r in m['rows']]
        env.suppliers.append(deepcopy(profile))
        return 'ISOLATED-NOT-A-REAL-CREDENTIAL'
    handles = MappingProxyType({**env.record.handles, **{
        a['supplier_handle']: inert_supplier for a in plan['accounts'].values()}})
    plans = {**c._load(env.record.plans_json), env.uid: plan}
    env.record = replace(env.record, plans_json=p.encoded(plans), handles=handles)
    c._ISOLATED_INSTALLATIONS[env.project] = env.record
    env.entry = op._Entry(env.uid, env.record)
    env.transport = replace(env.transport, accounts_json=p.encoded(plan['accounts']), supplier_handles=handles)
    op._ISOLATED_BOUND_OPERATORS[(env.project, env.uid)] = env.entry
    op._ISOLATED_BOUND_TRANSPORTS[(env.project, env.uid)] = env.transport
    return handoff


class HandoffTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = h.public_inputs(); cls.snapshot, cls.parent, cls.ledger = h.prep.parent_snapshot()
        cls.markers = h.simulation_markers(cls.inputs)
        cls.value = h.assemble(cls.inputs, cls.snapshot, cls.parent, cls.markers)

    def setUp(self):
        self.stack = ExitStack(); self.envs = []
        self.forbidden = [self.stack.enter_context(patch(n, side_effect=AssertionError('Offline only')))
            for n in ('socket.socket', 'socket.create_connection', 'benchmark.local_settings.read_setting')]

    def tearDown(self):
        try:
            self.assertFalse(any(m.call_count for m in self.forbidden))
            self.assertEqual(h.p.digest(h.p.ROOT/c.OWNED), self.ledger)
            self.assertFalse(c._APPLICATION_INSTALLATIONS); self.assertFalse(op._PRODUCTION_OPERATORS)
            for e in self.envs: e.close()
        finally: self.stack.close()

    def test_independent_rebuild_and_complete_exclusion_sets(self):
        self.assertTrue(h.verify(self.value)['verified'])
        self.assertEqual(len(self.value['producer_and_record_universe']), 50)
        self.assertEqual(h.summary(self.value)['representations'], 8177)
        self.assertTrue(h.summary(self.value)['review_payloads_null'])
        self.assertTrue(all(set(self.snapshot['metadata']['history'][k]) <= set(self.value['retained_exclusions'][k])
                            for k in h.BLOCK_KEYS))
        self.assertEqual(self.value['cost']['remaining_usd'], '8.076742')
        self.assertFalse(self.value['authority']['history_clearance'])

    def test_patched_flags_omitted_sources_removed_blocks_or_built_review_refused(self):
        # One independently built oracle; mutations are compared to its complete
        # value, not its caller-supplied digest or a caller-selected true flag.
        bads = []
        v = deepcopy(self.value); v['authority']['history_clearance'] = True; bads.append(v)
        v = deepcopy(self.value); v['producer_and_record_universe'].pop(); bads.append(v)
        v = deepcopy(self.value); v['retained_exclusions']['blocked_payload'].pop(); bads.append(v)
        v = deepcopy(self.value); v['request_state']['review_google']['payload'] = {'fake': 'answer'}; bads.append(v)
        with patch.object(h, 'build', return_value=self.value):
            for v in bads:
                with self.assertRaisesRegex(ValueError, 'independently bound'): h.verify(v)

    def test_changed_source_cannot_be_self_certified(self):
        with self.assertRaisesRegex(ValueError, 'Handoff source changed'):
            h.read(h.p.ROOT, h.PRIOR, '0'*64)
        bad = deepcopy(self.inputs); bad['sources']['sources'].pop()
        with self.assertRaisesRegex(ValueError, 'universe changed'):
            h.assemble(bad, self.snapshot, self.parent, self.markers)

    def test_settings_supplement_adds_only_required_evidence_metadata(self):
        freeze = self.inputs['values'][h.prep.FREEZE]
        for role, runtime in self.value['runtime_settings'].items():
            self.assertEqual({k: v for k, v in runtime.items() if k != 'bound_evidence_sha256'}, freeze['settings'][role])
            self.assertEqual(runtime['bound_evidence_sha256'], p.sha(self.value['settings_evidence'][role]))
        self.assertEqual(self.value['request_state']['candidate']['payload_sha256'],
                         '099659df5b52cbb6bf2b279b52f9c60aed52d8976683863acead585614a69d42')

    def test_actual_runtime_and_history_guards_with_isolated_frozen_projection(self):
        h.verify(self.value)
        e = Environment('handoff-projection'); self.envs.append(e)
        project_into_isolated(e, self.value)
        before = deepcopy(e.before)
        # No Runtime.admit, history, exclusions or no_resend mock. Only the
        # pre-existing isolated root/identity/transport/credential seams remain.
        report = op._execute(e.entry, transport=e.transport)
        self.assertEqual(len(e.calls), 3); self.assertEqual(len(e.suppliers), 3)
        self.assertEqual(report['request_states'], {'accepted': 3})
        self.assertIsNone(report['overall_score']); self.assertIsNone(report['category_scores'])
        self.assertEqual(report['review_coverage']['unresolved_or_missing'], 2)
        after = e.store().snapshot()
        for table, rows in before['tables'].items():
            self.assertEqual({k: after['tables'][table][k] for k in rows}, rows)
        self.assertTrue(h.summary(self.value)['review_payloads_null'])

    def test_changed_copied_proof_stops_before_supplier(self):
        e = Environment('handoff-source-drift'); self.envs.append(e)
        ref = project_into_isolated(e, self.value)
        (e.root/ref['path']).write_text('{"damaged":true}')
        with self.assertRaisesRegex(ValueError, 'Finite history evidence changed'):
            op._execute(e.entry, transport=e.transport)
        self.assertFalse(e.calls); self.assertFalse(e.suppliers)

    def test_offline_artifact_never_registers_production(self):
        with self.assertRaises(PermissionError):
            op.run('ClinReason-triage-probe-v1', 'semantic-development-unit-v1-001')


if __name__ == '__main__': unittest.main()
