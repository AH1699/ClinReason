"""Offline validation of the genuine fixed binding, plus inert runner projection."""
from contextlib import ExitStack
from copy import deepcopy
import unittest
from unittest.mock import patch

from benchmark.partner_beta import semantic_live_v1 as live
from tests.test_allowance_enforcement_v1 import Environment, bind_epoch
from tests.test_semantic_handoff_v1 import project_into_isolated

p,op,c,s = live.p,live.op,live.c,live.s
RESULTS = {}


class LiveBindingTests(unittest.TestCase):
    def setUp(self):
        self.stack=ExitStack(); self.env=None
        self.forbidden=[self.stack.enter_context(patch(n,side_effect=AssertionError('Offline only')))
            for n in ('socket.socket','socket.create_connection','benchmark.local_settings.read_setting')]
        self.before=p.digest(p.ROOT/c.OWNED);self.ready=p.read(p.ROOT/live.READY)

    def tearDown(self):
        try:
            self.assertFalse(any(m.call_count for m in self.forbidden))
            self.assertEqual(p.digest(p.ROOT/c.OWNED),self.before)
            self.assertFalse(c._APPLICATION_INSTALLATIONS)
            self.assertFalse(op._PRODUCTION_OPERATORS);self.assertFalse(op._PRODUCTION_TRANSPORTS)
            RESULTS[self._testMethodName]={'real_requests':0,'secret_reads':0,
                'inert_exchanges':len(self.env.calls) if self.env else 0,'actual_ledger_unchanged':True}
        finally:
            if self.env: self.env.close()
            self.stack.close()

    def test_actual_plan_and_fresh_epoch_validate_without_admission(self):
        rec=live.validate(self.ready)
        self.assertEqual(c._load(rec.metadata_json),c._load(self.ready['metadata_json']))
        plans=c._load(rec.plans_json)
        self.assertEqual(len(plans),2)
        for uid,plan in c._load(self.ready['old_plans_json']).items(): self.assertEqual(plans[uid],plan)
        self.assertEqual(self.ready['estimated_scenario_usd'],'0.959582')
        self.assertEqual(self.ready['plan']['manifest']['operator_config']['unit_max_calls'],3)

    def test_real_handles_keep_exact_roles_and_old_handle_disabled(self):
        rec=live.record(self.ready,live=True)
        old=next(iter(c._load(self.ready['old_plans_json']).values()))
        for a in old['accounts'].values(): self.assertIs(rec.handles[a['supplier_handle']],live.denied)
        for role,source in self.ready['supplier_sources'].items():
            handle=rec.handles[source['supplier_handle']]
            self.assertIsInstance(handle,live.suppliers.SemanticSupplier)
            self.assertEqual(handle.role,role)
            with self.assertRaisesRegex(ValueError,'No exact real'): handle(source['profile'])

    def test_unsealed_or_mutated_plan_does_not_validate(self):
        for field in ('run_id','project_id'):
            changed=deepcopy(self.ready);changed[field]='unapproved'
            with self.assertRaises(ValueError): live.record(changed)
        changed=deepcopy(self.ready);changed['plan']['manifest']['operator_config']['unit_max_calls']=4
        with self.assertRaises(ValueError): live.validate(changed,fresh=False)
        changed=deepcopy(self.ready);changed['plan']['allowance_epoch']['epoch_id']='foreign'
        with self.assertRaises(ValueError): live.validate(changed,fresh=False)

    def test_three_stage_existing_runner_projection_and_blind_reviews(self):
        self.env=env=Environment('fixed-native-installation')
        # Only domain/account/storage/clock differences are projected. The
        # genuine READY itself is separately validated, never relabelled inert.
        value=live.h.build();project_into_isolated(env,value);bind_epoch(env)
        actual=self.ready['plan']['manifest'];projected=env.plan['manifest']
        for key in ('semantic_task','semantic_settings','candidate_instruction','review_instruction_sha256','operator_config'):
            self.assertEqual(actual[key],projected[key])
        self.assertEqual(actual['prices']['roles'],projected['prices']['roles'])
        report=op._execute(env.entry,transport=env.transport)
        self.assertEqual(len(env.calls),3);self.assertEqual(report['request_states'],{'accepted':3})
        self.assertEqual(report['review_coverage']['unresolved_or_missing'],2)
        self.assertIsNone(report['overall_score']);self.assertIsNone(report['category_scores'])
        import json
        google=json.loads(env.calls[1]['input']);mini=json.loads(env.calls[2]['messages'][1]['content'])
        self.assertEqual(set(google),{'item','review_template'});self.assertEqual(set(mini),set(google))
        self.assertEqual(google['item'],mini['item'])
        self.assertNotEqual(google['review_template']['reviewer_id'],mini['review_template']['reviewer_id'])
        epoch=env.store().snapshot()['accounting']['allowance_epoch']
        self.assertEqual(epoch['new_estimated_reserved_usd'],'2.000000')
        self.assertEqual(epoch['new_remaining_usd'],'48.000000')
        self.assertFalse(epoch['actual_admission'])


if __name__=='__main__': unittest.main()
