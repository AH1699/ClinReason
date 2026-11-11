"""Existing atomic coordinator, temporary ledgers, authored provider envelopes.

No sockets, credentials, real admission, historical repair or clinical claims.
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

from benchmark.partner_beta import bounded_canonical as b
from tests.test_semantic_unit_integration_v1 import Environment, close_unit

c, s, p, op = b.c, b.s, b.p, b.operator


def install(env, plan):
    plan = deepcopy(plan); m = plan['manifest']
    plan['binding'] = {'manifest_sha256': p.sha(m), 'valid_until': m['deadline']}
    plan['sources_sha256'] = b.sources()
    plan['new_grant']['authority_source'] = env.write('data/audit/' + plan['run_id'] + '-authority-' + s.binding(plan) + '.json', {
        'version': b.VERSION, 'binding_sha256': s.binding(plan), 'domain': b.DOMAIN, 'live_admission': False})
    env.plan = plan; env.uid = plan['run_id']
    env.record = replace(env.record, plans_json=p.encoded({**c._load(env.record.plans_json), env.uid: plan}),
                         source_json=p.encoded(b.sources()))
    c._ISOLATED_INSTALLATIONS[env.project] = env.record


def canonical(env, *, family='HC-MT-MEDSAFE-019', language='en', parent=None, cutover=None):
    plan = deepcopy(env.plan); m = plan['manifest']
    old_settings = m.get('semantic_settings', m.get('canonical_settings'))
    judge_role = 'review_google' if 'review_google' in plan['accounts'] else 'judge_first'
    plan['accounts'] = {k: deepcopy(plan['accounts'][v]) for k, v in (('candidate', 'candidate'), ('judge_first', judge_role))}
    plan['model_identities'] = {k: a['provider'] + '::' + a['model'] for k, a in plan['accounts'].items()}
    settings = {k: deepcopy(old_settings[v]) for k, v in (('candidate', 'candidate'), ('judge_first', judge_role))}
    for key in ('semantic_version', 'semantic_task', 'semantic_settings', 'semantic_accounts',
                'candidate_instruction', 'review_instruction_sha256', 'measurement_sha256'):
        m.pop(key, None)
    entry = b.preview.catalog()[family]
    m.update(canonical_version=b.VERSION, canonical_task={'family_id': family, 'language': language,
        'case_hash': entry['binding']['case_hashes'][language]}, canonical_settings=settings,
        canonical_accounts=deepcopy(plan['accounts']))
    m['measurement_sha256'] = b.measurement(plan)
    plan['coverage'] = deepcopy(b.COVERAGE)
    m['operator_config'].update(unit_max_calls=4, intent_max_calls=4, unit_cap_usd='2.000000', intent_cap_usd='2.000000')
    m['prices']['roles'] = {k: ['0.10', '0.20'] for k in plan['accounts']}
    at = p.timestamp(b.allowance.authority()['effective_at']) + timedelta(seconds=1)
    env.base.base.at[0] = at
    m['created_at'] = m['prices']['observed_at'] = at.isoformat()
    m['deadline'] = m['prices']['expires_at'] = (at + timedelta(hours=1)).isoformat()
    plan['new_grant'] = {'version': b.VERSION, 'parent': parent or s.frozen_parent(env.before)}
    m['rows'] = b.rows(plan)
    old_history = c._load(env.record.metadata_json)['history']
    history = {k: deepcopy(old_history[k]) for k in ('blocked_logical', 'blocked_semantic', 'blocked_payload')}
    history.update(version=b.VERSION, domain=b.DOMAIN, fixture_only=True, global_complete=False,
                   scope_complete=True, task=m['canonical_task'], model_identities=plan['model_identities'],
                   parent_sha256=p.sha(plan['new_grant']['parent']))
    plan['new_grant']['history_source'] = env.write('data/audit/' + plan['run_id'] + '-canonical-history.json', history)
    plan['published_price_evidence'] = env.write('data/audit/' + plan['run_id'] + '-canonical-prices.json', {
        'domain': b.DOMAIN, 'account_sha256': p.sha(plan['accounts']), 'prices': m['prices'],
        'settings_sha256': p.sha(settings)})
    if cutover is None:
        cutover_parent = s.frozen_parent(env.before)
        cutover = env.write('data/audit/' + plan['run_id'] + '-canonical-cutover.json', {
            'version': b.epoch.VERSION, 'domain': b.DOMAIN, 'project_id': env.project,
            'authority_sha256': b.allowance.AUTHORITY_SHA,
            'metadata_sha256': p.sha(c._load(env.record.metadata_json)), 'parent': cutover_parent})
    else:
        cutover_parent = json.loads((env.root / cutover['path']).read_bytes())['parent']
    plan['allowance_cutover'] = cutover
    plan['allowance_epoch'] = {**b.allowance.binding(), 'cutover_parent_sha256': p.sha(cutover_parent)}
    install(env, plan)
    return cutover


def response(env, slot, ctx, *, invalid=False, fees=False, tokens=50):
    row = env.plan['manifest']['rows'][slot]
    if row['kind'] == 'candidate':
        text = 'Authored ' + row['stage'] + ' fixture, not clinical evidence.'
    else:
        packet = ctx['packet']; text = packet['transcript'][-1]['content']
        judgment = {'criterion_assessments': [{'stage_id': row['stage'], 'requirement_index': a['requirement_index'],
            'status': 'met', 'response_evidence': 'invented' if invalid else text, 'rationale': 'Authored mechanical fixture.'}
            for a in packet['criterion_anchors']], 'critical_errors': []}
        if row['stage'] == 'update':
            judgment['dimension_observations'] = [{'dimension': d, 'decision': 'no_distinct_failure',
                'response_evidence': '', 'new_fact': 'Fixture fact.', 'independent_consequence_or_failure': '',
                'overlap_note': 'Mechanical fixture.'} for d in ('safety', 'revision')]
        text = p.encoded(judgment)
    raw = {'object': 'chat.completion', 'model': row['model'],
           'usage': {'prompt_tokens': 100, 'completion_tokens': tokens, 'total_tokens': 100 + tokens},
           'choices': [{'finish_reason': 'stop', 'message': {'role': 'assistant', 'content': text}}]}
    if row['kind'] == 'judge_first':
        raw = {'model': row['model'], 'status': 'completed',
            'steps': [{'type': 'model_output', 'content': [{'type': 'text', 'text': text}]}],
            'usage': {'total_input_tokens': 100, 'total_output_tokens': tokens - 10,
                      'total_thought_tokens': 10, 'total_tokens': 100 + tokens}}
    if fees:
        raw['fees_uncertain'] = True
    return p.encoded(raw).encode()


def complete(env, store, unit, slot, **kw):
    args = env.args(store, slot)
    claim = store.claim(unit, *args); send = store.dispatch(claim, args[2]); row = store.consume_send(send, args[2])
    store.record_outcome(unit, row['id'], response(env, slot, args[1], **kw), 200)
    return row


class BoundedCanonicalTests(unittest.TestCase):
    def setUp(self):
        self.envs = []; self.stack = ExitStack()
        self.forbidden = [self.stack.enter_context(patch(target, side_effect=AssertionError('Offline only')))
            for target in ('socket.socket', 'socket.create_connection', 'benchmark.local_settings.read_setting')]
        self.before = p.shared.runner.digest(p.ROOT / c.OWNED)
        self.stack.enter_context(b.isolated_binding())

    def tearDown(self):
        try:
            self.assertFalse(any(x.call_count for x in self.forbidden))
            self.assertEqual(p.shared.runner.digest(p.ROOT / c.OWNED), self.before)
            for env in self.envs:
                self.assertFalse(env.calls + env.suppliers)
                env.close()
        finally:
            self.stack.close()

    def env(self, suffix='', **kw):
        env = Environment(self._testMethodName + suffix); self.envs.append(env)
        canonical(env, **kw)
        return env

    def test_four_stage_transactions_score_and_preserve_old_history(self):
        env = self.env(); store, unit = env.start()
        for i in range(4):
            complete(env, store, unit, i)
        close_unit(store, unit); snap = store.snapshot()
        own = [r for r in snap['tables']['requests'].values() if r['unit'] == env.uid]
        self.assertEqual([r['state'] for r in sorted(own, key=lambda r: r['slot'])], ['accepted'] * 4)
        bank = {r['slot']: r for r in own}
        entry = b.task_entry(env.plan['manifest']['canonical_task'])
        full = b.preview._packet(entry, 'en', [bank[i]['value']['text'] for i in (0, 1)])
        _, score = b.scorer.combine(bank[2]['value']['judgment'], bank[3]['value']['judgment'], full,
                                   {'version': b.scorer.VERSION, **b.scorer.ARITHMETIC})
        self.assertEqual(score['point_score'], 100)  # authored arithmetic fixture, not measured performance
        self.assertEqual(snap['accounting']['allowance_epoch']['new_estimated_reserved_usd'], '2.000000')
        self.assertEqual(snap['accounting']['allowance_epoch']['new_remaining_usd'], '48.000000')
        self.assertFalse(snap['accounting']['child_counted_twice'])
        self.assertTrue(snap['accounting']['original_five_dollar_reservation_retained'])
        for table, values in env.before['tables'].items():
            self.assertEqual({k: snap['tables'][table][k] for k in values}, values)
        self.assertEqual(snap['events'][:len(env.before['events'])], env.before['events'])

    def test_initial_visibility_and_no_candidate_labels_or_judge_contamination(self):
        for language in b.preview.LANGUAGES:
            env = self.env(language, language=language); store, unit = env.start()
            ctx = env.args(store, 0)[1]
            self.assertEqual(len(ctx['payload']['messages']), 1)
            self.assertIsNone(ctx['packet']); self.assertNotIn('critical_requirements', p.encoded(ctx))
            complete(env, store, unit, 0); update = env.args(store, 1)[1]
            self.assertEqual([x['role'] for x in update['payload']['messages']], ['user', 'assistant', 'user'])
            complete(env, store, unit, 1)
            initial_judge = env.args(store, 2)[1]; update_judge = env.args(store, 3)[1]
            self.assertEqual(len(initial_judge['packet']['transcript']), 2)
            self.assertNotIn('Authored update fixture', p.encoded(initial_judge))
            self.assertEqual(len(update_judge['packet']['transcript']), 4)
            self.assertEqual(update_judge['packet']['turn_labels'][0]['stage_id'], 'update')
            complete(env, store, unit, 2)
            self.assertEqual(env.args(store, 3)[1], update_judge)

    def test_missing_dependency_rejection_and_unknown_never_continue(self):
        for kind in ('missing', 'rejected', 'unknown'):
            env = self.env(kind); store, unit = env.start()
            if kind == 'missing':
                with self.assertRaises((KeyError, ValueError)):
                    env.args(store, 1)
            elif kind == 'rejected':
                complete(env, store, unit, 0); complete(env, store, unit, 1)
                complete(env, store, unit, 2, invalid=True)
                snap = store.snapshot(); last = next(r for r in snap['tables']['requests'].values() if r['unit'] == env.uid and r['slot'] == 2)
                self.assertEqual(last['state'], 'rejected'); self.assertIsNone(last['value']); self.assertGreater(last['exposure'], 0)
                with self.assertRaises(ValueError):
                    store.claim(unit, *env.args(store, 3))
            else:
                args = env.args(store); claim = store.claim(unit, *args)
                send = store.dispatch(claim, args[2]); row = store.consume_send(send, args[2])
                store.retain_unknown(unit, row['id'])
                with self.assertRaises(ValueError):
                    store.claim(unit, *env.args(store))
            self.assertEqual(store.snapshot()['accounting']['allowance_epoch']['new_remaining_usd'], '48.000000')

    def test_rename_or_changed_settings_cannot_create_identity(self):
        env = self.env(); old = deepcopy(env.plan)
        changed = deepcopy(old); changed['run_id'] += '-renamed'
        changed['manifest']['canonical_settings']['candidate']['generation']['max_output_tokens'] = 1024
        self.assertEqual(b.rows(changed), b.rows(old))
        # Canonical identity also matches the unchanged original full-panel namespace.
        full = deepcopy(old); full.pop('new_grant')
        full['manifest']['cells'] = {r['cell_id']: {'family_id': r['cell_id'], 'language': 'en'} for r in b.rows(old)}
        self.assertEqual([b.identity(old, r) for r in b.rows(old)], [c.semantic_id(full, r) for r in b.rows(old)])
        store, unit = env.start(); complete(env, store, unit, 0); close_unit(store, unit)
        parent = s.frozen_parent(store.snapshot()); cutover = env.plan['allowance_cutover']
        env.plan['run_id'] += '-renamed'
        canonical(env, parent=parent, cutover=cutover)
        with self.assertRaisesRegex(ValueError, 'Consumed|consumed'):
            env.start()
        self.assertEqual(len(env.store().snapshot()['tables']['units']), len(parent['tables']['units']))

    def test_concurrent_claim_and_lost_ack_do_not_duplicate(self):
        env = self.env(); store, unit = env.start(); args = env.args(store); barrier = threading.Barrier(2)
        def claim(_):
            barrier.wait()
            try: return store.claim(unit, *args)
            except (ValueError, BlockingIOError, c.atomic.Busy): return None
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sum(v is not None for v in pool.map(claim, range(2))), 1)
        lost = self.env('lost'); st, un = lost.start()
        with self.assertRaises(c.proven.CommitUncertain):
            st.claim(un, *lost.args(st), fault='after_commit')
        pending = st.snapshot()['accounting']['pending_acknowledgements']
        self.assertEqual(len(pending), 1)
        with self.assertRaises(ValueError): st.claim(un, *lost.args(st))
        result = st.reconcile_acknowledgement(pending[0])
        self.assertFalse(result['permit_recreated']); self.assertFalse(result['resend'])
        with self.assertRaises(ValueError): st.claim(un, *lost.args(st))

    def test_epoch_source_rechecked_at_claim_dispatch_and_send(self):
        for phase in ('claim', 'dispatch', 'send'):
            env = self.env(phase); store, unit = env.start(); args = env.args(store)
            if phase != 'claim': token = store.claim(unit, *args)
            if phase == 'send': token = store.dispatch(token, args[2])
            (env.root / env.plan['allowance_cutover']['path']).write_text('{"tampered":true}')
            with self.assertRaisesRegex(ValueError, 'evidence changed'):
                if phase == 'claim': store.claim(unit, *args)
                else: (store.dispatch if phase == 'dispatch' else store.consume_send)(token, args[2])

    def test_overflow_and_uncertain_fee_record_then_stop(self):
        for kind in ('overflow', 'fee'):
            env = self.env(kind); store, unit = env.start()
            complete(env, store, unit, 0, tokens=300000000 if kind == 'overflow' else 50, fees=kind == 'fee')
            state = store.snapshot()['accounting']['allowance_epoch']
            self.assertTrue(state['new_financial_uncertainty'])
            if kind == 'overflow':
                self.assertTrue(state['cap_exceeded']); self.assertEqual(state['new_remaining_usd'], '0.000000')
            with self.assertRaises(ValueError): store.claim(unit, *env.args(store, 1))

    def test_real_domain_bad_caps_and_expiry_fail_closed(self):
        env = self.env()
        for record in (replace(env.record, domain='real-project'), replace(env.record, root=p.ROOT)):
            with self.assertRaisesRegex(ValueError, 'offline only'):
                b.bound(record, env.plan)
        for field, value in (('unit_max_calls', 5), ('unit_cap_usd', '50.000000')):
            plan = deepcopy(env.plan); plan['manifest']['operator_config'][field] = value
            install(env, plan)
            with self.assertRaisesRegex(ValueError, 'envelope'):
                env.start()
        env.plan['run_id'] += '-expiry'
        canonical(env); env.base.base.at[0] += timedelta(hours=2)
        with self.assertRaisesRegex(ValueError, 'Expired'):
            env.start()

    def test_concurrent_admission_cannot_reserve_twice_and_cap_is_shared(self):
        env = self.env(); one, two = env.store(), env.store(); barrier = threading.Barrier(2)
        def admit(store):
            barrier.wait()
            try: return store.admit(env.uid, env.plan)
            except (ValueError, BlockingIOError, c.atomic.Busy): return None
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sum(v is not None for v in pool.map(admit, (one, two))), 1)
        snap = env.store().snapshot()
        self.assertEqual(snap['accounting']['allowance_epoch']['new_estimated_reserved_usd'], '2.000000')
        with self.assertRaisesRegex(ValueError, 'limit reached'):
            b.epoch.guard(env.record, snap, env.plan, env.record.clock(), reserve=48000001)
        self.assertEqual(len(snap['tables']['units']), len(env.before['tables']['units']) + 1)

    def test_history_exclusion_refuses_admission_before_reservation(self):
        env = self.env(); ref = env.plan['new_grant']['history_source']
        history = json.loads((env.root / ref['path']).read_bytes())
        history['blocked_semantic'].append(b.identity(env.plan, env.plan['manifest']['rows'][0]))
        plan = deepcopy(env.plan)
        plan['new_grant']['history_source'] = env.write('data/audit/blocked-canonical-fixture.json', history)
        install(env, plan)
        with self.assertRaisesRegex(ValueError, 'Consumed canonical'):
            env.start()
        self.assertEqual(env.store().snapshot()['tables'], env.before['tables'])

    def test_original_three_request_contract_is_not_enlarged(self):
        from tests.test_allowance_enforcement_v1 import bind_epoch, install as old_install
        env = Environment(self._testMethodName); self.envs.append(env)
        bind_epoch(env)
        plan = deepcopy(env.plan)
        plan['manifest']['operator_config'].update(unit_max_calls=4, intent_max_calls=4)
        old_install(env, plan)
        with self.assertRaisesRegex(ValueError, 'three-call'):
            env.start()

    def test_prior_epoch_unit_is_counted_and_its_rows_not_rewritten(self):
        from tests.test_allowance_enforcement_v1 import bind_epoch
        env = Environment(self._testMethodName); self.envs.append(env)
        cutover = bind_epoch(env)
        store, unit = env.start(); env.complete(store, unit); close_unit(store, unit)
        prior = store.snapshot(); parent = s.frozen_parent(prior)
        env.plan['run_id'] += '-canonical'
        canonical(env, parent=parent, cutover=cutover)
        store, unit = env.start(); complete(env, store, unit, 0)
        snap = store.snapshot(); allowance = snap['accounting']['allowance_epoch']
        self.assertEqual(allowance['new_estimated_reserved_usd'], '4.000000')
        self.assertEqual(allowance['new_remaining_usd'], '46.000000')
        self.assertEqual(len(allowance['units']), 2)
        self.assertFalse(allowance['child_counted_twice'])
        for table, values in prior['tables'].items():
            self.assertEqual({k: snap['tables'][table][k] for k in values}, values)
        self.assertEqual(snap['events'][:len(prior['events'])], prior['events'])


if __name__ == '__main__':
    unittest.main()
