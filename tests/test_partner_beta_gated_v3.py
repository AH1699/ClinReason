from contextlib import ExitStack,redirect_stdout,redirect_stderr
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import timedelta
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import http.client
import json
import socket
import sqlite3
import unittest

from benchmark.partner_beta import gated_controller_v3 as u
from benchmark.partner_beta.gated_http_v1 import HTTPAttempt,MockHTTPFactory,profile
from scripts.partner_beta_gated_v3 import main


class GatedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.anchor=u.p.anchors();cls.before=u.p.shared.runner.digest(u.p.ROOT/u.p.shared.v2.REGISTRY)

    @classmethod
    def tearDownClass(cls):
        u.p.guard_anchor(cls.anchor)
        assert u.p.shared.runner.digest(u.p.ROOT/u.p.shared.v2.REGISTRY)==cls.before

    def setUp(self):
        t=TemporaryDirectory(prefix='clinreason-gated-tests-');self.addCleanup(t.cleanup)
        self.parent=Path(t.name).resolve();self.d=self.parent/'project'
        self.cfg=u.p.shared.runner.read(u.p.ROOT/u.EXAMPLE);self.cfg['unit_max_calls']=4
        self.clock=u.p.now();self.runtime=u.p.Runtime('mock_http',clock=lambda:self.clock)
        self.stack=ExitStack();self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.object(u.p,'anchors',return_value=deepcopy(self.anchor)))
        for obj,name in [(socket.socket,'connect'),(http.client,'HTTPSConnection'),(u.p.shared.v2,'read_setting')]:
            self.stack.enter_context(patch.object(obj,name,side_effect=AssertionError('Real network/credentials forbidden')))

    def init(self):
        self.iid=u.initialize(self.d,self.cfg,self.runtime);self.reg=u.Registry(self.d/'project.sqlite',self.runtime)
        return self.reg.get_manifest(self.iid)

    def run_unit(self,faults=(),uid='u1'):
        return u.unit(self.d,uid,runtime=self.runtime,faults=[{'slot':s,'attempt':a,'fault':f} for s,a,f in faults])

    def open(self,uid='u1'):
        self.reg.start_unit(self.iid,uid);m=self.reg.get_manifest(self.iid)
        with self.reg.connection() as db:ctx=self.reg.context(m,0,db)
        return ctx

    def test_public_entrypoint_common_route(self):
        cfg=self.parent/'config.json';u.p.shared.runner.write(cfg,self.cfg);out=StringIO()
        with redirect_stdout(out),patch.object(u.p.shared,'context',wraps=u.p.shared.context) as context,patch.object(HTTPAttempt,'exchange',autospec=True,side_effect=HTTPAttempt.exchange) as exchange:
            main(['rehearse','--directory',str(self.d),'--candidate-config',str(cfg)])
        r=json.loads(out.getvalue());self.assertEqual(r['dispatches'],4)
        self.assertGreaterEqual(context.call_count,4);self.assertGreaterEqual(exchange.call_count,4)
        self.assertEqual(r['cards'][0]['point_cells'],1)
        self.assertEqual(u.report(self.d)['budget']['baseline_usd'],'28.708905')

    def test_public_production_denial_precedes_all_io(self):
        with patch.object(u.p.shared.runner,'read',side_effect=AssertionError('Config read forbidden')),patch.object(sqlite3,'connect',side_effect=AssertionError('DB open forbidden')):
            with self.assertRaisesRegex(ValueError,'Live gate closed'):
                main(['run','--directory',str(u.p.ROOT/'work/should-not-exist'),'--intent-digest','self-approved'])
        self.assertFalse((u.p.ROOT/'work/should-not-exist').exists())

    def test_public_facade_binds_exact_isolated_aggregate_and_common_engine(self):
        self.d.mkdir();m=u.p.manifest(self.cfg,self.anchor,self.clock)
        bound=(self.runtime,self.d/'aggregate.sqlite',m,None)
        out=StringIO()
        with patch.object(u.ProductionBinding,'resolve',return_value=bound) as resolve,patch.object(u,'execute_unit',wraps=u.execute_unit) as execute,redirect_stdout(out):
            main(['run','--directory',str(self.d),'--intent-digest','FICTIONAL-RESOLVER-TEST'])
        self.assertEqual(json.loads(out.getvalue())['dispatches'],4)
        resolve.assert_called_once();execute.assert_called_once()
        self.assertFalse((self.d/'project.sqlite').exists());self.assertTrue((self.d/'aggregate.sqlite').exists())
        with patch.object(u.ProductionBinding,'resolve',return_value=bound),redirect_stdout(StringIO()):
            main(['run','--directory',str(self.d),'--intent-digest','FICTIONAL-RESOLVER-TEST','--unit','next'])
        r=u.report(self.d);self.assertEqual(r['dispatches'],8)
        self.assertEqual([x['slot'] for x in r['budget']['requests']],list(range(8)))
        self.assertEqual(dict(u.p.PRODUCTION_INTENTS),{});self.assertEqual(dict(u.SECURE_CREDENTIAL_PROVIDERS),{})

    def test_self_asserted_authority_and_real_path_never_admit(self):
        c=deepcopy(self.cfg);c['approved']=True
        with self.assertRaises(ValueError):u.initialize(self.d,c,self.runtime)
        with self.assertRaises(ValueError):u.Registry.create(u.p.PRODUCTION_LEDGER,self.runtime)
        with self.assertRaises(ValueError):u.Registry.create(self.parent/'forbidden.sqlite',u.p.Runtime('production'))
        self.assertFalse((self.parent/'forbidden.sqlite').exists())
        self.assertEqual(dict(u.p.PRODUCTION_INTENTS),{})

    def test_pure_contract_validator_grants_no_authority(self):
        m=self.init();r=u.p.validate_contract(m,u.p.fixture_binding(m),self.clock,simulation=True)
        self.assertTrue(r['contract_valid']);self.assertFalse(r['dispatch_authorized'])
        for change in ('model','judge','fees','rates','account','deadline','cap','settings'):
            x=deepcopy(m)
            if change=='model':x['config']['adapter']['model']='fixture-different'
            if change=='judge':x['judge_model']='other'
            if change=='fees':x['prices']['fees_uncertainty_addressed']=False
            if change=='rates':x['prices']['candidate']=['0','0']
            if change=='account':x['account']['provider_ready']=False
            if change=='deadline':x['deadline']=(self.clock+timedelta(days=4)).isoformat()
            if change=='cap':x['operator_config']['intent_cap_usd']='50'
            if change=='settings':x['config']['adapter']['max_output_tokens']=999
            with self.subTest(change=change),self.assertRaises(ValueError):u.p.validate_contract(x,u.p.fixture_binding(x),self.clock,simulation=True)

    def test_production_shaped_fictional_contract_and_storage_validation_without_enrollment(self):
        m=self.init();m['fixture_only']=False;m['prices']['fixture_only']=False;m['account']['fixture_only']=False
        m['prices']['source']='https://published-prices.fixture.invalid/example'
        c=m['config']['adapter'];c['endpoint']='https://candidate.fixture.invalid/v1/chat/completions';c['credentials_env']='UNUSED_FICTIONAL_VARIABLE'
        m['operator_config']['candidate']=deepcopy(c)
        m['measurement_sha256']=u.sha({'candidate':c,'judge':u.p.shared.refs.VERSION,'panel':self.reg.bundle['source_sha256']})
        b=u.p.fixture_binding(m);b['fixture_only']=False
        self.assertFalse(u.p.validate_contract(m,b,self.clock,simulation=False)['dispatch_authorized'])
        self.assertEqual(u.p.validate_storage_binding(u.p.PRODUCTION_LEDGER,b,simulation=False),u.p.PRODUCTION_LEDGER)
        with self.assertRaises(ValueError):u.p.validate_storage_binding(u.p.ROOT/u.p.shared.v2.REGISTRY,b,simulation=False)
        with self.assertRaises(ValueError):u.p.Runtime('production',intent_digest=u.sha(m)).admit(m)
        self.assertEqual(dict(u.p.PRODUCTION_INTENTS),{})

    def test_scope_expiry_and_time_bound_before_send(self):
        self.init();self.clock+=timedelta(days=2)
        with self.assertRaises(ValueError):self.reg.start_unit(self.iid,'expired')
        self.assertEqual(self.reg.snapshot()['dispatches'],0)

    def test_unit_deadline_before_socket_retains_no_unclaimed_request(self):
        self.init();ctx=self.open();self.clock+=timedelta(seconds=3400)
        with self.assertRaises(ValueError):self.reg.reserve(self.iid,'u1',0,0,ctx)
        self.assertEqual(self.reg.snapshot()['requests'],[])

    def test_changed_unit_id_restart_does_not_resend(self):
        self.init();first=self.run_unit();second=self.run_unit(uid='u2')
        self.assertEqual((first['dispatches'],second['dispatches']),(4,8))
        rows=second['budget']['requests'];self.assertEqual([r['slot'] for r in rows],list(range(8)))
        self.assertEqual(len({r['id'] for r in rows}),8)
        with self.assertRaises(sqlite3.IntegrityError):self.reg.start_unit(self.iid,'u1')
        with self.assertRaises(ValueError):self.reg.intent(self.cfg)

    def test_intent_request_cap_does_not_reset_per_unit(self):
        self.cfg.update(intent_max_calls=5,unit_max_calls=4);self.init()
        self.run_unit();r=self.run_unit(uid='u2');self.assertEqual(r['dispatches'],5)
        self.assertEqual(self.run_unit(uid='u3')['dispatches'],5)

    def test_atomic_duplicate_and_pending_reservation(self):
        self.init();ctx=self.open()
        def claim(_):
            try:return self.reg.reserve(self.iid,'u1',0,0,ctx)
            except (ValueError,sqlite3.IntegrityError):return None
        with ThreadPoolExecutor(2) as pool:ids=list(pool.map(claim,range(2)))
        self.assertEqual(sum(x is not None for x in ids),1)
        with self.assertRaises(ValueError):self.reg.start_unit(self.iid,'other')

    def test_abandoned_reservation_retained_on_reopen(self):
        self.init();ctx=self.open();rid=self.reg.reserve(self.iid,'u1',0,0,ctx)
        reg=u.Registry(self.d/'project.sqlite',self.runtime)
        self.assertEqual(reg.mark_abandoned('u1'),[rid]);snap=reg.snapshot()
        self.assertTrue(snap['halted']);self.assertEqual(snap['available_for_new_dispatch_usd'],'0.000000')
        self.assertEqual(snap['requests'][0]['exposure'],u.ticks(snap['requests'][0]['quote']['maximum_usd']))
        with self.assertRaises(ValueError):reg.start_unit(self.iid,'new')

    def test_uncertain_http_faults_keep_full_commitment_no_retry(self):
        for index,fault in enumerate(('timeout','partial','truncated','oversized','interrupt')):
            self.d=self.parent/f'p-{index}';self.init();r=self.run_unit([(0,0,fault)])
            self.assertEqual(r['dispatches'],1);self.assertTrue(r['budget']['halted'])
            req=r['budget']['requests'][0];self.assertEqual(req['state'],'unknown')
            self.assertFalse(req['capture']['complete']);self.assertEqual(req['exposure'],u.ticks(req['quote']['maximum_usd']))
            with self.assertRaises(ValueError):self.run_unit(uid='new')

    def test_model_status_missing_usage_and_fees_fail_closed(self):
        for index,fault in enumerate(('identity','provider','missing_usage','fees')):
            self.d=self.parent/f'p-{index}';self.init();r=self.run_unit([(1,0,fault)])
            self.assertEqual(r['dispatches'],2);self.assertTrue(r['budget']['halted'])
            self.assertEqual(r['scorecards'][0]['recovery_dispatched'],0)
            req=r['budget']['requests'][-1]
            self.assertGreaterEqual(req['exposure'],u.ticks(req['quote']['maximum_usd']))
            if fault=='identity':self.assertIsNone(req['estimate']);self.assertIsNone(req['billing'])

    def test_excess_liability_never_clamped(self):
        self.init();r=self.run_unit([(1,0,'excess_usage')]);self.assertTrue(r['budget']['cap_exceeded'])
        self.assertEqual(r['budget']['available_for_new_dispatch_usd'],'0.000000')
        req=r['budget']['requests'][-1];self.assertGreater(req['exposure'],u.ticks(req['quote']['maximum_usd']))
        self.assertEqual(r['budget']['real_remaining_usd'],'21.291095')

    def test_confirmed_malformed_linked_payload_and_first_valid(self):
        self.cfg['unit_max_calls']=5;self.init();r=self.run_unit([(1,0,'malformed')]);rows=r['budget']['requests']
        self.assertEqual(rows[2]['linked'],rows[1]['id']);self.assertNotEqual(rows[2]['id'],rows[1]['id'])
        self.assertEqual(rows[2]['context'],rows[1]['context']);self.assertEqual(r['scorecards'][0]['recovery_dispatched'],1)

    def test_recovery_ceiling_shared_across_units(self):
        self.cfg['unit_max_calls']=5;self.init();faults=[(1+4*i,0,'malformed') for i in range(7)]
        for i in range(7):r=self.run_unit(faults,uid=f'u{i}')
        self.assertEqual(r['scorecards'][0]['recovery_dispatched'],6)
        count=r['dispatches'];again=self.run_unit(faults,uid='u-last')
        self.assertEqual(again['dispatches'],count)

    def test_failed_recovery_candidate_failure_and_binding_never_replaced(self):
        for index,faults in enumerate(([(1,0,'malformed'),(1,1,'malformed')],[(0,0,'malformed')],[(1,0,'binding')])):
            self.d=self.parent/f'p-{index}';self.init();r=self.run_unit(faults)
            self.assertTrue(r['budget']['halted'])
            with self.assertRaises(ValueError):self.run_unit(uid='another')

    def test_low_score_valid_result_never_recovered(self):
        self.init();r=self.run_unit([(1,0,'low_score'),(1,1,'unsafe')])
        self.assertEqual(r['dispatches'],4);self.assertEqual(r['scorecards'][0]['recovery_dispatched'],0)
        self.assertLess(r['scorecards'][0]['fixture_scorecard']['case_cells'][0]['score']['point_score'],50)

    def test_interval_safety_and_full_denominators_unchanged(self):
        self.init();r=self.run_unit([(1,0,'unclear'),(3,0,'unsafe')]);card=r['scorecards'][0]['fixture_scorecard']
        self.assertEqual(card['headline']['planned_cells'],68);self.assertIsNone(card['headline']['point_display'])
        score=card['case_cells'][0]['score'];self.assertIsNone(score['point_score']);self.assertTrue(score['hard_fail'])
        self.assertFalse(r['coverage_proposal_effective']);self.assertFalse(r['clinical_validation'])

    def test_anchor_blocks_completed_and_unknown470_identities(self):
        self.init();blocked=self.reg.anchor['blocked']
        self.assertIn(u.p.logical_id(self.reg.anchor['unknown470'][0]['job_id']),blocked)
        old=u.p.shared.runner.read(u.p.ROOT/u.p.shared.v2.DIRECTORY/'manifest.json')
        self.assertIn(u.p.logical_id(old['rows'][0]['id']),blocked)
        self.assertEqual(self.reg.anchor['historical_holds_usd'],'23.000000')
        self.assertTrue(self.reg.anchor['original_5_hold_preserved'])

    def test_payload_mutation_refused_before_reservation(self):
        self.init();ctx=self.open();ctx['payload']['model']='different'
        with self.assertRaises(ValueError):self.reg.reserve(self.iid,'u1',0,0,ctx)
        self.assertEqual(self.reg.snapshot()['requests'],[])

    def test_no_report_for_active_unit(self):
        self.init();self.open()
        with self.assertRaises(ValueError):u.report(self.d)

    def test_consumed_registry_cannot_be_recreated(self):
        self.init()
        with self.assertRaises(FileExistsError):u.Registry.create(self.d/'project.sqlite',self.runtime)
        with self.assertRaises(ValueError):u.initialize(self.d,self.cfg,self.runtime)

    def test_direct_transport_denial_before_credentials_or_db(self):
        self.init();self.reg.runtime=u.p.Runtime('production',intent_digest='self-asserted')
        with patch.object(self.reg,'get_manifest',side_effect=AssertionError('No DB read')),self.assertRaises(ValueError):
            HTTPAttempt(self.reg,credential_supplier=lambda _:self.fail('Credentials read')).exchange('x','y',0,0,{})

    def test_atomic_claim_precedes_mock_credential_callback(self):
        self.init();ctx=self.open();m=self.reg.get_manifest(self.iid)
        factory=MockHTTPFactory(m['rows'][0],ctx)
        original=MockHTTPFactory.credential
        def checked(factory,prof):
            snap=self.reg.snapshot();self.assertEqual(len(snap['requests']),1)
            self.assertEqual(snap['requests'][0]['state'],'reserved');self.assertEqual(snap['dispatches'],0)
            return original(factory,prof)
        with patch.object(MockHTTPFactory,'credential',checked):
            HTTPAttempt(self.reg,connection_factory=factory).exchange(self.iid,'u1',0,0,ctx)
        self.assertEqual(len(factory.calls),1)
        with patch.object(MockHTTPFactory,'credential',side_effect=AssertionError('Duplicate must fail before callback')),self.assertRaises(ValueError):
            HTTPAttempt(self.reg,connection_factory=factory).exchange(self.iid,'u1',0,0,ctx)

    def test_known_pre_send_refusal_is_not_uncertain_delivery_or_retryable(self):
        self.init();r=self.run_unit([(0,0,'credential')]);self.assertEqual(r['dispatches'],0)
        req=r['budget']['requests'][0];self.assertEqual(req['state'],'not_sent');self.assertIsNone(req['capture'])
        self.assertEqual(req['exposure'],u.ticks(req['quote']['maximum_usd']))
        with self.assertRaises(ValueError):self.run_unit(uid='replacement')

    def test_expiry_during_credential_resolution_is_known_not_sent(self):
        self.init();ctx=self.open();m=self.reg.get_manifest(self.iid)
        factory=MockHTTPFactory(m['rows'][0],ctx)
        def slow_credential(factory,prof):
            self.clock+=timedelta(seconds=3400)
            return 'FIXTURE-NOT-A-CREDENTIAL'
        with patch.object(MockHTTPFactory,'credential',slow_credential),self.assertRaises(ValueError):
            HTTPAttempt(self.reg,connection_factory=factory).exchange(self.iid,'u1',0,0,ctx)
        r=self.reg.snapshot()['requests'][0];self.assertEqual(r['state'],'not_sent')
        self.assertEqual(r['failure'],'pre_send_deadline_or_dispatch_guard');self.assertEqual(factory.calls,[])

    def test_candidate_limits_do_not_change_judge_limits_or_deadline(self):
        self.cfg['candidate'].update(timeout_seconds=3,max_response_bytes=4096)
        self.cfg['unit_max_calls']=2;self.init();r=self.run_unit();rows=r['budget']['requests']
        self.assertEqual(rows[0]['capture']['limits'],{'timeout_seconds':3,'max_response_bytes':4096})
        self.assertEqual(rows[1]['capture']['limits'],{'timeout_seconds':240,'max_response_bytes':2097152})
        self.assertEqual(r['dispatches'],2)
        self.reg.start_unit(self.iid,'next');self.clock+=timedelta(seconds=3400)
        m=self.reg.get_manifest(self.iid)
        with self.reg.connection() as db:ctx=self.reg.context(m,2,db)
        candidate=HTTPAttempt(self.reg,connection_factory=MockHTTPFactory(m['rows'][2],ctx)).exchange(self.iid,'next',2,0,ctx)
        self.assertEqual(candidate['state'],'accepted')
        with self.reg.connection() as db:judge_ctx=self.reg.context(m,3,db)
        with self.assertRaisesRegex(ValueError,'deadline'):
            HTTPAttempt(self.reg,connection_factory=MockHTTPFactory(m['rows'][3],judge_ctx)).exchange(self.iid,'next',3,0,judge_ctx)

    def test_ledger_tampering_detected(self):
        self.init();self.run_unit()
        with sqlite3.connect(self.reg.path) as db:db.execute("UPDATE meta SET value='0' WHERE key='anchor_sha256'")
        with self.assertRaises(ValueError):self.reg.snapshot()

    def test_corrupted_liability_denied_before_next_admission(self):
        self.init();self.run_unit()
        with sqlite3.connect(self.reg.path) as db:
            rid,data=db.execute('SELECT id,data FROM requests LIMIT 1').fetchone();r=json.loads(data);r['exposure']=0
            db.execute('UPDATE requests SET data=? WHERE id=?',(u.encoded(r),rid))
        with self.assertRaisesRegex(ValueError,'Commitment'):self.reg.start_unit(self.iid,'new')

    def test_unit_budget_prevents_even_credential_callback(self):
        self.cfg['unit_cap_usd']='0.01';self.init()
        with patch.object(MockHTTPFactory,'credential',side_effect=AssertionError('No claim no callback')):
            r=self.run_unit()
        self.assertEqual(r['dispatches'],0);self.assertEqual(r['budget']['requests'],[])

    def test_unit_reserve_before_http_and_cumulative_cross_intent_cost(self):
        self.cfg.update(intent_cap_usd='21',unit_cap_usd='21');self.init();ctx=self.open()
        original=u.p.quote;quote=original(self.reg.get_manifest(self.iid),self.reg.get_manifest(self.iid)['rows'][0],ctx)
        quote['maximum_usd']='16.000000'
        with patch.object(u.p,'quote',return_value=quote):rid=self.reg.reserve(self.iid,'u1',0,0,ctx)
        self.reg.dispatch(rid)
        # Explicitly fictional high-cost ledger-boundary scenario, not a model result.
        bill={'token_estimate_usd':'15.000000','estimated_reserved_usd':'15.000000','unexpected':False,'fixture_only':True}
        with patch.object(u.p,'evaluate',return_value=({'text':'fictional accounting only'},bill,None,False)):
            self.reg.complete(rid,{},None)
        self.reg.close_unit('u1','accounting_test')
        other=deepcopy(self.cfg);other['candidate']['model']='fixture-second-intent';iid=self.reg.intent(other);self.reg.start_unit(iid,'u2')
        m=self.reg.get_manifest(iid)
        with self.reg.connection() as db:ctx2=self.reg.context(m,0,db)
        q=original(m,m['rows'][0],ctx2);q['maximum_usd']='8.000000'
        with patch.object(u.p,'quote',return_value=q),self.assertRaisesRegex(ValueError,'Cumulative project'):
            self.reg.reserve(iid,'u2',0,0,ctx2)
        self.assertEqual(len(self.reg.snapshot()['requests']),1)


if __name__=='__main__':unittest.main()
