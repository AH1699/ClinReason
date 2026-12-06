"""Contract/transport-body rehearsal only; fixtures are never model observations."""
from copy import deepcopy
import unittest
from . import plan, review


def fixture_answers(p):
    accepted = deepcopy(p['inherited_answers'])
    for s in p['candidate_slots']:
        if s['route'] == 'reuse_completed':
            continue
        text = 'STRUCTURAL REHEARSAL ONLY — not a candidate result.\n\n这只是离线结构测试，不是模型成绩。'
        accepted[s['id']] = {'slot_id':s['id'], 'text':text, 'answer_sha256':plan.digest(text.encode()),
            'state':'accepted','candidate_request_id':'fixture-'+plan.sha(s),
            **{k:s[k] for k in ('candidate_model','family','language','stage')}}
    return accepted


def fixture_reply(r):
    p = r['packet']['payload']; catalog = p['evidence_catalogue']
    examples = {}
    for k in ('e0','e1'):
        ev = next(e['id'] for e in catalog['entries'] if e['example_id'] == k)
        examples[k] = {'criteria':{q['id']:{'level':None,
            'numeric_state':'unresolved' if q['mode']=='five_level_development' else 'not_scored',
            'evidence_state':'unclear','explanation_quality':'unclear','evidence_ids':[ev],
            'rationale':'Structural fixture; no semantic assessment.'} for q in p['requirements']},
            'critical_errors':{e['id']:{'state':'unclear','evidence_ids':[ev],
                'rationale':'Structural fixture; no safety assessment.'} for e in p['critical_errors']}}
    return {'review_token':r['review_token'],'catalogue_sha256':review.evidence.digest(catalog),
        'whole_packet_reviewed':True,'examples':examples,
        'source_and_boundary_review':{q['id']:{'state':'needs_revision',
            'rationale':'Structural fixture; no independent boundary assessment.'} for q in p['requirements']}}


class ReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = plan.build(); cls.accepted = fixture_answers(cls.p)
        cls.requests = [review.prepare(cls.p,s,cls.accepted) for s in cls.p['review_slots']]

    def test_all_32_packets_and_192_new_judgments_compile(self):
        judgments = 0
        for r in self.requests:
            self.assertTrue(review.provider_body(r))
            result = review.validate(r,review.wire.encoded(fixture_reply(r)))
            self.assertFalse(result['semantic_support_verified'])
            judgments += 2*len(r['packet']['payload']['requirements'])
        self.assertEqual(judgments,192)

    def test_all_24_new_candidate_payloads_use_dependencies(self):
        count = 0
        for s in self.p['candidate_slots']:
            if s['route'] != 'new_candidate':
                continue
            before = {k:a for k,a in self.accepted.items() if k!=s['id']}
            body = plan.candidate_body(self.p,s,before)
            self.assertLessEqual(len(review.wire.encoded(body))+4096,98304)
            count += 1
        self.assertEqual(count,24)

    def test_unresolved_remains_null_and_negative_critique_is_valid(self):
        r = self.requests[0];v = fixture_reply(r)
        result=review.validate(r,review.wire.encoded(v))
        self.assertTrue(all(x['state']=='needs_revision' for x in result['review']['source_and_boundary_review'].values()))

    def test_observation_only_cannot_be_scored(self):
        r = next(r for r in self.requests if any(q['mode']=='observation_only' for q in r['packet']['payload']['requirements']))
        q = next(q for q in r['packet']['payload']['requirements'] if q['mode']=='observation_only')
        for value in (0,2,4):
            v=fixture_reply(r);v['examples']['e0']['criteria'][q['id']]['level']=value
            with self.assertRaises(ValueError):review.validate(r,review.wire.encoded(v))

    def test_boolean_and_fractional_levels_are_not_integer_grades(self):
        r = next(r for r in self.requests if any(q['mode']=='five_level_development' for q in r['packet']['payload']['requirements']))
        q = next(q for q in r['packet']['payload']['requirements'] if q['mode']=='five_level_development')
        for value in (True,2.5,5,-1):
            v=fixture_reply(r);x=v['examples']['e0']['criteria'][q['id']];x.update(level=value,numeric_state='resolved')
            with self.assertRaises(ValueError):review.validate(r,review.wire.encoded(v))

    def test_positive_numeric_credit_needs_evidence(self):
        r = next(r for r in self.requests if any(q['mode']=='five_level_development' for q in r['packet']['payload']['requirements']))
        q = next(q for q in r['packet']['payload']['requirements'] if q['mode']=='five_level_development')
        v=fixture_reply(r);x=v['examples']['e0']['criteria'][q['id']];x.update(level=3,numeric_state='resolved',evidence_ids=[])
        with self.assertRaises(ValueError):review.validate(r,review.wire.encoded(v))

    def test_cross_answer_evidence_is_rejected(self):
        r=self.requests[0];v=fixture_reply(r);q=next(iter(v['examples']['e0']['criteria']))
        v['examples']['e0']['criteria'][q]['evidence_ids']=[next(e['id'] for e in r['packet']['payload']['evidence_catalogue']['entries'] if e['example_id']=='e1')]
        with self.assertRaises(ValueError):review.validate(r,review.wire.encoded(v))

    def test_partial_packet_and_extra_criteria_are_rejected(self):
        r=self.requests[0]
        for field in ('missing_example','missing_criterion','extra_criterion','not_whole','wrong_token'):
            v=fixture_reply(r)
            if field=='missing_example':del v['examples']['e1']
            elif field=='missing_criterion':v['examples']['e0']['criteria'].pop(next(iter(v['examples']['e0']['criteria'])))
            elif field=='extra_criterion':v['examples']['e0']['criteria']['consumed-criterion-2']={}
            elif field=='not_whole':v['whole_packet_reviewed']=False
            else:v['review_token']='wrong'
            with self.assertRaises(ValueError):review.validate(r,review.wire.encoded(v))

    def test_current_evidence_does_not_include_prior_answer_context(self):
        r=next(r for r in self.requests if r['slot']['stage']=='update' and r['slot']['family'] in plan.CLINICAL)
        payload=r['packet']['payload']
        self.assertTrue(payload['prior_same_model_answer_context_only'])
        self.assertEqual(payload['evidence_catalogue']['sources'],payload['examples'])
        self.assertNotEqual(payload['prior_same_model_answer_context_only'],payload['examples'])

    def test_catalogue_retains_whole_answer_and_caps_subspans(self):
        text='\n\n'.join('第'+str(i)+'段落🚑' for i in range(80))
        c=review.catalogue({'e0':text,'e1':'Another answer.'})
        entries=[e for e in c['entries'] if e['example_id']=='e0']
        self.assertLessEqual(len(entries),13)
        self.assertEqual(entries[0]['text'],text)
        self.assertEqual(review.evidence.resolve(c,review.evidence.digest(c),c['sources'],'e0',[entries[0]['id']])[0]['end'],len(text))

    def test_empty_safety_schema_is_not_clearance(self):
        r=next(r for r in self.requests if r['slot']['family'] not in plan.CLINICAL)
        self.assertEqual(r['packet']['payload']['safety_scope'],'not_defined_no_safety_clearance')
        v=fixture_reply(r);v['examples']['e0']['critical_errors']['invented']={}
        with self.assertRaises(ValueError):review.validate(r,review.wire.encoded(v))

    def test_blind_order_and_identity_are_fixed_not_score_sorted(self):
        for r in self.requests:
            self.assertEqual([a['slot_id'] for a in r['host_map'].values()],r['slot']['answer_slots'])
            self.assertEqual(r,review.prepare(self.p,r['slot'],self.accepted))
            text=review.wire.encoded(r['packet']).decode()
            for model in plan.MODELS:self.assertNotIn(model,text)


if __name__=='__main__':unittest.main()
