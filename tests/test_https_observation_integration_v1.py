"""New bounded integration acceptance. Real HTTPS constructor, zero sockets.

Reuses the four small observer regressions and existing isolated coordinator
fixtures, not prior paid units or sealed broad acceptance suites.
"""
import http.client
import json
from unittest.mock import patch
import unittest

from benchmark.partner_beta import shared_operator_v1 as op
from benchmark.partner_beta import https_observation_v1 as observation
from tests import test_https_observation_v1 as observer_regressions
from tests.test_finite_probe_history_v1 import ExactEnvironment
from tests.test_scoring_s36 import judgment

c=op.owned
PRIOR='data/audit/https_observation_integration_v1_prior/benchmark/partner_beta/shared_operator_v1.py'
RESULTS={}


class ObserverRegressions(observer_regressions.HTTPSObservationTests):
    def test_original_observer_reproduces_python39_constructor_failure(self):
        # Read the exact preserved execution bytes, not a removed current class.
        with patch.object(op,'SELF',PRIOR):
            super().test_original_observer_reproduces_python39_constructor_failure()


class SamePathTests(unittest.TestCase):
    def setUp(self):
        self.envs=[];self.boundaries=[]
        for target in ('socket.socket','socket.create_connection','benchmark.local_settings.read_setting'):
            p=patch(target,side_effect=AssertionError('Offline integration only'))
            self.boundaries.append((p,p.start()))
        self.original_class=http.client.HTTPSConnection

    def tearDown(self):
        try:
            self.assertIs(http.client.HTTPSConnection,self.original_class)
            self.assertFalse(any(m.call_count for _,m in self.boundaries))
            RESULTS[self._testMethodName]={'inert_wire_calls':sum(e.http_calls for e in self.envs),
                'inert_supplier_calls':sum(e.supplier_calls for e in self.envs),'actual_socket_calls':0,'paid_calls':0}
            for e in self.envs:e.close()
        finally:
            for p,_ in reversed(self.boundaries):p.stop()

    def env(self):
        e=ExactEnvironment('https-integration-'+self._testMethodName);self.envs.append(e)
        e.entry=op._Entry(e.uid,e.record);original=self.original_class;e.constructed=[]
        class StandardConstructorWithInertWire:
            def __new__(cls,host,port=443,timeout=240):
                connection=original(host,port=port,timeout=timeout)
                e.constructed.append(connection)
                return connection
            @staticmethod
            def request(connection,method,path,body=None,headers=None):
                # Unchanged standard request method; only its lower wire method
                # is an inert spy below. No module-global class replacement.
                return original.request(connection,method,path,body=body,headers=headers)
        e.transport=op._TransportAuthority(e.project,e.uid,op.p.encoded(e.plan['accounts']),e.record.handles,
                                           e.record.source_json,StandardConstructorWithInertWire)
        key=(e.project,e.uid);op._ISOLATED_BOUND_OPERATORS[key]=e.entry;op._ISOLATED_BOUND_TRANSPORTS[key]=e.transport
        return e

    def execute(self,e,fault=None):
        source=e.source['packet'];profile=e.plan['manifest']['experimental_profile'];phases=[]
        claim,dispatch,consume=c.OwnedCoordinator.claim,c.OwnedCoordinator.dispatch,c.OwnedCoordinator.consume_send
        def claim_after(*args,**kwargs):
            result=claim(*args,**kwargs);phases.append('claim');return result
        def dispatch_after(*args,**kwargs):
            result=dispatch(*args,**kwargs);phases.append('dispatch');return result
        def consume_after(*args,**kwargs):
            result=consume(*args,**kwargs);phases.append('send_consumed');return result
        def inert_send(conn,method,url,body,headers,encode_chunked):
            self.assertIs(http.client.HTTPSConnection,self.original_class)
            self.assertIs(type(conn),self.original_class)
            self.assertEqual(phases[-3:],['claim','dispatch','send_consumed'])
            self.assertEqual(method,'POST');self.assertFalse(encode_chunked)
            self.assertEqual(headers['x-goog-api-key'],'ISOLATED-NOT-A-REAL-CREDENTIAL')
            e.http_calls+=1;e.wires.append(body);phases.append('wire')
            if fault=='timeout':raise TimeoutError('Inert wire uncertainty')
        def inert_response(conn):
            value={'model':profile['model'],'status':'completed','steps':[{'type':'model_output','content':[
                {'type':'text','text':op.p.encoded(judgment(source))}]}],
                'usage':{'total_input_tokens':100,'total_output_tokens':40,'total_thought_tokens':10,'total_tokens':150}}
            if fault=='fees':value['fees_uncertain']=True
            return op.http.MockResponse(op.p.encoded(value).encode(),200,None)
        with patch.object(http.client.HTTPConnection,'_send_request',autospec=True,side_effect=inert_send),\
             patch.object(http.client.HTTPConnection,'getresponse',autospec=True,side_effect=inert_response),\
             patch.object(c.OwnedCoordinator,'claim',autospec=True,side_effect=claim_after),\
             patch.object(c.OwnedCoordinator,'dispatch',autospec=True,side_effect=dispatch_after),\
             patch.object(c.OwnedCoordinator,'consume_send',autospec=True,side_effect=consume_after),\
             patch.object(observation,'attach',wraps=observation.attach) as attached:
            report=op._execute(e.entry,transport=e.transport)
        self.assertEqual(attached.call_count,len(e.constructed))
        self.assertEqual(e.http_calls,len(e.constructed))
        package,_=op.paths(e.uid)
        events=[json.loads(line)['body'] for line in (package/'exchange-events.jsonl').read_text().splitlines()]
        wire_ids=[row['request_id'] for row in events if row['action']=='wire_entered']
        self.assertEqual(len(wire_ids),len(set(wire_ids)))
        self.assertEqual(len(wire_ids),e.http_calls)
        self.assertNotIn('ISOLATED-NOT-A-REAL-CREDENTIAL',(package/'exchange-events.jsonl').read_text())
        return report

    def test_real_constructor_same_path_four_exchanges_and_no_duplicate_wire(self):
        e=self.env();report=self.execute(e)
        self.assertEqual(e.http_calls,4);self.assertEqual(report['request_states'],{'accepted':4})
        self.assertEqual(report['missing_slots'],0);self.assertIsNone(report['overall_score'])
        self.assertEqual(e.wires[0],e.wires[3]);self.assertEqual(e.wires[1],e.wires[2])
        with self.assertRaisesRegex(ValueError,'Consumed'):op._execute(e.entry,transport=e.transport)

    def test_exception_after_wire_stops_once_keeps_unknown_and_hold(self):
        e=self.env();report=self.execute(e,'timeout')
        self.assertEqual(e.http_calls,1);self.assertEqual(report['request_states'],{'unknown':1})
        self.assertEqual(report['missing_slots'],4);self.assertEqual(report['budget']['outer_usd'],'2.000000')
        with self.assertRaisesRegex(ValueError,'Consumed'):op._execute(e.entry,transport=e.transport)

    def test_accepted_semantics_with_fee_uncertainty_stop_and_hold(self):
        e=self.env();report=self.execute(e,'fees')
        self.assertEqual(e.http_calls,1);self.assertEqual(report['request_states'],{'accepted':1})
        self.assertEqual(report['missing_slots'],3);self.assertTrue(report['budget']['financial_uncertainty'])
        self.assertEqual(report['budget']['outer_usd'],'2.000000')

    def test_only_registered_runtime_has_factory_and_observer_hooks(self):
        e=self.env();runtime=op.Runtime(e.entry,None,e.transport)
        with self.assertRaisesRegex(ValueError,'Unregistered'):runtime.http_connection_factory()
        with self.assertRaisesRegex(ValueError,'Unregistered'):runtime.observe_connection(None,{}, {})
        self.assertFalse(c._APPLICATION_INSTALLATIONS);self.assertFalse(op._PRODUCTION_OPERATORS)
        self.assertEqual(e.http_calls+e.supplier_calls,0)


if __name__=='__main__':unittest.main()
