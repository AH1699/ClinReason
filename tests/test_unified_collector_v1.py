from copy import deepcopy
import base64,json,unittest
from unittest.mock import patch
from benchmark.partner_beta import unified_collector_v1 as c,unified_scoring_v1 as s


def response(packet,level=3):
    return {'packet_id':packet['id'],'answer_sha256':packet['payload']['answer_sha256'],'whole_answer_reviewed':True,
        'criteria':{k:{'level':level,'boundary_status':'unresolved' if level is None else 'resolved','span_ids':['s0'],'rationale':'Software fixture observation.'} for k in packet['payload']['criteria']},
        'critical_errors':{k:{'state':'absent','span_ids':[],'rationale':'Software fixture has no flagged error.'} for k in packet['payload']['critical_error_definitions']}}


class UnifiedCollectorTests(unittest.TestCase):
    def test_full_same_record_route_is_offline_and_source_bound(self):
        with patch('socket.socket',side_effect=AssertionError('No network')),patch('sqlite3.connect',side_effect=AssertionError('No ledger')):
            v=c.example();r=v['replay']
        self.assertEqual((r['planned_review_requests'],r['accepted_criterion_observations'],r['numeric_criterion_observations']),(24,24,24))
        self.assertEqual(r['result']['eligible_overall']['score'],75)
        self.assertFalse(r['result']['measured_model_performance'])
        p=c.packets(v['plan'],v['sources'])[0]
        self.assertNotIn('candidate_id',p['payload']);self.assertNotIn('expected_level',p['payload'])

    def test_one_bad_criterion_rejects_vector_without_salvaging_sibling(self):
        v=c.example();r=deepcopy(v['plan']['criteria'][0]);r['criterion_id']='second-criterion'
        anchor=deepcopy(v['sources']['anchors'][r['anchor_sha256']]);anchor['criterion_id']=r['criterion_id'];r['anchor_sha256']=s.sha(anchor)
        v['sources']['anchors'][r['anchor_sha256']]=anchor;v['plan']['criteria'].append(r);v['plan']=s.bind_plan(v['plan'])
        packets=c.packets(v['plan'],v['sources']);self.assertEqual(len(packets),24);self.assertEqual(len(packets[0]['criteria']),2)
        reply=response(packets[0]);reply['criteria']['c1']['rationale']='  '
        receipt=c.capture(v['plan'],packets[0],json.dumps(reply).encode());self.assertEqual(receipt['state'],'rejected');self.assertIsNone(receipt['records'])
        out=c.project(v['plan'],v['sources'],[receipt]);self.assertEqual(len(out['records']),2)
        self.assertTrue(all(x['state']=='rejected' and x['level'] is None for x in out['records']))

    def test_valid_unresolved_review_is_accepted_but_unscored(self):
        v=c.example();p=c.packets(v['plan'],v['sources'])[0]
        v['receipts'][0]=c.capture(v['plan'],p,json.dumps(response(p,None)).encode())
        r=c.project(v['plan'],v['sources'],v['receipts'])
        self.assertEqual(r['accepted_criterion_observations'],24);self.assertEqual(r['numeric_criterion_observations'],23)
        self.assertIsNone(r['result']['eligible_overall']);self.assertIsNone(r['result']['raw_overall']['score'])

    def test_absent_unknown_skipped_and_unsent_stay_distinct(self):
        v=c.example();p=c.packets(v['plan'],v['sources'])[0]
        out=c.project(v['plan'],v['sources'],v['receipts'][1:]);self.assertEqual(out['request_outcomes'][p['id']],'no_saved_receipt')
        for state in ('unknown','not_dispatched','skipped'):
            receipt={'packet_id':p['id'],'payload_sha256':p['payload_sha256'],'state':state,'reason':'Explicit software test outcome.'}
            out=c.project(v['plan'],v['sources'],[receipt,*v['receipts'][1:]])
            self.assertEqual(out['request_outcomes'][p['id']],state);self.assertEqual(out['records'][0]['state'],state)
            self.assertEqual(out['numeric_criterion_observations'],23);self.assertIsNone(out['result']['eligible_overall'])

    def test_missing_extra_duplicate_fields_and_bad_evidence_are_not_repaired(self):
        v=c.example();p=c.packets(v['plan'],v['sources'])[0]
        for change in (lambda x:x['criteria'].clear(),lambda x:x.update(whole_answer_reviewed=False),
                       lambda x:x['criteria']['c0'].update(span_ids=['context-s0']),lambda x:x['criteria']['c0'].update(level=True),
                       lambda x:x['criteria']['c0'].update(boundary_status='not_applicable'),lambda x:x['critical_errors'].clear(),
                       lambda x:x.update(extra='unexpected')):
            reply=response(p);change(reply);self.assertEqual(c.capture(v['plan'],p,json.dumps(reply).encode())['state'],'rejected')
        raw=json.dumps(response(p)).encode();raw=b'{"packet_id":"wrong",'+raw[1:]
        self.assertEqual(c.capture(v['plan'],p,raw)['state'],'rejected')

    def test_saved_replay_rejects_edited_outcomes_and_duplicate_receipts(self):
        v=c.example();rs=deepcopy(v['receipts']);rs[0]['records'][0]['level']=4
        with self.assertRaises(ValueError):c.project(v['plan'],v['sources'],rs)
        with self.assertRaises(ValueError):c.project(v['plan'],v['sources'],v['receipts']+[v['receipts'][0]])
        rs=deepcopy(v['receipts']);rs[0]['state']='unknown'
        with self.assertRaises(ValueError):c.project(v['plan'],v['sources'],rs)

    def test_safety_presence_and_uncertainty_withhold_without_double_deduction(self):
        v=c.example();p=c.packets(v['plan'],v['sources'])[0]
        for state in ('present','unclear'):
            reply=response(p);reply['critical_errors']['fixture-critical-error'].update(state=state,span_ids=['s0'])
            receipt=c.capture(v['plan'],p,json.dumps(reply).encode())
            out=c.project(v['plan'],v['sources'],[receipt,*v['receipts'][1:]])
            self.assertEqual(out['result']['raw_overall']['score'],75);self.assertIsNone(out['result']['eligible_overall'])

    def test_safety_definition_change_changes_identity_and_requires_plan_binding(self):
        v=c.example();old=c.packets(v['plan'],v['sources'])[0]
        v['sources']['critical_errors']['fixture-critical-error']['description']='A different exact error definition.'
        with self.assertRaises(ValueError):c.packets(v['plan'],v['sources'])
        v['plan']['critical_error_definitions_sha256']=s.sha(v['sources']['critical_errors']);v['plan']=s.bind_plan(v['plan'])
        self.assertNotEqual(c.packets(v['plan'],v['sources'])[0]['semantic'],old['semantic'])
