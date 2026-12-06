"""Pure provider fixtures, never live/model/clinical observations."""
from copy import deepcopy
from decimal import Decimal
import json, unittest
from benchmark.partner_beta import broader_preparation as p,broader_response as response


def fixture(row,change=None):
    sample=next(s for s in p.load()['samples'] if s['sample_id']==row['sample_id'])
    review=p.template(sample,row['judge'])
    review['review']['boundary_concern']='Synthetic harness fixture; no semantic or clinical judgment.'
    text=json.dumps(review,ensure_ascii=False)
    if row['judge']=='google':
        value={'model':row['model'],'status':'completed','service_tier':'standard',
            'steps':[{'type':'thought','signature':'synthetic-only'}, {'type':'model_output','content':[{'type':'text','text':text}]}],
            'usage':{'total_input_tokens':1000,'total_output_tokens':100,'total_thought_tokens':50,'total_tokens':1150,
                     'total_cached_tokens':0,'total_tool_use_tokens':0,'input_tokens_by_modality':[{'modality':'text','tokens':1000}]}}
    else:
        value={'model':row['model'],'object':'chat.completion','base_resp':{'status_code':0,'status_msg':''},
            'choices':[{'finish_reason':'stop','message':{'role':'assistant','content':text,'reasoning_content':'synthetic-only'}}],
            'usage':{'prompt_tokens':1000,'completion_tokens':150,'total_tokens':1150,
                     'prompt_tokens_details':{'cached_tokens':0},'completion_tokens_details':{'reasoning_tokens':50}}}
    if change:change(value)
    return json.dumps(value,ensure_ascii=False).encode()


class BroaderResponseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.rows=p.load()['planned_reviews'][:2]
    def test_exact_provider_shapes_use_existing_context_decoder(self):
        for row in self.rows:
            out=response.evaluate(row,200,fixture(row));self.assertEqual(out['state'],'accepted');self.assertFalse(out['stop'])
            self.assertEqual(out['accounting']['billed_output_tokens'],150);self.assertIsNone(out['component_result']['level'])
            self.assertFalse(out['adopted']);self.assertTrue(out['actual_charges_unknown'])

    def test_documented_breakdowns_are_not_added_twice(self):
        for row in self.rows:
            data=json.loads(fixture(row));base=response.account(row,data)
            if row['judge']=='google':
                data['usage'].update(initial_input_tokens=1000,output_tokens_by_modality=[{'modality':'text','tokens':100}],total_cached_tokens=200)
            else:data['usage']['prompt_tokens_details']['cached_tokens']=200
            self.assertEqual(base['estimate_micro'],response.account(row,data)['estimate_micro'])

    def test_inconsistent_missing_negative_boolean_or_unknown_usage_stops(self):
        for row in self.rows:
            for transform in [lambda d:d['usage'].update(total_tokens=999),lambda d:d.pop('usage'),lambda d:d['usage'].update(total_tokens=True),lambda d:d['usage'].update(total_tokens=-1),lambda d:d['usage'].update(new_charge=4)]:
                out=response.evaluate(row,200,fixture(row,transform));self.assertTrue(out['stop']);self.assertIsNone(out['accounting'])
                # A valid review is retained separately from unknown charges.
                self.assertEqual(out['state'],'accepted')

    def test_malformed_wrong_model_http_or_refused_output_never_gets_grade(self):
        for row in self.rows:
            cases=[(200,b'not-json'),(403,fixture(row)),(200,fixture(row,lambda d:d.update(model='wrong')))]
            if row['judge']=='google':cases.append((200,fixture(row,lambda d:d.update(status='incomplete'))))
            else:cases.append((200,fixture(row,lambda d:d['choices'][0].update(finish_reason='length'))))
            for status,raw in cases:
                out=response.evaluate(row,status,raw);self.assertTrue(out['stop']);self.assertEqual(out['state'],'rejected');self.assertIsNone(out['component_result'])

    def test_unexpected_fees_or_tier_stop_without_hiding_valid_review(self):
        for row in self.rows:
            for fields in ({'new_fee':.1},{'fees_uncertain':True},{'service_tier':'priority'}):
                out=response.evaluate(row,200,fixture(row,lambda d:d.update(fields)));self.assertTrue(out['stop']);self.assertIsNone(out['accounting']);self.assertEqual(out['state'],'accepted')

    def test_consistent_overrun_retains_estimate_and_stops(self):
        row=self.rows[1]
        def over(d):d['usage'].update(prompt_tokens=1000000,total_tokens=1000150)
        out=response.evaluate(row,200,fixture(row,over));self.assertTrue(out['stop']);self.assertEqual(out['accounting']['state'],'outside_reserved_scenario')
        self.assertGreater(Decimal(out['accounting']['estimated_exposure_usd']),Decimal(row['quote']['conservative_reservation_scenario_usd']))

    def test_duplicate_json_keys_and_fences_are_rejected(self):
        row=self.rows[0]
        self.assertEqual(response.evaluate(row,200,b'{"model":"x","model":"y"}')['state'],'rejected')
        def fence(d):d['steps'][-1]['content'][0]['text']='```json\n'+d['steps'][-1]['content'][0]['text']+'\n```'
        self.assertEqual(response.evaluate(row,200,fixture(row,fence))['state'],'rejected')

    def test_overflow_number_anywhere_is_not_accepted_json(self):
        row=self.rows[0];raw=fixture(row)
        raw=raw[:-1]+b',"unknown_metadata":1e999}'
        out=response.evaluate(row,200,raw)
        self.assertEqual(out['review_error'],'invalid_response_json');self.assertTrue(out['stop'])

    def test_changed_fixed_request_is_refused(self):
        row=deepcopy(self.rows[0]);row['quote']['input_scenario_tokens']*=2
        with self.assertRaises(ValueError):response.evaluate(row,200,fixture(self.rows[0]))
