"""New fixed-installation checks. Fake keys/responses; no real network or keys."""
from copy import deepcopy
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch

from benchmark.partner_beta import triage_probe_live_v1 as live
from benchmark.partner_beta import triage_probe_binding_v1 as binding
from tests.test_finite_probe_history_v1 import ExactEnvironment
from tests.test_scoring_s36 import judgment

op, c = live.op, live.c
RESULTS = {}


class FixedProbeTests(unittest.TestCase):
    def setUp(self):
        self.environments=[];self.blockers=[]
        for target in ('socket.socket','socket.create_connection','benchmark.local_settings.read_setting'):
            p=patch(target,side_effect=AssertionError('Offline verification only'))
            self.blockers.append((p,p.start()))

    def tearDown(self):
        try:
            self.assertFalse(any(mock.call_count for _,mock in self.blockers))
            RESULTS[self._testMethodName]={'fake_http_calls':sum(e.http_calls for e in self.environments),
                'fake_supplier_calls':sum(e.supplier_calls for e in self.environments),'actual_paid_calls':0}
            for env in self.environments:env.close()
        finally:
            for patcher,_ in reversed(self.blockers):patcher.stop()

    def ready(self):return live.p.read(live.p.ROOT/live.READY)

    def test_prepared_real_contract_validates_without_installation(self):
        ready=self.ready();record=live.validate_materials(ready,c._utc())
        self.assertEqual(record.domain,'real-project')
        self.assertFalse(c._APPLICATION_INSTALLATIONS)
        self.assertEqual(ready['planning_total_usd'],'1.876824')
        self.assertEqual(ready['plan']['experiment']['slot_schedule'],['A1','B1','B2','A2'])
        self.assertFalse(c._history(record)['complete'])

    def test_not_accepted_yet_denies_before_any_io(self):
        with patch.object(binding,'READY_SHA',None),patch.object(binding,'OFFLINE_SHA',None),patch.object(live,'_pinned') as read:
            with self.assertRaisesRegex(ValueError,'readiness acceptance'):live.run()
            read.assert_not_called()

    def test_account_payload_budget_or_history_mutations_fail_validation(self):
        for kind in ('account','wire','reserve','history'):
            ready=deepcopy(self.ready())
            if kind=='account':ready['plan']['accounts']['judge_first']['endpoint']='https://other.invalid/'
            elif kind=='wire':ready['plan']['experiment']['slots'][0]['context']['payload']['input']='changed'
            elif kind=='reserve':ready['plan']['experiment']['maximum_usd']='50.000000'
            else:ready['metadata']['history']['blocked_payload'].pop()
            with self.assertRaises(ValueError):live.validate_materials(ready,c._utc())

    def test_exclusive_empty_store_has_no_financial_admission_and_no_reset(self):
        with tempfile.TemporaryDirectory(prefix='clinreason-fixed-store-') as folder:
            root=Path(folder).resolve();(root/'work').mkdir()
            with patch.object(live.p,'ROOT',root):
                marks=live._create_store({'test_only':True})
                self.assertEqual(set(marks),{'.',str(Path(c.OWNED).parent),c.OWNED,c.LOCK})
                with c.sqlite3.connect(root/c.OWNED) as db:
                    self.assertEqual(db.execute('SELECT count(*) FROM units').fetchone()[0],0)
                    self.assertEqual(db.execute('SELECT count(*) FROM requests').fetchone()[0],0)
                before=(root/c.OWNED).read_bytes()
                with self.assertRaisesRegex(ValueError,'already exists'):live._create_store({'changed':True})
                self.assertEqual((root/c.OWNED).read_bytes(),before)

    def env(self, fault=None):
        env=ExactEnvironment('new-fixed-'+self._testMethodName);self.environments.append(env)
        # Rebind the new exact plan to the SAME maintained isolated operator seam.
        env.entry=op._Entry(env.uid,env.record)
        profile=env.plan['manifest']['experimental_profile']
        pkt=env.source['packet'];model=profile['model']
        class Connection:
            def __init__(self,host,port=443,timeout=240):pass
            def request(self,method,path,body=None,headers=None):
                env.http_calls+=1;env.wires.append(body)
                if fault=='timeout':raise TimeoutError('Fake timeout')
            def getresponse(self):
                value={'model':model,'status':'completed','steps':[{'type':'model_output','content':[
                    {'type':'text','text':op.p.encoded(judgment(pkt))}]}],
                    'usage':{'total_input_tokens':100,'total_output_tokens':40,'total_thought_tokens':10,'total_tokens':150}}
                if fault=='usage':value.pop('usage')
                return op.http.MockResponse(op.p.encoded(value).encode(),200,None)
            def close(self):pass
        env.transport=op._TransportAuthority(env.project,env.uid,op.p.encoded(env.plan['accounts']),
            env.record.handles,env.record.source_json,Connection)
        key=(env.project,env.uid);op._ISOLATED_BOUND_OPERATORS[key]=env.entry;op._ISOLATED_BOUND_TRANSPORTS[key]=env.transport
        return env

    def test_four_fixed_wires_use_same_http_attempt_and_no_replay(self):
        env=self.env()
        with patch.object(op.http.HTTPAttempt,'exchange',autospec=True,side_effect=op.http.HTTPAttempt.exchange) as attempt:
            report=op._execute(env.entry,transport=env.transport)
        self.assertEqual(attempt.call_count,4);self.assertEqual(env.http_calls,4)
        self.assertEqual(report['request_states'],{'accepted':4});self.assertIsNone(report['overall_score'])
        self.assertEqual(env.wires[0],env.wires[3]);self.assertEqual(env.wires[1],env.wires[2])
        self.assertEqual([op.p.sha(json.loads(w)) for w in env.wires],
            [env.proof['wire_sha256'][sid[0]] for sid in ['A1','B1','B2','A2']])
        with self.assertRaisesRegex(ValueError,'Consumed'):op._execute(env.entry,transport=env.transport)

    def test_usage_uncertainty_stops_after_first_and_retains_hold(self):
        env=self.env('usage');report=op._execute(env.entry,transport=env.transport)
        self.assertEqual(env.http_calls,1)
        snap=op.JoinedStore(env.record,c._ISOLATED_INSTALLATIONS).snapshot()
        self.assertTrue(snap['accounting']['financial_uncertainty'])
        self.assertEqual(snap['accounting']['outer_usd'],'2.000000')
        self.assertEqual(report['missing_slots'],4)

    def test_delivery_uncertainty_stops_after_first_no_resume(self):
        env=self.env('timeout');report=op._execute(env.entry,transport=env.transport)
        self.assertEqual(env.http_calls,1);self.assertEqual(report['request_states'],{'unknown':1})
        self.assertEqual(report['missing_slots'],4)
        with self.assertRaisesRegex(ValueError,'Consumed'):op._execute(env.entry,transport=env.transport)


if __name__=='__main__':unittest.main()
