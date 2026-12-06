from copy import deepcopy
import unittest
from benchmark.partner_beta import unified_draft_review_reporting_v1 as r
from benchmark.partner_beta import unified_anchor_lab_v1 as lab

class DraftReviewReportingTests(unittest.TestCase):
    def test_closed_failure_never_becomes_grades_or_zero(self):
        v=r.build();a=v['analysis'];self.assertEqual(a['request_outcomes'],{'rejected':1,'not_dispatched':7})
        self.assertEqual(a['example_state_counts'],{'missing_review':80});self.assertEqual(a['critique_counts'],{'missing_review':56})
        self.assertIsNone(a['category_scores']);self.assertIsNone(a['overall_scores']);self.assertFalse(a['drafts_adopted'])
        self.assertEqual(a['newly_operational_slots'],0);self.assertTrue(v['diagnostic']['raw_grades_excluded'])
    def example(self):
        v=deepcopy(r.build());c=v['closeout'];c['request_outcomes']={'accepted':2,'not_dispatched':6};records=[]
        fixtures=[f for f in lab.build()['config']['fixtures'] if f['criterion_id']==r.CRITERIA[0] and f['language']=='en']
        for i,j in enumerate(r.JUDGES):
            host={f'e{k}':deepcopy(f) for k,f in enumerate(fixtures)}
            examples={k:{'level':None if f['id'].endswith('contradictory') else 2+i*2,'status':'unresolved' if f['id'].endswith('contradictory') else 'resolved','quotes':[f['text']],'rationale':'Software fixture.'} for k,f in host.items()}
            records.append({'criterion_id':r.CRITERIA[0],'language':'en','judge':j,'model':v['settings'][j]['model'],'request_id':r.sha(j),
                            'host_map':host,'review':{'whole_packet_reviewed':True,'examples':examples,'critique':{t:{'status':'unclear','rationale':'Software fixture.'} for t in r.TOPICS},'verdict':'insufficient_information'}})
        c['groups'][0]['records']=records;return v
    def test_disagreement_null_and_missing_remain_distinct(self):
        v=self.example();a=r.analyze(v['closeout'],v['settings'])
        self.assertEqual(a['example_state_counts'],{'numeric':18,'reviewed_unresolved':2,'missing_review':60})
        self.assertEqual(a['judge_pair_counts'],{'gap_at_least_two':9,'both_unresolved':1,'missing_review':30})
        self.assertEqual(a['boundary_counts'],{'tied':4,'missing_review':12});self.assertIsNone(a['overall_scores'])
    def test_duplicate_scope_tamper_fabricated_evidence_and_boolean_grade_rejected(self):
        for mode in ('duplicate','scope','quote','bool','denominator'):
            v=self.example();rs=v['closeout']['groups'][0]['records']
            if mode=='duplicate':rs.append(deepcopy(rs[0]))
            elif mode=='scope':rs[0]['criterion_id']='unexpected'
            elif mode=='quote':rs[0]['review']['examples']['e0']['quotes']=['invented']
            elif mode=='bool':rs[0]['review']['examples']['e0']['level']=True
            else:v['closeout']['planned_example_observations']=79
            with self.assertRaises(ValueError):r.analyze(v['closeout'],v['settings'])
    def test_budget_append_does_not_rewrite_prior_view(self):
        old={'known_conservative_estimate_usd':'0.993766','available_usd':'91.50','unknown_charges':True}
        workflow={'current_budget':deepcopy(old),'latest_closed_unit_id':'unified-nonce-native-v1'}
        out=r.integrate(workflow,r.build());self.assertEqual(out['previous_draft_review_budget'],old)
        self.assertEqual(out['current_budget']['new_reservations_usd'],'9.50');self.assertEqual(out['current_budget']['available_usd'],'90.50')
        self.assertEqual(out['current_budget']['known_conservative_estimate_usd'],'1.010855')
    def test_bilingual_render_reports_incomplete_scope(self):
        v=r.build()
        for lang in ('en','zh-Hans'):
            text=r.render(v,lang);self.assertIn('80',text);self.assertIn('90.50',text)
