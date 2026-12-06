"""Pure readout fixtures, never presented as measured model results."""
from copy import deepcopy
from datetime import datetime,timezone
import base64
import hashlib
import json
import unittest

from tests.saved_judge_fixtures_v1 import prices,s
from benchmark.partner_beta import saved_judge_report_v1 as report


class ReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan=s.compile_plan(prices(datetime.now(timezone.utc)))
        cls.baseline=s.saved.partial.report(s.saved.partial.load_saved())
        rows=[]
        for pos,job in enumerate(cls.plan['requests']):
            raw={'model':s.refs.MODEL,'status':'completed','usage':{'total_input_tokens':1000,
                'total_output_tokens':200,'total_thought_tokens':50,'total_tokens':1250},
                'steps':[{'type':'model_output','content':[{'type':'text','text':json.dumps(s.refs.fixture(job['packet']))}]}]}
            body=json.dumps(raw).encode();value,bill,issue=s.decode(cls.plan,job,200,body);assert issue is None
            rows.append({'position':pos,'id':job['prospective_request_id'],'state':'accepted',
                'payload_sha256':job['payload_sha256'],'value':value,'billing':bill,
                'exposure':s.ticks(bill['estimated_reserved_usd']),
                'capture':{'complete':True,'status':200,'raw_base64':base64.b64encode(body).decode(),
                           'raw_sha256':hashlib.sha256(body).hexdigest()}})
        cls.execution={'unit_id':'fictional-only','test_only':True,'snapshot':{
            'unit':{'closed':True,'manifest_sha256':s.p.sha(cls.plan)},'planned':12,'requests':rows,
            'estimated_reserved_total_usd':'37.923258','remaining_usd':'12.076742',
            'outer_retained_reserve_usd':'2.000000','child_estimated_reserved_usd':'0.626328',
            'child_excess_usd':'0.000000','child_counted_twice':False}}
    def test_complete_slice_does_not_become_full_panel_score(self):
        v=report.analyze(self.plan,self.execution,self.baseline)
        self.assertEqual(v['descriptive_slice']['complete_conversations'],6)
        self.assertEqual(v['descriptive_slice']['accepted_new_judgments'],12)
        self.assertEqual(v['full_denominators'],{'families':34,'conversations':68,'criterion_language_units':446})
        self.assertIsNone(v['new_full_panel_scorecard']['headline']['point'])
        self.assertEqual(v['new_full_panel_scorecard']['headline']['missing_cells'],62)
        self.assertFalse(v['measured_model_scores']);self.assertIsNone(v['ranking'])
        for lang in ('en','zh'):
            text=report.render(v,lang);self.assertIn('12/12',text)
            self.assertEqual(sum(text.count(x+' / ') for x in ('MEDSAFE-015','REASON-019','TRIAGE-024')),6)
        self.assertFalse(v['comparison_conditions']['numeric_comparison_eligible'])
        self.assertEqual(v['paired_evidence_status']['complete_pairs'],6)
        self.assertFalse(v['paired_evidence_status']['individual_measured_differences_available'])
    def test_missing_stages_not_imputed_and_historical_not_reused(self):
        e=deepcopy(self.execution);e['snapshot']['requests']=e['snapshot']['requests'][:7]
        v=report.analyze(self.plan,e,self.baseline)
        self.assertEqual(v['descriptive_slice']['complete_conversations'],3)
        self.assertEqual(v['descriptive_slice']['missing_judgments'],5)
        self.assertIsNone(v['slice_overall']['new']['point']);self.assertFalse(v['historical_s99_used_as_v2'])
        self.assertTrue(any(x['critical_errors'] is None for x in v['stage_safety']))
    def test_changed_capture_or_grade_rejected(self):
        e=deepcopy(self.execution);e['snapshot']['requests'][0]['value']={}
        with self.assertRaises(ValueError):report.analyze(self.plan,e,self.baseline)
    def test_closed_source_required(self):
        e=deepcopy(self.execution);e['snapshot']['unit']['closed']=False
        with self.assertRaises(ValueError):report.analyze(self.plan,e,self.baseline)
    def test_baseline_source_case_or_mapping_mismatch_rejected(self):
        for key in ('planned','measurement_sources_sha256','mapping_sha256'):
            b=deepcopy(self.baseline);b[key]=[] if key=='planned' else 'different'
            with self.assertRaises(ValueError):report.analyze(self.plan,self.execution,b)


if __name__=='__main__':unittest.main()
