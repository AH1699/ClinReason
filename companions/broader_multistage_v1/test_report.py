from copy import deepcopy
import unittest
from . import plan,review,report
from .test_review import fixture_answers,fixture_reply


class ReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p=plan.build();accepted=fixture_answers(cls.p);cls.records=[]
        for slot in cls.p['review_slots']:
            r=review.prepare(cls.p,slot,accepted)
            cls.records.append({'request_id':r['identity_sha256'],'slot':slot,'host_map':r['host_map'],
                'model':r['settings']['model'],'assessment':review.validate(r,review.wire.encoded(fixture_reply(r)))})

    def closeout(self,records):
        return {'planned_criterion_judgments':208,'historical_scores_changed':False,'test_only':True,'records':records}

    def test_empty_new_run_keeps_208_and_original_eight_numeric(self):
        r=report.analyze(self.p,self.closeout([]));s=r['summary']
        self.assertEqual((s['numeric'],s['missing_review'],s['planned']),(8,200,208))
        self.assertIsNone(r['overall_score'])
        self.assertFalse(any(p['paired_numeric'] for p in r['development_pairs']))

    def test_full_reviewed_nulls_differ_from_unmeasured_and_missing(self):
        r=report.analyze(self.p,self.closeout(self.records));s=r['summary']
        self.assertEqual((s['numeric'],s['reviewed_null'],s['observation_only_reviewed'],s['missing_review']),(8,32,160,8))
        self.assertEqual(sum(v['planned'] for v in r['by_language'].values()),208)
        self.assertEqual(sum(v['planned'] for v in r['by_group'].values()),208)
        self.assertTrue(all(v['score'] is None for v in r['by_group'].values()))

    def test_duplicate_record_rejected_instead_of_double_counted(self):
        with self.assertRaises(ValueError):report.analyze(self.p,self.closeout([self.records[0],self.records[0]]))

    def test_two_point_disagreement_is_not_averaged(self):
        records=deepcopy(self.records)
        for r in records:
            for x in r['assessment']['review']['examples'].values():
                for q in x['criteria'].values():
                    if q['numeric_state']=='unresolved':q.update(level=2 if r['slot']['judge']=='google' else 4,numeric_state='resolved')
        result=report.analyze(self.p,self.closeout(records));pairs=[p for p in result['development_pairs'] if p['paired_numeric']]
        self.assertEqual(len(pairs),16)
        self.assertTrue(all(p['requires_disagreement_review'] and p['development_pair_score_0_100'] is None for p in pairs))


if __name__=='__main__':unittest.main()
