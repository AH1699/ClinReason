"""Offline compilation and duplicate classification; no ledger or transport."""
from copy import deepcopy
import unittest,os,subprocess,sys
from . import native as n, duplicates as d
from companions.large_batch1_v8 import plan as previous_plan, collection as previous_collection


class DuplicateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prices=n.read(n.design.PRICE)
        cls.now=cls.prices['observed_at']+100
        cls.templates=n.templates(n.FIXED_PLAN,cls.prices,cls.now)
        cls.accepted={}
        cls.requests=[]
        for t in cls.templates:
            r=n.collection.request(n.FIXED_PLAN,t,cls.accepted,cls.prices,cls.now)
            cls.requests.append(r)
            if r['kind']=='candidate':
                env=n.collection.software_envelope(r)
                text='{"usable_units":24,"boxes":6,"review_status":"pending"}'
                if t['position']>=14:
                    if r['provider']=='google':env['steps'][0]['content'][0]['text']=text
                    else:env['choices'][0]['message']['content']=text
                cap=n.collection.capture(r,200,n.bridge.encoded(env),True)
                cls.accepted[r['slot_id']]=cap['evaluation']['answer']

    def source(self,position=56,unknown=False,rejected=False):
        r=self.requests[position]
        cap=n.collection.capture(r,200,n.bridge.encoded(n.collection.software_envelope(r,3)),True)
        saved={'capture':cap,'decision_state':'accepted'}
        if unknown:
            saved['decision_state']='usage_inconsistent';cap['evaluation']['accounting']=None
        if rejected:
            saved['decision_state']='rejected_known_charge';cap['evaluation']['outcome']='rejected'
            cap['evaluation']['review_receipt']=None
        return d.completed_entry(position,r,saved,'a'*64,'b'*64)

    def test_all84_requests_and_plan_exactly_equal_v8(self):
        self.assertEqual(n.FIXED_PLAN,previous_plan.build())
        for t,r in zip(self.templates,self.requests):
            old=previous_collection.request(previous_plan.build(),t,self.accepted,self.prices,self.now)
            self.assertEqual(r,old)

    def test_all3_unadmitted_plans_and_candidate_requests_equal_v8(self):
        code="""from companions.large_batch1_v9 import plan as new
from companions.large_batch1_v8 import plan as old
p=new.build();q=old.build();assert p==q
price=new.read(new.PRICE);now=price['observed_at']+100
for ns,os in zip(p['candidate_slots'],q['candidate_slots']):
 assert new.candidate_request(p,ns,price['native_observation'],now)==old.candidate_request(q,os,price['native_observation'],now)
"""
        for index in (13,14,15):
            with self.subTest(index=index):
                done=subprocess.run([sys.executable,'-c',code],cwd=n.ROOT,
                    env={**os.environ,'CLINREASON_BATCH1_UNIT':str(index)},capture_output=True,text=True)
                self.assertEqual(done.returncode,0,done.stderr)

    def test_exact_json_duplicates_preserve_distinct_slots(self):
        source=self.source()
        proof=d.evidence(60,self.requests[60],[source])
        self.assertEqual(proof['source_position'],56)
        self.assertNotEqual(proof['slot_id'],proof['source_slot_id'])
        self.assertTrue(proof['no_transport'] and proof['no_grade_reuse'] and proof['planned_review_remains_missing'])
        self.assertEqual(proof['identity'],{k:self.requests[56][k] for k in d.FIELDS})
        self.assertEqual(proof['source_capture_sha256'],'b'*64)

    def test_each_language_and_judge_are_distinct(self):
        source=self.source()
        for pos in (57,58,59):
            self.assertIsNone(d.evidence(pos,self.requests[pos],[source]))
        self.assertIsNotNone(d.evidence(61,self.requests[61],[self.source(57)]))
        self.assertIsNotNone(d.evidence(62,self.requests[62],[self.source(58)]))
        self.assertIsNotNone(d.evidence(63,self.requests[63],[self.source(59)]))

    def test_partial_identity_or_wire_match_never_qualifies(self):
        source=self.source()
        for field in d.WIRE_FIELDS:
            r=deepcopy(self.requests[60]);r[field]='different'
            self.assertIsNone(d.evidence(60,r,[source]),field)

    def test_unknown_and_provisional_receipts_never_qualify(self):
        self.assertIsNone(self.source(unknown=True))
        r=self.requests[56]
        cap=n.collection.capture(r,200,n.bridge.encoded(n.collection.software_envelope(r,3)),True)
        for field,value in (('complete',False),('http_status',429)):
            c=deepcopy(cap);c[field]=value
            self.assertIsNone(d.completed_entry(56,r,{'capture':c,'decision_state':'accepted'},'a','b'))
        cap['evaluation']['accounting_is_provisional']=True
        self.assertIsNone(d.completed_entry(56,r,{'capture':cap,'decision_state':'accepted'},'a','b'))

    def test_completed_rejection_stays_missing_without_retry(self):
        source=self.source(rejected=True)
        proof=d.evidence(60,self.requests[60],[source])
        self.assertEqual(proof['source_state'],'rejected')
        self.assertTrue(proof['no_grade_reuse'])

    def test_candidates_same_slot_or_future_source_cannot_skip(self):
        self.assertIsNone(d.evidence(16,self.requests[16],[self.source()]))
        with self.assertRaises(ValueError):d.evidence(56,self.requests[56],[self.source()])
        source=self.source();source['position']=70
        with self.assertRaises(ValueError):d.evidence(60,self.requests[60],[source])

    def test_mismatched_receipt_identity_is_rejected(self):
        r=self.requests[56]
        cap=n.collection.capture(r,200,n.bridge.encoded(n.collection.software_envelope(r,3)),True)
        cap['request_id']='different'
        with self.assertRaises(ValueError):d.completed_entry(56,r,{'capture':cap,'decision_state':'accepted'},'a','b')


if __name__=='__main__':unittest.main()
