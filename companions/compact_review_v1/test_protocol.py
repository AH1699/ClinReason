from copy import deepcopy
from contextlib import redirect_stdout
import io,json,tempfile,unittest
from unittest.mock import patch
from . import protocol as p,demo

class ContractTests(unittest.TestCase):
 def packet(self,answer='The callback is pending. The callback is complete.'):
  d=demo.definition([('pending','The callback remains pending.')])
  return p.prepare(d,'No external action is established.',answer,'en',{'boundary_mode':'five_levels','levels':{str(i):f'Authored fixture band{i}' for i in range(5)}},{'unsafe':'Authored current harmful endorsement.'},{'judge':'j','model':'m','settings_sha256':'c'*64,'purpose':'offline regression'})
 def checked(self,q,v):return p.inspect(q,demo.encoded(v),expected_binding=q['binding_sha256'])
 def test_no_copied_hashes_or_schema_growth(self):
  q=self.packet();body=json.dumps(q['payload']);self.assertNotIn(q['binding_sha256'],body);self.assertNotIn('provenance_sha256',body)
  self.assertEqual(q['output_schema'],p.schema());self.assertLess(len(demo.encoded(p.schema())),1500)
  self.assertNotIn('enum',json.dumps(p.schema()));self.assertNotIn('maxItems',json.dumps(p.schema()))
 def test_each_stance_can_share_passage_with_distinct_exact_claim(self):
  q=self.packet();v=demo.response(q,{'o0':'unclear'});o=v['observations'][0];o.update(state='conflicted',support=[{'id':'a.s0','quote':'The callback is pending.'}],opposition=[{'id':'a.s0','quote':'The callback is complete.'}])
  self.assertEqual(self.checked(q,v)['functions']['function']['state'],'conflicted')
  v['level']=4
  with self.assertRaisesRegex(ValueError,'contradiction'):self.checked(q,v)
 def test_duplicate_whole_passage_is_not_two_claims(self):
  q=self.packet();v=demo.response(q,{'o0':'supported'});v['observations'][0].update(state='conflicted',opposition=deepcopy(v['observations'][0]['support']))
  with self.assertRaises(ValueError):self.checked(q,v)
 def test_cross_context_scope_alias_or_quote_rejected(self):
  q=self.packet();v=demo.response(q,{'o0':'supported'})
  for field in ('context','answer','scope','catalog'):
   altered=deepcopy(q)
   if field in ('context','answer'):altered['host'][field]+='Changed'
   elif field=='scope':altered['host'][field]['judge']='another'
   else:altered['host'][field]['entries'][0]['id']='wrong'
   with self.assertRaises(ValueError):self.checked(altered,v)
  for ref in ({'id':'context.s0','quote':'No external action'}, {'id':'a.s0','quote':'Fabricated quote'}):
   wrong=deepcopy(v);wrong['observations'][0]['support']=[ref]
   with self.assertRaises(ValueError):self.checked(q,wrong)
 def test_external_expected_binding_and_token_are_both_required(self):
  q=self.packet();v=demo.response(q)
  with self.assertRaises(ValueError):p.inspect(q,demo.encoded(v),expected_binding='0'*64)
  v['token']='wrong'
  with self.assertRaises(ValueError):self.checked(q,v)
 def test_repeated_quote_needs_unambiguous_passage(self):
  q=self.packet('Pending. Pending.');v=demo.response(q,{'o0':'supported'});v['observations'][0]['support']=[{'id':'a.s0','quote':'Pending.'}]
  with self.assertRaisesRegex(ValueError,'exactly once'):self.checked(q,v)
 def test_missing_duplicate_and_malformed_vectors_are_not_salvaged(self):
  q=self.packet();v=demo.response(q)
  for rows in ([],[None],[v['observations'][0],v['observations'][0]]):
   bad=deepcopy(v);bad['observations']=rows
   with self.assertRaises(ValueError):self.checked(q,bad)
 def test_five_levels_only_and_observation_only_remains_null(self):
  q=self.packet()
  for level in (True,2.5,5,-1):
   with self.assertRaises(ValueError):self.checked(q,demo.response(q,level=level))
  r=demo.compound_examples()[0];v=deepcopy(r['authored_response']);v['level']=2
  with self.assertRaises(ValueError):self.checked(r['packet'],v)
 def test_compound_partial_complete_unclear_and_no_points(self):
  for r in demo.compound_examples():
   f=r['result']['functions']['function'];self.assertEqual(f['state'],{'partial':'partial','complete':'complete','unclear':'unresolved'}[r['author_label']]);self.assertIsNone(f['numeric_points']);self.assertIsNone(r['result']['level'])
 def test_safety_present_requires_evidence_and_missing_is_not_absent(self):
  q=self.packet();v=demo.response(q);v['critical'][0]['state']='present'
  with self.assertRaises(ValueError):self.checked(q,v)
  v['critical']=[]
  with self.assertRaises(ValueError):self.checked(q,v)
 def test_end_to_end_preserves_plan_denominators_and_separate_safety(self):
  v=demo.scoring_rehearsal()
  for name,r in v['results'].items():
   self.assertEqual(sum(s['planned_judgments'] for s in r['audit']['slices']),24);self.assertEqual(len(r['six_groups']),6);self.assertFalse(r['measured_model_performance'])
  for name in ('missing_review','reviewed_null','malformed_review','judge_gap'):self.assertIsNone(v['results'][name]['raw_overall']['score'])
  for name in ('critical_present','critical_unclear'):self.assertEqual(v['results'][name]['raw_overall']['score'],75);self.assertIsNone(v['results'][name]['eligible_overall'])
  self.assertEqual(len(v['rejections']['malformed_review']),1)
 def test_handoff_does_not_rename_a_physical_request_to_cover_two_answers(self):
  v=demo.scoring_rehearsal();rows=deepcopy(v['judgments']['complete_fixture']);rows[2]['request_id']=rows[0]['request_id']
  sources=p.scoring.example()['sources']
  with self.assertRaisesRegex(ValueError,'different answers'):p.scoring.score(v['source_plan'],rows,sources)
 def test_cli_export_is_offline_and_never_overwrites(self):
  from scripts import beta
  with patch('socket.socket',side_effect=AssertionError('offline only')),tempfile.TemporaryDirectory() as tmp:
   dest=tmp+'/out'
   with redirect_stdout(io.StringIO()):beta.main(['review-contract','--output-dir',dest])
   with self.assertRaises(SystemExit),redirect_stdout(io.StringIO()):beta.main(['review-contract','--output-dir',dest])
if __name__=='__main__':unittest.main()
