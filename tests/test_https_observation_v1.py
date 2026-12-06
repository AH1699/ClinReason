"""New standard-library regression tests. No real socket, request or key."""
import ast
import http.client
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from benchmark.partner_beta import https_observation_v1 as proposed
from benchmark.partner_beta import shared_operator_v1 as old


class HTTPSObservationTests(unittest.TestCase):
    def setUp(self):
        self.patches=[]
        for name in ('socket.socket','socket.create_connection'):
            p=patch(name,side_effect=AssertionError('No socket in compatibility test'))
            self.patches.append((p,p.start()))

    def tearDown(self):
        try:self.assertFalse(any(m.call_count for _,m in self.patches))
        finally:
            for p,_ in self.patches:p.stop()

    def test_original_observer_reproduces_python39_constructor_failure(self):
        tree=ast.parse((old.p.ROOT/old.SELF).read_text())
        node=next(n for n in ast.walk(tree) if isinstance(n,ast.ClassDef) and n.name=='ObservedHTTPS')
        namespace={'transport':SimpleNamespace(connection_type=old._ORIGINAL_HTTPS),'p':old.p,'reg':None}
        exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),old.SELF,'exec'),namespace)
        observer=namespace['ObservedHTTPS']
        with patch.object(http.client,'HTTPSConnection',observer):
            with self.assertRaises(RecursionError):observer('offline.invalid',port=443,timeout=240)

    def test_proposed_observer_leaves_standard_constructor_global_intact(self):
        constructor=http.client.HTTPSConnection
        conn=constructor('offline.invalid',port=443,timeout=240)
        try:
            calls=[]
            def capture(connection,method,path,body,headers):
                calls.append((connection,method,path,body,headers))
                # Same class request method as the maintained registry delegates
                # to; only its lower HTTP base is an inert spy in this test.
                return constructor.request(connection,method,path,body=body,headers=headers)
            with patch.object(http.client.HTTPConnection,'request',return_value='INERT') as sent:
                proposed.attach(conn,'offline.invalid',443,240,capture)
                self.assertEqual(conn.request('POST','/v1beta/interactions',body=b'{}',headers={'x-goog-api-key':'FAKE'}),'INERT')
                self.assertEqual(sent.call_count,1)
            self.assertIs(http.client.HTTPSConnection,constructor)
            self.assertEqual(len(calls),1)
            self.assertEqual(conn.observed_route,[{'host':'offline.invalid','port':443,'timeout':240}])
        finally:conn.close()

    def test_route_substitution_and_duplicate_attachment_denied(self):
        conn=http.client.HTTPSConnection('offline.invalid',port=443,timeout=240)
        try:
            with self.assertRaises(ValueError):proposed.attach(conn,'different.invalid',443,240,lambda *args:None)
            proposed.attach(conn,'offline.invalid',443,240,lambda *args:None)
            with self.assertRaises(ValueError):proposed.attach(conn,'offline.invalid',443,240,lambda *args:None)
            with self.assertRaises(ValueError):conn.request('POST','/',encode_chunked=True)
        finally:conn.close()

    def test_no_subclass_or_patched_factory_accepted(self):
        class Other(http.client.HTTPSConnection):pass
        conn=Other('offline.invalid')
        try:
            with self.assertRaises(ValueError):proposed.attach(conn,'offline.invalid',443,240,lambda *args:None)
        finally:conn.close()


if __name__=='__main__':unittest.main()
