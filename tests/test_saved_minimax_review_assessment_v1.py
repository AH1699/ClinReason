from copy import deepcopy
import unittest
from unittest.mock import patch

from scripts import assess_saved_minimax_review_v1 as a


class SavedMiniMaxAssessmentTests(unittest.TestCase):
    def test_exact_accepted_source_and_unattempted_review_no_admission(self):
        with patch('socket.socket',side_effect=AssertionError('Offline only')):
            value=a.build()
        self.assertEqual(value['source']['answer_sha256'],'284373360658d4bfaff6ee9ae6710fabed00bb0e14bbfbea8c2721fc1cb81fb6')
        self.assertEqual(value['original_status']['minimax_claim_count'],0)
        self.assertEqual(value['original_status']['minimax_exchange_events'],0)
        self.assertEqual(value['original_status']['google_review'],'rejected')
        self.assertEqual(value['retained_exclusion_check']['exact_intersections'],{'logical':False,'semantic':False,'payload':False})
        self.assertFalse(value['dispatch_eligible']);self.assertFalse(value['admitted'])
        self.assertEqual(len(value['concrete_policy_conflicts']),5)
        self.assertEqual(value['budget_preserved']['held'],'2.000000')
        self.assertEqual(value['budget_preserved']['available'],'48.000000')
        self.assertFalse(value['intended_work']['wire_change_is_novelty'])

    def test_an_exclusion_match_cannot_be_cleared_by_new_wire_version(self):
        original=a.build();reader=a.load
        identity=original['intended_work']['preserved_original_identity']['semantic']
        def excluded(path,digest):
            value=reader(path,digest)
            if path==original['retained_exclusion_check']['history_source']['path']:
                value=deepcopy(value);value['blocked_semantic'].append(identity)
            return value
        with patch.object(a,'load',side_effect=excluded):value=a.build()
        self.assertTrue(value['retained_exclusion_check']['exact_intersections']['semantic'])
        self.assertEqual(value['assessment'],'blocked_by_retained_exclusion')
        self.assertFalse(value['dispatch_eligible']);self.assertFalse(value['retained_exclusion_check']['exclusions_cleared'])

    def test_changed_source_receipt_refused_before_sql(self):
        with patch.object(a,'CLOSEOUT_SHA','0'*64),patch('sqlite3.connect',side_effect=AssertionError('Must verify before SQL')):
            with self.assertRaisesRegex(ValueError,'hash mismatch'):a.build()


if __name__=='__main__':unittest.main()
