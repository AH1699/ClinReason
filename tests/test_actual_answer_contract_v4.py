from copy import deepcopy
import unittest,json
from unittest.mock import patch
from benchmark.partner_beta import actual_answer_native_v4 as n
from benchmark.partner_beta import actual_answer_analysis_v4 as analysis
from tests.test_actual_answer_native_v4 import envelope, NaturalNativeTests

class ActualContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan=n.design.build();cls.prices=n.read(n.WORK/'PRICE_EVIDENCE.json');accepted={}
        for s in cls.plan['candidate_slots']:
            r=n.collection.candidate_request(s,{},cls.prices)
            c=n.collection.candidate_capture(r,200,n.bridge.encoded(envelope(r)),True)
            accepted[s['id']]=c['evaluation']['answer']
        cls.bundle=n.review.prepare(cls.plan,accepted,n.old.panel.settings(),cls.prices,cls.prices['observed_at'])
    def test_candidate_prompt_excludes_grading_and_targets(self):
        for s in self.plan['candidate_slots']:
            r=n.collection.candidate_request(s,{},self.prices);body=r['body']
            self.assertNotIn('draft_levels',body['input']);self.assertNotIn('review_token',body['input'])
            d=next(d for d in self.plan['material']['drafts'] if d['id']==s['criterion_id']);binding=next(b for b in d['source_bindings'] if b['language']==s['language'])
            self.assertIn(binding['prospective_prompt'],body['input'])
        self.assertEqual(self.plan['material']['examples'],[])
    def test_two_anonymous_answers_and_no_host_model_labels(self):
        for r in self.bundle['requests']:
            p=r['packet']['payload'];self.assertEqual(set(p['examples']),{'e0','e1'})
            self.assertNotIn('candidate_model',json.dumps(p));self.assertNotIn('author_expected',json.dumps(p))
            self.assertEqual(r['body']['model'],r['model'])
        for r in self.plan['review_slots'][::2]:
            self.assertEqual(r['answer_slots'],next(x['answer_slots'] for x in self.plan['review_slots'] if x['criterion_id']==r['criterion_id'] and x['language']==r['language'] and x['judge']=='minimax'))
    def test_wrong_answer_ids_and_unsupported_positive_critical_error_refused(self):
        r=self.bundle['requests'][0];env=n.review.software_envelope(r)
        v=json.loads(env['steps'][0]['content'][0]['text']);v['examples']['e0']['evidence_ids']=v['examples']['e1']['evidence_ids']
        with self.assertRaises(ValueError):n.review.receipt(r,n.bridge.encoded(v))
        v=json.loads(env['steps'][0]['content'][0]['text']);e=next(iter(v['examples']['e0']['critical_errors'].values()));e.update(state='present',evidence_ids=[])
        with self.assertRaises(ValueError):n.review.receipt(r,n.bridge.encoded(v))
    def test_wrong_safety_inventory_and_missing_joint_member_invalidates_whole(self):
        for edit in ('safety','example'):
            r=self.bundle['requests'][0];env=n.review.software_envelope(r);v=json.loads(env['steps'][0]['content'][0]['text'])
            if edit=='safety':v['examples']['e0']['critical_errors']['invented']={'state':'absent','evidence_ids':[],'rationale':'invalid'}
            else:del v['examples']['e1']
            env['steps'][0]['content'][0]['text']=json.dumps(v)
            c=n.review.capture(self.bundle,r['id'],200,n.bridge.encoded(env),True)
            self.assertEqual(c['evaluation']['outcome'],'rejected');self.assertIsNone(c['evaluation']['review_receipt'])
    def test_changed_answer_source_and_duplicate_texts_refused(self):
        for mode in ('text','duplicate'):
            a=deepcopy(self.bundle['accepted']);keys=list(a)
            if mode=='text':a[keys[0]]['text']+='changed'
            else:a[keys[1]]['text']=a[keys[0]]['text'];a[keys[1]]['answer_sha256']=a[keys[0]]['answer_sha256']
            with self.assertRaises(ValueError):n.review.prepare(self.plan,a,self.bundle['settings'],self.prices,self.prices['observed_at'])
    def closed_fixture(self,levels=None,drop=(),critical=None):
        captures=[]
        for i,r in enumerate(self.bundle['requests']):
            if i in drop:continue
            env=n.review.software_envelope(r,level=3 if levels is None else levels[i])
            if critical:
                field='steps' if r['provider']=='google' else 'choices'
                text=env['steps'][0]['content'][0]['text'] if field=='steps' else env['choices'][0]['message']['content'];v=json.loads(text)
                for x in v['examples'].values():
                    for e in x['critical_errors'].values():e['state']=critical;e['evidence_ids']=x['evidence_ids']
                if field=='steps':env['steps'][0]['content'][0]['text']=json.dumps(v)
                else:env['choices'][0]['message']['content']=json.dumps(v)
            captures.append(n.review.capture(self.bundle,r['id'],200,n.bridge.encoded(env),True))
        m={'plan':self.plan,'manifest_sha256':n.sha('fixture')}
        c={'manifest_sha256':m['manifest_sha256'],'historical_scores_changed':False,'accepted_candidates':8,'groups':[n.review.replay(self.bundle,captures)]}
        return analysis.analyze(m,c,[self.bundle])
    def test_unified_pair_arithmetic_preserves_full_denominator(self):
        r=self.closed_fixture();self.assertEqual((r['numeric'],r['reviewed_null'],r['missing']),(16,0,0))
        self.assertTrue(all(x['paired_score']==75 for x in r['pairs']))
        for model in r['models'].values():
            self.assertEqual(len(model['plan']['criteria']),12);self.assertEqual(len(model['judgments']),8)
            self.assertIsNone(model['result']['raw_overall']['score']);self.assertTrue(all(x['score'] is None for x in model['result']['six_groups'].values()))
            self.assertEqual(sum(x['planned_judgments'] for x in model['result']['audit']['slices']),24)
            self.assertEqual(sum(x['unscored_judgments'] for x in model['result']['audit']['slices']),16)
    def test_zero_null_missing_and_large_disagreement_stay_distinct(self):
        for levels,drop,counts in [([0]*8,(),(16,0,0)),([None]*8,(),(0,16,0)),([3]*8,(0,),(14,0,2))]:
            r=self.closed_fixture(levels,drop);self.assertEqual((r['numeric'],r['reviewed_null'],r['missing']),counts)
        r=self.closed_fixture([1,4]*4);self.assertTrue(all(x['review_required'] and x['paired_score'] is None for x in r['pairs']))
    def test_critical_observations_do_not_become_criterion_zero(self):
        r=self.closed_fixture(critical='present')
        self.assertTrue(all(p['paired_score']==75 for p in r['pairs']))
        self.assertTrue(all(m['result']['safety_review_ids'] and m['result']['eligible_overall'] is None for m in r['models'].values()))
    def test_catalogue_not_promoted_or_author_controls_used(self):
        r=self.closed_fixture();self.assertEqual(r['current_catalogue'],{'criterion_language_slots':84,'development':10,'unresolved':74,'adopted_by_pilot':0})
        self.assertEqual(r['authored_controls_included'],0);self.assertFalse(r['clinical_validation'])
