"""Exact four-request binding on copied native rows, never provider execution.

No HTTP mock runner or old acceptance/sealing script. Fabricated blank response
envelopes exercise local journal accounting only; they are not observations.
"""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from benchmark.partner_beta import text_review_binding as b


def args(env, slot):
    row = env['plan']['manifest']['rows'][slot]
    return slot, b.context(env['plan'], row, {}), env['plan']['accounts'][b.ROLE]


def envelope(ctx, *, fees=False, output=50):
    blank = b.review.q.template(ctx['item'], ctx['reviewer_id'])
    return b.review.wire.encoded({'model': b.history.proposal.MODEL, 'status': 'completed',
        'usage': {'total_input_tokens': 100, 'total_output_tokens': output,
                  'total_thought_tokens': 10, 'total_tokens': 110+output},
        'steps': [{'type': 'model_output', 'content': [{'type': 'text', 'text': b.p.encoded(blank)}]}],
        'fees_uncertain': fees})


def start(env):
    store = env['store']; unit = store.admit(b.UID, env['plan']); store.start(unit)
    return store, unit


def sent(env, store, unit, slot=0):
    _, ctx, account = args(env, slot)
    token = store.claim(unit, slot, ctx, account); send = store.dispatch(token, account)
    row = store.consume_send(send, account)
    return row, ctx, send


class TextReviewBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.protected = {name: b.p.digest(b.p.ROOT/name) for name in (
            b.c.OWNED, 'work/offline-beta-deliveries/2026-11-11/clinreason-offline-beta.zip',
            'work/offline-beta-deliveries/2026-11-11-coverage/clinreason-offline-beta.zip', b.history.PACKET)}

    def tearDown(self):
        self.assertIsNone(b._copy)
        self.assertFalse(b.c._APPLICATION_INSTALLATIONS or b.c._ISOLATED_INSTALLATIONS or
                         b.op._PRODUCTION_OPERATORS or b.op._PRODUCTION_TRANSPORTS or b.op._RUNNING)
        for name, sha in self.protected.items(): self.assertEqual(b.p.digest(b.p.ROOT/name), sha)

    def test_sorted_json_journal_roundtrip_keeps_frozen_wire_bytes_and_decoder_binding(self):
        for row in b.history.packet()['rows']:
            request=row['request']; item=json.loads(request['body']['input'])['item']
            ctx=json.loads(b.p.encoded({'quote_request':request,'item':item,'reviewer_id':b.history.proposal.REVIEWER}))
            before=deepcopy(ctx)
            value,bill,failure,_=b.evaluate({'text_review_version':b.VERSION},{},ctx,
                {'http_status':200,'raw':envelope(ctx)})
            self.assertEqual(ctx,before)
            self.assertIsNotNone(value);self.assertIsNone(failure)
            self.assertIsNone(value['component_result']['canonical_score'])
            self.assertFalse(bill['unexpected'])
            bad=deepcopy(ctx);bad['item']['definition']['features']['faintness']='Different rule'
            with self.assertRaisesRegex(ValueError,'original frozen definitions'):
                b.evaluate({'text_review_version':b.VERSION},{},bad,{'http_status':200,'raw':envelope(ctx)})

    def test_four_exact_payloads_original_parent_and_atomic_budget_through_both_send_checks(self):
        with b.offline_copy() as e:
            store=e['store']; before=store.snapshot(); parent=e['facts']['parent']
            self.assertEqual(before['tables'], parent['tables'])
            self.assertEqual(len(parent['tables']['requests']), 9)
            self.assertEqual(e['facts']['original_producer_joins'], 2996)
            self.assertEqual(e['facts']['opaque_records_retained'], 1328)
            self.assertEqual(e['facts']['reference_sources'], 10)
            store, unit=start(e)
            for slot in range(4):
                row, ctx, send=sent(e,store,unit,slot)
                expected=e['plan']['text_review_proposal']['rows'][slot]['request']['body']
                self.assertEqual(ctx['payload'],expected)
                self.assertEqual(row['exposure'],171885)
                store.record_outcome(unit,row['id'],envelope(ctx),200)
                with self.assertRaises(ValueError):store.consume_send(send,args(e,slot)[2])
            after=store.snapshot()
            for table,rows in parent['tables'].items():
                self.assertEqual({k:after['tables'][table][k] for k in rows},rows)
            self.assertEqual(after['events'][:parent['event_count']],before['events'])
            allowance=after['accounting']['allowance_epoch']
            self.assertEqual(allowance['new_estimated_reserved_usd'],'5.180000')
            self.assertFalse(allowance['actual_admission'])
            self.assertTrue(allowance['new_financial_uncertainty'])
            self.assertEqual(after['tables']['requests'][b.h.RID]['state'],'unknown')
            self.assertEqual(after['tables']['units'][b.h.UID]['reserve'],230000)
            self.assertTrue(all(x['transaction_open'] for x in e['checks']))
            self.assertEqual(sum(x['reserve']==720000 for x in e['checks']),1)
            with self.assertRaises(ValueError):store.claim(unit,4,None,None)
            with self.assertRaises(ValueError):store.admit(b.UID,e['plan'])
            own=[r for r in after['tables']['requests'].values() if r['unit']==b.UID]
            self.assertEqual(len(own),4)
            self.assertTrue(all(r['value']['component_result']['canonical_score'] is None for r in own))

    def test_racing_duplicate_claims_and_renamed_identity_cannot_create_second_attempt(self):
        with b.offline_copy() as e:
            store,unit=start(e)
            def claim():
                try:return store.claim(unit,*args(e,0))
                except ValueError:return None
            with ThreadPoolExecutor(max_workers=2) as pool:claims=list(pool.map(lambda _:claim(),range(2)))
            self.assertEqual(sum(x is not None for x in claims),1)
            snap=store.snapshot(); row=e['plan']['manifest']['rows'][0]
            renamed=deepcopy(e['plan']);renamed['run_id']='different-filename-and-nonce'
            renamed['manifest']['rows'][0]['id']='semantic__new-wrapper'
            alias=renamed['manifest']['rows'][0];ctx=b.context(renamed,alias,{})
            self.assertEqual(b.identity(renamed,alias),b.identity(e['plan'],row))
            ctx['payload']['system_instruction']+=' A different wrapper is not a new task.'
            with self.assertRaisesRegex(ValueError,'Consumed|consumed'):
                b.s.no_resend(e['record'],snap,renamed,alias,ctx)
            self.assertEqual(len([r for r in snap['tables']['requests'].values() if r['unit']==b.UID]),1)

    def test_retained_exclusions_same_answer_and_native_activation_refuse(self):
        with b.offline_copy() as e:
            store=e['store'];before=store.snapshot();row=e['plan']['manifest']['rows'][0]
            for old in e['facts']['parent']['tables']['requests'].values():
                with self.assertRaisesRegex(ValueError,'Consumed|consumed'):
                    b.s.no_resend(e['record'],before,e['plan'],row,old['context'])
            item=json.loads(e['plan']['text_review_proposal']['rows'][0]['request']['body']['input'])['item']
            original={'model':b.history.proposal.MODEL,'input':json.dumps({'case_id':'HC-MT-TRIAGE-019-EN',
                'language':'en','transcript':[{'role':'assistant','chunks':[['a','  '+item['answer']['text']+'\n']]}]})}
            with self.assertRaisesRegex(ValueError,'same-answer'):
                b.history.relation(original,'HC-MT-TRIAGE-019','judge', {b.history.normalized(item['answer']['text'])})
            with self.assertRaisesRegex(ValueError,'real activation refused'):
                b.validate(replace(e['record'],root=b.p.ROOT),b.UID,e['plan'],e['clock'][0])
            with self.assertRaises(ValueError):b.c._resolve(b.c._ISOLATED_INSTALLATIONS,e['record'].project_id)
            with self.assertRaises(PermissionError):b.c.ApplicationResolver().resolve(e['record'].project_id)
            with self.assertRaises(PermissionError):e['record'].handles['offline-text-review-denied']()
            self.assertEqual(store.snapshot(),before)

    def test_changed_parent_binding_refuses_at_claim_dispatch_and_send(self):
        for phase in ('claim','dispatch','send'):
            with self.subTest(phase=phase),b.offline_copy() as e:
                store,unit=start(e);account=args(e,0)[2]
                if phase!='claim':token=store.claim(unit,*args(e,0))
                if phase=='send':token=store.dispatch(token,account)
                before=store.snapshot()
                with patch.object(b.h,'binding',return_value={}),self.assertRaisesRegex(ValueError,'retained risk changed'):
                    if phase=='claim':store.claim(unit,*args(e,0))
                    elif phase=='dispatch':store.dispatch(token,account)
                    else:store.consume_send(token,account)
                self.assertEqual(store.snapshot(),before)

    def test_new_unknown_fee_and_incurred_over_cap_usage_stop_without_releasing_holds(self):
        for failure in ('unknown','fee','over_cap'):
            with self.subTest(failure=failure),b.offline_copy() as e:
                store,unit=start(e);row,ctx,_=sent(e,store,unit)
                if failure=='unknown':store.retain_unknown(unit,row['id'])
                else:store.record_outcome(unit,row['id'],envelope(ctx,fees=True,output=11000000 if failure=='over_cap' else 50),200)
                snap=store.snapshot()
                with self.assertRaisesRegex(ValueError,'uncertainty'):
                    store.claim(unit,*args(e,1))
                self.assertEqual(snap['tables']['units'][b.UID]['reserve'],720000)
                self.assertEqual(snap['tables']['units'][b.h.UID]['reserve'],230000)
                if failure=='over_cap':self.assertTrue(snap['accounting']['allowance_epoch']['cap_exceeded'])
                self.assertEqual(store.snapshot()['tables']['requests'][row['id']],snap['tables']['requests'][row['id']])

    def test_commit_interruption_and_plan_budget_history_drift_never_recreate_authority(self):
        with b.offline_copy() as e:
            store=e['store'];before=store.snapshot()
            for change in ('limit','history','packet'):
                plan=deepcopy(e['plan'])
                if change=='limit':plan['manifest']['operator_config']['unit_cap_usd']='0.730000'
                elif change=='history':plan['history_binding']='0'*64
                else:plan['text_review_proposal']['rows'][0]['request']['body']['model']='different'
                with self.assertRaises(ValueError):store.admit(b.UID,plan)
                self.assertEqual(store.snapshot(),before)
            store,unit=start(e)
            with self.assertRaises(b.c.proven.CommitUncertain):store.claim(unit,*args(e,0),fault='after_commit')
            snap=store.snapshot()
            self.assertTrue(snap['accounting']['pending_acknowledgements'])
            with self.assertRaises(ValueError):store.claim(unit,*args(e,1))
            self.assertEqual(snap['tables']['units'][b.UID]['reserve'],720000)
            self.assertEqual(len([r for r in snap['tables']['requests'].values() if r['unit']==b.UID]),1)


if __name__=='__main__':unittest.main()
