from copy import deepcopy
import json,unittest
from benchmark.partner_beta import measured_category_v2 as p,measured_category_analysis_v2 as a

def review(req,score=3):
    row=req['row'];v=p.variant(row['case_id']);answer=req['answer']
    value={'task_id':row['id'],'answer_sha256':p.text_sha(answer),'whole_answer_reviewed':True,
        'requirements':{x['requirement_id']:{'state':'observed','evidence':[answer],'rationale':'Synthetic test observation, not clinical truth.'} for x in v['requirements']},
        'errors':{x['id']:{'state':'absent','evidence':[],'rationale':'Synthetic software fixture.'} for x in v['case']['critical_errors']},
        'confidence':.9,'requires_human_review':False,'review_reason':''}
    if row['mode']=='numeric':value['dimension_scores']={x['id']:{'applicable':x['id'] in v['case']['applicable_dimensions'],'score':score if x['id'] in v['case']['applicable_dimensions'] else None,'evidence':[answer],'rationale':'Synthetic vector only.'} for x in p.load()['rubric']['dimensions']}
    return value

def wire(req,alter=None,text=None):
    row=req['row']
    if text is None:text=('Synthetic answer '+row['id']) if row['kind']=='candidate' else json.dumps(review(req))
    if row['provider']=='google':
        data={'model':row['model'],'status':'completed','service_tier':'standard','steps':[{'type':'model_output','content':[{'type':'text','text':text}]}],
            'usage':{'total_input_tokens':1000,'total_output_tokens':100,'total_thought_tokens':50,'total_tokens':1150,'total_cached_tokens':0,'total_tool_use_tokens':0,'input_tokens_by_modality':[{'modality':'text','tokens':1000}]}}
    else:
        data={'model':row['model'],'object':'chat.completion','base_resp':{'status_code':0,'status_msg':''},'choices':[{'finish_reason':'stop','message':{'role':'assistant','content':text,'reasoning_content':'fixture'}}],
            'usage':{'prompt_tokens':1000,'completion_tokens':150,'total_tokens':1150,'prompt_tokens_details':{'cached_tokens':0},'completion_tokens_details':{'reasoning_tokens':50}}}
    if alter:alter(data)
    return json.dumps(data).encode()

class MeasuredCategoryTests(unittest.TestCase):
    def test_serialization_expansion_cannot_exceed_review_reservation(self):
        row=p.schedule()[0];req=p.request(row)
        # A valid UTF-8 answer can expand greatly when escaped inside JSON.
        raw='x'+chr(1)*11999
        result=p.evaluate(req,200,wire(req,text=raw))
        self.assertEqual(result['state'],'rejected');self.assertTrue(result['continue'])
        with self.assertRaises(ValueError):p.request(p.schedule()[1],raw)
    def test_scope_reference_separation_and_budget(self):
        rows=p.schedule();self.assertEqual(len(rows),72);self.assertEqual(sum(x['kind']=='candidate' for x in rows),24)
        self.assertEqual(sum(x['kind']=='review' and x['mode']=='numeric' for x in rows),32)
        self.assertLess(sum(float(p.quote(x)['conservative_reservation_scenario_usd']) for x in rows if x['mode']=='numeric'),9)
        for row in rows:
            v=p.variant(row['case_id'])
            if row['kind']=='candidate':
                b=p.body(row);self.assertEqual(b.get('input',b.get('messages',[])[-1]['content'] if b.get('messages') else None),v['case']['prompt']);self.assertNotIn('reference_answer',p.encoded(b))
            elif row['mode']=='observation_only':self.assertNotIn('dimension_scores',p.output_schema(row)['properties'])
    def test_binding_evidence_severity_and_missing(self):
        row=next(x for x in p.schedule() if x['kind']=='review' and x['mode']=='numeric');req=p.request(row,'literal fixture answer');v=review(req)
        self.assertTrue(p.usable_numeric(row,p.decode(req,json.dumps(v))))
        for change in [lambda x:x.update(answer_sha256='wrong'),lambda x:x['dimension_scores']['safety'].update(score=True),lambda x:x['requirements'][next(iter(x['requirements']))].update(evidence=['invented']),lambda x:x['errors'].update(INVENTED={'state':'present'})]:
            bad=deepcopy(v);change(bad)
            with self.assertRaises(ValueError):p.decode(req,json.dumps(bad))
        dim=next(k for k,x in v['dimension_scores'].items() if x['applicable']);v['dimension_scores'][dim]['score']=None
        self.assertFalse(p.usable_numeric(row,p.decode(req,json.dumps(v))))
        obs=next(x for x in p.schedule() if x['kind']=='review' and x['mode']=='observation_only');q=p.request(obs,'fixture');bad=review(q);bad['dimension_scores']={}
        with self.assertRaises(ValueError):p.decode(q,json.dumps(bad))
    def test_usage_and_response_stop_policy(self):
        for row in p.schedule()[:3]:
            req=p.request(row,None if row['kind']=='candidate' else 'fixture');self.assertTrue(p.evaluate(req,200,wire(req))['continue'])
            for alteration in [lambda x:x['usage'].update(total_tokens=1),lambda x:x.update(fees_uncertain=True),lambda x:x.update(model='wrong')]:self.assertFalse(p.evaluate(req,200,wire(req,alteration))['continue'])
            self.assertFalse(p.evaluate(req,403,wire(req))['continue']);self.assertFalse(p.evaluate(req,200,wire(req),False)['continue'])
        req=p.request(p.schedule()[1],'fixture');bad=p.evaluate(req,200,wire(req,text='not json'));self.assertEqual(bad['state'],'rejected');self.assertTrue(bad['continue'])
    def test_full_analysis_and_missing_denominators(self):
        records=[];answers={}
        for row in p.schedule():
            req=p.request(row,answers.get(row['parent_slot']));result=p.evaluate(req,200,wire(req));records.append({'row':row,'state':result['state'],'result':result})
            if row['kind']=='candidate':answers[row['slot']]=result['data']['answer']
        snap={'unit':'measured-category-v2','records':records};out=a.analyze(snap)
        self.assertEqual((out['accepted_answers'],out['accepted_reviews'],out['scored_numeric_answers']),(24,48,16));self.assertIsNone(out['overall_score'])
        numeric=[x for x in out['categories'] if x['status']!='observation_only'];self.assertTrue(all(x['category_score']==75 for x in numeric))
        idx=next(i for i,x in enumerate(records) if x['row']['kind']=='review' and x['row']['mode']=='numeric');records[idx].update(state='rejected',result=None)
        out=a.analyze(snap);self.assertEqual(out['scored_numeric_answers'],15);self.assertEqual(out['planned_reviews'],48)
        missing=[x for x in out['categories'] if x['status']=='incomplete'];self.assertTrue(missing);self.assertTrue(all(x['category_score'] is None and x['available_case_mean_descriptive']==75 for x in missing))
if __name__=='__main__':unittest.main()
