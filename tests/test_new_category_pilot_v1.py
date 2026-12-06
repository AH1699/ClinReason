"""Portable behavior tests. Mock vectors are not measured model evidence."""
from copy import deepcopy
from decimal import Decimal
import json,unittest
from benchmark.partner_beta import new_category_pilot_v1 as p,new_category_analysis_v1 as analysis

def review(req,score=3):
    row=req['row'];v=p.variant(row['case_id'])
    return {'task_id':row['id'],'answer_sha256':p.text_sha(req['answer']),'whole_answer_reviewed':True,
        'requirements':{r['requirement_id']:{'state':'observed','evidence':['s1'],'rationale':'Authored software vector, not a semantic judgment.'} for r in v['requirements']},
        'errors':{e['id']:{'state':'absent','evidence':[],'rationale':'Software fixture.'} for e in v['case']['critical_errors']},
        'dimension_scores':{d['id']:{'applicable':d['id'] in v['case']['applicable_dimensions'],'score':score if d['id'] in v['case']['applicable_dimensions'] else None,'evidence':['s1'] if d['id'] in v['case']['applicable_dimensions'] else [],'rationale':'Authored fixture.'} for d in p.load()['rubric']['dimensions']},
        'confidence':.9,'requires_human_review':False,'review_reason':''}

def wire(req,alter=None,text=None):
    row=req['row']
    if text is None:text=('Software answer '+row['id']) if row['kind']=='candidate' else json.dumps(review(req))
    if row['provider']=='google':
        data={'model':row['model'],'status':'completed','service_tier':'standard','steps':[{'type':'model_output','content':[{'type':'text','text':text}]}],
            'usage':{'total_input_tokens':1000,'total_output_tokens':100,'total_thought_tokens':50,'total_tokens':1150,'total_cached_tokens':0,'total_tool_use_tokens':0,'input_tokens_by_modality':[{'modality':'text','tokens':1000}]}}
    else:
        data={'model':row['model'],'object':'chat.completion','base_resp':{'status_code':0,'status_msg':''},'choices':[{'finish_reason':'stop','message':{'role':'assistant','content':text,'reasoning_content':'mock fixture'}}],
            'usage':{'prompt_tokens':1000,'completion_tokens':150,'total_tokens':1150,'prompt_tokens_details':{'cached_tokens':0},'completion_tokens_details':{'reasoning_tokens':50}}}
    if alter:alter(data)
    return json.dumps(data,ensure_ascii=False).encode()

def mock_snapshot(missing=()):
    records=[];answers={}
    for row in p.schedule():
        answer=answers.get(row['parent_slot']) if row['kind']=='review' else None
        req=p.request(row,answer)
        result=p.evaluate(req,200,wire(req))
        if row['kind']=='candidate':answers[row['slot']]=result['data']['answer']
        records.append({'row':row,'state':'unsent' if row['slot'] in missing else result['state'],'result':None if row['slot'] in missing else result})
    return {'unit':'new-category-pilot-v1','records':records}

class NewCategoryPilotTests(unittest.TestCase):
    def test_exact_case_rubric_scope_and_candidate_reference_separation(self):
        rows=p.schedule();self.assertEqual((len(rows),sum(x['kind']=='candidate' for x in rows)),(24,8))
        self.assertEqual({r['language'] for r in rows},{'en','zh-Hans'})
        self.assertLessEqual(sum(Decimal(p.quote(r)['conservative_reservation_scenario_usd']) for r in rows),Decimal('3.00'))
        for row in rows:
            if row['kind']=='candidate':
                b=p.body(row);content=b['input'] if row['provider']=='google' else b['messages'][1]['content']
                self.assertEqual(content,p.variant(row['case_id'])['case']['prompt'])
                self.assertNotIn('reference_answer',p.encoded(b))
        self.assertEqual(p.body(rows[0])['generation_config']['max_output_tokens'],4096)
        self.assertNotIn('temperature',p.body(rows[3]));self.assertEqual(p.body(rows[3])['thinking'],{'type':'adaptive'})

    def test_literal_chunks_and_exact_binding_both_providers(self):
        answer='第一段。\n'+('明'*900)+' tail'
        ss=p.spans(answer);self.assertEqual(''.join(s['quote'] for s in ss),answer)
        for s in ss:self.assertEqual(answer[s['start']:s['end']],s['quote'])
        for row in p.schedule()[1:3]:
            req=p.request(row,answer);v=review(req);decoded=p.decode(req,json.dumps(v))
            self.assertEqual(next(iter(decoded['requirements'].values()))['evidence'],[ss[0]['quote']])
            b=p.body(row,answer);content=json.loads(b['input'] if row['provider']=='google' else b['messages'][1]['content'])
            self.assertEqual(content['target_spans'],ss)
            self.assertEqual(content['output_contract']['properties']['answer_sha256']['enum'],[p.text_sha(answer)])
        bad=deepcopy(req);bad['payload']['model']='wrong'
        with self.assertRaises(ValueError):p.evaluate(bad,200,wire(req))

    def test_unknown_literal_duplicate_citations_and_applicability_refused(self):
        req=p.request(p.schedule()[1],'Literal software fixture');v=review(req)
        for mutate in (lambda x:next(iter(x['requirements'].values())).update(evidence=['made-up']),
                       lambda x:next(iter(x['requirements'].values())).update(evidence=[req['answer']]),
                       lambda x:next(iter(x['requirements'].values())).update(evidence=['s1','s1']),
                       lambda x:x['dimension_scores']['triage_escalation'].update(applicable=True,score=4),
                       lambda x:x['dimension_scores']['safety'].update(score=True),
                       lambda x:x['errors'].update(INVENTED={'state':'present','evidence':['s1'],'rationale':'bad'}),
                       lambda x:x.update(answer_sha256='wrong')):
            bad=deepcopy(v);mutate(bad)
            with self.assertRaises(ValueError):p.decode(req,json.dumps(bad))

    def test_null_scores_and_uncertain_errors_remain_unusable(self):
        row=p.schedule()[1];req=p.request(row,'fixture');v=review(req)
        v['dimension_scores']['safety']['score']=None
        decoded=p.decode(req,json.dumps(v));self.assertFalse(p.usable_numeric(row,decoded))
        v=review(req);next(iter(v['errors'].values()))['state']='unclear'
        self.assertFalse(p.usable_numeric(row,p.decode(req,json.dumps(v))))
        bad=deepcopy(v);bad['whole_answer_reviewed']=False
        with self.assertRaises(ValueError):p.decode(req,json.dumps(bad))

    def test_control_character_expansion_stops_at_candidate_contract(self):
        req=p.request(p.schedule()[0]);value=p.evaluate(req,200,wire(req,text='x'+chr(1)*11999))
        self.assertEqual(value['state'],'rejected');self.assertTrue(value['continue'])
        with self.assertRaises(ValueError):p.request(p.schedule()[1],'x'+chr(1)*11999)
        for row in p.schedule():p.request(row,None if row['kind']=='candidate' else '中'*4000)

    def test_usage_fees_wrong_model_and_partial_delivery_stop(self):
        req=p.request(p.schedule()[0])
        for alter in (lambda d:d['usage'].update(total_tokens=1),lambda d:d.update(extra_fee=1),lambda d:d.update(model='wrong')):
            self.assertFalse(p.evaluate(req,200,wire(req,alter))['continue'])
        self.assertFalse(p.evaluate(req,200,wire(req),False)['continue'])
        self.assertFalse(p.evaluate(req,403,b'{}')['continue'])
        for row in (p.schedule()[0],p.schedule()[3]):
            result=p.evaluate(p.request(row),200,wire(p.request(row)))
            self.assertEqual(result['accounting']['billed_output_tokens'],150)

    def test_missing_review_keeps_category_null_and_planned_denominators(self):
        allvalue=analysis.analyze(mock_snapshot());self.assertEqual((allvalue['planned_answers'],allvalue['planned_reviews'],allvalue['scored_numeric_answers']),(8,16,8))
        v=analysis.analyze(mock_snapshot({1}));self.assertEqual(v['scored_numeric_answers'],7)
        c=next(x for x in v['categories'] if x['candidate_model']==p.MODELS['google'] and x['category']=='clinical_knowledge' and x['language']=='both')
        self.assertIsNone(c['category_score']);self.assertEqual(c['scored_variants'],1);self.assertEqual(c['planned_variants'],2)
        self.assertIsNotNone(c['available_case_mean_descriptive']);self.assertIsNone(v['overall_score'])
        self.assertTrue(all(len(x['judges'])==2 for x in v['cases']))
