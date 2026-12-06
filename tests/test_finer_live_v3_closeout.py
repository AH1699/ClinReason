"""Offline console/journal linkage tests; never start an execution runtime."""
from copy import deepcopy
import unittest
from unittest.mock import patch

from scripts import finer_live_v3_closeout as c


def example():
    def marker(event,second,**extra):
        return dict(event=event,at=f'2026-11-07T16:00:{second:02d}+00:00',unit_id=c.l.UNIT_ID,**extra)
    rows=[dict(position=n,id=f'fictional-{n}',state='accepted',failure=None,
               capture={'status':200},exposure=10000) for n in range(2)]
    events=[marker('paid_admission',0)]
    journal=[]
    for n in range(2):
        events.extend([marker('durable_dispatch_intent',1+10*n,position=n,request_id=rows[n]['id']),
                       marker('request_captured',4+10*n,position=n,request_id=rows[n]['id'],state='accepted',
                              failure=None,http_status=200,estimated_exposure_usd='0.010000')])
        journal.extend([dict(at=events[-2]['at'],action='dispatched',value={'position':n}),
                        dict(at=events[-1]['at'],action='accepted',value={'position':n})])
    events.append(marker('closed',20,dispatches=2,reason='fixture_cutoff'))
    snapshot={'unit':{'started_at':events[0]['at'],'deadline':'2026-11-07T17:00:00+00:00',
                      'closed_at':events[-1]['at'],'stop_reason':'fixture_cutoff'},'dispatches':2,'requests':rows}
    return events,snapshot,journal


class CloseoutMarkerTests(unittest.TestCase):
    def test_exact_markers_and_latency_limits_without_activation(self):
        args=example();saved=deepcopy(args)
        with patch.object(c.l,'run',side_effect=AssertionError('activation forbidden')), \
             patch('socket.create_connection',side_effect=AssertionError('network forbidden')):
            result=c.executor_timing(*args)
        self.assertEqual(args,saved)
        self.assertEqual(result['admission_to_first_intent_seconds'],1)
        self.assertEqual(result['requests'][1]['previous_capture_to_intent_seconds'],7)
        self.assertEqual(result['requests'][1]['intent_to_capture_seconds'],3)
        self.assertFalse(result['pure_provider_latency_available'])
        self.assertFalse(result['per_check_runtime_timings_persisted'])

    def test_duplicate_marker_rejected(self):
        e,s,j=example();e.insert(2,deepcopy(e[1]))
        with self.assertRaises(ValueError):c.executor_timing(e,s,j)

    def test_no_closed_marker_not_final(self):
        e,s,j=example();e.pop()
        with self.assertRaises(ValueError):c.executor_timing(e,s,j)

    def test_missing_intent_rejected(self):
        e,s,j=example();e.pop(1)
        with self.assertRaises(ValueError):c.executor_timing(e,s,j)

    def test_wrong_unit_or_request_rejected(self):
        for key in ('unit_id','request_id'):
            with self.subTest(key=key):
                e,s,j=example();e[1][key]='different'
                with self.assertRaises(ValueError):c.executor_timing(e,s,j)

    def test_capture_status_cost_or_state_drift_rejected(self):
        for key,value in (('http_status',403),('state','rejected'),('failure','changed'),('estimated_exposure_usd','1.000000')):
            with self.subTest(key=key):
                e,s,j=example();e[2][key]=value
                with self.assertRaises(ValueError):c.executor_timing(e,s,j)

    def test_closed_reason_or_count_drift_rejected(self):
        for key,value in (('reason','changed'),('dispatches',3)):
            with self.subTest(key=key):
                e,s,j=example();e[-1][key]=value
                with self.assertRaises(ValueError):c.executor_timing(e,s,j)

    def test_reversed_clock_rejected(self):
        e,s,j=example();e[2]['at']='2026-11-07T15:00:00+00:00'
        with self.assertRaises(ValueError):c.executor_timing(e,s,j)

    def test_unknown_event_rejected(self):
        e,s,j=example();e.insert(-1,dict(e[-1],event='unexpected'))
        with self.assertRaises(ValueError):c.executor_timing(e,s,j)

    def test_unknown_capture_is_not_fabricated(self):
        e,s,j=example();e.pop(-2)
        s['requests'][1].update(state='unknown',failure='transport_uncertain',capture=None)
        j[-1]['action']='unknown'
        result=c.executor_timing(e,s,j)
        self.assertIsNone(result['requests'][1]['capture_emitted_at'])
        self.assertIsNone(result['requests'][1]['intent_to_capture_seconds'])

    def test_known_not_sent_has_no_dispatch_marker(self):
        e,s,j=example();e.pop(-2);e.pop(-2)
        s['requests'][1].update(state='not_sent',failure='pre_send',capture=None)
        s['dispatches']=e[-1]['dispatches']=1
        j=j[:2]+[dict(at='2026-11-07T16:00:15+00:00',action='not_sent',value={'position':1})]
        result=c.executor_timing(e,s,j)
        self.assertIsNone(result['requests'][1]['intent_emitted_at'])

    def test_closed_before_first_dispatch_has_no_latency(self):
        e,s,j=example();e=[e[0],e[-1]];e[-1]['dispatches']=0
        s['dispatches']=0;s['requests']=[]
        result=c.executor_timing(e,s,[])
        self.assertIsNone(result['admission_to_first_intent_seconds'])
        self.assertEqual(result['requests'],[])


if __name__=='__main__':unittest.main()
