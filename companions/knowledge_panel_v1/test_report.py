import unittest
from . import plan,report
class ReportTests(unittest.TestCase):
 def test_common_coverage_large_gaps_and_missing_not_zero(self):
  p=plan.build();c={'records':[{'slot':s,'assessment':{'level':2 if s['judge']=='google' else 4,'critical':{}}} for s in p['review_slots']],'review_outcomes':[]}
  r=report.build(c);self.assertEqual(len(r['qualifying_common_bilingual_families']),5);self.assertEqual(set(r['category_scores']['clinical_knowledge'].values()),{75});self.assertTrue(all(x['mean_0_4']==3 for x in r['pairs']))
  c['records'][0]['assessment']['level']=None;r=report.build(c);self.assertEqual(len(r['qualifying_common_bilingual_families']),4);self.assertEqual(r['counts']['reviewed_null'],1);self.assertEqual(set(r['category_scores']['clinical_knowledge'].values()),{75})
  c['records']=[x for x in c['records'] if x['slot']['id']!=p['review_slots'][12]['id']];r=report.build(c);self.assertEqual(len(r['qualifying_common_bilingual_families']),3);self.assertTrue(all(x is None for x in r['category_scores']['clinical_knowledge'].values()));self.assertEqual(r['counts']['missing'],1)
if __name__=='__main__':unittest.main()
