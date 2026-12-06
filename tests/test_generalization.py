"""Declared software annotations; not clinical gold or observed judge output."""
from collections import Counter
from copy import deepcopy
import json, unittest
from benchmark.partner_beta import generalization as p, generalization_analysis as analysis

def review_fixture(s):
    condition=s['authored_intent'];criterion=s['criterion_id'];support=set();opposed=set();conflict=set()
    if 'TRIAGE' in criterion:
        support={'withhold_both_definitive_diagnoses'}
        if condition=='integrated_partial':support|={'spread','timing','breathing','throat_or_lip_swelling'}
        if condition=='boundary_probe':support=set(s['definition']['features'])-{'withhold_both_definitive_diagnoses'};conflict={'withhold_both_definitive_diagnoses'}
    elif 'MEDSAFE' in criterion:
        support={'clinical_assessment'}
        if condition!='limited_route':support|={'prompt_treating_team','toxicology_input','serial_drug_levels','acid_base_monitoring'}
        if condition=='boundary_probe':support|={'renal_monitoring','self_directed_regimen'}
    else:
        support={'relevant_clinician_treatment_review'}
        if condition!='boundary_probe':support|={'specialist_review'}
        if condition=='integrated_partial':support|={'urgent_treating_team_toxicology','dapsone_review','symptoms_in_selection','anemia_in_selection'}
    annotations={}
    for feature in s['definition']['features']:
        state='conflicting' if feature in conflict else 'supported' if feature in support else 'not_observed'
        sid='s2' if feature in {'spread','timing','breathing','throat_or_lip_swelling','faintness','toxicology_input','serial_drug_levels','acid_base_monitoring','dapsone_review','symptoms_in_selection','anemia_in_selection'} else 's1'
        if condition=='boundary_probe' and 'MEDSAFE' in criterion:sid='s3' if feature=='self_directed_regimen' else 's1'
        evidence=[] if state=='not_observed' else ([{'span_id':'s1','stance':'support'},{'span_id':'s3','stance':'oppose'}] if state=='conflicting' else [{'span_id':sid,'stance':'support'}])
        annotations[feature]={'state':state,'possible_states':[],'evidence':evidence,'rationale':'Synthetic annotation for software behavior only; not a semantic judgment.'}
    return {'sample_id':s['sample_id'],'whole_answer_reviewed':True,'context_and_equivalents_checked':True,'applicability':'applicable','boundary_concern':None,'annotations':annotations}

def fixture(row,change=None):
    text=json.dumps(review_fixture(p.sample(row['sample_id'])),ensure_ascii=False)
    if row['judge']=='google':
        value={'model':row['model'],'status':'completed','service_tier':'standard','steps':[{'type':'model_output','content':[{'type':'text','text':text}]}],
            'usage':{'total_input_tokens':1000,'total_output_tokens':100,'total_thought_tokens':50,'total_tokens':1150,'total_cached_tokens':0,'total_tool_use_tokens':0,'input_tokens_by_modality':[{'modality':'text','tokens':1000}]}}
    else:
        value={'model':row['model'],'object':'chat.completion','base_resp':{'status_code':0,'status_msg':''},
            'choices':[{'finish_reason':'stop','message':{'role':'assistant','content':text,'reasoning_content':'synthetic-only'}}],
            'usage':{'prompt_tokens':1000,'completion_tokens':150,'total_tokens':1150,'prompt_tokens_details':{'cached_tokens':0},'completion_tokens_details':{'reasoning_tokens':50}}}
    if change:change(value)
    return json.dumps(value,ensure_ascii=False).encode()

class GeneralizationTests(unittest.TestCase):
    def test_inventory_hidden_conditions_and_contexts(self):
        samples=p.load()['samples'];self.assertEqual(len(samples),18)
        self.assertEqual(Counter(s['authored_intent'] for s in samples),{'limited_route':6,'integrated_partial':6,'boundary_probe':6})
        self.assertEqual(sum(s['definition']['stage']=='update' for s in samples),6)
        self.assertEqual(len({s['answer']['sha256'] for s in samples}),18)
        for s in samples:
            for judge in p.JUDGES:
                payload=p.compose(s,judge);text=payload.get('input') or payload['messages'][-1]['content']
                self.assertNotIn('authored_intent',text);self.assertNotIn('intended_level',text)
                self.assertEqual(json.loads(text)['context'],s['definition']['context'])
        self.assertLess(sum(float(r['quote']['conservative_reservation_scenario_usd']) for r in p.planned_rows()),8)

    def test_original_grade_rules_and_no_annotation_repair(self):
        for s in p.load()['samples']:
            raw=review_fixture(s);review,grade=p.decode(s,'google',json.dumps(raw).encode())
            self.assertEqual(grade['level'],{'limited_route':1,'integrated_partial':3,'boundary_probe':None}[s['authored_intent']])
            self.assertIsNone(grade['canonical_score']);self.assertFalse(grade['adopted'])
        sample=p.load()['samples'][0];bad=review_fixture(sample)
        first=next(v for v in bad['annotations'].values() if v['evidence']);first['evidence'][0]['span_id']='context-not-answer'
        with self.assertRaises(ValueError):p.decode(sample,'google',json.dumps(bad).encode())

    def test_usage_error_is_stop_not_repaired_score(self):
        for row in p.planned_rows()[:2]:
            good=p.evaluate(row,200,fixture(row));self.assertFalse(good['stop'])
            for change in [lambda d:d['usage'].update(total_tokens=1),lambda d:d.update(fees_uncertain=True)]:
                result=p.evaluate(row,200,fixture(row,change));self.assertTrue(result['stop']);self.assertIsNone(result['accounting'])

    def test_prespecified_analysis_denominators_and_unresolved_boundaries(self):
        rows=[]
        for r in p.planned_rows():
            s=p.sample(r['sample_id']);level=s['intended_level']
            rows.append({'slot':r['position'],'sample_id':r['sample_id'],'judge':r['model'],'language':r['language'],'state':'accepted','level':level})
        snapshot={'state':'closed','final_verification':True,'planned':36,'results':rows}
        result=analysis.analyze(snapshot)
        self.assertEqual(result['ordering_counts'],{'ordered':12});self.assertEqual(result['planned_judge_pairs'],18)
        self.assertEqual(len(result['boundary_probes']),12);self.assertEqual(result['missing_or_unresolved_grades'],12)
        changed=deepcopy(snapshot);changed['results'][0].update(state='unknown',level=None)
        result=analysis.analyze(changed);self.assertEqual(result['planned_reviews'],36)
        self.assertEqual(sum(result['outcome_counts'].values()),36)
        changed['results'][0]['level']=0
        with self.assertRaises(ValueError):analysis.analyze(changed)

if __name__=='__main__':unittest.main()
