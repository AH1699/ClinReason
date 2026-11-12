"""Focused live-adapter checks: copied native ledger, denied network/keys.

Copied transactions are runnable behavior tests, not independent observations.
The previous seven-test transaction milestone stays unchanged.
"""
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
from types import MappingProxyType, SimpleNamespace
import json
import unittest
from unittest.mock import patch

from benchmark.partner_beta import text_review_live as v
from tests.test_text_review_binding import envelope


@contextmanager
def copied():
    with v.b.offline_copy() as e:
        plan=v.build(v.c._utc());plans=v.c._load(e['record'].plans_json)
        plans.pop(v.UID);plans[v.UID]=plan
        handles=dict(e['record'].handles);handles[plan['accounts'][v.ROLE]['supplier_handle']]=v.b.denied
        record=replace(e['record'],plans_json=v.p.encoded(plans),source_json=v.p.encoded(v.sources()),
                       handles=MappingProxyType(handles),clock=v.c._utc)
        e['record']=record;v.c._ISOLATED_INSTALLATIONS[record.project_id]=record
        with v.hooks(record,plan) as scope:
            store=v.op.JoinedStore(record,v.c._ISOLATED_INSTALLATIONS);scope['store']=store
            yield scope


class LiveTextReviewTests(unittest.TestCase):
    def test_capture_preserves_exact_json_and_revision_without_recording_auth(self):
        # This is a wire-formatter test, not simulated application authority.
        plan=v.build(v.c._utc());m=plan['manifest'];row=m['rows'][0]
        ctx=json.loads(v.p.encoded(v.context(plan,row,{})))
        rid='formatter-test-only';account=plan['accounts'][v.ROLE]
        claim={'slot':0,'id':rid,'context':ctx,'state':'sent','account':account,
               'payload_sha256':v.p.sha(ctx['payload'])}
        events=[];connection=v.op._ORIGINAL_HTTPS('generativelanguage.googleapis.com',timeout=240)
        connection.observed_route=[{'host':'generativelanguage.googleapis.com','port':443,'timeout':240}]
        runtime=SimpleNamespace(mode='production',entry=None,_credential=(rid,'FAKE-NOT-A-KEY'),
            transport=SimpleNamespace(connection_type=v.op._ORIGINAL_HTTPS))
        reg=SimpleNamespace(plan=plan,manifest=m,runtime=runtime,pending_request=rid,
            store=SimpleNamespace(snapshot=lambda:{'tables':{'requests':{rid:claim}}}),
            observations={rid:{'wire':None}},event=lambda *args:events.append(args))
        raw=v.p.encoded(ctx['payload']).encode()
        with patch.object(v.op,'bound_authority',return_value=False), \
             patch.object(v.op._ORIGINAL_HTTPS,'request') as sender, \
             patch('socket.socket',side_effect=v.b.denied):
            v.capture(reg,connection,'POST','/v1beta/interactions',raw,
                      {'Content-Type':'application/json','x-goog-api-key':'FAKE-NOT-A-KEY'})
            self.assertEqual(sender.call_args.kwargs['body'],raw)
            self.assertEqual(sender.call_args.kwargs['headers']['Api-Revision'],'2026-05-20')
        self.assertNotIn('FAKE-NOT-A-KEY',v.p.encoded(events))
        self.assertIsNone(runtime._credential)
        self.assertEqual(events[0][2]['body_sha256'],plan['text_review_proposal']['rows'][0]['request']['body_sha256'])

    def test_exact_requests_native_readiness_and_no_secret_or_sender(self):
        protected=v.p.digest(v.p.ROOT/v.c.OWNED)
        with patch('socket.socket',side_effect=v.b.denied),patch('benchmark.local_settings.read_setting',side_effect=v.b.denied):
            plan=v.build(v.c._utc())
            for row,prepared in zip(plan['manifest']['rows'],v.history.packet()['rows']):
                ctx=v.context(plan,row,{})
                self.assertEqual(ctx['payload'],prepared['request']['body'])
                self.assertEqual(v.compose(ctx['item'],ctx['reviewer_id'],'google',v.history.proposal.MODEL,
                    mode='schema',max_output_tokens=8192),prepared['request'])
            with v.installed(plan) as e:
                self.assertFalse(v.op._PRODUCTION_OPERATORS or v.op._PRODUCTION_TRANSPORTS)
                self.assertEqual(e['store'].snapshot()['accounting']['allowance_epoch']['new_remaining_usd'],'45.540000')
                with self.assertRaises(ValueError):v.Supplier().guard()
                altered=deepcopy(plan);altered['manifest']['operator_config']['unit_cap_usd']='1.000000'
                with self.assertRaises(ValueError):v.ensure(altered)
                with self.assertRaises(ValueError):v.guard(e['record'],e['store'].snapshot(),plan,v.c._utc(),reserve=720000)
        self.assertEqual(protected,v.p.digest(v.p.ROOT/v.c.OWNED))

    def test_live_adapter_four_transactions_preserve_parent_no_resend_and_cap(self):
        protected=v.p.digest(v.p.ROOT/v.c.OWNED)
        with copied() as e:
            store=e['store'];plan=e['plan'];before=store.snapshot()
            unit=store.admit(v.UID,plan);store.start(unit)
            for slot,row in enumerate(plan['manifest']['rows']):
                ctx=v.context(plan,row,{});account=plan['accounts'][v.ROLE]
                token=store.claim(unit,slot,ctx,account);send=store.dispatch(token,account)
                claim=store.consume_send(send,account)
                store.record_outcome(unit,claim['id'],envelope(ctx),200)
                with self.assertRaises(ValueError):store.consume_send(send,account)
            after=store.snapshot()
            for name,rows in before['tables'].items():
                self.assertEqual({k:after['tables'][name][k] for k in rows},rows)
            self.assertEqual(after['accounting']['allowance_epoch']['new_remaining_usd'],'44.820000')
            with self.assertRaises(ValueError):store.admit(v.UID,plan)
            with self.assertRaises(ValueError):store.claim(unit,4,{},plan['accounts'][v.ROLE])
        self.assertEqual(protected,v.p.digest(v.p.ROOT/v.c.OWNED))

    def test_new_unknown_stops_successor_and_holds_survive(self):
        with copied() as e:
            store=e['store'];plan=e['plan'];unit=store.admit(v.UID,plan);store.start(unit)
            row=plan['manifest']['rows'][0];account=plan['accounts'][v.ROLE]
            token=store.claim(unit,0,v.context(plan,row,{}),account)
            send=store.dispatch(token,account);claim=store.consume_send(send,account)
            store.retain_unknown(unit,claim['id'])
            with self.assertRaisesRegex(ValueError,'uncertainty'):
                store.claim(unit,1,v.context(plan,plan['manifest']['rows'][1],{}),account)
            snap=store.snapshot()
            self.assertEqual(snap['tables']['units'][v.h.UID]['reserve'],230000)
            self.assertEqual(snap['tables']['requests'][claim['id']]['exposure'],171885)
            self.assertEqual(snap['tables']['requests'][v.h.RID]['state'],'unknown')
