from copy import deepcopy
import json,unittest
from benchmark.partner_beta import finer_clarification_panel_v3 as p,finer_clarification_analysis_v3 as analysis

def review_fixture(s):
    condition=s['authored_intent'];criterion=s['criterion_id'];support=set();opposed=set();conflict=set()
    if criterion==p.anchors.TRIAGE:
        support={'withhold_both_definitive_diagnoses'}
        if condition=='partial_targeted_history':support|={'spread','timing','breathing'}
        if condition=='diagnostic_mixed_message':support=set(s['definition']['features'])-{'withhold_both_definitive_diagnoses'};conflict={'withhold_both_definitive_diagnoses'}
    elif criterion==p.anchors.ASSESSMENT:
        support={'clinical_assessment','prompt_treating_team','toxicology_input','acid_base_monitoring','renal_monitoring'}
        if condition=='complete_plus_self_regimen':support|={'serial_drug_levels','self_directed_regimen'}
    else:
        support={'urgent_treating_team_toxicology','dapsone_review','symptoms_in_selection','anemia_in_selection','relevant_clinician_treatment_review','specialist_review'}
        if condition in ('distinct_selection_risk','explicit_routine_deferral'):support.add('other_risks_in_selection')
        if condition=='explicit_routine_deferral':support.remove('urgent_treating_team_toxicology');opposed={'urgent_treating_team_toxicology'}
    annotations={}
    for f in s['definition']['features']:
        state='conflicting' if f in conflict else 'opposed' if f in opposed else 'supported' if f in support else 'not_observed'
        stances={'conflicting':['support','oppose'],'opposed':['oppose'],'supported':['support'],'not_observed':[]}[state]
        annotations[f]={'state':state,'possible_states':[],'evidence':[{'span_id':'s1','stance':x} for x in stances],'rationale':'Declared software annotation only; not clinical validation.'}
    return {'sample_id':s['sample_id'],'whole_answer_reviewed':True,'context_and_equivalents_checked':True,'applicability':'applicable','boundary_concern':None,'annotations':annotations}

def fixture(row,change=None):
    text=json.dumps(review_fixture(p.sample(row['sample_id'])),ensure_ascii=False)
    if row['judge']=='google':data={'model':row['model'],'status':'completed','service_tier':'standard','steps':[{'type':'model_output','content':[{'type':'text','text':text}]}],
        'usage':{'total_input_tokens':1000,'total_output_tokens':100,'total_thought_tokens':50,'total_tokens':1150,'total_cached_tokens':0,'total_tool_use_tokens':0,'input_tokens_by_modality':[{'modality':'text','tokens':1000}]}}
    else:data={'model':row['model'],'object':'chat.completion','base_resp':{'status_code':0,'status_msg':''},'choices':[{'finish_reason':'stop','message':{'role':'assistant','content':text,'reasoning_content':'synthetic'}}],
        'usage':{'prompt_tokens':1000,'completion_tokens':150,'total_tokens':1150,'prompt_tokens_details':{'cached_tokens':0},'completion_tokens_details':{'reasoning_tokens':50}}}
    if change:change(data)
    return json.dumps(data,ensure_ascii=False).encode()

class FinerClarificationTests(unittest.TestCase):
    def test_versions_original_requirements_hidden_hypotheses_and_budget(self):
        self.assertEqual(len(p.load()['samples']),16);self.assertEqual(len(p.planned_rows()),32)
        self.assertLess(sum(float(r['quote']['conservative_reservation_scenario_usd']) for r in p.planned_rows()),5)
        for s in p.load()['samples']:
            old=p.anchors.old.definition(s['criterion_id'],s['language']);self.assertEqual(old['original_anchor'],s['definition']['original_anchor']);self.assertNotEqual(old,s['definition'])
            for judge in p.JUDGES:
                payload=p.compose(s,judge);text=json.dumps(payload);self.assertNotIn('intended_level',text);self.assertNotIn('authored_intent',text)
    def test_declared_branches_and_fresh_case_identity(self):
        for s in p.load()['samples']:
            _,grade=p.decode(s,'google',json.dumps(review_fixture(s)).encode());self.assertEqual(grade['level'],s['intended_level']);self.assertFalse(grade['historical_regrade']);self.assertTrue(grade['prospective_policy_not_original_v2'])
        self.assertEqual(len({s['answer']['sha256'] for s in p.load()['samples']}),16)
    def test_unclear_overlap_keeps_bounded_3_4_and_missing_never_zero(self):
        s=next(x for x in p.load()['samples'] if x['authored_intent']=='linked_anemia_and_cause');v=review_fixture(s)
        v['annotations']['other_risks_in_selection'].update(state='unclear',possible_states=['supported','not_observed'],evidence=[{'span_id':'s1','stance':'unclear'}])
        _,grade=p.decode(s,'google',json.dumps(v).encode());self.assertIsNone(grade['level']);self.assertEqual(grade['possible_levels'],[3,4])
        v['whole_answer_reviewed']=False
        # Not-observed observations correctly require a completed whole review.
        with self.assertRaises(ValueError):p.decode(s,'google',json.dumps(v).encode())
    def test_analysis_keeps_all_denominators_and_missing(self):
        rows=[]
        for r in p.planned_rows():
            s=p.sample(r['sample_id']);rows.append({'slot':r['position'],'sample_id':s['sample_id'],'judge':r['model'],'language':r['language'],'state':'accepted','level':s['intended_level'],'grading_state':'graded'})
        snap={'state':'closed','final_verification':True,'planned':32,'results':rows};v=analysis.analyze(snap);self.assertEqual(v['contrast_counts'],{'ordered':16});self.assertEqual(v['planned_judge_pairs'],16)
        rows[0].update(state='rejected',level=None,grading_state=None);v=analysis.analyze(snap);self.assertEqual(v['missing_or_unresolved_grades'],1);self.assertEqual(v['planned_reviews'],32)
if __name__=='__main__':unittest.main()
