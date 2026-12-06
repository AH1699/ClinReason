from collections import Counter
from copy import deepcopy
from decimal import Decimal
import unittest
from benchmark.partner_beta import unified_draft_continuation_reporting_v2 as r
from benchmark.partner_beta import unified_anchor_lab_v1 as lab

class DraftContinuationReportingTests(unittest.TestCase):
    def test_original_denominator_and_consumed_missing_review_are_preserved(self):
        v=r.build();a=v['analysis']
        self.assertEqual(sum(a['continuation_request_outcomes'].values()),7)
        self.assertEqual(sum(a['request_outcomes'].values()),8)
        self.assertEqual(sum(a['example_state_counts'].values()),80);self.assertEqual(len(a['critiques']),56)
        missing=[x for x in a['observations'] if x['criterion_id']==r.parent.CRITERIA[0] and x['language']=='en' and x['judge']=='google']
        self.assertEqual(len(missing),10);self.assertTrue(all(x['state']=='missing_review' and x['level'] is None for x in missing))
        self.assertEqual(len(a['judge_pairs']),40);self.assertEqual(len(a['language_pairs']),40);self.assertEqual(len(a['boundary_observations']),16)
        self.assertFalse(a['drafts_adopted']);self.assertFalse(a['mixed_level_adopted']);self.assertIsNone(a['overall_scores'])
    def example(self):
        v=deepcopy(r.build());c=v['closeout'];p=r.parent.build();c['request_outcomes']={'accepted':7};records=[]
        for edge in c['canonical_recovery_origins']:
            s=p['scope'][edge['origin_position']]
            fixtures=[f for f in lab.build()['config']['fixtures'] if f['criterion_id']==s['criterion_id'] and f['language']==s['language']]
            host={f'e{i}':deepcopy(f) for i,f in enumerate(fixtures)}
            records.append({'request_id':edge['attempt_id'],'canonical_semantic':edge['canonical_semantic'],'origin_request_id':edge['origin_request_id'],'origin_position':edge['origin_position'],
                'criterion_id':s['criterion_id'],'language':s['language'],'judge':s['judge'],'model':v['settings'][s['judge']]['model'],
                'host_map':host,'review':{'whole_packet_reviewed':True,'examples':{k:{'level':3,'status':'resolved','quotes':[f['text']],'rationale':'Software fixture only.'} for k,f in host.items()},
                    'critique':{t:{'status':'unclear','rationale':'Software fixture.'} for t in r.parent.TOPICS},'verdict':'insufficient_information'}})
        c['groups'][0]['records']=records;return v,p
    def test_null_and_tied_boundaries_are_preserved_without_author_fitting(self):
        v,p=self.example();v['closeout']['groups'][0]['records'][0]['review']['examples']['e0'].update(level=None,status='unresolved')
        a=r.analyze(v['closeout'],v['settings'],p)
        self.assertEqual(a['example_state_counts'],{'missing_review':10,'reviewed_unresolved':1,'numeric':69})
        self.assertEqual(a['boundary_counts'],{'missing_review':2,'tied':14});self.assertFalse(a['parent_rejected_response_regraded'])
    def test_wrong_origin_duplicate_semantics_settings_or_scope_are_rejected(self):
        for mode in ('position','semantic','record','settings','denominator'):
            v,p=self.example();c=v['closeout']
            if mode=='position':c['canonical_recovery_origins'][0]['origin_position']=0
            elif mode=='semantic':c['canonical_recovery_origins'][1]['canonical_semantic']=c['canonical_recovery_origins'][0]['canonical_semantic']
            elif mode=='record':c['groups'][0]['records'][0]['origin_request_id']=p['scope'][0]['request_id']
            elif mode=='settings':v['settings']['google']['model']='changed'
            else:c['original_planned_example_observations']=70
            with self.assertRaises(ValueError):r.analyze(c,v['settings'],p)
    def test_old_rejected_grades_cannot_be_imported_as_accepted(self):
        v,p=self.example();p=deepcopy(p);p['closeout']['groups'][0]['records']=[{'fabricated':'old response'}];p['result_sha256']=r.sha(p['closeout'])
        with self.assertRaises(ValueError):r.analyze(v['closeout'],v['settings'],p)
    def test_budget_preserves_parent_hold_and_estimate_separately(self):
        v=r.build();old={'known_conservative_estimate_usd':'1.010855','available_usd':'90.50','new_reservations_usd':'9.50'}
        out=r.integrate({'current_budget':deepcopy(old),'latest_closed_unit_id':'unified-draft-review-v1'},v)
        self.assertEqual(out['previous_draft_continuation_budget'],old);self.assertEqual(out['current_budget']['available_usd'],'89.50')
        self.assertEqual(out['current_budget']['new_reservations_usd'],'10.50')
        expected=Decimal('1.010855')+Decimal(v['closeout']['known_conservative_estimate_micro'])/1000000
        self.assertEqual(Decimal(out['current_budget']['known_conservative_estimate_usd']),expected)
    def test_bilingual_readout_keeps_all_eighty_observations(self):
        for lang in ('en','zh-Hans'):
            text=r.render(r.build(),lang);self.assertIn('80',text);self.assertIn('89.50',text)
