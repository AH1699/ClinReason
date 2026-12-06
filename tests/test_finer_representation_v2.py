"""Offline fixtures; no provider, credentials or ledger writes.

schema_matches checks exactly the JSON Schema vocabulary generated here. It is
not a general schema implementation or a claim of live provider compatibility.
"""
from copy import deepcopy
from decimal import Decimal
import json
import re
import socket
import unittest
from unittest.mock import patch
from benchmark.partner_beta import finer_representation_v2 as p


def schema_matches(value,s):
    allowed={'type','enum','properties','required','additionalProperties','items','minItems','maxItems','pattern','anyOf'}
    assert set(s)<=allowed,set(s)-allowed
    if 'anyOf' in s and not any(schema_matches(value,x) for x in s['anyOf']):return False
    types={'object':lambda x:type(x) is dict,'array':lambda x:type(x) is list,
        'string':lambda x:type(x) is str,'integer':lambda x:type(x) is int,'null':lambda x:x is None}
    if 'type' in s:
        names=s['type'] if isinstance(s['type'],list) else [s['type']]
        if not any(types[n](value) for n in names):return False
    if 'enum' in s and not any(type(value) is type(x) and value==x for x in s['enum']):return False
    if 'pattern' in s and (type(value) is not str or re.search(s['pattern'],value) is None):return False
    if type(value) is dict:
        if not set(s.get('required',[]))<=set(value):return False
        if s.get('additionalProperties') is False and not set(value)<=set(s.get('properties',{})):return False
        for k,v in value.items():
            if k in s.get('properties',{}) and not schema_matches(v,s['properties'][k]):return False
    if type(value) is list:
        if len(value)<s.get('minItems',0) or len(value)>s.get('maxItems',len(value)):return False
        if 'items' in s and not all(schema_matches(v,s['items']) for v in value):return False
    return True


class RepresentationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(socket,'socket',side_effect=AssertionError('No network')):
            cls.m=p.build();cls.old=p.v1.read(p.ROOT/p.V1_MANIFEST)
    def setUp(self):
        self.packet=deepcopy(self.m['packets'][0]);self.value=p.v1.fixture(self.packet['packet'],self.packet['supplements'])
        self.value['protocol']=p.VERSION
    def valid(self):return p.validate(self.value,self.packet['packet'],self.packet['supplements'])
    def test_representation_matrix_schema_and_validator_agree(self):
        cases=[('',True,False),('none',True,False),('A boundary overlaps another anchor.',False,True),
            ('None',False,False),('NONE',False,False),('nOnE',False,False),(' none',False,False),
            ('none ',False,False),('none\n',False,False),(' ',False,False),('\t',False,False),
            ('\u00a0',False,False),(' concern ',False,False),(None,False,False),
            (False,False,False),(0,False,False),([],False,False),({},False,False)]
        for state in ('graded','anchor_boundary_unresolved','applicability_unknown','unresolved_anchor','unclear_evidence'):
            for concern,is_none,is_real in cases:
                with self.subTest(state=state,concern=concern):
                    self.setUp();idx=1 if state=='unresolved_anchor' else 0;row=self.value['assessments'][idx]
                    row.update(state=state,boundary_concern=concern,level=4 if state=='graded' else None,
                        ordinal_interval=[4,4] if state=='graded' else ([1,3] if state=='unclear_evidence' else None))
                    expected=is_none if state=='graded' else (is_real if state in p.REQUIRED else is_none or is_real)
                    self.assertEqual(schema_matches(self.value,p.schema(3)),expected)
                    if expected:self.valid()
                    else:
                        with self.assertRaises(ValueError):self.valid()
    def test_missing_field_rejected_in_every_state(self):
        for state in ('graded',*p.REQUIRED,*p.OPTIONAL):
            with self.subTest(state=state):
                self.setUp();self.value['assessments'][0].update(state=state);self.value['assessments'][0].pop('boundary_concern')
                self.assertFalse(schema_matches(self.value,p.schema(3)))
                with self.assertRaises(ValueError):self.valid()
    def test_explicit_none_not_rewritten_or_mutated(self):
        self.value['assessments'][0]['boundary_concern']='none';before=deepcopy(self.value)
        self.assertEqual(self.valid(),before);self.assertEqual(self.value,before)
    def test_real_concern_not_coerced(self):
        for text in ('none but the boundary is ambiguous','No concern about A; concern about B.','none.','Null','false'):
            with self.subTest(text=text):
                self.setUp();self.value['assessments'][0]['boundary_concern']=text
                self.assertEqual(p.concern_kind(text),'real')
                with self.assertRaises(ValueError):self.valid()
    def test_real_concern_retained_for_unresolved(self):
        row=self.value['assessments'][0];row.update(state='anchor_boundary_unresolved',level=None,ordinal_interval=None,boundary_concern='Two levels overlap.')
        self.assertEqual(self.valid()['assessments'][0]['boundary_concern'],'Two levels overlap.')
    def test_unknown_applicability_still_requires_explanation(self):
        row=self.value['assessments'][1];row.update(state='applicability_unknown',boundary_concern='none')
        with self.assertRaises(ValueError):self.valid()
        row['boundary_concern']='Applicability is unclear for this observation.';self.valid()
    def test_unresolved_anchors_cannot_be_graded(self):
        self.value['assessments'][1].update(state='graded',level=4,ordinal_interval=[4,4],boundary_concern='none')
        with self.assertRaises(ValueError):self.valid()
    def test_interval_not_coerced_to_point(self):
        self.value['assessments'][0].update(state='unclear_evidence',level=None,ordinal_interval=[1,3],boundary_concern='none')
        self.assertEqual(self.valid()['assessments'][0]['ordinal_interval'],[1,3])
        self.value['assessments'][0]['ordinal_interval']=[2,2]
        with self.assertRaises(ValueError):self.valid()
    def test_evidence_still_required(self):
        self.value['assessments'][0].update(evidence_ref=None,boundary_concern='none')
        with self.assertRaises(ValueError):self.valid()
    def test_wrong_turn_evidence_still_rejected(self):
        self.packet=deepcopy(self.m['packets'][1]);self.value=p.v1.fixture(self.packet['packet'],self.packet['supplements']);self.value['protocol']=p.VERSION
        self.value['assessments'][1].update(evidence_ref={'first':'r1','last':'r1'},boundary_concern='none')
        with self.assertRaises(ValueError):self.valid()
    def test_packet_identity_unchanged(self):
        self.value['packet_sha256']='wrong'
        with self.assertRaises(ValueError):self.valid()
    def test_old_protocol_not_admitted_by_new_parser(self):
        self.value['protocol']='finer-anchor-pilot-v1'
        with self.assertRaises(ValueError):self.valid()
    def test_critical_rule_severity_unchanged(self):
        e=self.packet['packet']['turn_labels'][0]['critical_errors'][0]
        self.value['critical_errors']=[{'error_id':e['id'],'severity':9,'rationale':'Fixture'}]
        with self.assertRaises(ValueError):self.valid()
    def test_invented_error_rejected(self):
        self.value['critical_errors']=[{'error_id':'invented','severity':1,'rationale':'Fixture'}]
        with self.assertRaises(ValueError):self.valid()
    def test_malformed_json_duplicate_nonfinite_and_types(self):
        for raw in (b'{',b'[]',b'{"protocol":1,"protocol":2}',b'{"x":NaN}',b'null',b'\xff'):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):p.decode_text(raw,self.packet['packet'],self.packet['supplements'])
    def test_extra_fields_and_duplicate_criteria_rejected(self):
        self.value['overall']=90
        with self.assertRaises(ValueError):self.valid()
        self.value.pop('overall');self.value['assessments'][1]=deepcopy(self.value['assessments'][0])
        with self.assertRaises(ValueError):self.valid()
    def test_no_clinical_sample_or_mapping_changes(self):
        self.assertEqual(self.m['packets'],self.old['packets'])
        self.assertEqual(self.m['inherited_criteria_design_sha256'],self.old['criteria_design_sha256'])
        self.assertEqual(self.m['predeclared_decision_unchanged_from_v1'],self.old['plan']['predeclared_decision'])
    def test_payload_only_representation_and_version_changes(self):
        for j,old in zip(self.m['requests'],self.old['requests']):
            new=deepcopy(j['payload']);before=deepcopy(old['payload']);a=json.loads(new.pop('input'));b=json.loads(before.pop('input'))
            a.pop('protocol');b.pop('protocol');self.assertEqual(a,b)
            self.assertEqual(new.pop('system_instruction'),before.pop('system_instruction')+'\n'+p.RULE)
            new['response_format'].pop('schema');before['response_format'].pop('schema');self.assertEqual(new,before)
    def test_schema_only_representation_and_protocol_changes(self):
        old=p.v1.schema(3);new=p.schema(3);new['properties']['protocol']=deepcopy(old['properties']['protocol'])
        branches=new['properties']['assessments']['items']['anyOf']
        for b in branches:
            b['properties']['state']=deepcopy(old['properties']['assessments']['items']['properties']['state'])
            b['properties']['boundary_concern']=deepcopy(old['properties']['assessments']['items']['properties']['boundary_concern'])
            self.assertEqual(b,old['properties']['assessments']['items'])
        new['properties']['assessments']['items']=branches[0];self.assertEqual(new,old)
    def test_new_identities_not_unused_continuation(self):
        self.assertFalse({j['request_id'] for j in self.m['requests']}&{j['request_id'] for j in self.old['requests']})
        self.assertEqual(len({j['request_id'] for j in self.m['requests']}),16)
        self.assertEqual(self.m['call_plan']['total_if_full_fresh_series'],17)
        self.assertFalse(self.m['call_plan']['unused_v1_continuation'])
    def test_preselected_repeats_byte_identical(self):
        for j in self.m['requests'][12:]:self.assertEqual(j['payload'],self.m['requests'][j['repeat_of_position']]['payload'])
    def test_budget_carries_closed_call_without_spending(self):
        b=self.m['budget'];self.assertEqual(b['current_estimated_reserved_usd'],'28.724209')
        self.assertEqual(b['available_usd'],'21.275791');self.assertEqual(b['historical_holds_usd'],'23.000000')
        self.assertEqual(b['incurred_v1_exposure_already_included_usd'],'0.015304')
        total=sum(Decimal(j['proposed_cost']['proposed_request_reserve_usd']) for j in self.m['requests'])
        self.assertEqual(total,Decimal(b['request_scenario_sum_usd']));self.assertLess(total,Decimal('6'))
        self.assertEqual(self.m['new_reservation_usd'],'0.000000')
    def test_old_response_fixture_not_a_paid_score(self):
        r=p.historical_regression();self.assertTrue(r['new_parser_fixture_valid'])
        self.assertEqual(r['original_result'],'rejected');self.assertEqual(r['historical_scores_accepted'],0)
        self.assertEqual(r['raw_response_sha256'],'8193e95d9c26b35ac2e4051991917b52a555e2baa6f1c18e65b5280fe24f8427')
    def test_dispatch_closed_before_io(self):
        with patch.object(socket,'socket',side_effect=AssertionError('Network')):
            with self.assertRaises(PermissionError):p.dispatch()
    def test_builder_has_no_credentials_or_calls(self):
        from benchmark import local_settings
        with patch.object(socket,'socket',side_effect=AssertionError('Network')),patch.object(local_settings,'read_setting',side_effect=AssertionError('Credential')):
            m=p.build();self.assertEqual(m,self.m);self.assertFalse(m['live_authorized']);self.assertFalse(m['live_controller_registered'])
    def test_every_frozen_old_binding_preserved(self):
        for path,h in self.m['source_sha256'].items():self.assertEqual(p.v1.digest(p.ROOT/path),h)


if __name__=='__main__':unittest.main()
