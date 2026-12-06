from copy import deepcopy
import unittest
from benchmark.partner_beta import category_contract_prototype as p


class CategoryContractPrototypeTests(unittest.TestCase):
    def setUp(self):
        self.x=p.example();self.req=self.x['request_binding'];self.case=p.old.variant(self.req['row']['case_id'])
        self.bound=p.packet(self.req['row']['case_id'],self.req['answer'],origin='authored_fixture')
        self.review={'task_id':self.req['row']['id'],'answer_sha256':self.x['answer_sha256'],'whole_answer_reviewed':True,
            'requirements':{x['requirement_id']:{'state':'observed','evidence':['s1'],'rationale':'Software fixture only.'} for x in self.case['requirements']},
            'errors':{x['id']:{'state':'absent','evidence':[],'rationale':'Software fixture only.'} for x in self.case['case']['critical_errors']},
            'dimension_scores':{x['id']:{'applicable':x['id'] in self.case['case']['applicable_dimensions'],
                'score':3 if x['id'] in self.case['case']['applicable_dimensions'] else None,'evidence':['s2'],'rationale':'Declared fixture vector.'} for x in p.old.load()['rubric']['dimensions']},
            'confidence':.8,'requires_human_review':False,'review_reason':''}

    def test_spans_resolve_literal_text_and_leave_input_untouched(self):
        original=deepcopy(self.review);v=p.decode_fixture(self.bound,self.review)
        self.assertEqual(self.review,original)
        self.assertEqual(next(iter(v['requirements'].values()))['evidence'],['First authored software observation.\n'])
        self.assertEqual(next(iter(v['dimension_scores'].values()))['evidence'],['第二条自编程序观察。'])
        self.assertTrue(self.x['simulation_only']);self.assertIsNone(self.x['category_score'])
        self.assertEqual(self.req['row']['candidate_model'],'authored_fixture')

    def test_unknown_duplicate_citations_and_applicability_changes_fail(self):
        for evidence in (['invented'],['s1','s1'],['First authored software observation.']):
            bad=deepcopy(self.review);next(iter(bad['requirements'].values()))['evidence']=evidence
            with self.assertRaises(ValueError):p.decode_fixture(self.bound,bad)
        bad=deepcopy(self.review);dim=next(iter(bad['dimension_scores']));bad['dimension_scores'][dim]['applicable']=not bad['dimension_scores'][dim]['applicable']
        with self.assertRaisesRegex(ValueError,'Original applicability'):p.decode_fixture(self.bound,bad)
        for name,item in self.bound['schema']['properties']['dimension_scores']['properties'].items():
            self.assertEqual(item['properties']['applicable']['enum'],[name in self.case['case']['applicable_dimensions']])

    def test_actual_records_and_unresolved_variants_are_not_admitted(self):
        with self.assertRaises(ValueError):p.packet(self.req['row']['case_id'],'text',origin='saved_observations')
        case=next(x['case_id'] for x in p.old.schedule() if x['mode']=='observation_only')
        with self.assertRaises(ValueError):p.packet(case,'new fixture',origin='authored_fixture')
        bad=deepcopy(self.bound);bad['request_binding']['answer']='substitution'
        with self.assertRaises(ValueError):p.decode_fixture(bad,self.review)
