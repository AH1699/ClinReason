from copy import deepcopy
from itertools import product
import unittest
from unittest.mock import patch
from benchmark.partner_beta import unified_anchor_lab_v1 as a


class AnchorLabTests(unittest.TestCase):
    def test_complete_source_coverage_draft_counts_do_not_promote_readiness(self):
        with patch('socket.socket',side_effect=AssertionError('Offline')),patch('sqlite3.connect',side_effect=AssertionError('No ledger')):
            v=a.build()
        r=v['analysis'];self.assertEqual(r['classification_counts_unique'],{'few_states':17,'compound_unordered':11,'negative_boundary':7,'draft_multidomain':2})
        self.assertEqual((r['current_development_five_level_slots'],r['newly_operational_slots'],r['unresolved_language_slots']),(10,0,74))
        self.assertEqual((r['authored_examples'],len(r['boundary_pairs'])),(40,8))
        self.assertFalse(r['drafts_adopted']);self.assertEqual(r['new_holds_micro'],0);self.assertIsNone(r['overall_score'])
    def test_all_domain_subsets_monotonic_without_domain_priority(self):
        fs=['a','b','c']
        for flags in product((False,True),repeat=3):
            obs={'gate':True,'domains':dict(zip(fs,flags)),'contradiction':False};self.assertEqual(a.draft_level(obs,fs),1+sum(flags))
            for i,x in enumerate(flags):
                if not x:
                    more=deepcopy(obs);more['domains'][fs[i]]=True;self.assertEqual(a.draft_level(more,fs),a.draft_level(obs,fs)+1)
    def test_ambiguity_contradiction_and_non_nested_not_zero(self):
        fs=['a','b','c'];base={'gate':True,'domains':dict.fromkeys(fs,True),'contradiction':False}
        for mode in ('unknown','contradiction','non_nested'):
            v=deepcopy(base)
            if mode=='unknown':v['domains']['a']=None
            if mode=='contradiction':v['contradiction']=True
            if mode=='non_nested':v['gate']=False
            self.assertIsNone(a.draft_level(v,fs))
        with self.assertRaises(ValueError):a.draft_level({'gate':1,'domains':dict.fromkeys(fs,True),'contradiction':False},fs)
    def test_source_mutation_or_omission_is_detected(self):
        v=a.build();m=a.inventory.build()['material']
        bad=deepcopy(m);bad['rows'][0]['requirements'][0]['exact_requirement']='changed'
        with self.assertRaises(ValueError):a.analyze(v['config'],bad)
        bad=deepcopy(v['config']);bad['classification'].pop()
        with self.assertRaises(ValueError):a.analyze(bad,m)
        bad=deepcopy(v['config']);bad['classification'][0]['bindings'][0]['exact_requirement']='changed'
        with self.assertRaises(ValueError):a.analyze(bad,m)
    def test_pending_prompt_and_non_adoption_cannot_be_erased(self):
        v=a.build();m=a.inventory.build()['material']
        for mutation in ('prompt','mixed','live','grade'):
            c=deepcopy(v['config'])
            if mutation=='prompt':c['drafts'][1]['pending_prompt_clarification']=False
            if mutation=='mixed':c['mixed_level_adopted']=True
            if mutation=='live':c['drafts'][0]['live_dispatch_ready']=True
            if mutation=='grade':c['fixtures'][0]['expected_draft_level']=4
            with self.assertRaises(ValueError):a.analyze(c,m)
    def test_bilingual_packet_exposes_examples_limits_and_no_automatic_text_grading(self):
        v=a.build();packet=a.review_packet(v)
        self.assertIn('手写示例',packet);self.assertIn('not certified',packet)
        self.assertTrue(v['analysis']['fixture_checks_are_not_semantic_validation'])
        self.assertFalse(v['analysis']['text_extraction_implemented'])
        fs=v['config']['drafts'][0]['features']
        examples={x['id'].rsplit('/',1)[-1]:x for x in v['config']['fixtures'] if x['criterion_id']==v['config']['drafts'][0]['criterion_id'] and x['language']=='en'}
        self.assertEqual(a.draft_level(examples['verbose_same_coverage']['declared_observations'],fs),3)
        self.assertEqual(a.draft_level(examples['mention_only']['declared_observations'],fs),0)
        self.assertEqual(a.draft_level(examples['grounded_statement']['declared_observations'],fs),2)
