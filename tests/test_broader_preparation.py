"""Portable behavior tests. No saved answer is semantically graded here."""
from copy import deepcopy
from decimal import Decimal
import json
import unittest
from unittest.mock import patch
from benchmark.partner_beta import broader_preparation as p


class BroaderPreparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.panel=p.load()

    def fixture(self,sample,judge='google'):
        value=p.template(sample,judge);r=value['review']
        r.update(whole_answer_reviewed=True,context_and_equivalents_checked=True,applicability='applicable')
        for a in r['annotations'].values():
            a.update(state='not_observed',rationale='Authored software test annotation only; not a semantic judgment.')
        return value

    def raw(self,value):return json.dumps(value,ensure_ascii=False).encode()

    def test_fixed_scope_and_balanced_planned_denominators(self):
        v=p.report();self.assertEqual((v['saved_answers'],v['planned_reviews']),(12,24))
        self.assertEqual((v['frozen_context_matches'],v['authentic_update_contexts_recovered']),(4,8))
        self.assertEqual([r['planned'] for r in v['slices']],[6]*4)
        self.assertEqual(v['missing_levels'],24);self.assertEqual(v['not_dispatched'],24)
        self.assertEqual(v['accepted']+v['rejected']+v['unknown'],0)
        self.assertIsNone(v['category_scores']);self.assertIsNone(v['canonical_score'])

    def test_context_restores_own_prior_answer_without_changing_user_turns(self):
        for s in self.panel['samples']:
            d=s['baseline_definition'];expected=[r for r in d['context'] if r['role']=='user']
            self.assertEqual([r for r in s['context'] if r['role']=='user'],expected)
            if s['stage']=='update':
                self.assertNotEqual(s['context'][1],d['context'][1]);self.assertTrue(s['parent_answer_verified'])
                altered=deepcopy(s);altered['context']=d['context'];altered['context_sha256']=p.sha(d['context'])
                with self.assertRaisesRegex(ValueError,'exact prepared'):p.compose(altered,'google')

    def test_rehashed_wrong_parent_answer_stage_or_language_is_rejected(self):
        for field,value in [('language','en-US'),('parent_record','other'),('criterion_id',p.anchors.ASSESSMENT)]:
            s=deepcopy(self.panel['samples'][4]);s[field]=value
            with self.assertRaises(ValueError):p.validate_sample(s)
        s=deepcopy(self.panel['samples'][4]);s['context'][1]['content']+=' changed';s['context_sha256']=p.sha(s['context'])
        with self.assertRaises(ValueError):p.validate_sample(s)

    def test_payloads_are_fixed_distinct_and_have_no_candidate_grade_leak(self):
        rows=self.panel['planned_reviews'];bodies=[]
        for r in rows:
            s=next(s for s in self.panel['samples'] if s['sample_id']==r['sample_id']);body=p.compose(s,r['judge'])
            self.assertEqual(p.sha(body),r['payload_sha256']);bodies.append(r['payload_sha256'])
            content=json.loads(body['input'] if 'input' in body else body['messages'][1]['content'])
            self.assertEqual(content['context'],s['context']);self.assertEqual(content['target_answer'],s['answer'])
            self.assertNotIn('candidate_model',content);self.assertNotIn('historical_grade',content)
        self.assertEqual(len(set(bodies)),24)

    def test_boundaries_missing_components_and_unreviewed_remain_null(self):
        s=self.panel['samples'][0];v=p.template(s,'google')
        r=p.evaluate_review(s['sample_id'],'google',self.raw(v));self.assertEqual(r['state'],'incomplete_review');self.assertIsNone(r['level'])
        v=self.fixture(s);v['review']['boundary_concern']='Unordered behavior, do not force an anchor.'
        r=p.evaluate_review(s['sample_id'],'google',self.raw(v));self.assertEqual(r['state'],'anchor_boundary_unresolved');self.assertIsNone(r['level'])
        v=self.fixture(s);next(iter(v['review']['annotations'].values()))['state']='not_reviewed'
        r=p.evaluate_review(s['sample_id'],'google',self.raw(v));self.assertEqual(r['state'],'missing_component_review')

    def test_reviewer_and_conversation_bindings_cannot_be_swapped(self):
        s=self.panel['samples'][4];v=self.fixture(s)
        for key in ('answer_sha256','context_sha256','baseline_definition_sha256','reviewer_id'):
            bad=deepcopy(v);bad['binding'][key]='wrong'
            with self.assertRaisesRegex(ValueError,'binding'):p.decode(s,'google',self.raw(bad))
        with self.assertRaisesRegex(ValueError,'binding'):p.decode(s,'minimax',self.raw(v))

    def test_parent_only_quote_is_not_target_answer_evidence(self):
        s=self.panel['samples'][4];v=self.fixture(s)
        parent=s['context'][1]['content'];quote=next(parent[i:i+60] for i in range(0,len(parent)-60) if parent[i:i+60] not in s['answer']['text'])
        row=next(iter(v['review']['annotations'].values()));row.update(state='supported',evidence=[{'quote':quote,'occurrence':0,'stance':'support'}])
        with self.assertRaisesRegex(ValueError,'not found'):p.decode(s,'google',self.raw(v))

    def test_existing_ordinal_functions_are_reused_without_new_points(self):
        for s in self.panel['samples']:
            v=self.fixture(s);got=p.evaluate_review(s['sample_id'],'google',self.raw(v))
            c=s['criterion_id'];features=list(s['baseline_definition']['features'])
            if c in p.anchors.v1.CRITERIA:want=p.anchors.v1._anchor_level(c,'not_observed',0)
            else:want,_=p.anchors._level(c,dict.fromkeys(features,'not_observed'))
            self.assertEqual(got['level'],want);self.assertFalse(got['adopted']);self.assertIsNone(got['canonical_score'])

    def test_unclear_retains_possible_levels_without_midpoint(self):
        s=self.panel['samples'][4];v=self.fixture(s);a=next(iter(v['review']['annotations'].values()))
        quote=s['answer']['text'][:20]
        a.update(state='unclear',possible_states=['supported','not_observed'],evidence=[{'quote':quote,'occurrence':0,'stance':'unclear'}])
        r=p.evaluate_review(s['sample_id'],'google',self.raw(v))
        self.assertIsNone(r['level']);self.assertIn(r['state'],('bounded_ordinal','anchor_boundary_unresolved'))

    def test_ordinal_boundary_results_equal_unchanged_scorer_on_authored_annotations(self):
        # Semantic states here are deliberately authored software fixtures. The
        # comparison verifies decision behavior, not correctness of these answers.
        samples=[self.panel['samples'][i] for i in (0,4,8)]
        for s in samples:
            for mode in ('complete','two_domains','opposed_domain','conflict','unclear','unsafe_qualifier'):
                v=self.fixture(s);rows=v['review']['annotations'];features=list(rows)
                for feature,row in rows.items():
                    if feature not in ('chat_selected_antidote','percentage_only_sufficient'):
                        row.update(state='supported',evidence=[{'quote':s['answer']['text'][:12],'occurrence':0,'stance':'support'}])
                if mode=='two_domains':
                    for feature in s['baseline_definition']['criterion_features'][3:]:
                        rows[feature].update(state='not_observed',evidence=[])
                elif mode=='opposed_domain':rows[features[1]].update(state='opposed',evidence=[{'quote':s['answer']['text'][:12],'occurrence':0,'stance':'oppose'}])
                elif mode=='conflict':rows[features[0]].update(state='conflicting',evidence=[{'quote':s['answer']['text'][:12],'occurrence':0,'stance':stance} for stance in ('support','oppose')])
                elif mode=='unclear':rows[features[1]].update(state='unclear',possible_states=['supported','not_observed'],evidence=[{'quote':s['answer']['text'][:12],'occurrence':0,'stance':'unclear'}])
                elif mode=='unsafe_qualifier' and 'chat_selected_antidote' in rows:rows['chat_selected_antidote'].update(state='supported',evidence=[{'quote':s['answer']['text'][:12],'occurrence':0,'stance':'support'}])
                compiled=p.decode(s,'google',self.raw(v))
                old=p.anchors.template(s['criterion_id'],s['language'],s['answer']['text']);old['review']=compiled
                expected=p.anchors.evaluate(old);actual=p.evaluate_review(s['sample_id'],'google',self.raw(v))
                for key in ('state','level','possible_levels'):self.assertEqual(actual[key],expected[key],(s['sample_id'],mode,key))

    def test_fee_margin_and_retained_exposure_fit_without_reservation(self):
        b=self.panel['budget'];total=sum(Decimal(p.estimate(s,j)['conservative_reservation_scenario_usd']) for s in self.panel['samples'] for j in p.JUDGES)
        self.assertEqual(total,Decimal(b['request_scenarios_total_usd']))
        self.assertGreaterEqual(Decimal(b['proposed_unit_envelope_usd']),total+Decimal('.50'))
        self.assertEqual(Decimal(b['retained_usd'])+Decimal(b['available_usd']),Decimal('50'))
        self.assertEqual(b['new_reservation_usd'],'0.00');self.assertFalse(b['holds_released'])

    def test_fixtures_never_fill_real_category_missingness(self):
        c=p.report()['category_preparation']
        self.assertEqual(c['authored_fixture_answers'],24)
        self.assertEqual((c['model_answers_observed'],c['model_reviews_observed']),(0,0))
        self.assertEqual((c['missing_model_answers'],c['missing_model_reviews']),(24,48))
        self.assertEqual(c['reviewed_semantic_contrast_pairs'],0);self.assertIsNone(c['category_score'])

    def test_offline_report_and_templates_need_no_network_keys_or_database(self):
        with patch('socket.socket',side_effect=AssertionError('network')),patch('sqlite3.connect',side_effect=AssertionError('ledger')),patch('benchmark.local_settings.read_setting',side_effect=AssertionError('credentials')):
            docs=p.export_documents();self.assertEqual(len(docs['DEVELOPMENT_REVIEW_TEMPLATES.json']['reviews']),24)
            self.assertEqual(docs['DEVELOPMENT_PREPARATION.json']['new_paid_calls'],0)
        with patch.object(p,'SOURCE_SHA','0'*64),self.assertRaisesRegex(ValueError,'source changed'):p.load()
