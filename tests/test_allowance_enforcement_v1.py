"""Real maintained transactions in isolated stores; no network/secret seam.

Private test installation is the existing one. Mock HTTP/credentials are inert;
admission, journal, claim, dispatch, send, outcome and archive guards are real.
"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
import json
import threading
import unittest
from unittest.mock import patch

from benchmark.partner_beta import allowance_epoch_v1 as a
from benchmark.partner_beta import allowance_enforcement_v1 as e
from tests.test_semantic_unit_integration_v1 import Environment, close_unit, op, c, s, p, ROOT

RESULTS = {}


def install(env, plan):
    """Independent fixture evidence resealed BEFORE admission, never old rows."""
    plan = deepcopy(plan); m = plan['manifest']
    plan['binding'] = {'manifest_sha256': p.sha(m), 'valid_until': m['deadline']}
    ref = env.write('data/audit/'+plan['run_id']+'-epoch-authority-'+p.sha(plan)+'.json', {
        'version': s.VERSION, 'binding_sha256': s.binding(plan), 'domain': env.record.domain,
        'scope': 'one_distinct_unit_no_resume_no_score_adoption'})
    plan['new_grant']['authority_source'] = ref
    env.plan = plan; env.uid = plan['run_id']
    env.record = replace(env.record, plans_json=p.encoded({**c._load(env.record.plans_json), env.uid: plan}),
                         source_json=p.encoded(op.sources()))
    c._ISOLATED_INSTALLATIONS[env.project] = env.record
    env.entry = op._Entry(env.uid, env.record)
    env.transport = replace(env.transport, run_id=env.uid, source_json=env.record.source_json)
    op._ISOLATED_BOUND_OPERATORS[(env.project, env.uid)] = env.entry
    op._ISOLATED_BOUND_TRANSPORTS[(env.project, env.uid)] = env.transport


def bind_epoch(env, *, cutover=None):
    plan = deepcopy(env.plan); m = plan['manifest']
    at = p.timestamp(a.authority()['effective_at'])+timedelta(seconds=1)
    env.base.base.at[0] = at
    m['created_at'] = at.isoformat(); m['deadline'] = (at+timedelta(hours=1)).isoformat()
    m['prices']['expires_at'] = m['deadline']
    plan['published_price_evidence'] = env.write('data/audit/'+env.uid+'-epoch-prices.json', {
        'domain': env.record.domain, 'account_sha256': p.sha(plan['accounts']), 'prices': m['prices'],
        'settings_sha256': p.sha(m['semantic_settings'])})
    if cutover is None:
        parent = s.frozen_parent(env.before)
        cutover = env.write('data/audit/epoch-cutover.json', {
            'version': e.VERSION, 'domain': env.record.domain, 'project_id': env.project,
            'authority_sha256': a.AUTHORITY_SHA, 'metadata_sha256': p.sha(c._load(env.record.metadata_json)),
            'parent': parent})
    else:
        parent = json.loads((env.root/cutover['path']).read_text())['parent']
    plan['allowance_cutover'] = cutover
    plan['allowance_epoch'] = {**a.binding(), 'cutover_parent_sha256': p.sha(parent)}
    install(env, plan)
    return cutover


def retask_fixture(env, criterion_id, language):
    # Distinct exposed contexts in isolated storage only; no UID-based novelty
    # assertion. A completed candidate payload may not be repeated.
    plan = deepcopy(env.plan); m = plan['manifest']
    task = {'criterion_id': criterion_id, 'language': language,
            'definition': s.anchors.definition(criterion_id, language)}
    m['semantic_task'] = task; m['rows'] = []
    for role in s.ROLES:
        row = {'kind': role}; row['id'] = 'semantic__'+s.identity(plan, row)
        row.update(stage=task['definition']['stage'], cell_id=criterion_id, model=plan['accounts'][role]['model'],
                   dependencies=[] if role == 'candidate' else [m['rows'][0]['id']])
        m['rows'].append(row)
    m['measurement_sha256'] = p.sha({'task': task, 'roles': s.ROLES,
                                     'models': plan['model_identities'], 'protocol': s.VERSION})
    history = json.loads((env.root/plan['new_grant']['history_source']['path']).read_text())
    history['scope']['task_sha256'] = p.sha(task)
    plan['new_grant']['history_source'] = env.write('data/audit/'+env.uid+'-retasked-history.json', history)
    env.plan = plan


class EnforcementTests(unittest.TestCase):
    def setUp(self):
        self.envs = []; self.stack = ExitStack()
        self.forbidden = [self.stack.enter_context(patch(t, side_effect=AssertionError('Offline only')))
            for t in ('socket.socket', 'socket.create_connection', 'benchmark.local_settings.read_setting')]
        self.actual_before = op.p.digest(ROOT/c.OWNED)

    def tearDown(self):
        try:
            self.assertFalse(any(m.call_count for m in self.forbidden))
            self.assertEqual(op.p.digest(ROOT/c.OWNED), self.actual_before)
            RESULTS[self._testMethodName] = {'isolated_roots': [str(x.root) for x in self.envs],
                'inert_http_exchanges': sum(len(x.calls) for x in self.envs), 'paid_requests': 0}
            for x in self.envs: x.close()
        finally: self.stack.close()

    def env(self, suffix=''):
        value = Environment('epoch-'+self._testMethodName+suffix); self.envs.append(value)
        return value

    def test_same_runner_frozen_projection_and_archive(self):
        from tests.test_semantic_handoff_v1 import project_into_isolated, h
        env = self.env(); value = h.build(); project_into_isolated(env, value)
        bind_epoch(env)
        report = op._execute(env.entry, transport=env.transport)
        self.assertEqual(len(env.calls), 3); self.assertEqual(report['request_states'], {'accepted': 3})
        self.assertEqual(report['review_coverage']['unresolved_or_missing'], 2)
        self.assertIsNone(report['overall_score']); self.assertIsNone(report['category_scores'])
        snap = env.store().snapshot(); epoch = snap['accounting']['allowance_epoch']
        self.assertEqual(epoch['new_remaining_usd'], '48.000000')
        self.assertEqual(epoch['new_estimated_reserved_usd'], '2.000000')
        self.assertEqual(epoch['combined_monitoring_usd'], '43.923258')
        self.assertFalse(epoch['child_counted_twice'])
        for table, rows in env.before['tables'].items():
            self.assertEqual({k: snap['tables'][table][k] for k in rows}, rows)
        from benchmark.partner_beta import shared_archive_v1 as archive
        self.assertEqual(archive.report(env.uid), report)

    def test_fifth_two_dollar_unit_crosses_legacy_limit_but_not_epoch(self):
        env = self.env(); cutover = bind_epoch(env)
        # Five distinct exposed context/language candidates, one inert recorded
        # response per closed fixture unit. No genuine clinical/model results.
        tasks = [('HC-MT-MEDSAFE-019/initial/3', 'en'), ('HC-MT-MEDSAFE-019/initial/3', 'zh-Hans'),
                 ('HC-MT-REASON-029/update/3', 'en'), ('HC-MT-REASON-029/update/3', 'zh-Hans'),
                 ('HC-MT-TRIAGE-019/initial/1', 'en')]
        for i, task in enumerate(tasks):
            if i:
                parent = s.frozen_parent(env.store().snapshot())
                env.build(uid=env.old_uid+'-epoch-'+str(i), parent=parent)
                retask_fixture(env, *task)
                bind_epoch(env, cutover=cutover)
            store, token = env.start(); env.complete(store, token); close_unit(store, token)
        snap = env.store().snapshot(); acc = snap['accounting']
        self.assertEqual(acc['combined_usd'], '51.923258')
        self.assertTrue(acc['legacy_cap_exceeded']); self.assertFalse(acc['cap_exceeded'])
        self.assertEqual(acc['remaining_usd'], '40.000000')
        self.assertEqual(acc['allowance_epoch']['new_estimated_reserved_usd'], '10.000000')
        with self.assertRaisesRegex(ValueError, 'Legacy'):
            e.guard(env.record, snap, env.old_plan, env.record.clock(), reserve=1)
        with self.assertRaisesRegex(ValueError, 'limit reached'):
            e.guard(env.record, snap, env.plan, env.record.clock(), reserve=40000001)
        self.assertFalse(env.calls)

    def test_concurrent_admission_writes_one_envelope(self):
        env = self.env(); bind_epoch(env)
        one, two = env.store(), env.store(); gate = threading.Barrier(2)
        def admit(store):
            gate.wait()
            try: return store.admit(env.uid, env.plan)
            except ValueError: return None
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(admit, (one, two)))
        self.assertEqual(sum(x is not None for x in results), 1)
        snap = env.store().snapshot()
        self.assertEqual(snap['accounting']['allowance_epoch']['new_estimated_reserved_usd'], '2.000000')
        self.assertEqual(len(snap['tables']['units']), len(env.before['tables']['units'])+1)

    def test_pending_acknowledgement_cannot_reclaim_or_recreate_send(self):
        env = self.env(); bind_epoch(env); store, token = env.start()
        with self.assertRaises(c.proven.CommitUncertain):
            store.claim(token, *env.args(store), fault='after_commit')
        snap = store.snapshot(); pending = snap['accounting']['pending_acknowledgements']
        self.assertEqual(len(pending), 1)
        self.assertTrue(snap['accounting']['allowance_epoch']['new_financial_uncertainty'])
        with self.assertRaises(ValueError): store.claim(token, *env.args(store))
        result = store.reconcile_acknowledgement(pending[0])
        self.assertFalse(result['permit_recreated']); self.assertFalse(result['resend'])
        with self.assertRaises(ValueError): store.claim(token, *env.args(store))
        self.assertEqual(store.snapshot()['accounting']['allowance_epoch']['new_remaining_usd'], '48.000000')
        self.assertFalse(env.calls)

    def test_cutover_source_rechecked_at_dispatch_and_send(self):
        for phase in ('claim', 'dispatch', 'send'):
            env = self.env(phase); ref = bind_epoch(env); store, token = env.start()
            args = env.args(store)
            if phase != 'claim': claim = store.claim(token, *args)
            if phase == 'send': claim = store.dispatch(claim, args[2])
            # Deliberate corruption in the isolated fixture, never a real file.
            (env.root/ref['path']).write_text('{"tampered":true}')
            with self.assertRaisesRegex(ValueError, 'cutover source changed'):
                if phase == 'claim': store.claim(token, *args)
                else: (store.dispatch if phase == 'dispatch' else store.consume_send)(claim, args[2])
            self.assertFalse(env.calls)

    def test_actual_usage_overflow_records_then_stops(self):
        env = self.env(); bind_epoch(env); store, token = env.start()
        args = env.args(store); claim = store.claim(token, *args)
        send = store.dispatch(claim, args[2]); row = store.consume_send(send, args[2])
        raw = json.loads(env.raw(0)); raw['usage'] = {'prompt_tokens': 100,
            'completion_tokens': 300000000, 'total_tokens': 300000100}
        store.record_outcome(token, row['id'], p.encoded(raw).encode(), 200)
        snap = store.snapshot(); epoch = snap['accounting']['allowance_epoch']
        self.assertTrue(epoch['cap_exceeded']); self.assertTrue(epoch['new_financial_uncertainty'])
        self.assertTrue(epoch['units'][0]['uncovered_child_excess'])
        self.assertEqual(epoch['new_remaining_usd'], '0.000000')
        with self.assertRaisesRegex(ValueError, 'limit reached'):
            store.claim(token, *env.args(store, 1))

    def test_unknown_fee_or_delivery_blocks_next_claim_without_release(self):
        for kind in ('fee', 'delivery'):
            env = self.env(kind); bind_epoch(env); store, token = env.start()
            if kind == 'fee': env.complete(store, token, fees=True)
            else:
                args = env.args(store); q = store.claim(token, *args)
                send = store.dispatch(q, args[2]); row = store.consume_send(send, args[2])
                store.retain_unknown(token, row['id'])
            snap = store.snapshot()
            self.assertTrue(snap['accounting']['allowance_epoch']['new_financial_uncertainty'])
            with self.assertRaises(ValueError): store.claim(token, *env.args(store, 1 if kind == 'fee' else 0))
            self.assertEqual(snap['accounting']['allowance_epoch']['new_remaining_usd'], '48.000000')

    def test_half_binding_forged_real_domain_and_increased_unit_cap_refused(self):
        for kind in ('half', 'domain', 'cap'):
            env = self.env(kind); ref = bind_epoch(env); plan = deepcopy(env.plan)
            if kind == 'half': plan.pop('allowance_epoch')
            elif kind == 'cap':
                plan['manifest']['operator_config'].update(unit_cap_usd='40.000000', intent_cap_usd='40.000000')
            else:
                value = json.loads((env.root/ref['path']).read_text()); value['domain'] = 'real-project'
                plan['allowance_cutover'] = env.write('data/audit/forged-real-cutover.json', value)
            install(env, plan)
            before = op.p.digest(env.root/c.OWNED)
            with self.assertRaises(ValueError): env.store().admit(env.uid, env.plan)
            self.assertEqual(op.p.digest(env.root/c.OWNED), before)
            self.assertFalse(env.calls)

    def test_immutable_cutover_and_saved_scores_remain_bound(self):
        env = self.env(); bind_epoch(env)
        snap = env.store().snapshot()
        bad = deepcopy(snap); bad['tables']['requests'].clear()
        with self.assertRaisesRegex(ValueError, 'Old liability'):
            e.assessment(env.record, bad, env.plan)
        bad = deepcopy(snap); bad['events'][0]['hash'] = '0'*64
        # Full chain integrity is enforced by _read; mutation of a prefix row
        # is additionally rejected even when supplying its old last hash.
        body = json.loads(bad['events'][-1]['body']); body['row']['value']['id'] = 'forged'
        bad['events'][-1]['body'] = p.encoded(body)
        with self.assertRaisesRegex(ValueError, 'Cutover omits'):
            e.assessment(env.record, bad, env.plan)
        from benchmark.partner_beta import beta_report_v2 as report
        current = report.build()
        saved = json.loads((ROOT/'reports/beta_observations_v2/report.json').read_text())
        self.assertEqual(current['historical'], saved['historical'])
        self.assertEqual(current['missing_scores'], saved['missing_scores'])
        self.assertEqual(current['allowance']['new_remaining_usd'], '50.000000')


if __name__ == '__main__': unittest.main()
