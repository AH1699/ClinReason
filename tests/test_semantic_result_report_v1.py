"""Pure authored report fixtures only; never authenticate them as provider data."""
from copy import deepcopy
import unittest
from unittest.mock import patch

from benchmark.partner_beta import semantic_result_report_v1 as r


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.ready=r.p.read(r.p.ROOT/r.live.READY);self.plan=self.ready['plan']
        self.base=r.live.h.read(r.p.ROOT,r.BASE,r.BASE_SHA)
        self.report={'closed_verified':True,'fixture_only':False,'run_id':self.plan['run_id'],
            'plan_sha256':r.p.sha(self.plan),'experiment_version':r.s.VERSION,'slots':[],
            'budget':{'allowance_epoch':{**self.base['allowance'],'new_estimated_reserved_usd':'2.000000',
                'new_remaining_usd':'48.000000','units':[{'outer_usd':'2.000000'}]}},
            'terminal_reason':'authored_test_only','planned_requests':3,'dispatches':0,
            'request_states':{},'missing_slots':3}

    def candidate(self):
        text='Please discuss assessment with the treating team.'
        self.report['slots'].append({'slot':0,'state':'accepted','judgment':{'text':text}})
        return r.s.anchors.template(self.plan['manifest']['semantic_task']['criterion_id'],'en',text)

    def test_fixture_producer_refused_at_import_boundary(self):
        self.report['fixture_only']=True
        with self.assertRaisesRegex(ValueError,'closed actual'):r.observation(self.plan,self.report)

    def test_missing_candidate_never_becomes_a_zero_score(self):
        value=r.combine(self.base,self.plan,self.report,[],{'authored_test_only':True})
        self.assertFalse(value['experimental']['observation']['available'])
        self.assertEqual(value['historical'],self.base['historical'])
        self.assertEqual(value['missing_scores'],self.base['missing_scores'])
        self.assertIsNone(value['experimental']['overall_score'])
        self.assertIsNone(value['experimental']['category_scores'])
        self.assertEqual(value['execution']['known_token_estimate_usd'],'0.000000')

    def test_accepted_blank_review_and_missing_review_remain_unresolved(self):
        item=self.candidate();item['review']=r.s.anchors.review_template(item,self.plan['model_identities']['review_google'],'model')
        self.report['slots'].append({'slot':1,'state':'accepted','judgment':{'review':item['review'],
            'component_result':r.s.anchors.evaluate(item)}})
        value=r.observation(self.plan,self.report);coverage=value['comparison']['review_coverage']
        self.assertEqual(coverage['accepted_records'],1)
        self.assertEqual(coverage['determinate_ordinal'],0)
        self.assertEqual(coverage['unresolved_or_missing'],2)
        self.assertFalse(value['can_feed_historical_score'])

    def test_wrong_saved_result_or_duplicate_slot_rejected(self):
        item=self.candidate();item['review']=r.s.anchors.review_template(item,self.plan['model_identities']['review_google'],'model')
        self.report['slots'].append({'slot':1,'state':'accepted','judgment':{'review':item['review'],'component_result':{}}})
        with self.assertRaisesRegex(ValueError,'evaluator differs'):r.observation(self.plan,self.report)
        self.report['slots']=[self.report['slots'][0],self.report['slots'][0]]
        with self.assertRaisesRegex(ValueError,'Duplicate'):r.observation(self.plan,self.report)

    def test_no_hidden_calls_and_bilingual_budget_and_missing_explanation(self):
        self.candidate()
        requests=[{'exposure':100000,'billing':{'token_estimate_usd':'0.010000'}},
                  {'exposure':614488,'billing':None}]
        value=r.combine(self.base,self.plan,self.report,requests,{'authored_test_only':True})
        self.assertEqual(value['execution']['unknown_charge_requests'],1)
        self.assertEqual(value['execution']['child_estimated_reserved_usd'],'0.714488')
        with patch('socket.socket',side_effect=AssertionError('offline')),patch('benchmark.local_settings.read_setting',side_effect=AssertionError('offline')):
            english=r.render(value,'en');chinese=r.render(value,'zh-Hans')
        self.assertIn('95.83',english);self.assertIn('Withheld',english)
        self.assertIn('暂不显示',chinese);self.assertIn('未纳入正式分数',chinese)
        self.assertIn('unresolved or missing 2/2',english)


if __name__=='__main__':unittest.main()
