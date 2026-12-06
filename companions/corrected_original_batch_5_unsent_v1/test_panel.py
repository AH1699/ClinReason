import json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from . import native as n, report, review
from companions.shared_overcredit_check_v1.authority import Bootstrap
class TestBaseline(Bootstrap):
 def admit(self,spec,requests,**kw):
  from companions.authority_cap_v1.store import AuthorityCapStore,POLICY_SHA
  return AuthorityCapStore.admit(self,{**spec,'charge_carry_policy_sha256':POLICY_SHA},requests,**kw)
 def state(self,db):
  result=super().state(db)
  for row in result['epoch']:row['authority']=n.sha(json.loads(row['authority']))
  return result



def fixture_answers():
 answers={}
 for s in n.FIXED_PLAN['candidate_slots']:
  text='Disposable software answer. No clinical evidence.'
  answers[s['id']]={k:s[k] for k in ('family','language','stage','candidate_model')}|{'slot_id':s['id'],'state':'accepted','text':text,'answer_sha256':n.bridge.digest(text.encode()),'candidate_request_id':'fixture:'+s['id'],'candidate_payload_sha256':n.sha(s)}
 return answers

class PanelTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name); self.book = self.root/'book.sqlite'; self.run = self.root/'run'
        self.prices = n.read(n.WORK/'PRICE_EVIDENCE.json')
        self.now = self.prices['observed_at']+100; self.mono = 100.; self.sent = []
        source = self.root/'protected'; source.write_text('History')
        locks = [self.root/'a.lock', self.root/'b.lock']
        for p in locks: p.touch()
        a = {'simulation_only':True,'fresh_cap_micro':200000000,'prior_retained_micro':414720000,
             'older_separate_liabilities_usd':'81.253258', 'protected_files':{str(source):n.old.binding.digest(source)},
             'shared_lock_paths':[str(p) for p in locks], 'blocked':{f:[] for f in n.FIELDS}}
        b = TestBaseline(self.book,a,clock=lambda:self.now)
        with b.lease():
            b.create()
            for unit,hold,outcome in [('old-completed',93600000,'accepted'),('old-unknown',5000000,'unknown')]:
                r={f:n.sha(unit+f) for f in n.FIELDS}|{'quote_micro':286890}
                spec={'unit':unit,'hold_micro':hold,'maximum_calls':1,'deadline':self.now+60,
                      'evidence_expires_at':self.now+100,'window_seconds':60,
                      'plan_sha256':n.sha(unit),'requests_sha256':n.sha([r])}
                b.admit(spec,[r]); b.claim(unit)
                b.settle(r['id'],outcome,1000 if outcome=='accepted' else None,n.sha(unit+'result'),usage_consistent=outcome=='accepted')
                if outcome=='accepted': b.claim(unit)
        original=n.origin_manifest(); rows=[{k:t[k] for k in n.FIELDS}|{'quote_micro':t['quote_micro']} for t in original['templates']]
        with b.lease():
            spec={'unit':n.preceding.UNIT,'hold_micro':17600000,'maximum_calls':108,'deadline':self.now+60,'evidence_expires_at':self.now+100,'window_seconds':60,'plan_sha256':n.sha('stopped-original'),'requests_sha256':n.sha(rows)}
            b.admit(spec,rows)
            with b.transaction() as db:
                b._close(db,n.preceding.UNIT,'identity_or_admission_guard');b.event(db,'test_origin_stopped_before_claim')
        self.m=n.assemble(n.FIXED_PLAN,self.prices,n.book_snapshot(self.book),self.now,{},test_only=True)
        self.store=n.Store(self.book,self.m,clock=lambda:self.now)

    def tearDown(self): self.tmp.cleanup()

    def fake(self,r):
        self.sent.append(r['id']); self.now+=.01; self.mono+=.01
        d=n.collection.software_envelope(r,level=3)
        if r['provider']=='google':
            d['usage']['total_cached_tokens']=25;d['usage']['cached_tokens_by_modality']=[{'modality':'text','tokens':25}]
        return 200,n.bridge.encoded(d),True

    def run_unit(self,send=None):
        with patch('socket.socket',side_effect=AssertionError('No network')),self.store.lease():
            n.execute(self.store,send or self.fake,self.run,monotonic=lambda:self.mono)
        return n.replay(self.run,self.book)

    def test_price_observation_binding(self):
        n.verify_price_binding(self.prices)
        wrong=json.loads(json.dumps(self.prices));wrong['rates']['google']['output_rate_per_million_usd']='1.00'
        with self.assertRaises(ValueError):n.verify_price_binding(wrong)
        wrong=json.loads(json.dumps(self.prices));wrong['observed_at']+=1
        with self.assertRaises(ValueError):n.verify_price_binding(wrong)

    def test_full_bilingual_check_and_sources(self):
        c=self.run_unit();self.assertEqual(c['request_outcomes'],{'accepted':108})
        self.assertEqual(c['fresh_retained_micro'],133800000);self.assertEqual(c['fresh_available_micro'],66200000)
        self.assertEqual(c['retained_exposure']['retained_micro'],133800000);self.assertEqual(c['retained_exposure']['available_micro'],66200000)
        self.assertEqual(next(x for x in c['retained_exposure']['units'] if x['unit']=='old-unknown')['unresolved_reserve_inside_hold_micro'],286890)
        self.assertEqual(c['accepted_new_candidates'],36);self.assertEqual(c['inherited_candidates_preserved'],0)
        self.assertEqual(len(set(self.sent)),108);r=report.build(c);self.assertEqual(r['counts']['numeric'],72)
        self.assertEqual({x['language'] for x in r['rows']},{'en','zh-Hans'})
        self.assertEqual(len({x['model'] for x in r['rows']}),3)
        self.assertEqual(c['current_allowance_cap_micro'],200000000)
        self.assertIsNone(r['overall_arithmetic'])
        with self.store.lease(),self.assertRaises(ValueError):self.store.admit(self.m['spec'],self.m['requests'])

    def test_first_invalid_review_stops_no_replacement(self):
        def send(r):
            v=n.collection.software_envelope(r);v['steps'][0]['content'][0]['text']=''
            self.sent.append(r['id']);return 200,n.bridge.encoded(v),True
        c=self.run_unit(send);self.assertEqual(c['request_outcomes'],{'rejected':1,'not_dispatched':107})
        self.assertEqual(report.build(c)['counts']['missing'],72)

    def test_failed_candidate_skips_two_reviews_without_refill(self):
        def send(r):
            v=n.collection.software_envelope(r,level=3);self.sent.append(r['id']);self.now+=.01;self.mono+=.01
            if r['slot_id']==n.FIXED_PLAN['candidate_slots'][1]['id']:v['steps'][0]['content'][0]['text']=''
            return 200,n.bridge.encoded(v),True
        c=self.run_unit(send)
        self.assertEqual(c['request_outcomes'],{'accepted':105,'rejected':1,'not_dispatched':2})
        self.assertEqual(c['accepted_new_candidates'],35);self.assertEqual(c['accepted_review_packets'],70)
        self.assertEqual(report.build(c)['counts']['missing'],2)

    def test_unknown_stops_no_retry(self):
        def send(r):self.sent.append(r['id']);raise TimeoutError()
        c=self.run_unit(send);self.assertEqual(c['request_outcomes'],{'unknown':1,'not_dispatched':107})
        self.assertEqual(len(self.sent),1)

    def test_usage_mismatch_stops(self):
        def send(r):
            v=n.collection.software_envelope(r);v['usage']['total_tokens']+=1
            return 200,n.bridge.encoded(v),True
        self.assertEqual(self.run_unit(send)['request_outcomes'],{'unknown':1,'not_dispatched':107})

    def test_deadline_no_successor(self):
        def send(r):v=self.fake(r);self.now+=n.WINDOW;self.mono+=n.WINDOW;return v
        c=self.run_unit(send);self.assertEqual(c['request_outcomes'],{'accepted':1,'not_dispatched':107})

    def test_rollback_cap_and_exclusive_owner(self):
        before=n.old.binding.digest(self.book)
        with self.store.lease():
            def fail():raise RuntimeError('rollback')
            with self.assertRaises(RuntimeError):self.store.admit(self.m['spec'],self.m['requests'],before_commit=fail)
        self.assertEqual(n.old.binding.digest(self.book),before)
        with self.store.lease(),self.assertRaises(BlockingIOError):
            with n.Store(self.book,self.m,clock=lambda:self.now).lease():pass
        m=json.loads(json.dumps(self.m))
        with patch.object(n,'HOLD',195000000):
            m['spec']['hold_micro']=n.HOLD;m['spec']['runtime_contract_sha256']=n.contract(m)
            m.pop('manifest_sha256');m['manifest_sha256']=n.sha(m);s=n.Store(self.book,m,clock=lambda:self.now)
            with s.lease(),self.assertRaises(ValueError):s.admit(m['spec'],m['requests'])

    def test_duplicate_identity_refused(self):
        with self.store.lease():
            self.store.admit(self.m['spec'],self.m['requests'])
            r=n.collection.request(n.FIXED_PLAN,self.m['templates'][0],n.FIXED_PLAN['inherited_answers'],self.prices,self.now)
            self.store.claim_bound(0,r);self.store.settle(r['id'],'accepted',100,n.sha('result'),usage_consistent=True)
            q=n.collection.request(n.FIXED_PLAN,self.m['templates'][1],n.FIXED_PLAN['inherited_answers'],self.prices,self.now)
            q.update({f:r[f] for f in n.FIELDS})
            with self.assertRaises(ValueError):self.store.claim_bound(1,q)

    def test_exact_one_use_transport(self):
        for t in self.m['templates']:
            r=n.collection.request(n.FIXED_PLAN,t,fixture_answers() if t['kind']=='judge' else {},self.prices,self.now)
            raw=n.bridge.encoded(n.collection.software_envelope(r,level=3));seen=[]
            saved=n.bridge.strict_json(n.bridge.encoded(r),n.bridge.LIMIT)
            self.assertEqual(n.collection.capture(r,200,raw,True),n.collection.capture(saved,200,raw,True))
            class Response:
                status=200
                def read(self,limit):return raw
                def getheader(self,name):return str(len(raw))
            class Connection:
                def __init__(self,host,timeout):pass
                def request(self,method,path,body,headers):seen.append(body)
                def getresponse(self):return Response()
                def close(self):pass
            transport=n.Transport(Connection,lambda provider:'not-a-key')
            transport.authorize(r,{k:r[k] for k in n.FIELDS})
            self.assertEqual(transport(r),(200,raw,True));self.assertEqual(seen,[n.bridge.encoded(r['body'])])
            with self.assertRaises(ValueError):transport(r)



class ComparabilityTests(unittest.TestCase):
 def test_frozen_plan_tasks_and_rubrics_identical(self):
  from companions.corrected_original_batch_5 import plan
  self.assertEqual(n.FIXED_PLAN,plan.build())
 def test_all_candidate_and_review_payloads_identities_unchanged(self):
  from companions.corrected_original_batch_5_cache_v1 import collection as old
  prices=n.read(n.WORK/'PRICE_EVIDENCE.json');now=prices['observed_at']+100
  answers=fixture_answers()
  for template in n.templates(n.FIXED_PLAN,prices,now):
   self.assertEqual(n.collection.request(n.FIXED_PLAN,template,{} if template['kind']=='candidate' else answers,prices,now),old.request(n.FIXED_PLAN,template,{} if template['kind']=='candidate' else answers,prices,now))
 def test_old_and_new_review_receipts_identical(self):
  from companions.corrected_original_batch_5_cache_v1 import collection as old
  prices=n.read(n.WORK/'PRICE_EVIDENCE.json');now=prices['observed_at']+100
  answers=fixture_answers()
  for template in n.templates(n.FIXED_PLAN,prices,now):
   req=n.collection.request(n.FIXED_PLAN,template,{} if template['kind']=='candidate' else answers,prices,now)
   raw=n.bridge.encoded(n.collection.software_envelope(req,level=3))
   self.assertEqual(n.collection.capture(req,200,raw,True),old.capture(req,200,raw,True))

class OriginGuardTests(PanelTests):
 def test_reject_consumed_and_already_owned_origin(self):
  for state in ['accepted','unknown','intent']:
   m=json.loads(json.dumps(self.m)); row=next(r for r in m['prior']['tables']['requests'] if r['unit']==n.preceding.UNIT);row['state']=state
   with self.assertRaises(ValueError):n.origin_proof(m)
  m=json.loads(json.dumps(self.m));m['prior']['tables']['units'].append({'id':'other-continuation','state':'closed','spec':json.dumps({'recovery_origins':m['spec']['recovery_origins']})})
  with self.assertRaises(ValueError):n.origin_proof(m)
 def test_per_hold_unknown_reserve_not_reused(self):
  from companions.authority_cap_v1.store import retained_exposure
  with self.store.lease():
   self.store.admit(self.m['spec'],self.m['requests']);r=n.collection.request(n.FIXED_PLAN,self.m['templates'][0],{},self.prices,self.now)
   self.store.claim_bound(0,r)
   with self.store.transaction() as db:
    e=retained_exposure(db,self.store.a);u=next(x for x in e['units'] if x['unit']==n.UNIT)
    self.assertEqual(u['unresolved_reserve_inside_hold_micro'],r['quote_micro'])
    db.execute('UPDATE units SET held=1 WHERE id=?',(n.UNIT,))
    with self.assertRaises(ValueError):retained_exposure(db,self.store.a)
    db.execute('UPDATE units SET held=? WHERE id=?',(n.HOLD,n.UNIT))
# Avoid duplicating inherited test cases: attach only the two additional behaviors.
PanelTests.test_reject_consumed_and_already_owned_origin=OriginGuardTests.test_reject_consumed_and_already_owned_origin
PanelTests.test_per_hold_unknown_reserve_not_reused=OriginGuardTests.test_per_hold_unknown_reserve_not_reused
del OriginGuardTests
if __name__=='__main__':unittest.main()
