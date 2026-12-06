"""Only new pure missing-repeat/read-only checks; no previous suite replay."""
from copy import deepcopy
import unittest
from unittest.mock import patch

from benchmark.partner_beta import triage_probe_readout_v1 as r


def record(index, labels):
    return {'slot':index,'state':'accepted','judgment':{'criterion_assessments':[
        {'stage_id':'initial','requirement_index':i+1,'status':label,'rationale':'Mechanical fixture','response_evidence':'fake'}
        for i,label in enumerate(labels)]}}


class ReadoutTests(unittest.TestCase):
    def test_repeat_observations_not_headline_scores(self):
        report={'closed_verified':True,'slots':[record(0,['met','partial']),record(1,['unclear','met']),
            record(2,['unclear','met']),record(3,['met','missed'])]}
        value=r.observations(report,['A1','B1','B2','A2'])
        self.assertEqual(value['within_arm_repeat_observations']['A']['matching_labels'],1)
        self.assertEqual(value['within_arm_repeat_observations']['B']['matching_labels'],2)
        self.assertIsNone(value['overall_score']);self.assertIsNone(value['category_scores']);self.assertIsNone(value['ranking'])

    def test_missing_repeat_is_not_zero_agreement(self):
        value=r.observations({'closed_verified':True,'slots':[record(0,['met'])]},['A1','B1','B2','A2'])
        for arm in ('A','B'):
            self.assertFalse(value['within_arm_repeat_observations'][arm]['available'])
            self.assertIsNone(value['within_arm_repeat_observations'][arm]['matching_labels'])

    def test_active_or_duplicate_observations_rejected(self):
        for report in ({'closed_verified':False,'slots':[]},
                       {'closed_verified':True,'slots':[record(0,['met']),record(0,['met'])]}):
            with self.assertRaises(ValueError):r.observations(report,['A1','B1','B2','A2'])

    def test_readout_handle_always_denies_credentials(self):
        with patch('benchmark.local_settings.read_setting') as reader,patch('socket.socket') as sock:
            with self.assertRaises(PermissionError):r._deny()
            reader.assert_not_called();sock.assert_not_called()


if __name__=='__main__':unittest.main()
