from pathlib import Path
import socket
import unittest
from unittest.mock import patch
from scripts import beta_saved_interpretation_v1 as a


class SavedInterpretationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(socket, 'socket', side_effect=AssertionError('Network forbidden')):
            cls.report = a.build()

    def test_fixed_closed_inventory(self):
        r=self.report
        self.assertEqual(r['fixed_scope']['conversations'],68)
        self.assertEqual(r['saved_headline']['point_display'],'96.65')
        self.assertFalse(r['rescored']);self.assertEqual(r['paid_calls'],0)

    def test_ceiling_and_histogram_denominators(self):
        slices=self.report['conversation_breakdown']
        all_=next(x for x in slices if x['category']=='all' and x['language']=='all')
        self.assertEqual(all_['histogram']['100'],42)
        for x in slices:self.assertEqual(sum(x['histogram'].values()),x['planned'])

    def test_full_pair_inventory(self):
        r=self.report['paired_audit']
        self.assertEqual(len(r['packet_pairs']),36);self.assertEqual(r['complete_pairs'],17)
        self.assertEqual(sum(x['v1_status']=='accepted' for x in r['packet_pairs']),35)
        self.assertTrue(all(x['exact_packet_match'] for x in r['packet_pairs']))
        self.assertFalse(r['causal_protocol_effect_established'])

    def test_rejection_not_zero_or_imputed(self):
        rejected=[x for x in self.report['paired_audit']['packet_pairs'] if x['v1_status']!='accepted']
        self.assertEqual(len(rejected),1)
        self.assertIsNone(rejected[0]['criterion_status_changes'])
        self.assertEqual(len(self.report['all_lower_score_examples_in_score_order']),26)

    def test_no_rankings(self):
        self.assertIsNone(self.report['ranking'])
        self.assertTrue(all(not x['ranking_eligible'] for x in self.report['comparison_eligibility']))

    def test_all_evidence_unchanged(self):
        for p,h in self.report['source_sha256'].items():self.assertEqual(a.digest(a.ROOT/p),h,p)

    def test_packet_mismatch_fails(self):
        old={'x':{'request':{'context':{'packet':{'case_id':'a'}}}}}
        new={'x':{'request':{'context':{'packet':{'case_id':'b'}}}}}
        with self.assertRaisesRegex(ValueError,'packet mismatch'):a.paired_audit(old,new,{}, {})

    def test_fixed_bins(self):
        self.assertEqual(list(a.histogram([0,69.99,70,79.99,80,89.99,90,99.99,100]).values()),[2,2,2,2,1])


if __name__=='__main__':unittest.main()
