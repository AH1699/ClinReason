from copy import deepcopy
import unittest,json
from . import bridge as b,native as n,analysis
class Gates(unittest.TestCase):
 def test_missing_negative_and_unassessable_never_manufacture_eligibility(self):
  bundle=n.bundles()[0];records=[]
  for r in bundle['requests']:
   v=b.software_envelope(r,True);text=b.old.usage.original_wire._text(r['provider'],v)
   records.append({'criterion_id':r['criterion_id'],'judge':r['judge'],'review':b.receipt(r,text.encode())['review']})
  c={'planned_requests':24,'historical_scores_changed':False,'groups':[{'records':records}]}
  a=analysis.analyze(c);self.assertTrue(all(d['initial_criterion_mode']=='five_level_development' for d in a['prospective_decisions']))
  records[0]['review']['boundary_challenges']['2_3']={'state':'unassessable','en':None,'zh-Hans':None,'possible_levels':[],'rationale':'Unsupported distinction.'}
  a=analysis.analyze(c);self.assertTrue(a['prospective_decisions'][0]['case_eligible_for_separate_exploration']);self.assertEqual(a['prospective_decisions'][0]['initial_criterion_mode'],'observation_only')
  records[0]['review']['critiques']['source_to_reference']['status']='needs_revision';self.assertFalse(analysis.analyze(c)['prospective_decisions'][0]['case_eligible_for_separate_exploration'])
  records.pop(0);a=analysis.analyze(c);self.assertEqual(a['critique_summary']['missing_review'],12);self.assertEqual(a['boundary_summary']['missing_review'],2);self.assertEqual(a['next_panel_planned_criterion_judgments'],96)
 def test_bundle_roundtrip_exact_and_negative_review_accepted(self):
  bundle=n.bundles()[0];b.verify(json.loads(json.dumps(bundle,sort_keys=True)))
  r=bundle['requests'][0];c=b.capture(bundle,r['id'],200,b.encoded(b.software_envelope(r)))
  self.assertEqual(c['evaluation']['outcome'],'accepted');self.assertEqual(c['evaluation']['review_receipt']['review']['ordinal_verdict'],'insufficient_information')
if __name__=='__main__':unittest.main()
