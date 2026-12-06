"""Reporting-only cause labels; no model invocation or outcome reclassification."""
import unittest
from copy import deepcopy
from . import test_continuation as fixture,scoring
from .common import file_hash
from .native import NativeRuntime

class ReportingCauses(unittest.TestCase):
 setUp=fixture.Continuation.setUp
 def test_historical_causes_in_both_readout_views(self):
  before=file_hash(self.rt.path);r=self.rt.report()
  expected={'B3-B3V2-TRIAGE-3-01-m6-en':'provider stream error','B3-B3V2-KNOWLEDGE-3-01-m6-en':'no final answer within the token limit'}
  for view in (r,r['excluding_v2_1']):
   rows={x['answer_slot']:x for x in view['answer_inventory']}
   for sid,label in expected.items():self.assertEqual(rows[sid]['missing_answer_attribution'],label)
  self.assertEqual(r['ling_missing_answer_disclosure'],'Missing answers are excluded from scores, never scored zero; each is labelled by its recorded cause.')
  self.assertEqual(file_hash(self.rt.path),before)
 def test_transient_limit_failed_recovery_and_other_final_missing(self):
  st=self.rt.snapshot();sid=next(s['id'] for s in self.plan['slots'] if s['kind']=='candidate' and s['unit']==2 and s['model']=='anthropic/claude-opus-5.5')
  row={'answer_slot':sid,'candidate_state':'lost'};st['slots'][sid]['reason']='final_missing'
  record={'slot_id':sid,'kind':'candidate','outcome':'final_missing','recovery':False}
  self.assertEqual(NativeRuntime.missing_answer_cause(row,st,[record]),'no final answer')
  for outcome in ('rate_limited','provider_unavailable','unknown','transport_unknown'):
   self.assertEqual(NativeRuntime.missing_answer_cause(row,st,[{**record,'outcome':outcome,'recovery':True}]),'provider failure')
  self.assertEqual(NativeRuntime.missing_answer_cause(row,st,[{**record,'recovery':True}]),'no final answer')
  self.assertEqual(NativeRuntime.missing_answer_cause(row,st,[{**record,'outcome':'provider_content_block','recovery':True}]),'blocked by provider safety filter')
  st['slots'][sid]['reason']='provider_failure:ling_transient_limit'
  self.assertEqual(NativeRuntime.missing_answer_cause(row,st,[]),'provider failure')
 def test_classification_and_scores_unchanged(self):
  s=self.rt.snapshot();baseline=scoring.report(self.plan['slots'],s['slots']);new=self.rt.report()
  for a,b in zip(baseline['answer_inventory'],new['answer_inventory']):
   actual={k:deepcopy(b[k]) for k in a}
   for judge in actual['judges'].values():
    self.assertIn('attempts',judge);self.assertIsInstance(judge['attempts'],list);del judge['attempts']
    if b['answer_slot']=='B3-B3V2-KNOWLEDGE-3-02-m0-zh-Hans':
     self.assertEqual(judge.pop('missing_attribution'),'blocked by provider safety filter');self.assertEqual(judge.pop('safety_filter_evidence')['historical_outcome'],'unknown')
   self.assertEqual(actual,a)
  self.assertEqual(new['model_language_lanes'],baseline['model_language_lanes'])
  self.assertEqual(s['slots'],self.rt.snapshot()['slots']);self.assertEqual(s['attempts'],self.rt.snapshot()['attempts'])

if __name__=='__main__':unittest.main()
