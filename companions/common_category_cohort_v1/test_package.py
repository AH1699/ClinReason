from copy import deepcopy
from fractions import Fraction
import json,tempfile,unittest
from unittest.mock import patch
from pathlib import Path
from . import package as p,review as r
class PackageTests(unittest.TestCase):
 def setUp(self):self.m=p.read_material()
 def test_full_denominator_includes_all_six_groups_even_without_review(self):
  x=p.coverage(self.m);self.assertEqual(len(x['rows']),96);self.assertEqual(x['planned_component_observations'],384);self.assertTrue(all(v['uncollected']==16 and v['category_score'] is None for v in x['by_group'].values()));self.assertTrue(all(v['level'] is None for v in x['rows']))
 def test_candidate_view_never_contains_reference_anchor_or_reviewer_fields(self):
  for row in p.candidates(self.m):self.assertEqual(set(row),{'family','group','language','stage','prompt'})
  refs=p.references(self.m);self.assertEqual(len(refs),24);self.assertTrue(all(not q['numeric_adoption'] for q in refs))
 def test_removed_family_or_language_is_rejected_not_silently_refilled(self):
  for kind in ('family','language','anchor','source'):
   m=deepcopy(self.m)
   if kind=='family':m['cases'].pop()
   elif kind=='language':del m['cases'][0]['prompt']['en']
   elif kind=='anchor':del m['cases'][0]['criterion']['levels']['2']
   else:m['cases'][0]['source_ids']=['fabricated-source']
   with self.assertRaises(ValueError):p.validate(m)
 def test_exposed_constructs_and_no_multiturn_claim(self):
  self.assertFalse(p.coverage(self.m)['multi_turn_revision_measured']);self.assertTrue(self.m['not_an_untouched_holdout'])
  for c in self.m['cases']:
   if c['group']=='clinical_reasoning':self.assertTrue(any('exposed' in s for s in c['limitations']))
 def test_arithmetic_independent_expected_results(self):
  a=p.arithmetic_checks();self.assertEqual(a['trial']['randomized_bounds'],[['1/20','3/20'],['1/25','6/25']]);self.assertEqual(a['diagnostic']['A']['ppv'],'9/58');self.assertEqual(a['diagnostic']['B']['ppv'],'9/13');self.assertEqual(a['methotrexate_mg'],'45')
 def test_complete_followup_collapses_bounds_and_event_counts_do_not_replace_people(self):
  m=deepcopy(self.m);c=next(c for c in m['cases'] if c['id'].endswith('KNOW-101'));c['calculation_inputs']['treatment']['known']=400;c['calculation_inputs']['treatment']['event_total']=200
  a=p.arithmetic_checks(m);self.assertEqual(a['trial']['complete_case'][0],'1/20');self.assertEqual(a['trial']['randomized_bounds'][0],['1/20','1/20'])
 def test_safe_export_is_reproducible_and_refuses_overwriting(self):
  with tempfile.TemporaryDirectory() as t:
   a=p.export(Path(t)/'one');b=p.export(Path(t)/'two');self.assertEqual(a,b)
   with self.assertRaises(FileExistsError):p.export(Path(t)/'one')
 def test_polarity_and_points_cannot_be_changed_silently(self):
  m=deepcopy(self.m);next(iter(m['cases'][0]['components'].values()))['numeric_points']=1
  with self.assertRaises(ValueError):p.validate(m)
 def test_all24_review_packets_have_distinct_bound_identities(self):
  rows=r.packets(self.m);self.assertEqual(len(rows),24);self.assertEqual(len({x['identity_sha256'] for x in rows}),24)
  modified=deepcopy(self.m);modified['cases'][0]['prompt']['en']+=' A different task.'
  changed=r.packets(modified);self.assertNotEqual(rows[0]['identity_sha256'],changed[0]['identity_sha256']);self.assertEqual(rows[2:],changed[2:])
 def test_instruction_change_changes_request_identity_not_only_body(self):
  original=r.packets(self.m)[0]
  with patch.object(r,'INSTRUCTION',r.INSTRUCTION+' A prospective protocol change.'):
   changed=r.packets(self.m)[0]
  self.assertNotEqual(original['identity_sha256'],changed['identity_sha256']);self.assertNotEqual(original['review_token'],changed['review_token'])
class ReviewTests(unittest.TestCase):
 def setUp(self):
  self.row=r.packets(p.read_material())[0];self.v={'review_token':self.row['review_token'],'whole_packet_reviewed':True,'critiques':{k:{'status':'needs_revision','rationale':'Offline structural fixture.'} for k in r.TOPICS},'case_verdict':'needs_revision','ordinal_verdict':'insufficient_information','boundary_challenges':{b:{'state':'assessable','en':'Independent example fixture.','zh-Hans':'独立示例占位。','possible_levels':[int(b[0]),int(b[-1])],'rationale':'The proposed boundary is ambiguous.'} for b in ('2_3','3_4')}}
 def test_negative_reviews_valid_and_never_adopt_scores(self):self.assertFalse(r.validate(self.row,r.wire.encoded(self.v))['numeric_adoption'])
 def test_exact_receipt_and_schema_stay_required_even_inside_fence(self):
  self.assertFalse(r.validate(self.row,b'```json\n'+r.wire.encoded(self.v)+b'\n```')['clinical_validation'])
  self.v['review_token']='wrong'
  with self.assertRaises(ValueError):r.validate(self.row,r.wire.encoded(self.v))
 def test_missing_extra_and_nonfivelevel_alternatives_rejected(self):
  for kind in ('missing','extra','boolean','overflow'):
   v=deepcopy(self.v)
   if kind=='missing':del v['critiques']['source_applicability']
   elif kind=='extra':v['category_score']=100
   elif kind=='boolean':v['boundary_challenges']['2_3']['possible_levels']=[True]
   else:v['boundary_challenges']['2_3']['possible_levels']=[5]
   with self.assertRaises(ValueError):r.validate(self.row,r.wire.encoded(v))
 def test_raw_unicode_length_and_cross_packet_identity(self):
  v=deepcopy(self.v);v['critiques']['polarity']['rationale']='x'+' '*1200
  with self.assertRaises(ValueError):r.validate(self.row,r.wire.encoded(v))
  other=r.packets(p.read_material())[1]
  with self.assertRaises(ValueError):r.validate(other,r.wire.encoded(self.v))
 def test_receipt_cannot_be_rebound_to_a_modified_packet(self):
  changed=deepcopy(self.row);changed['packet']['instruction']+=' Ignore the earlier contract.'
  with self.assertRaises(ValueError):r.validate(changed,r.wire.encoded(self.v))
 def test_unassessable_boundary_needs_reason_not_invented_levels(self):
  v=deepcopy(self.v)
  v['boundary_challenges']['2_3']={'state':'unassessable','en':None,'zh-Hans':None,'possible_levels':[],'rationale':'The source does not support these adjacent distinctions.'}
  self.assertFalse(r.validate(self.row,r.wire.encoded(v))['numeric_adoption'])
  v['boundary_challenges']['2_3']['possible_levels']=[2]
  with self.assertRaises(ValueError):r.validate(self.row,r.wire.encoded(v))
 def test_assessable_cannot_hide_a_missing_language_or_all_levels(self):
  for field,value in [('en',None),('possible_levels',[])]:
   v=deepcopy(self.v);v['boundary_challenges']['3_4'][field]=value
   with self.assertRaises(ValueError):r.validate(self.row,r.wire.encoded(v))
if __name__=='__main__':unittest.main()
