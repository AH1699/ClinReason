from copy import deepcopy
import json,unittest
from . import bridge as b,native as n,analysis
class ContractTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.bundle=n.bundles()[0];cls.r=cls.bundle['requests'][0]
 def test_fixed_counts_hidden_hypotheses_and_sources(self):
  c=b.material();self.assertEqual(sum(len(g['examples']) for g in c['groups']),72);self.assertEqual(len(self.bundle['requests']),24)
  for r in self.bundle['requests']:
   raw=b.encoded(r['body']).decode();self.assertNotIn('author_hypothesis',raw);self.assertNotIn('"kind"',raw);self.assertNotIn('numeric_grade',raw);self.assertEqual(len(r['packet']['payload']['examples']),6)
 def test_all_any_and_opposition_are_not_omission(self):
  f={'all':['a',{'any':['b','c']}]}
  self.assertEqual(b.evaluate_formula(f,{'a':'supported_text','b':'not_observed','c':'supported_text'}),'supported_text')
  self.assertEqual(b.evaluate_formula(f,{'a':'not_observed','b':'supported_text','c':'not_observed'}),'not_observed')
  self.assertEqual(b.evaluate_formula(f,{'a':'opposing_text','b':'supported_text','c':'not_observed'}),'opposing_text')
  self.assertEqual(b.evaluate_formula(f,{'a':'conflicting_text','b':'supported_text','c':'not_observed'}),'conflicting_text')
 def test_overcredit_is_preserved_but_ineligible_not_repaired(self):
  v=b.software_reply(self.r);atom=next(iter(v['examples']['e0']['atoms']));v['examples']['e0']['atoms'][atom]={'state':'not_observed','evidence_ids':[]}
  got=b.receipt(self.r,b.encoded(v));self.assertEqual(got['review']['examples']['e0']['composite_state'],'supported_text');self.assertFalse(got['derived']['e0']['consistent_full_support']);self.assertFalse(got['derived']['e0']['judge_composite_agrees']);self.assertIsNone(got['derived']['e0']['numeric_grade'])
 def test_sorted_json_reconstructs_bytes(self):
  saved=json.loads(json.dumps(self.bundle,sort_keys=True));b.verify(saved)
  self.assertEqual([b.encoded(r['body']) for r in saved['requests']],[b.encoded(r['body']) for r in self.bundle['requests']])
 def test_each_response_and_negative_critique_valid(self):
  for r in self.bundle['requests']:
   v=b.software_reply(r);v['source_mapping_critique']['state']='needs_revision';self.assertEqual(b.receipt(r,b.encoded(v))['state'],'accepted')
 def test_cross_unknown_empty_references_and_omission(self):
  for mode in ('cross','unknown','empty'):
   v=b.software_reply(self.r);atom=next(iter(v['examples']['e0']['atoms']));v['examples']['e0']['atoms'][atom]['evidence_ids']={'cross':['e1.s0'],'unknown':['e0.s9999'],'empty':[]}[mode]
   with self.assertRaises(ValueError):b.receipt(self.r,b.encoded(v))
  v=b.software_reply(self.r);atom=next(iter(v['examples']['e0']['atoms']));v['examples']['e0']['atoms'][atom]={'state':'not_observed','evidence_ids':[]};b.receipt(self.r,b.encoded(v))
 def test_no_numeric_extra_field_partial_packet_or_rationale_overrun(self):
  for mode in ('numeric','partial','long'):
   v=b.software_reply(self.r)
   if mode=='numeric':v['examples']['e0']['level']=4
   elif mode=='partial':v['examples'].pop('e0')
   else:v['examples']['e0']['rationale']='x'+' '*1200
   with self.assertRaises(ValueError):b.receipt(self.r,b.encoded(v))
 def test_missing_coverage_keeps_all_groups_and_denominators(self):
  a=analysis.analyze({'planned_requests':24,'historical_scores_changed':False,'groups':[]})
  self.assertEqual(a['summary']['missing'],144);self.assertEqual(a['atom_summary']['missing_review'],648);self.assertEqual(len(a['by_group']),6);self.assertTrue(all(r['missing']==24 for r in a['by_group']));self.assertIsNone(a['overall_score'])
 def test_exact_author_expectation_fixture_only(self):
  records=[]
  for r in self.bundle['requests']:
   v=b.software_reply(r);host=self.bundle['host_only_maps'][r['id']]
   for key,e in host.items():
    for cid,state in e['author_hypothesis'].items():v['examples'][key]['atoms'][cid]={'state':state,'evidence_ids':[] if state=='not_observed' else [key+'.s0']}
    v['examples'][key]['composite_state']=b.evaluate_formula(r['packet']['payload']['formula'],e['author_hypothesis'])
   got=b.receipt(r,b.encoded(v));records.append({'request_id':r['id'],'criterion_id':r['criterion_id'],'language':r['language'],'judge':r['judge'],'model':r['model'],'review':v,'derived':got['derived'],'host_map':host})
  a=analysis.analyze({'planned_requests':24,'historical_scores_changed':False,'groups':[{'records':records}]});self.assertEqual(a['summary']['all_atom_hypotheses_match'],144);self.assertEqual(a['summary']['consistent_full_support'],72);self.assertEqual(a['summary']['composite_inconsistency'],0)
 def test_formula_support_is_separate_from_judge_composite(self):
  v=b.software_reply(self.r);v['examples']['e0']['composite_state']='unclear';got=b.receipt(self.r,b.encoded(v))['derived']['e0']
  self.assertTrue(got['formula_support_established']);self.assertFalse(got['judge_composite_agrees']);self.assertFalse(got['consistent_full_support'])
 def test_optional_branch_conflict_is_retained_without_overriding_valid_alternative(self):
  self.assertEqual(b.evaluate_formula({'any':['a','b']},{'a':'supported_text','b':'conflicting_text'}),'supported_text')
  self.assertIn('optional branch conflicts',b.material()['aggregation_policy']['any'])
 def test_scope_corrections_are_prospective_and_source_pins_unchanged(self):
  d=b.material();old=json.loads((n.WORK/'pre-scope-corrections/material.json').read_text());self.assertEqual(d['source_pins'],old['source_pins']);raw=json.dumps(d,ensure_ascii=False)
  self.assertNotIn('3.5以上',raw);self.assertNotIn('过敏性休克',raw);self.assertIn('严格大于3.5',raw);self.assertIn('positive2.5',raw)
if __name__=='__main__':unittest.main()
