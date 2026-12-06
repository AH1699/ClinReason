"""In-memory scoped-handle predicates, NOT production installation/admission.

Upstream Runtime.admit and the independent history-file read are explicit test
seams. Real carry/no-resend/role/time/recipient guards run; credential reading is
always replaced by an inert value. No real catalogue or ledger is changed.
"""
from contextlib import ExitStack
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from benchmark.partner_beta import semantic_suppliers_v1 as s
from benchmark.partner_beta import semantic_development_preflight_v1 as prep


class ScopedClaimTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch('socket.socket', side_effect=AssertionError('Offline only')), \
             patch('benchmark.local_settings.read_setting', side_effect=AssertionError('No credentials')):
            cls.saved, cls.parent, cls.ledger_sha = prep.parent_snapshot()

    def setUp(self):
        self.stack = ExitStack()
        for target in ('socket.socket', 'socket.create_connection'):
            self.stack.enter_context(patch(target, side_effect=AssertionError('Offline only')))
        self.reader = self.stack.enter_context(patch('benchmark.local_settings.read_setting', return_value='INERT_VALUE_NOT_A_KEY'))
        self.history = deepcopy(self.saved['metadata']['history'])
        self.stack.enter_context(patch.object(s.op.owned.semantic, 'exclusions', side_effect=lambda *args: self.history))

    def tearDown(self):
        self.stack.close()
        self.assertFalse(s.op._PRODUCTION_OPERATORS); self.assertFalse(s.op._PRODUCTION_TRANSPORTS)
        self.assertFalse(s.op.owned._APPLICATION_INSTALLATIONS); self.assertFalse(s.op._RUNNING)
        self.assertEqual(s.p.digest(s.p.ROOT/s.op.owned.OWNED), self.ledger_sha)

    def prepare(self, role):
        source = s.sources()[role]
        self.handle = s.SemanticSupplier('in-memory-contract-rehearsal', role, source)
        freeze = s.p.read(s.p.ROOT/s.FREEZE)
        accounts = {}
        for r, value in s.sources().items():
            accounts[r] = {k:value[k] for k in ('account_ref','provider','model','api_shape','supplier_handle')}
            accounts[r]['endpoint'] = value['profile']['endpoint']
        m = {'semantic_task': freeze['task'], 'semantic_settings': freeze['settings'], 'rows': []}
        plan = {'run_id': s.UID, 'accounts': accounts, 'manifest': m,
                'model_identities': {r: a['provider']+'::'+a['model'] for r,a in accounts.items()},
                'new_grant': {'version': s.op.owned.semantic.VERSION, 'parent': deepcopy(self.parent)}}
        for r in s.op.owned.semantic.ROLES:
            row = {'kind': r}; row['id'] = 'semantic__'+s.op.owned.semantic.identity(plan, row)
            m['rows'].append(row)
        row = next(r for r in m['rows'] if r['kind'] == role)
        sentinel = {m['rows'][0]['id']: {'value': {'text': 'INERT UNSENT ANSWER'}}}
        ctx = s.op.owned.semantic.context(plan, row, sentinel)
        self.snap = deepcopy(self.saved)
        now = datetime.now(timezone.utc)
        self.snap['tables']['units'][s.UID] = {'id': s.UID, 'state': 'running', 'reserve': 2000000,
                                              'deadline': (now+timedelta(minutes=10)).isoformat()}
        self.claim = {'id': 'in-memory-claim', 'unit': s.UID, 'state': 'reserved',
                      'slot': m['rows'].index(row), 'account': deepcopy(accounts[role]), 'context': ctx,
                      'logical': s.op.policy.logical_id(row['id']),
                      'semantic': s.op.owned.semantic.identity(plan, row), 'payload_sha256': s.p.sha(ctx['payload'])}
        self.snap['tables']['requests'][self.claim['id']] = self.claim
        self.snap['accounting'].update(combined_usd='43.923258', remaining_usd='6.076742')
        handles = {source['supplier_handle']: self.handle}
        record = SimpleNamespace(project_id=self.handle.project_id, root=s.p.ROOT, domain='real-project',
                                 handles=handles, clock=lambda:now)
        runtime = object.__new__(s.op.Runtime)
        runtime.mode = 'production'  # Predicate fixture only; no registered operator.
        runtime.entry = SimpleNamespace(uid=s.UID, record=record)
        runtime.registry = SimpleNamespace(pending_request=self.claim['id'], plan=plan, manifest=m)
        runtime.transport = SimpleNamespace(supplier_handles=dict(handles))
        runtime.store = SimpleNamespace(snapshot=lambda:self.snap)
        runtime.admit = Mock(return_value=None)  # Explicit upstream assumption, never production authority.
        self.runtime = runtime
        self.stack.enter_context(patch.object(s.op, '_RUNNING', {s.UID:runtime}))
        return source

    def test_each_exact_role_reaches_only_inert_reader_after_guard(self):
        for role in s.ROLE_MODELS:
            with self.subTest(role=role):
                source = self.prepare(role); before = self.reader.call_count
                self.assertEqual(self.handle(source['profile']), 'INERT_VALUE_NOT_A_KEY')
                self.assertEqual(self.reader.call_count, before+1)
                self.assertEqual(self.reader.call_args.kwargs, {'environ': {}, 'secret': True})
                self.assertEqual(self.runtime.admit.call_count, 2)

    def test_wrong_role_account_handle_or_pending_state_blocks_before_reader(self):
        source = self.prepare('candidate'); original = deepcopy(self.claim)
        for field, value in (('state','sent'), ('unit','other-unit'), ('account',{**self.claim['account'],'model':'MiniMax-M3'})):
            self.claim[field] = value
            with self.assertRaises(ValueError): self.handle(source['profile'])
            self.claim.clear(); self.claim.update(deepcopy(original))
        self.runtime.registry.manifest['rows'][0]['kind'] = 'review_minimax'
        with self.assertRaises(ValueError): self.handle(source['profile'])
        self.runtime.registry.manifest['rows'][0]['kind'] = 'candidate'
        self.runtime.transport.supplier_handles[source['supplier_handle']] = object()
        with self.assertRaises(ValueError): self.handle(source['profile'])
        self.reader.assert_not_called()

    def test_money_ack_deadline_and_consumed_payload_stop_before_reader(self):
        source = self.prepare('candidate')
        for key, value in (('financial_uncertainty',{'old':'unpriced'}), ('pending_acknowledgements',['pending']), ('cap_exceeded',True)):
            old = self.snap['accounting'][key]; self.snap['accounting'][key] = value
            with self.assertRaises(ValueError): self.handle(source['profile'])
            self.snap['accounting'][key] = old
        self.history['blocked_payload'].append(self.claim['payload_sha256'])
        with self.assertRaisesRegex(ValueError,'Consumed'): self.handle(source['profile'])
        self.history['blocked_payload'].pop()
        self.snap['tables']['units'][s.UID]['deadline'] = '2000-01-01T00:00:00+00:00'
        with self.assertRaisesRegex(ValueError,'expired'): self.handle(source['profile'])
        self.reader.assert_not_called()

    def test_closed_unknown_and_second_guard_remain_controlling(self):
        source = self.prepare('candidate')
        prior = next(r for r in self.snap['tables']['requests'].values() if r['unit'] != s.UID)
        old = prior['state']; prior['state'] = 'sent'
        with self.assertRaisesRegex(ValueError,'parent row changed'): self.handle(source['profile'])
        prior['state'] = old
        def mutate_after_read(*args, **kwargs):
            self.claim['state'] = 'unknown'
            return 'INERT_VALUE_NOT_A_KEY'
        self.reader.side_effect = mutate_after_read
        with self.assertRaisesRegex(ValueError,'pre-send'): self.handle(source['profile'])
        self.assertEqual(self.reader.call_count, 1)

    def test_rehearsal_runtime_is_not_an_actual_registration(self):
        source = self.prepare('candidate')
        self.runtime.admit = s.op.Runtime.admit.__get__(self.runtime, s.op.Runtime)
        with self.assertRaisesRegex(ValueError, 'Unregistered runtime'): self.handle(source['profile'])
        self.reader.assert_not_called()


if __name__ == '__main__': unittest.main()
