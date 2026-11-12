"""Explicit native lane. Temporary ledger transactions, no provider activation.

Text fixtures test mechanics only and are never reported as model evidence.
"""
from contextlib import contextmanager,ExitStack
from copy import deepcopy
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import tempfile
from types import MappingProxyType,SimpleNamespace
import unittest
from unittest.mock import patch

from benchmark.partner_beta import calibration_native as n

c=n.codec


def envelope(row,text='Mechanics fixture only. 仅测试程序。',*,overflow=False):
    provider=c.ROLES[row['kind']][0]
    if provider=='google':
        usage={'total_input_tokens':100,'total_output_tokens':40,'total_thought_tokens':20,'total_tokens':160}
        if overflow:usage.update(total_output_tokens=40000,total_tokens=40120)
        value={'model':row['model'],'status':'completed','usage':usage,
            'steps':[{'type':'model_output','content':[{'type':'text','text':text}]}]}
    else:
        value={'model':row['model'],'object':'chat.completion','usage':{'prompt_tokens':100,'completion_tokens':60,'total_tokens':160},
               'choices':[{'finish_reason':'stop','message':{'role':'assistant','content':text,'reasoning_content':'not visible'}}]}
    return c.wire.encoded(value)


def small_plan():
    return {'manifest':{'rows':c.rows(),'prices':{'roles':{r:c.prices()['standard_rates'][m] for r,(_,m) in c.ROLES.items()}}}}


def candidate_claim(plan,slot=0):
    row=plan['manifest']['rows'][slot];ctx=c.context(plan,row,{})
    value,bill,_,_=c.evaluate(plan['manifest'],row,ctx,{'raw':envelope(row),'http_status':200})
    return {'id':'unit-test-'+str(slot),'job_id':row['id'],'state':'accepted','value':value,'context':ctx,'slot':slot}


class CalibrationCodecTests(unittest.TestCase):
    def test_exact_finite_scope_and_price_arithmetic(self):
        result=c.cost();self.assertEqual(result['request_sum_usd'],'30.865184')
        self.assertEqual(result['outer_reservation_usd'],'30.870000')
        rows=c.rows();self.assertEqual(len(rows),96)
        self.assertEqual(sum(r['task']=='candidate' for r in rows),32)
        prior=set()
        for r in rows:
            self.assertTrue(set(r['dependencies'])<=prior);prior.add(r['id'])

    def test_stage_payloads_preserve_fixed_visible_context_and_no_labels(self):
        plan=small_plan();rows=plan['manifest']['rows'];first=candidate_claim(plan)
        accepted={first['job_id']:first}
        ctx=c.context(plan,rows[0],{})
        self.assertEqual(ctx['payload']['generation_config'],{'max_output_tokens':32768,'thinking_level':'medium'})
        self.assertFalse(ctx['payload']['store']);self.assertNotIn('tools',ctx['payload'])
        self.assertEqual(json.loads(ctx['payload']['input']),{'conversation':ctx['visible_context'][1:]})
        self.assertNotIn('sources',ctx['payload']['input'])
        update=c.context(plan,rows[3],accepted)
        self.assertEqual(update['visible_context'][2]['content'],first['value']['answer']['text'])
        with self.assertRaisesRegex(ValueError,'initial'):c.context(plan,rows[3],{})
        for slot in (1,2):
            review=c.context(plan,rows[slot],accepted)
            body=review['payload'];data=json.loads(body['input'] if slot==1 else body['messages'][1]['content'])
            self.assertEqual(data['context'],ctx['visible_context'])
            for name in c.local.design()['protocol']['candidates']:self.assertNotIn(name,c.wire.encoded(data).decode())
            if slot==2:
                self.assertEqual(body['thinking'],{'type':'adaptive'});self.assertEqual(body['service_tier'],'standard')

    def test_usage_keeps_thinking_and_preserves_charged_rejections_and_overflow(self):
        plan=small_plan();row=plan['manifest']['rows'][0];ctx=c.context(plan,row,{})
        value,bill,_,_=c.evaluate(plan['manifest'],row,ctx,{'raw':envelope(row),'http_status':200})
        self.assertEqual(bill['token_estimate_usd'],'0.000180');self.assertEqual(bill['estimated_reserved_usd'],'0.010234')
        self.assertFalse(bill['unexpected']);self.assertEqual(value['answer']['complete'],True)
        _,bill,_,_=c.evaluate(plan['manifest'],row,ctx,{'raw':envelope(row,overflow=True),'http_status':200})
        self.assertTrue(bill['unexpected'])
        bad=json.loads(envelope(row));bad['usage']['total_tokens']=999
        value,bill,_,_=c.evaluate(plan['manifest'],row,ctx,{'raw':c.wire.encoded(bad),'http_status':200})
        self.assertIsNone(value);self.assertIsNone(bill)
        value,bill,_,_=c.evaluate(plan['manifest'],row,ctx,{'raw':envelope(row),'http_status':403})
        self.assertIsNone(value);self.assertTrue(bill['unexpected'])

    def test_judge_decode_quotes_and_readout_keep_missing_not_zero(self):
        from tests.test_interpretation_calibration import annotated
        plan=small_plan();candidate=candidate_claim(plan);row=plan['manifest']['rows'][1]
        ctx=c.context(plan,row,{candidate['job_id']:candidate})
        review=annotated(row['item'],row['model']);text=c.wire.encoded(review).decode()
        value,bill,fail,_=c.evaluate(plan['manifest'],row,ctx,{'raw':envelope(row,text),'http_status':200})
        self.assertIsNone(fail);self.assertEqual(value['interpretation']['level'],4)
        claim={'id':'review-fixture','job_id':row['id'],'state':'accepted','context':ctx,'value':value,'slot':1}
        out=c.readout(plan,[candidate,claim]);self.assertEqual(out['complete_answers'],1);self.assertEqual(out['determinate_reviews'],1)
        self.assertEqual(out['planned_answers'],32);self.assertEqual(out['planned_reviews'],64)
        self.assertEqual(out['local_evidence_exit'],'inconclusive_coverage_or_semantics')
        self.assertFalse(out['provider_provenance_authenticated']);self.assertIsNone(out['category_score'])
        review['annotations'][0]['evidence'][0]['quote']='invented'
        value,bill,fail,_=c.evaluate(plan['manifest'],row,ctx,{'raw':envelope(row,c.wire.encoded(review).decode()),'http_status':200})
        self.assertIsNone(value);self.assertIsNotNone(bill);self.assertIsNotNone(fail)

    def test_oversized_dependency_stops_before_quote_without_truncation(self):
        plan=small_plan();candidate=candidate_claim(plan)
        text='x'*62000;candidate['value']['answer'].update(text=text,sha256=c.local.evidence.text_sha(text))
        with self.assertRaisesRegex(ValueError,'byte allowance'):
            c.context(plan,plan['manifest']['rows'][1],{candidate['job_id']:candidate})
        self.assertEqual(len(candidate['value']['answer']['text']),62000)

    def test_complete_fixed_cycle_decodes_and_reports_without_canonical_scores(self):
        from tests.test_interpretation_calibration import annotated
        plan=small_plan();accepted={}
        for slot,row in enumerate(plan['manifest']['rows']):
            ctx=c.context(plan,row,accepted)
            text='Mechanics fixture only. 仅测试程序。' if row['task']=='candidate' else c.wire.encoded(annotated(row['item'],row['model'])).decode()
            value,bill,failure,_=c.evaluate(plan['manifest'],row,ctx,{'raw':envelope(row,text),'http_status':200})
            self.assertIsNone(failure);self.assertFalse(bill['unexpected'])
            accepted[row['id']]={'id':'fixture-'+str(slot),'job_id':row['id'],'slot':slot,
                'state':'accepted','context':ctx,'value':value}
        result=c.readout(plan,list(accepted.values()))
        self.assertEqual((result['complete_answers'],result['determinate_reviews']),(32,64))
        self.assertEqual(result['local_evidence_exit'],'no_added_resolution_observed')
        self.assertIsNone(result['overall_score']);self.assertIsNone(result['category_score'])
        self.assertFalse(result['provider_provenance_authenticated'])
        self.assertFalse(result['candidate_packets'] or result['judge_packets'])

    def test_readonly_commands_do_not_activate_and_render_missing_counts(self):
        from contextlib import redirect_stdout,redirect_stderr
        import io
        from scripts import calibration_runtime,beta
        value={'closed_verified':True,'planned_requests':96,'terminal_reason':'uncertain_stop',
               'accepted':1,'rejected':0,'unknown':1,'not_dispatched':94,
               'calibration':{'complete_answers':1,'determinate_reviews':0,'local_evidence_exit':'inconclusive_coverage_or_semantics'},
               'budget':{'allowance_epoch':{'new_estimated_reserved_usd':'36.050000','new_remaining_usd':'13.950000'}}}
        for language in ('en','zh-Hans'):
            rendered=calibration_runtime.render(value,language)
            self.assertIn('1/32',rendered);self.assertIn('0/64',rendered);self.assertIn('94',rendered)
        with tempfile.TemporaryDirectory() as td,patch.object(n,'check',return_value=value), \
             patch.object(n,'replay',return_value=value),patch.object(n,'activate',side_effect=AssertionError('No activation')) as paid, \
             redirect_stdout(io.StringIO()),redirect_stderr(io.StringIO()):
            target=Path(td)/'check.json'
            calibration_runtime.main(['--output',str(target),'--json'])
            self.assertEqual(json.loads(target.read_text()),value)
            with self.assertRaises(SystemExit):calibration_runtime.main(['--output',str(target)])
            self.assertEqual(beta.main(['calibration-ready','--json']),value)
            self.assertEqual(beta.main(['calibration-replay','--language','zh-Hans']),value)
            paid.assert_not_called()


@contextmanager
def copied(plan):
    """One complete native-parent copy, no account/domain relabel or real write."""
    fixed=n.facts();meta=fixed['metadata'];parent=fixed['parent']
    protected=n.p.digest(n.p.ROOT/n.c.OWNED)
    with ExitStack() as stack:
        for name in ('socket.socket','socket.create_connection','benchmark.local_settings.read_setting',
                     'benchmark.partner_beta.shared_operator_v1.run'):
            stack.enter_context(patch(name,side_effect=n.denied))
        td=stack.enter_context(tempfile.TemporaryDirectory(prefix='clinreason-calibration-copy-'));root=Path(td).resolve()
        copies={**meta['baseline_snapshot']['actual_ledger_file_sha256'],**meta['baseline_snapshot']['evidence_sha256'],
                **meta['history']['sources_sha256'],n.c.OWNED:n.PARENT_SHA}
        for u in parent['tables']['units'].values():
            ref=u['plan'].get('allowance_cutover')
            if ref:copies[ref['path']]=ref['sha256']
        for name,sha in copies.items():
            raw=n.c._read_file(n.p.ROOT,name);assert hashlib.sha256(raw).hexdigest()==sha
            dest=root/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
        (root/n.c.LOCK).touch(exist_ok=False)
        previous_plan=parent['tables']['units'][n.previous.UID]['plan']
        base=stack.enter_context(n.previous.installed(previous_plan,closed_replay=True))
        plans=n.c._load(base['record'].plans_json);plans[n.UID]=plan
        handles={a['supplier_handle']:n.denied for v in plans.values() for a in v['accounts'].values()}
        marks={rel:n.op._marks(root if rel=='.' else root/rel) for rel in ('.',str(Path(n.c.OWNED).parent),n.c.OWNED,n.c.LOCK)}
        record=replace(base['record'],root=root,marks_json=n.p.encoded(marks),plans_json=n.p.encoded(plans),
            source_json=n.p.encoded(n.sources()),handles=MappingProxyType(handles))
        n.c._ISOLATED_INSTALLATIONS[record.project_id]=record
        try:
            with n.hooks(record,plan) as scope:
                scope['store']=n.op.JoinedStore(record,n.c._ISOLATED_INSTALLATIONS)
                yield scope
        finally:n.c._ISOLATED_INSTALLATIONS.pop(record.project_id,None)
    assert n.p.digest(n.p.ROOT/n.c.OWNED)==protected


class CalibrationNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.plan=n.build(n.c._utc())

    def test_current_native_readiness_does_not_install_sender_or_touch_budget(self):
        before=n.p.digest(n.p.ROOT/n.c.OWNED);result=n.check()
        self.assertEqual(result['existing_estimated_reserved_usd'],'5.180000')
        self.assertEqual(result['estimated_reserved_if_admitted_usd'],'36.050000')
        self.assertEqual(result['remaining_if_admitted_usd'],'13.950000')
        self.assertEqual(result['new_reservation_usd'],'0.000000');self.assertEqual(result['new_paid_calls'],0)
        self.assertEqual(n.p.digest(n.p.ROOT/n.c.OWNED),before)
        self.assertFalse(n.op._PRODUCTION_OPERATORS or n.op._PRODUCTION_TRANSPORTS or n.c._APPLICATION_INSTALLATIONS)
        with self.assertRaises(ValueError):n.Supplier('candidate_lite').guard()
        wrong=deepcopy(self.plan);wrong['manifest']['operator_config']['unit_cap_usd']='31.000000'
        with self.assertRaises(ValueError):n.ensure(wrong)

    def test_exact_sender_serialization_includes_revision_and_never_logs_auth(self):
        plan=self.plan;row=plan['manifest']['rows'][0];ctx=n.context(plan,row,{})
        account=plan['accounts'][row['kind']];rid='formatter-only';events=[]
        claim={'id':rid,'slot':0,'state':'sent','context':ctx,'account':account,'payload_sha256':n.p.sha(ctx['payload'])}
        runtime=SimpleNamespace(mode='production',entry=None,_credential=(rid,'FAKE-KEY'),
            transport=SimpleNamespace(connection_type=n.op._ORIGINAL_HTTPS))
        reg=SimpleNamespace(plan=plan,manifest=plan['manifest'],runtime=runtime,pending_request=rid,
            store=SimpleNamespace(snapshot=lambda:{'tables':{'requests':{rid:claim}}}),
            observations={rid:{'wire':None}},event=lambda *a:events.append(a))
        connection=n.op._ORIGINAL_HTTPS('generativelanguage.googleapis.com',timeout=240)
        connection.observed_route=[{'host':'generativelanguage.googleapis.com','port':443,'timeout':240}]
        with patch.object(n.op,'bound_authority',return_value=False),patch.object(n.op._ORIGINAL_HTTPS,'request') as sender, \
             patch('socket.socket',side_effect=n.denied):
            raw=n.p.encoded(ctx['payload']).encode()
            n.capture(reg,connection,'POST','/v1beta/interactions',raw,{'Content-Type':'application/json','x-goog-api-key':'FAKE-KEY'})
            self.assertEqual(sender.call_args.kwargs['body'],raw)
            self.assertEqual(sender.call_args.kwargs['headers']['Api-Revision'],'2026-05-20')
        self.assertNotIn('FAKE-KEY',n.p.encoded(events));self.assertIsNone(runtime._credential)

    def test_copied_atomic_lifecycle_retains_holds_rejects_duplicates_and_new_unknown(self):
        with copied(self.plan) as e:
            store=e['store'];plan=e['plan'];before=store.snapshot();rows=plan['manifest']['rows']
            unit=store.admit(n.UID,plan);store.start(unit)
            snap=store.snapshot();self.assertEqual(snap['accounting']['allowance_epoch']['new_remaining_usd'],'13.950000')
            row=rows[0];ctx=n.context(plan,row,{});a=plan['accounts'][row['kind']]
            token=store.claim(unit,0,ctx,a);send=store.dispatch(token,a);claim=store.consume_send(send,a)
            store.record_outcome(unit,claim['id'],envelope(row),200)
            with self.assertRaises(ValueError):store.consume_send(send,a)
            with self.assertRaises(ValueError):store.claim(unit,0,ctx,a)
            with self.assertRaises(ValueError):store.admit(n.UID,plan)
            snap=store.snapshot();accepted={r['job_id']:r for r in snap['tables']['requests'].values() if r['unit']==n.UID and r['state']=='accepted'}
            row=rows[1];ctx=n.context(plan,row,accepted);a=plan['accounts'][row['kind']]
            token=store.claim(unit,1,ctx,a);send=store.dispatch(token,a);claim=store.consume_send(send,a)
            store.retain_unknown(unit,claim['id'])
            with self.assertRaisesRegex(ValueError,'uncertain|uncertainty'):
                store.claim(unit,2,n.context(plan,rows[2],accepted),plan['accounts'][rows[2]['kind']])
            after=store.snapshot()
            for table,oldrows in before['tables'].items():
                self.assertEqual({k:after['tables'][table][k] for k in oldrows},oldrows)
            self.assertEqual(after['tables']['units'][n.h.UID]['reserve'],230000)
            self.assertEqual(after['tables']['requests'][n.h.RID]['state'],'unknown')
            self.assertEqual(after['tables']['requests'][claim['id']]['exposure'],323642)
            self.assertEqual(after['tables']['units'][n.UID]['reserve'],n.ENVELOPE)


if __name__=='__main__':unittest.main()
