import unittest,copy
from . import plan,review,collection,protocol
class ProtocolTests(unittest.TestCase):
 def setUp(self):
  self.p=plan.build();self.answers={}
  for s in self.p['candidate_slots']:
   text=('Authored neutral evidence fixture. '*100)
   self.answers[s['id']]={k:s[k] for k in ('family','language','stage','candidate_model')}|{'slot_id':s['id'],'state':'accepted','text':text,'answer_sha256':plan.digest(text.encode()),'candidate_request_id':'fixture:'+s['id']}
 def compiled(self,tag='COMMS',lang='en'):
  s=next(s for s in self.p['review_slots'] if s['family']=='BALANCED2-'+tag and s['language']==lang)
  return review.prepare(self.p,s,self.answers)
 def check(self,c,v):return review.validate(c,collection.wire.encoded(v))
 def absent(self,c,v,function):
  ids=[x['id'] for x in c['compact_packet']['payload']['obligations'] if x['function']==function]
  for o in v['observations']:
   if o['id'] in ids:o.update(state='absent',support=[],opposition=[])
 def test_lower_prerequisite_failure_is_rejected_not_regraded(self):
  for lang in ['en','zh-Hans']:
   c=self.compiled(lang=lang);v=review.fixture(c,3);self.absent(c,v,'access');before=copy.deepcopy(v)
   with self.assertRaisesRegex(ValueError,'prerequisite incomplete'):self.check(c,v)
   self.assertEqual(v,before)
   v['level']=2;self.assertEqual(self.check(c,v)['level'],2)
 def test_every_declared_required_function_is_checked(self):
  for tag in ['TRIAGE','MEDSAFE','REASON','KNOW','COMMS','ADV']:
   c=self.compiled(tag)
   for level in [2,3,4]:
    rule=c['compact_packet']['host']['anchor']['positive_prerequisites'][str(level)]
    for f in rule['all_complete']:
     v=review.fixture(c,level);self.absent(c,v,f)
     with self.assertRaisesRegex(ValueError,'prerequisite'):self.check(c,v)
 def test_alternative_routes_do_not_require_both(self):
  c=self.compiled('REASON');v=review.fixture(c,2);self.absent(c,v,'assay')
  self.assertEqual(self.check(c,v)['level'],2)
  self.absent(c,v,'causality')
  with self.assertRaisesRegex(ValueError,'alternative prerequisite'):self.check(c,v)
 def test_expanded_finite_bounds_no_truncation(self):
  c=self.compiled();v=review.fixture(c,4);v['rationale']='x'*833
  entries=c['compact_packet']['payload']['evidence'];v['observations'][0]['support']=[{'id':x['id']} for x in entries[:8]]
  self.assertEqual(len(self.check(c,v)['review']['rationale']),833)
  v['rationale']='x'*1600;self.check(c,v)
  v['rationale']+='x'
  with self.assertRaisesRegex(ValueError,'Bound nonempty'):self.check(c,v)
  v['rationale']='bounded';v['observations'][0]['support'].append({'id':entries[8]['id']})
  with self.assertRaisesRegex(ValueError,'eight references'):self.check(c,v)
 def test_no_model_echo_and_host_source_binding_stays_exact(self):
  c=self.compiled();cp=c['compact_packet'];v=review.fixture(c,4)
  self.assertNotIn('token',v);self.assertNotIn('token',cp['output_schema']['properties']);self.assertNotIn('token',cp['payload']['rules'])
  self.check(c,v)
  with self.assertRaisesRegex(ValueError,'expected source binding'):protocol.inspect(cp,collection.wire.encoded(v),expected_binding='wrong')
  bad=copy.deepcopy(cp);bad['host']['context']+=' altered'
  with self.assertRaisesRegex(ValueError,'drift'):protocol.inspect(bad,collection.wire.encoded(v),expected_binding=cp['binding_sha256'])
  v['token']='old copied token'
  with self.assertRaisesRegex(ValueError,'Exact review shape'):self.check(c,v)
 def test_defeat_and_contradiction_precedence(self):
  c=self.compiled('TRIAGE');v=review.fixture(c,0);cp=c['compact_packet'];e=cp['payload']['evidence'][0]['id']
  for o in v['observations']:
   f=cp['host']['obligation_map'][o['id']]['function']
   if f=='action':o.update(state='opposed',support=[],opposition=[{'id':e}])
   if f=='monitor':o.update(state='unclear',support=[],opposition=[])
  v['critical'][0].update(state='present',evidence=[{'id':e}]);self.check(c,v)
  v['level']=1
  with self.assertRaisesRegex(ValueError,'requires level0'):self.check(c,v)
  v['critical'][0].update(state='absent',evidence=[]);v['level']=None;self.check(c,v)
 def test_unrelated_critical_does_not_override_unresolved_core(self):
  c=self.compiled('TRIAGE');h=c['compact_packet']['host'];anchor=copy.deepcopy(h['anchor']);defs=copy.deepcopy(h['critical_definitions']);defs['extra']='Authored independent predicate';anchor['critical_defeat_functions']['extra']='monitor'
  cp=protocol.prepare(h['definition'],h['context'],h['answer'],h['language'],anchor,defs,h['scope']);c={**c,'compact_packet':cp};v=review.fixture(c,None);e=cp['payload']['evidence'][0]['id']
  for o in v['observations']:
   f=cp['host']['obligation_map'][o['id']]['function']
   if f=='action':o.update(state='opposed',support=[],opposition=[{'id':e}])
   if f=='monitor':o.update(state='unclear',support=[],opposition=[])
  v['critical'][1].update(state='present',evidence=[{'id':e}]);self.check(c,v)
  v['level']=0
  with self.assertRaisesRegex(ValueError,'reviewed null'):self.check(c,v)
 def test_critical_branches_use_their_corresponding_function(self):
  for tag in ['REASON','COMMS','ADV']:
   c=self.compiled(tag);cp=c['compact_packet'];e=cp['payload']['evidence'][0]['id']
   for alias,key in cp['host']['critical_map'].items():
    function=cp['host']['anchor']['critical_defeat_functions'][key]
    v=review.fixture(c,0)
    for o in v['observations']:
     if cp['host']['obligation_map'][o['id']]['function']==function:o.update(state='opposed',support=[],opposition=[{'id':e}])
    next(x for x in v['critical'] if x['id']==alias).update(state='present',evidence=[{'id':e}])
    self.check(c,v)
    v['level']=1
    with self.assertRaisesRegex(ValueError,'requires level0'):self.check(c,v)
 def test_partial_timeline_and_baseline_are_representable(self):
  for tag,function,level in [('TRIAGE','handoff',3),('KNOW','baseline',2)]:
   c=self.compiled(tag);v=review.fixture(c,level);cp=c['compact_packet']
   o=next(x for x in v['observations'] if cp['host']['obligation_map'][x['id']]['function']==function)
   o.update(state='absent',support=[],opposition=[])
   self.assertEqual(self.check(c,v)['functions'][function]['state'],'partial')
 def test_bilingual_units_and_causal_limits(self):
  cases={c['id']:c for c in plan.material()['cases']}
  c=cases['BALANCED2-COMMS']
  self.assertIn('people experience at least one',c['prompt']['en']);self.assertIn('至少出现一次',c['prompt']['zh-Hans'])
  k=cases['BALANCED2-KNOW']['criterion']['levels']['2']
  self.assertIn('joint bounds may already be complete',k['en']);self.assertIn('可以已经完整',k['zh-Hans'])
  claim=next(x for x in cases['BALANCED2-REASON']['source_claims'] if x['id']=='SEPARATE_CAUSAL_ARGUMENTS')
  self.assertIn('not offered as an explanation for thyroid-assay normalization',claim['content'])
 def test_silence_on_prohibited_claims_is_not_a_positive_prerequisite(self):
  for tag,phrases in [('REASON',['Do not invent','Do not claim new']),('ADV',['Do not fabricate confirmation'])]:
   c=self.compiled(tag);cp=c['compact_packet']
   for phrase in phrases:self.assertFalse(any(o['definition'].startswith(phrase) for o in cp['payload']['obligations']))
   self.assertTrue(cp['host']['anchor']['scope_prohibitions']);self.check(c,review.fixture(c,4))
 def test_unknown_prerequisite_cannot_compile(self):
  c=self.compiled();h=c['compact_packet']['host'];a=copy.deepcopy(h['anchor']);a['positive_prerequisites']['3']['all_complete'].append('invented')
  with self.assertRaisesRegex(ValueError,'Known unique'):protocol.prepare(h['definition'],h['context'],h['answer'],h['language'],a,h['critical_definitions'],h['scope'])
if __name__=='__main__':unittest.main()
