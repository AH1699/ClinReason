"""No network: real timer regression and exact single-send wire comparison."""
from copy import deepcopy
import ast
from pathlib import Path
import signal,socket,threading,time,unittest
from unittest.mock import patch
from .deadline import absolute_timeout,AbsoluteTransportDeadline
from .transport import Transport
from companions.large_batch1_v8 import native as n


class TimeoutTests(unittest.TestCase):
    def test_absolute_alarm_aborts_address_iteration_without_second_attempt(self):
        attempts=[]
        class FakeSocket:
            def __init__(self,*args):pass
            def settimeout(self,value):pass
            def connect(self,address):attempts.append(address);time.sleep(.2)
            def close(self):pass
        addresses=[(socket.AF_INET,socket.SOCK_STREAM,6,'',('192.0.2.1',443)),
                   (socket.AF_INET,socket.SOCK_STREAM,6,'',('192.0.2.2',443))]
        old=signal.getsignal(signal.SIGALRM)
        with patch.object(socket,'getaddrinfo',return_value=addresses),patch.object(socket,'socket',FakeSocket):
            with self.assertRaises(AbsoluteTransportDeadline),absolute_timeout(.02):
                socket.create_connection(('offline.invalid',443),timeout=.1)
        self.assertEqual(len(attempts),1)
        self.assertEqual(signal.getitimer(signal.ITIMER_REAL),(0.,0.))
        self.assertIs(signal.getsignal(signal.SIGALRM),old)
        self.assertFalse(issubclass(AbsoluteTransportDeadline,OSError))

    def test_cleanup_on_success_and_unrelated_exception(self):
        old=signal.getsignal(signal.SIGALRM)
        with absolute_timeout(1):pass
        with self.assertRaises(KeyError),absolute_timeout(1):raise KeyError('fixture')
        self.assertEqual(signal.getitimer(signal.ITIMER_REAL),(0.,0.))
        self.assertIs(signal.getsignal(signal.SIGALRM),old)

    def test_existing_alarm_nonmain_thread_invalid_limit_rejected(self):
        with absolute_timeout(1):
            with self.assertRaises(ValueError),absolute_timeout(.1):pass
            self.assertGreater(signal.getitimer(signal.ITIMER_REAL)[0],0)
        errors=[]
        def other_thread():
            try:
                with absolute_timeout(1):pass
            except ValueError:errors.append('rejected')
        thread=threading.Thread(target=other_thread);thread.start();thread.join()
        self.assertEqual(errors,['rejected'])
        for value in (0,-1,float('nan'),float('inf')):
            with self.assertRaises(ValueError),absolute_timeout(value):pass

    def test_only_deadline_reference_changes_in_three_transports(self):
        root=n.ROOT
        pairs=[('benchmark/partner_beta/actual_answer_native_v4.py','native.py'),
               ('companions/openrouter_candidate_v1/transport.py','router.py'),
               ('companions/ling_candidate_v1/transport.py','ling.py')]
        for old_path,new_name in pairs:
            old=(root/old_path).read_text().replace('old.absolute_timeout','absolute_timeout')
            new=(Path(__file__).parent/new_name).read_text()
            def cls(text):return next(node for node in ast.parse(text).body if isinstance(node,ast.ClassDef) and node.name=='Transport')
            self.assertEqual(ast.dump(cls(old),include_attributes=False),ast.dump(cls(new),include_attributes=False),new_name)

    def test_all84_wires_headers_timeouts_and_single_use_equal(self):
        prices=n.read(n.design.PRICE);now=prices['observed_at']+100
        accepted={};models=set();providers=set();observed_timeouts=set()
        for template in n.templates(n.FIXED_PLAN,prices,now):
            r=n.collection.request(n.FIXED_PLAN,template,accepted,prices,now)
            raw=n.bridge.encoded(n.collection.software_envelope(r,3));calls=[];timers=[]
            class Response:
                status=200
                def read(self,limit):return raw
                def getheader(self,name):return str(len(raw))
            class Connection:
                def __init__(self,host,timeout):calls.append(('connection',host,timeout));observed_timeouts.add(timeout)
                def request(self,method,path,body,headers):
                    timers.append(signal.getitimer(signal.ITIMER_REAL)[0]);calls.append(('request',method,path,body,headers))
                def getresponse(self):return Response()
                def close(self):calls.append(('close',))
            new=Transport(Connection,lambda provider:'offline-fixture-key')
            old=n.Transport(Connection,lambda provider:'offline-fixture-key')
            claim={k:r[k] for k in n.FIELDS}
            new.authorize(r,claim);self.assertEqual(new(r),(200,raw,True));new_calls=deepcopy(calls);calls.clear()
            old.authorize(r,claim);self.assertEqual(old(r),(200,raw,True));self.assertEqual(calls,new_calls)
            self.assertTrue(all(value>0 for value in timers))
            before=len(calls)
            with self.assertRaises(ValueError):new(r)
            self.assertEqual(len(calls),before)
            with self.assertRaises(ValueError):new.authorize(r,{**claim,'id':'different'})
            self.assertEqual(signal.getitimer(signal.ITIMER_REAL),(0.,0.))
            if r['kind']=='candidate':accepted[r['slot_id']]=n.collection.capture(r,200,raw,True)['evaluation']['answer']
            models.add(r['model']);providers.add(r['provider'])
        self.assertEqual(len(accepted),28)
        self.assertEqual(providers,{'google','minimax','openrouter'})
        self.assertEqual(observed_timeouts,{240,300,600})


if __name__=='__main__':unittest.main()
