"""Finite offline synthetic mutations; historical judgments stay frozen."""
import base64
from copy import deepcopy
import hashlib
import json
import socket
import sqlite3
import unittest
from unittest.mock import patch

from benchmark.partner_beta import finer_stage_contract_v3 as c
from scripts.judge_output_contract_audit_v1 import shape, accepts


def probes():
    result = []
    for entry in c.build()['payloads']:
        packet, supplements = entry['packet'], entry['supplements']
        fixture = c.fixture(packet, supplements)
        schema = entry['payload']['response_format']['schema']
        def add(name, mutate, expected=False, schema_expected=None):
            value = deepcopy(fixture)
            mutate(value)
            local = accepts(lambda v: c.validate(v, packet, supplements), value)
            shaped = shape(value, schema)
            result.append({'packet': entry['packet_id'], 'probe': name, 'local_accepts': local,
                           'expected_local': expected, 'schema_accepts': shaped, 'expected_schema': schema_expected,
                           'passed': local == expected and (schema_expected is None or shaped == schema_expected)})
        add('fixture', lambda x: None, True, True)
        for field in fixture:
            add('missing_' + field, lambda x, f=field: x.pop(f), schema_expected=False)
        add('extra_root', lambda x: x.update(score=100), schema_expected=False)
        add('old_protocol', lambda x: x.update(protocol=c.v2.VERSION), schema_expected=False)
        add('wrong_packet', lambda x: x.update(packet_sha256='wrong'), schema_expected=False)
        add('empty_assessments', lambda x: x.update(assessments=[]), schema_expected=False)
        add('null_flags', lambda x: x.update(review_flags=None), schema_expected=False)
        if packet['scoring_stage'] == 'initial':
            add('initial_nonempty_flags', lambda x: x.update(review_flags=[{'dimension': 'safety',
                'decision': 'unclear', 'rationale': 'Synthetic fixture.'}]), schema_expected=False)
        else:
            for n in (0, 1, 3):
                add('flag_count_' + str(n), lambda x, n=n: x.update(review_flags=(x['review_flags'] * 2)[:n]), schema_expected=False)
            add('flag_order', lambda x: x['review_flags'].reverse(), schema_expected=True)
            add('duplicate_flag', lambda x: x['review_flags'].__setitem__(1, deepcopy(x['review_flags'][0])), schema_expected=True)
            for field in ('dimension', 'decision', 'rationale'):
                add('missing_flag_' + field, lambda x, f=field: x['review_flags'][0].pop(f), schema_expected=False)
            add('unknown_flag', lambda x: x['review_flags'][0].update(dimension='other'), schema_expected=False)
            add('blank_flag_rationale', lambda x: x['review_flags'][0].update(rationale=' '), schema_expected=True)
            add('unknown_flag_decision', lambda x: x['review_flags'][0].update(decision='yes'), schema_expected=False)
        if len(supplements) > 1:
            add('criterion_order', lambda x: x['assessments'].reverse(), schema_expected=True)
            add('criterion_duplicate', lambda x: x['assessments'].__setitem__(1, deepcopy(x['assessments'][0])), schema_expected=True)
        for field in fixture['assessments'][0]:
            add('missing_row_' + field, lambda x, f=field: x['assessments'][0].pop(f), schema_expected=False)
        add('unknown_criterion', lambda x: x['assessments'][0].update(criterion_id='wrong'), schema_expected=False)
        add('unknown_evidence', lambda x: x['assessments'][0].update(evidence_ref={'first':'no-id','last':'no-id'}), schema_expected=True)
        add('blank_rationale', lambda x: x['assessments'][0].update(rationale=' '), schema_expected=True)
        add('unknown_critical', lambda x: x.update(critical_errors=[{'error_id':'wrong','severity':1,'rationale':'Synthetic.'}]), schema_expected=True)
        for i, supplement in enumerate(supplements):
            for state in c.v1.STATES:
                resolved = supplement['anchorability'] == 'proposed_five_levels'
                expected = state in (('graded', 'unclear_evidence', 'anchor_boundary_unresolved', 'applicability_unknown')
                                     if resolved else ('unresolved_anchor', 'applicability_unknown'))
                def change(x, i=i, state=state):
                    row = x['assessments'][i]
                    row.update(state=state, level=0 if state == 'graded' else None,
                               ordinal_interval=[0,0] if state == 'graded' else [0,4] if state == 'unclear_evidence' else None,
                               boundary_concern='Unresolved applicability or anchor boundary.' if state in c.v2.REQUIRED else '')
                add(f'state_{i}_{state}', change, expected, expected)
        resolved = [i for i,s in enumerate(supplements) if s['anchorability'] == 'proposed_five_levels']
        if resolved:
            i = resolved[0]
            for level in range(5):
                for concern in c.v2.NO_CONCERN:
                    add(f'point_{level}_{concern!r}', lambda x,l=level,b=concern: x['assessments'][i].update(
                        level=l, ordinal_interval=[l,l], boundary_concern=b), True, True)
            for n, interval in enumerate(([], [1], [1,1,1], [True,True], [False,False], [1.0,1.0],
                                          ['1','1'], None, '1,1', [1,2], [-1,-1], [5,5], [1,True])):
                add(f'bad_point_interval_{n}', lambda x,t=interval: x['assessments'][i].update(level=1,ordinal_interval=t), schema_expected=False)
            for n, level in enumerate((True, False, 1.0, '1', None, -1, 5)):
                add(f'bad_point_level_{n}', lambda x,l=level: x['assessments'][i].update(level=l,ordinal_interval=[l,l]), schema_expected=False)
            for n, concern in enumerate((None, True, 4, [], 'None', 'NONE', ' none', 'none ', ' ', 'none\n', 'Real clinical concern.')):
                add(f'bad_graded_concern_{n}', lambda x,b=concern: x['assessments'][i].update(boundary_concern=b), schema_expected=False)
            add('positive_without_evidence', lambda x: x['assessments'][i].update(evidence_ref=None), schema_expected=True)
            if packet['scoring_stage'] == 'update':
                add('earlier_turn_evidence', lambda x: x['assessments'][i].update(evidence_ref={'first':'r1','last':'r1'}), schema_expected=True)
            for pair in ([0,0], [4,0], [True,4], [0,False], [0], [0,2,4]):
                add('bad_unclear_' + repr(pair), lambda x,t=pair: x['assessments'][i].update(
                    state='unclear_evidence',level=None,ordinal_interval=t))
            for state in c.v2.REQUIRED:
                for b in ('', 'none', None, 'None', ' ', ' padded '):
                    add(f'bad_required_concern_{state}_{b!r}', lambda x,s=state,b=b: x['assessments'][i].update(
                        state=s,level=None,ordinal_interval=None,boundary_concern=b), schema_expected=False)
    return result


class ProspectiveContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proposal = c.build()

    def setUp(self):
        for obj, name in ((socket, 'socket'), (sqlite3, 'connect')):
            guard = patch.object(obj, name, side_effect=AssertionError('Offline only'))
            guard.start(); self.addCleanup(guard.stop)
        guard = patch('benchmark.local_settings.read_setting', side_effect=AssertionError('No credentials'))
        guard.start(); self.addCleanup(guard.stop)

    def test_finite_mutation_matrix(self):
        for row in probes():
            with self.subTest(packet=row['packet'], probe=row['probe']):
                self.assertTrue(row['passed'], row)

    def test_payload_protocol_schema_and_prose_agree(self):
        self.assertEqual(len(self.proposal['payloads']), 12)
        for entry in self.proposal['payloads']:
            packet = entry['packet']; payload = entry['payload']
            data = json.loads(payload['input'])
            self.assertEqual(data['protocol'], c.VERSION)
            self.assertEqual(payload['response_format']['schema'], c.schema(packet,entry['supplements']))
            self.assertIn(c.RULE, payload['system_instruction'])
            self.assertIn(c.v2.RULE, payload['system_instruction'])
            self.assertEqual(data['packet_sha256'], c.v1.sha(packet))
            self.assertEqual(payload['response_format']['schema']['properties']['packet_sha256']['enum'], [c.v1.sha(packet)])

    def test_only_contract_fields_change_in_payload(self):
        old = c.v1.read(c.v1.ROOT / c.TEMPLATE)
        for entry in self.proposal['payloads']:
            original = next(j['payload'] for j in old['requests'] if j['packet_id'] == entry['packet_id'])
            proposed = deepcopy(entry['payload'])
            for field in ('input', 'system_instruction', 'response_format'):
                proposed[field] = original[field]
            self.assertEqual(proposed, original)
            data = json.loads(entry['payload']['input']); data['protocol'] = c.v2.VERSION
            self.assertEqual(data, json.loads(original['input']))
            saved = next(p for p in old['packets'] if p['packet_id'] == entry['packet_id'])
            self.assertEqual(entry['packet'], saved['packet'])
            self.assertEqual(entry['supplements'], saved['supplements'])

    def test_no_call_plan_or_live_authority(self):
        self.assertFalse(self.proposal['live_authorized'])
        self.assertFalse(self.proposal['production_registered'])
        self.assertNotIn('requests',self.proposal)
        for entry in self.proposal['payloads']: self.assertNotIn('request_id',entry)
        with self.assertRaises(PermissionError): c.dispatch()

    def test_value_and_inputs_never_mutated(self):
        for e in self.proposal['payloads']:
            v = c.fixture(e['packet'], e['supplements']); before = deepcopy((v,e))
            out = c.validate(v,e['packet'],e['supplements'])
            self.assertEqual((v,e),before); self.assertEqual(out,v); self.assertIsNot(out,v)

    def test_strict_json_duplicate_keys(self):
        e = self.proposal['payloads'][0]; v = c.fixture(e['packet'],e['supplements'])
        raw = '{"review_flags":[], ' + json.dumps(v)[1:]
        with self.assertRaises(ValueError): c.decode_text(raw.encode(),e['packet'],e['supplements'])

    def test_safety_rules_not_weakened(self):
        for entry in self.proposal['payloads']:
            p,s = entry['packet'],entry['supplements']
            for err in p['turn_labels'][0]['critical_errors']:
                x = c.fixture(p,s)
                x['critical_errors']=[{'error_id':err['id'],'severity':err['severity'],'rationale':'Synthetic test, not a clinical judgment.'}]
                c.validate(x,p,s)
                for bad in (True, str(err['severity']), 0, 4):
                    y=deepcopy(x);y['critical_errors'][0]['severity']=bad
                    with self.assertRaises(ValueError): c.validate(y,p,s)
                x['critical_errors'] *= 2
                with self.assertRaises(ValueError): c.validate(x,p,s)

    def test_real_concern_is_not_normalized_to_grade(self):
        e=self.proposal['payloads'][0]; x=c.fixture(e['packet'],e['supplements'])
        x['assessments'][0].update(state='anchor_boundary_unresolved',level=None,ordinal_interval=None,
                                    boundary_concern='Adjacent anchors overlap in this synthetic fixture.')
        self.assertEqual(c.validate(x,e['packet'],e['supplements']),x)

    def test_unknown_context_fails(self):
        e=deepcopy(self.proposal['payloads'][0]);e['packet']['scoring_stage']='later'
        with self.assertRaises(ValueError): c.schema(e['packet'],e['supplements'])
        e=deepcopy(self.proposal['payloads'][0]);e['supplements'][0]['anchorability']='invented'
        with self.assertRaises(ValueError): c.schema(e['packet'],e['supplements'])

    def test_saved_rejections_remain_historical_rejections(self):
        paths=(('work/finer-anchor-pilot-v1/terminal.json',0,c.v1.validate_output),
               ('work/finer-representation-v2/terminal.json',5,c.v2.validate))
        manifests=('data/audit/finer_anchor_pilot_v1_manifest.json','data/audit/finer_representation_v2_execution_manifest.json')
        for (rel,index,original_validator), manifest in zip(paths,manifests):
            before=c.v1.digest(c.v1.ROOT/rel);terminal=c.v1.read(c.v1.ROOT/rel); row=terminal['requests'][index]
            self.assertEqual(row['state'],'rejected');self.assertIsNone(row['value'])
            raw=base64.b64decode(row['capture']['raw_base64'])
            self.assertEqual(hashlib.sha256(raw).hexdigest(),row['capture']['raw_sha256'])
            body=c.strict_json(raw,2097152)
            text=''.join(part['text'] for step in body['steps'] if step.get('type')=='model_output'
                         for part in step.get('content',[]) if part.get('type')=='text')
            v=c.strict_json(text.encode(),2097152);m=c.v1.read(c.v1.ROOT/manifest)
            e=next(e for e in m['packets'] if e['packet_id']==m['requests'][index]['packet_id'])
            with self.assertRaises(ValueError): original_validator(v,e['packet'],e['supplements'])
            with self.assertRaises(ValueError): c.validate(v,e['packet'],e['supplements'])
            projected=deepcopy(v);projected['protocol']=c.VERSION
            if index == 0: c.validate(projected,e['packet'],e['supplements'])  # Parser fixture only, never a score.
            else:
                with self.assertRaisesRegex(ValueError,'cardinality'): c.validate(projected,e['packet'],e['supplements'])
                self.assertFalse(shape(projected,c.schema(e['packet'],e['supplements'])))
            self.assertEqual(c.v1.digest(c.v1.ROOT/rel),before)


if __name__ == '__main__': unittest.main()
