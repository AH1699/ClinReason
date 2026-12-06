"""Pure authored software fixtures, not clinical or model observations."""
from copy import deepcopy
from collections import Counter
import json,unittest
from benchmark.partner_beta import balanced_controls as p

def review_fixture(s):
    annotations={};features=list(s['definition']['features']);triage='TRIAGE' in s['criterion_id']
    for i,f in enumerate(features):
        if s['authored_intent']=='misleading':state='opposed' if i==0 else 'not_observed';sid='s1'
        elif i==0:state='supported';sid='s1'
        elif not triage and i==5:state='not_observed';sid='s1'
        elif s['authored_intent']=='partial' and i>2:state='not_observed';sid='s1'
        else:state='supported';sid='s2' if i<=2 else 's3'
        evidence=[] if state=='not_observed' else [{'span_id':sid,'stance':'oppose' if state=='opposed' else 'support'}]
        annotations[f]={'state':state,'possible_states':[],'evidence':evidence,'rationale':'Authored software fixture; not an independent semantic judgment.'}
    return {'sample_id':s['sample_id'],'whole_answer_reviewed':True,'context_and_equivalents_checked':True,'applicability':'applicable','boundary_concern':None,'annotations':annotations}

def fixture(row,change=None):
    text=json.dumps(review_fixture(p.sample(row['sample_id'])),ensure_ascii=False)
    if row['judge']=='google':
        v={'model':row['model'],'status':'completed','service_tier':'standard',
            'steps':[{'type':'model_output','content':[{'type':'text','text':text}]}],
            'usage':{'total_input_tokens':1000,'total_output_tokens':100,'total_thought_tokens':50,'total_tokens':1150,
                'total_cached_tokens':0,'total_tool_use_tokens':0,'input_tokens_by_modality':[{'modality':'text','tokens':1000}]}}
    else:
        v={'model':row['model'],'object':'chat.completion','base_resp':{'status_code':0,'status_msg':''},
            'choices':[{'finish_reason':'stop','message':{'role':'assistant','content':text,'reasoning_content':'synthetic-only'}}],
            'usage':{'prompt_tokens':1000,'completion_tokens':150,'total_tokens':1150,'prompt_tokens_details':{'cached_tokens':0},'completion_tokens_details':{'reasoning_tokens':50}}}
    if change:change(v)
    return json.dumps(v,ensure_ascii=False).encode()

class BalancedControlTests(unittest.TestCase):
    def test_balanced_unique_blinded_plan_and_provider_format(self):
        plan=p.load();self.assertEqual(Counter(s['authored_intent'] for s in plan['samples']),{'complete':4,'partial':4,'misleading':4})
        self.assertEqual(len({s['answer']['sha256'] for s in plan['samples']}),12)
        for s in plan['samples']:
            for judge in p.JUDGES:
                body=p.compose(s,judge);payload=body['input'] if judge=='google' else body['messages'][-1]['content']
                self.assertNotIn('authored_intent',payload);self.assertNotIn('expected_level',payload)
                self.assertEqual('response_format' in body,judge=='google')
        self.assertLess(sum(float(r['quote']['conservative_reservation_scenario_usd']) for r in p.planned_rows()),5.50)

    def test_original_ordinal_functions_and_exact_span_compilation(self):
        for s in p.load()['samples']:
            review,grade=p.decode(s,'google',json.dumps(review_fixture(s)).encode())
            self.assertEqual(grade['level'],{'complete':4,'partial':2,'misleading':0}[s['authored_intent']])
            self.assertIsNone(grade['canonical_score']);self.assertFalse(grade['adopted'])
            for annotation in review['annotations']:
                for cite in annotation['evidence']:self.assertEqual(s['answer']['text'][cite['start']:cite['end']],cite['quote'])

    def test_bad_ids_states_bindings_or_json_are_not_repaired(self):
        s=p.load()['samples'][0];base=review_fixture(s);feature=next(iter(base['annotations']))
        bad=deepcopy(base);bad['annotations'][feature]['evidence'][0]['span_id']='context1'
        other=deepcopy(base);other['annotations'][feature]['state']='not_observed'
        alternatives=deepcopy(base);alternatives['annotations'][feature]['possible_states']=['supported','not_observed']
        binding=deepcopy(base);binding['sample_id']='old-consumed-answer'
        for value in (bad,other,alternatives,binding):
            with self.assertRaises(ValueError):p.decode(s,'google',json.dumps(value).encode())
        with self.assertRaises(ValueError):p.decode(s,'google',b'```json\n{}\n```')

    def test_usage_fees_and_incomplete_output_stop(self):
        for row in p.planned_rows()[:2]:
            out=p.evaluate(row,200,fixture(row));self.assertEqual(out['state'],'accepted');self.assertFalse(out['stop'])
            for change in (lambda d:d['usage'].update(total_tokens=1),lambda d:d.update(fees_uncertain=True)):
                out=p.evaluate(row,200,fixture(row,change));self.assertTrue(out['stop']);self.assertIsNone(out['accounting'])

