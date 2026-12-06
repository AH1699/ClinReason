import json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from . import native as n, report, review
from companions.comparable_panel_continuation_v2.test_panel import TestBaseline


class PanelTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name); self.book = self.root/'book.sqlite'; self.run = self.root/'run'
        self.prices = n.read(n.WORK/'PRICE_EVIDENCE.json')
        self.now = self.prices['observed_at']+100; self.mono = 100.; self.sent = []
        source = self.root/'protected'; source.write_text('History')
        locks = [self.root/'a.lock', self.root/'b.lock']
        for p in locks: p.touch()
        a = {'simulation_only':True,'fresh_cap_micro':100000000,'prior_retained_micro':158420000,
             'older_separate_liabilities_usd':'81.253258', 'protected_files':{str(source):n.old.binding.digest(source)},
             'shared_lock_paths':[str(p) for p in locks], 'blocked':{f:[] for f in n.FIELDS}}
        b = TestBaseline(self.book,a,clock=lambda:self.now)
        with b.lease():
            b.create()
            for unit,hold,outcome in [('old-completed',20000000,'accepted'),('old-unknown',25000000,'unknown')]:
                r={f:n.sha(unit+f) for f in n.FIELDS}|{'quote_micro':286890}
                spec={'unit':unit,'hold_micro':hold,'maximum_calls':1,'deadline':self.now+60,
                      'evidence_expires_at':self.now+100,'window_seconds':60,
                      'plan_sha256':n.sha(unit),'requests_sha256':n.sha([r])}
                b.admit(spec,[r]); b.claim(unit)
                b.settle(r['id'],outcome,1000 if outcome=='accepted' else None,n.sha(unit+'result'),usage_consistent=outcome=='accepted')
                if outcome=='accepted': b.claim(unit)
        self.m=n.assemble(n.FIXED_PLAN,self.prices,n.book_snapshot(self.book),self.now,{},test_only=True)
        self.store=n.Store(self.book,self.m,clock=lambda:self.now)

    def tearDown(self): self.tmp.cleanup()

    def fake(self,r):
        self.sent.append(r['id']); self.now+=.01; self.mono+=.01
        return 200,n.bridge.encoded(n.collection.software_envelope(r,level=3)),True

    def run_unit(self,send=None):
        with patch('socket.socket',side_effect=AssertionError('No network')),self.store.lease():
            n.execute(self.store,send or self.fake,self.run,monotonic=lambda:self.mono)
        return n.replay(self.run,self.book)

    def test_three_reviews_no_generation_preserve_holds_and_grades(self):
        c=self.run_unit(); self.assertEqual(c['request_outcomes'],{'accepted':3})
        self.assertEqual(c['fresh_retained_micro'],45500000); self.assertEqual(c['fresh_available_micro'],54500000)
        self.assertEqual(c['accepted_new_candidates'],0); self.assertEqual(c['inherited_candidates_preserved'],3)
        self.assertEqual(len(set(self.sent)),3)
        r=report.build(c); self.assertEqual([x['new_gap_from_argon'] for x in r['rows']],[2,2,1])
        self.assertEqual([x['old_minimax_level'] for x in r['rows']],[4,4,4])
        self.assertEqual(r['material_gaps_persisting'],2)
        with self.store.lease(),self.assertRaises(ValueError):self.store.admit(self.m['spec'],self.m['requests'])

    def test_argon_protocol_exact_except_judge_binding(self):
        selections=n.read(n.WORK/'SELECTION.json')
        for slot,selected in zip(n.FIXED_PLAN['review_slots'],selections):
            old=next(n.read(p) for p in n.preceding.RUN.glob('request-*.json') if n.read(p)['id']==selected['argon_request_id'])
            compiled=review.prepare(n.FIXED_PLAN,slot,n.FIXED_PLAN['inherited_answers'])
            oldcp=old['compiled_review']['compact_packet']; cp=compiled['compact_packet']
            self.assertEqual(cp['instruction'],oldcp['instruction']);self.assertEqual(cp['output_schema'],oldcp['output_schema'])
            left=json.loads(json.dumps(cp['payload']));right=json.loads(json.dumps(oldcp['payload']))
            left['rules'].pop('token');right['rules'].pop('token');self.assertEqual(left,right)
            for key in ('answer','context','anchor','definition','catalog','critical_definitions'):
                self.assertEqual(cp['host'][key],oldcp['host'][key])
            self.assertEqual(compiled['settings']['model'],'MiniMax-M3')
            self.assertNotEqual(compiled['identity_sha256'],old['id'])
        with self.assertRaises(ValueError):n.design.candidate_body()

    def test_first_invalid_review_stops_no_replacement(self):
        def send(r):
            v=n.collection.software_envelope(r);v['choices'][0]['message']['content']='{}'
            self.sent.append(r['id']);return 200,n.bridge.encoded(v),True
        c=self.run_unit(send);self.assertEqual(c['request_outcomes'],{'rejected':1,'not_dispatched':2})
        self.assertEqual(report.build(c)['inconclusive'],3)

    def test_unknown_stops_no_retry(self):
        def send(r):self.sent.append(r['id']);raise TimeoutError()
        c=self.run_unit(send);self.assertEqual(c['request_outcomes'],{'unknown':1,'not_dispatched':2})
        self.assertEqual(len(self.sent),1)

    def test_usage_mismatch_stops(self):
        def send(r):
            v=n.collection.software_envelope(r);v['usage']['total_tokens']+=1
            return 200,n.bridge.encoded(v),True
        self.assertEqual(self.run_unit(send)['request_outcomes'],{'unknown':1,'not_dispatched':2})

    def test_deadline_no_successor(self):
        def send(r):v=self.fake(r);self.now+=n.WINDOW;self.mono+=n.WINDOW;return v
        c=self.run_unit(send);self.assertEqual(c['request_outcomes'],{'accepted':1,'not_dispatched':2})

    def test_rollback_cap_and_exclusive_owner(self):
        before=n.old.binding.digest(self.book)
        with self.store.lease():
            def fail():raise RuntimeError('rollback')
            with self.assertRaises(RuntimeError):self.store.admit(self.m['spec'],self.m['requests'],before_commit=fail)
        self.assertEqual(n.old.binding.digest(self.book),before)
        with self.store.lease(),self.assertRaises(BlockingIOError):
            with n.Store(self.book,self.m,clock=lambda:self.now).lease():pass
        m=json.loads(json.dumps(self.m))
        with patch.object(n,'HOLD',56000000):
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
            r=n.collection.request(n.FIXED_PLAN,t,n.FIXED_PLAN['inherited_answers'],self.prices,self.now)
            raw=n.bridge.encoded(n.collection.software_envelope(r,level=3));seen=[]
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


if __name__=='__main__':unittest.main()
