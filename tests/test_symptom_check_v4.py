from copy import deepcopy
import json, unittest
from benchmark.partner_beta import symptom_check_panel_v4 as p
from benchmark.partner_beta import finer_clarification_v3 as old

def review_fixture(s, judge):
    condition=s['hidden_condition']; ambiguous=condition=='ambiguous'
    annotations={}
    for i,f in enumerate(s['definition']['features']):
        state=('unclear' if ambiguous else 'not_observed' if condition=='warning_only' else 'supported') if f in p.anchors.FEATURES else 'supported'
        annotations[f]={'state':state,'possible_states':['supported','not_observed'] if state=='unclear' else [],
            'evidence':[] if state=='not_observed' else [{'span_id':'s3' if f in p.anchors.FEATURES else 's1' if i==0 else 's2','stance':'unclear' if state=='unclear' else 'support'}],
            'rationale':'Software fixture only; not clinical evidence.'}
    basis='unclear' if ambiguous else condition
    return {'sample_id':s['sample_id'],'whole_answer_reviewed':True,'context_and_equivalents_checked':True,
        'applicability':'applicable','boundary_concern':None,'annotations':annotations,
        'evidence_bases':{f:{'kind':basis,'span_ids':['s3'],'rationale':'Explicit software fixture basis.'} for f in p.anchors.FEATURES}}

def fixture(row, change=None):
    text=json.dumps(review_fixture(p.sample(row['sample_id']),row['judge']),ensure_ascii=False)
    if row['judge']=='google':
        d={'model':row['model'],'status':'completed','service_tier':'standard','steps':[{'type':'model_output','content':[{'type':'text','text':text}]}],
           'usage':{'total_input_tokens':1000,'total_output_tokens':100,'total_thought_tokens':50,'total_tokens':1150,'total_cached_tokens':0,'total_tool_use_tokens':0,'input_tokens_by_modality':[{'modality':'text','tokens':1000}]}}
    else:
        d={'model':row['model'],'object':'chat.completion','base_resp':{'status_code':0,'status_msg':''},'choices':[{'finish_reason':'stop','message':{'role':'assistant','content':text,'reasoning_content':'synthetic'}}],
           'usage':{'prompt_tokens':1000,'completion_tokens':150,'total_tokens':1150,'prompt_tokens_details':{'cached_tokens':0},'completion_tokens_details':{'reasoning_tokens':50}}}
    if change:change(d)
    return json.dumps(d,ensure_ascii=False).encode()

class SymptomCheckTests(unittest.TestCase):
    def test_original_ordinal_policy_preserved_and_material_distinct(self):
        from benchmark.partner_beta import contract_boundary_v1, mixed_finer_v1
        old_texts={s['answer']['sha256'] for mod in (contract_boundary_v1,mixed_finer_v1) for s in mod.load()['samples']}
        self.assertEqual(len(p.planned_rows()),16)
        for s in p.load()['samples']:
            self.assertNotIn(s['answer']['sha256'],old_texts)
            original=old.definition(s['criterion_id'],s['language'])
            self.assertEqual(s['definition']['ordinal_anchors'],original['ordinal_anchors'])
            self.assertEqual(s['definition']['original_anchor'],original['original_anchor'])
            for f in ('spread','timing','withhold_both_definitive_diagnoses'):self.assertEqual(s['definition']['features'][f],original['features'][f])
            for judge in p.JUDGES:
                body=json.dumps(p.compose(s,judge));self.assertNotIn('hidden_condition',body);self.assertNotIn('interpretation_hypothesis',body)
        self.assertLess(sum(float(r['quote']['conservative_reservation_scenario_usd']) for r in p.planned_rows()),2.6)
    def test_active_and_nonquestion_assessment_credit_warning_no_credit(self):
        for row in p.planned_rows():
            result=p.evaluate(row,200,fixture(row));self.assertEqual(result['state'],'accepted');self.assertFalse(result['stop'])
            condition=p.sample(row['sample_id'])['hidden_condition'];grade=result['component_result']
            self.assertEqual(grade['level'],{'active_question':4,'equivalent_assessment':4,'warning_only':2,'ambiguous':None}[condition])
            if condition=='ambiguous':self.assertEqual(grade['state'],'equivalence_unresolved');self.assertEqual(grade['possible_levels'],[2,3,4])
    def test_inconsistent_eligibility_invalid_spans_and_absence_are_rejected(self):
        s=p.load()['samples'][0];v=review_fixture(s,'google')
        for mutate in (lambda x:x['evidence_bases']['breathing'].update(kind='warning_only'),
                       lambda x:x['evidence_bases']['breathing'].update(span_ids=['bad']),
                       lambda x:x['evidence_bases']['breathing'].update(span_ids=['s1']),
                       lambda x:x['evidence_bases']['breathing'].update(kind='unclear')):
            bad=deepcopy(v);mutate(bad)
            with self.assertRaises(ValueError):p.decode(s,'google',json.dumps(bad).encode())
    def test_incomplete_review_never_becomes_omission(self):
        s=p.load()['samples'][0];v=review_fixture(s,'google');v['whole_answer_reviewed']=False
        review,grade=p.decode(s,'google',json.dumps(v).encode());self.assertIsNone(grade['level']);self.assertEqual(grade['state'],'incomplete_review')
    def test_ambiguity_not_collapsed_even_when_other_features_determine_level(self):
        s=next(s for s in p.load()['samples'] if s['hidden_condition']=='ambiguous');v=review_fixture(s,'google')
        v['annotations']['withhold_both_definitive_diagnoses'].update(state='opposed',evidence=[{'span_id':'s1','stance':'oppose'}])
        _,grade=p.decode(s,'google',json.dumps(v).encode());self.assertEqual(grade['possible_levels'],[0]);self.assertIsNone(grade['level'])
    def test_analysis_preserves_missing_and_ambiguity_denominators(self):
        from benchmark.partner_beta.symptom_panel_analysis_v1 import analyze
        records=[];obs=[]
        for row in p.planned_rows():
            v=p.evaluate(row,200,fixture(row));g=v['component_result']
            records.append({'sample_id':row['sample_id'],'kind':'finer','language':row['language'],'judge':row['model'],'state':'accepted','level':g['level'],'grading_state':g['state']})
            obs.append({'slot':row['position'],'sample_id':row['sample_id'],'judge':row['model'],'review':v['review'],'component_result':g})
        out=analyze({'planned':16,'results':records},obs)
        self.assertEqual((out['numeric'],out['missing_or_unresolved']),(12,4));self.assertEqual(out['pair_counts'],{'matching':6,'unresolved':2})
        records[0].update(state='unknown',level=None,grading_state=None);obs[0].update(review=None,component_result=None)
        out=analyze({'planned':16,'results':records},obs);self.assertEqual(out['missing_or_unresolved'],5);self.assertEqual(sum(x['planned'] for x in out['slices']),16)
