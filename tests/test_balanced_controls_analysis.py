"""Prespecified descriptive analysis on synthetic software outcomes only."""
from copy import deepcopy
import unittest
from benchmark.partner_beta import balanced_controls as p,balanced_controls_analysis as analysis

def snapshot():
    rows=[]
    for row in p.planned_rows():
        s=p.sample(row['sample_id']);rows.append({'slot':row['position'],'sample_id':row['sample_id'],
            'judge':row['model'],'language':row['language'],'state':'accepted','level':{'complete':4,'partial':2,'misleading':0}[s['authored_intent']]})
    return {'state':'closed','planned':24,'final_verification':True,'results':rows}

class BalancedAnalysisTests(unittest.TestCase):
    def test_full_planned_contrasts_and_no_aggregate_score(self):
        out=analysis.analyze(snapshot());self.assertEqual(out['grade_histogram'],{'0':8,'2':8,'4':8})
        self.assertEqual(out['ordering_counts'],{'ordered':24});self.assertEqual(out['judge_pair_counts'],{'matching':12})
        self.assertIsNone(out['canonical_score']);self.assertIsNone(out['category_score'])

    def test_missing_stays_missing_and_reversals_remain_visible(self):
        data=snapshot();data['results'][0].update(state='unknown',level=None)
        out=analysis.analyze(data);self.assertEqual(out['missing_or_unresolved_grades'],1)
        self.assertEqual(out['ordering_counts']['unavailable'],2);self.assertEqual(out['judge_pair_counts']['incomplete'],1)
        data=snapshot()
        for r in data['results']:r['level']=4-r['level']
        out=analysis.analyze(data);self.assertEqual(out['ordering_counts'],{'reversed':24})

    def test_wrong_position_or_unclosed_data_rejected(self):
        for name in ('state','binding'):
            data=snapshot()
            if name=='state':data['state']='running'
            else:data['results'][0]['sample_id']='foreign'
            with self.assertRaises(ValueError):analysis.analyze(data)
