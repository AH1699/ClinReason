"""Explicit native saved-archive tests; not part of the portable test lane."""
import unittest
from unittest.mock import patch

from benchmark.partner_beta import calibration_closed as reader


class ClosedCalibrationTests(unittest.TestCase):
    def test_full_closed_replay_preserves_originals_and_missingness_without_writer(self):
        n=reader.n;p=n.p
        original,proofs=reader.recovery.evidence()
        paths={**proofs,**original['sources_sha256'],n.c.OWNED:p.digest(p.ROOT/n.c.OWNED)}
        value=reader.replay()
        self.assertTrue(value['closed_verified'])
        self.assertEqual((value['accepted'],value['rejected'],value['unknown'],value['not_dispatched']),(1,1,0,94))
        self.assertEqual(value['calibration']['local_evidence_exit'],'inconclusive_coverage_or_semantics')
        self.assertEqual((value['calibration']['complete_answers'],value['calibration']['determinate_reviews']),(1,0))
        self.assertIsNone(value['canonical_score']);self.assertIsNone(value['category_score'])
        self.assertEqual(value['budget']['allowance_epoch']['new_remaining_usd'],'13.950000')
        for path,sha in paths.items():self.assertEqual(p.digest(p.ROOT/path),sha,path)
        self.assertFalse(n.op._RUNNING);self.assertIsNone(n._scope)
        self.assertEqual(n.UID,reader.recovery.OLD_UID)

    def test_foreign_or_changed_closure_is_refused_before_installation(self):
        with patch.object(reader,'CLOSED_SHA','0'*64),self.assertRaisesRegex(ValueError,'Exact known closed'):
            reader.replay()
        self.assertIsNone(reader.n._scope)


if __name__=='__main__':unittest.main()
