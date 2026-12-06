import json,unittest
from copy import deepcopy
from . import review as r,bridge,analysis
class ReviewTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.config=r.material();cls.rows=r.packets(cls.config)
 def test_scope_and_blinding(self):
  self.assertEqual(len(self.rows),14)
  for row in self.rows:
   s=json.dumps(row['packet']);self.assertNotIn('authored_observations',s);self.assertNotIn('stipulated_facts',s);self.assertNotIn('authored_review',s)
  self.assertEqual([x['id'] for x in self.config['branch_payload']['answers']],[f'branch-{i:03d}' for i in range(12)])
 def test_all_fixtures_accepted_without_gold_comparison(self):
  for row in self.rows:r.validate(row,bridge.encoded(r.fixture(row)))
 def test_wrong_binding_and_cross_context_evidence_rejected(self):
  row=self.rows[0];v=r.fixture(row);key=next(iter(v['observations']));p=row['packet']['payload']['records'][0]['packet']
  v['observations'][key]['binding_sha256']='0'*64
  with self.assertRaises(ValueError):r.validate(row,bridge.encoded(v))
  v=r.fixture(row);o=v['observations'][key]['obligations'][0];o['state']='supported';o['support_ids']=[next(x['id'] for x in p['catalog']['entries'] if x['example_id']=='context')]
  with self.assertRaises(ValueError):r.validate(row,bridge.encoded(v))
 def test_missing_not_absent_and_unknown_grade_rejected(self):
  row=self.rows[0];v=r.fixture(row);v['observations'].pop(next(iter(v['observations'])))
  with self.assertRaises(ValueError):r.validate(row,bridge.encoded(v))
  row=self.rows[-1];v=r.fixture(row);v['branches']['branch-000']['proposed_level']=5
  with self.assertRaises(ValueError):r.validate(row,bridge.encoded(v))
 def test_branch_semantic_disagreement_is_retained(self):
  row=self.rows[-1];v=r.fixture(row);v['branches']['branch-000']['proposed_level']=4
  self.assertEqual(r.validate(row,bridge.encoded(v))['review']['branches']['branch-000']['proposed_level'],4)
 def test_unknown_reference_quote_refused(self):
  row=self.rows[-1];v=r.fixture(row);v['branches']['branch-000']['answer_quotes']=['not in this answer']
  with self.assertRaises(ValueError):r.validate(row,bridge.encoded(v))
 def test_missing_analysis_keeps_all_denominators(self):
  a=analysis.analyze({'groups':[],'request_outcomes':{'not_dispatched':14}})
  self.assertEqual(len(a['observation_rows']),48);self.assertEqual(len(a['branch_rows']),24)
  self.assertTrue(all(x['missing_observations']==12 and x['missing_branches']==6 for x in a['judge_language'].values()))
if __name__=='__main__':unittest.main()
