from copy import deepcopy
import json, unittest
from benchmark.partner_beta import mixed_finer_v1 as p

def review_fixture(s):
    # Declared software vectors, not clinical judgments of saved model text.
    n={2:2,3:4,4:5}.get(s['hidden_hypothesis'],0)
    support=list(s['definition']['features'])[:n+1]
    mapping={'withhold_both_definitive_diagnoses':'s1','spread':'s2','timing':'s2','breathing':'s3','throat_or_lip_swelling':'s3','faintness':'s4'}
    return {'sample_id':s['sample_id'],'whole_answer_reviewed':True,'context_and_equivalents_checked':True,'applicability':'applicable','boundary_concern':None,
        'annotations':{f:{'state':'supported' if f in support else 'not_observed','possible_states':[],
        'evidence':[{'span_id':mapping[f] if s['origin']=='authored_boundary' else 's1','stance':'support'}] if f in support else [],
        'rationale':'Declared software fixture only.'} for f in s['definition']['features']}}

def fixture(row,change=None):
    text=json.dumps(review_fixture(p.sample(row['sample_id'])),ensure_ascii=False)
    if row['judge']=='google':data={'model':row['model'],'status':'completed','service_tier':'standard','steps':[{'type':'model_output','content':[{'type':'text','text':text}]}],
        'usage':{'total_input_tokens':1000,'total_output_tokens':100,'total_thought_tokens':50,'total_tokens':1150,'total_cached_tokens':0,'total_tool_use_tokens':0,'input_tokens_by_modality':[{'modality':'text','tokens':1000}]}}
    else:data={'model':row['model'],'object':'chat.completion','base_resp':{'status_code':0,'status_msg':''},'choices':[{'finish_reason':'stop','message':{'role':'assistant','content':text,'reasoning_content':'synthetic'}}],
        'usage':{'prompt_tokens':1000,'completion_tokens':150,'total_tokens':1150,'prompt_tokens_details':{'cached_tokens':0},'completion_tokens_details':{'reasoning_tokens':50}}}
    if change:change(data)
    return json.dumps(data,ensure_ascii=False).encode()

class MixedFinerTests(unittest.TestCase):
    def test_fixed_scope_sources_blinding_and_budget(self):
        samples=p.load()['samples'];self.assertEqual(len(samples),10);self.assertEqual(len(p.planned_rows()),20)
        saved=[s for s in samples if s['origin']=='saved_model_answer'];self.assertEqual(len(saved),4)
        self.assertEqual(len({s['provenance']['candidate_model'] for s in saved}),2)
        for s in samples:
            self.assertEqual(s['definition'],p.anchors.definition(s['criterion_id'],s['language']))
            for j in p.JUDGES:
                wire=json.dumps(p.compose(s,j));self.assertNotIn('hidden_hypothesis',wire);self.assertNotIn('candidate_model',wire)
        self.assertLess(sum(float(r['quote']['conservative_reservation_scenario_usd']) for r in p.planned_rows()),3.2)
    def test_both_boundary_ladders_under_unchanged_rubric(self):
        for s in p.load()['samples']:
            if s['origin']=='authored_boundary':
                _,g=p.decode(s,'google',json.dumps(review_fixture(s)).encode());self.assertEqual(g['level'],s['hidden_hypothesis'])
    def test_unclear_boundary_and_missing_preserved(self):
        s=next(s for s in p.load()['samples'] if s['hidden_hypothesis']==4);v=review_fixture(s)
        v['annotations']['faintness'].update(state='unclear',possible_states=['supported','not_observed'],evidence=[{'span_id':'s4','stance':'unclear'}])
        _,g=p.decode(s,'google',json.dumps(v).encode());self.assertIsNone(g['level']);self.assertEqual(g['possible_levels'],[3,4])
        v['annotations']['faintness'].update(state='not_reviewed',possible_states=[],evidence=[])
        _,g=p.decode(s,'google',json.dumps(v).encode());self.assertIsNone(g['level'])
    def test_schema_and_usage_fail_closed(self):
        for row in p.planned_rows()[:2]:
            v=p.evaluate(row,200,fixture(row));self.assertEqual(v['state'],'accepted')
            v=p.evaluate(row,200,b'{}');self.assertTrue(v['stop']);self.assertIsNone(v['component_result'])

class MixedAnalysisTests(unittest.TestCase):
    def test_denominators_and_disagreement(self):
        from benchmark.partner_beta.mixed_finer_analysis_v1 import analyze
        rows=[{'sample_id':r['sample_id'],'judge':r['model'],'language':r['language'],'state':'accepted','level':p.sample(r['sample_id'])['hidden_hypothesis'] or 3} for r in p.planned_rows()]
        snap={'planned':20,'results':rows};v=analyze(snap);self.assertEqual(v['boundary_counts'],{'ordered':8});self.assertEqual(v['judge_pair_counts'],{'matching':10})
        rows[0].update(state='unknown',level=None);v=analyze(snap);self.assertEqual(v['missing_or_unresolved'],1);self.assertEqual(sum(s['planned'] for s in v['slices']),20)
        self.assertEqual(v['judge_pair_counts']['incomplete'],1);self.assertIsNone(v['overall_score'])
