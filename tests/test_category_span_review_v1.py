from copy import deepcopy
import json
import unittest
from benchmark.partner_beta import category_span_review_v1 as p
from tests.test_category_contract_prototype import CategoryContractPrototypeTests

class CategorySpanReviewTests(unittest.TestCase):
    def setUp(self):
        fixture = CategoryContractPrototypeTests(); fixture.setUp()
        self.row = next(r for r in p.old.schedule() if r['case_id'] == fixture.req['row']['case_id'] and r['kind'] == 'review')
        self.bound = p.packet(self.row, fixture.req['answer']); self.value = deepcopy(fixture.review)
        self.value['task_id'] = self.bound['request_binding']['row']['id']
    def decode(self, value): return p.decode(self.bound, json.dumps(value, ensure_ascii=False).encode())
    def test_exact_unicode_spans_and_original_numerics(self):
        result = self.decode(self.value)
        self.assertEqual(next(iter(result['requirements'].values()))['evidence'], ['First authored software observation.\n'])
        self.assertEqual(result['dimension_scores'], p.old.decode(self.bound['request_binding'], json.dumps(result))['dimension_scores'])
        self.assertNotEqual(self.row['id'], self.value['task_id'])
    def test_unknown_duplicate_and_literal_citations_rejected(self):
        for citations in (['unknown'], ['s1','s1'], ['First authored software observation.']):
            v=deepcopy(self.value);next(iter(v['requirements'].values()))['evidence']=citations
            with self.assertRaises(ValueError): self.decode(v)
    def test_locked_applicability_and_missing_score(self):
        v=deepcopy(self.value); x=next(iter(v['dimension_scores'].values()));x['applicable']=not x['applicable']
        with self.assertRaises(ValueError): self.decode(v)
        v=deepcopy(self.value)
        for x in v['dimension_scores'].values(): x['score']=None
        result=self.decode(v);self.assertFalse(p.old.usable_numeric(self.row,result))
    def test_binding_tampering_and_historical_task_rejected(self):
        v=deepcopy(self.value);v['task_id']=self.row['id']
        with self.assertRaises(ValueError): self.decode(v)
        b=deepcopy(self.bound);b['spans'][0]['quote']='changed'
        with self.assertRaises(ValueError): p.decode(b,json.dumps(self.value).encode())
    def test_observation_only_stays_blocked(self):
        r=next(r for r in p.old.schedule() if r['kind']=='review' and r['mode']!='numeric')
        with self.assertRaises(ValueError): p.packet(r,'fixture')
    def test_payload_preserves_rubric_and_fixed_schema_both_providers(self):
        for provider in ('google','minimax'):
            r=next(r for r in p.old.schedule() if r['kind']=='review' and r['case_id']==self.row['case_id'] and r['provider']==provider)
            b=p.packet(r,self.bound['request_binding']['answer']); wire=p.body(b)
            content=json.loads(wire['input'] if provider=='google' else wire['messages'][1]['content'])
            self.assertEqual(content['rubric'],p.old.load()['rubric']);self.assertEqual(content['case'],p.old.variant(r['case_id'])['case'])
            for item in content['output_contract']['properties']['dimension_scores']['properties'].values():
                self.assertEqual(len(item['properties']['applicable']['enum']),1)
    def test_malformed_json_and_incomplete_review_fail(self):
        with self.assertRaises(ValueError): p.decode(self.bound,b'{')
        v=deepcopy(self.value);v['whole_answer_reviewed']=False
        with self.assertRaises(ValueError): self.decode(v)
