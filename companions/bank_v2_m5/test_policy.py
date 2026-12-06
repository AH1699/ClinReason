"""Focused prospective runtime tests; synthetic requests and temporary books only."""
import base64
import copy
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from .admission import BudgetPolicy, canonical, digest, validate_plan
from .runtime import OfflineRuntime
from . import policy


def plan(batch=2, lifetime_transport=1):
    slots=[];models=[f'm{i}' for i in range(7)]
    for i in range(36):
        for model in models:
            for lang in ('en','zh-Hans'):
                ident=f'f{i}-{model}-{lang}';provider='google' if model in ('m0','m1') else 'minimax' if model=='m2' else 'openrouter'
                common=dict(model=model,language=lang,family_id=f'f{i}',category=f'cat{i%6}',unit=i//6+1)
                slots.append(dict(common,id=ident,kind='candidate',provider=provider,request_model=model,parent_slot=None,quote_micro=1000))
                for p in ('google','minimax'):
                    slots.append(dict(common,id=ident+'-'+p,kind='judge',provider=p,request_model='judge-'+p,parent_slot=ident,quote_micro=2000))
    return dict(version='bank-v2-M5-offline-plan-v1',offline_only=True,batch=batch,candidate_models=models,slots=slots,
                maximum_hold_micro=sum(s['quote_micro']*(2 if s['kind']=='judge' else 1) for s in slots),forecast_micro=10_000_000,
                price_evidence_hash='1'*64,historical_blocked_identities={k:[] for k in ('id','logical','semantic','payload_sha256')},
                lifetime_counters_before={'content_blocks':dict(google=3,minimax=0,openrouter=0),
                                          'transport_unknowns':dict(google=lifetime_transport,minimax=0,openrouter=0),'source_sha256':'2'*64})


def request(p,slot_id,answer='synthetic answer',replacement=None):
    s=next(x for x in p['slots'] if x['id']==slot_id);raw=canonical({'fixture':slot_id,'model':s['request_model']})
    r=dict(id=digest({'slot':slot_id,'attempt':1}),logical=digest({'slot':slot_id,'type':'logical'}),semantic=digest({'slot':slot_id,'type':'semantic'}),
           payload_sha256=hashlib.sha256(raw).hexdigest(),wire_base64=base64.b64encode(raw).decode(),provider=s['provider'],model=s['request_model'])
    if s['kind']=='judge':r.update(candidate_answer_sha256=hashlib.sha256(answer.encode()).hexdigest(),compiled_review_sha256='a'*64,contract_version='synthetic-trusted-fixture')
    if replacement:r.update(id=digest({'slot':slot_id,'attempt':2}),replacement_of=replacement)
    return r


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.path=Path(self.temp.name)/'fixture.sqlite';self.p=plan()
        self.runtime=OfflineRuntime.create(self.path,self.p,dict(google=100,minimax=100,openrouter=100),dict(google=10_000_000,minimax=10_000_000,openrouter=10_000_000))
        self.enterContext(self.runtime.lease())
    def claim(self,slot):
        r=request(self.p,slot);self.runtime.claim(slot,r);return r
    def good(self,slot,level=4):
        r=self.claim(slot);spec=next(s for s in self.p['slots'] if s['id']==slot)
        if spec['kind']=='candidate':
            self.runtime.settle_known(r['id'],outcome='accepted',cost_micro=10,capture_sha256='e'*64,answer_text='synthetic answer')
        else:
            # Policy-only fixture injects its synthetic state privately. Public
            # accepted reviews are exercised through the strict integration tests.
            with self.runtime._transaction() as (_,state):
                self.runtime._settle(state,r['id'],'accepted',10,'e'*64,level=level,review_sha256='f'*64)
        return r
    def block(self,slot):
        r=self.claim(slot);before=self.runtime.report()['held_micro']
        out=self.runtime.settle_wire_terminal(r['id'],status=400,raw=b'{"error":{"code":"content_blocked"}}',complete=True)
        self.assertEqual(out,'provider_content_block');self.assertEqual(self.runtime.report()['held_micro'],before);return r
    def transport(self,slot):
        r=self.claim(slot);w={'version':'sent-http-witness-v1',**{k:r[k] for k in ('id','logical','semantic','payload_sha256')},
               'request_send_completed':True,'complete_http_response_seen':False,'reason':'transport_exception','error_class':'TimeoutError'}
        self.assertEqual(self.runtime.settle_wire_terminal(r['id'],status=0,raw=b'',complete=False,witness=w),'transport_unknown');return r

    def test_whole_batch_admission_and_prospective_cap_do_not_mutate_active(self):
        p=plan();validate_plan(p);p['slots']=p['slots'][:-1]
        with self.assertRaises(ValueError):validate_plan(p)
        p=plan();policy_budget=BudgetPolicy();protected=dict(google=300_000_000,minimax=0,openrouter=0)
        r=policy_budget.evaluate(p,protected,prospective_cap_micro=950_000_000)
        self.assertTrue(r['fits_evaluated_cap']);self.assertFalse(r['fits_active_cap']);self.assertFalse(r['cap_changed'])
        with self.assertRaises(ValueError):policy_budget.admit_offline_fixture(p,protected,dict(google=999_000_000,minimax=999_000_000,openrouter=999_000_000))
        self.assertEqual(policy_budget.active_cap_micro,300_000_000)
        p=plan();p['slots'][0]['family_id']='f1'
        with self.assertRaises(ValueError):validate_plan(p)
    def test_fourth_lost_candidate_pauses_all_dependent_lanes_and_drains(self):
        for i in range(3):self.block(f'f{i}-m0-en')
        r=self.runtime.report();self.assertIsNone(r['dispatch_block']);self.assertEqual(r['counters']['google']['lifetime_content_blocks'],6)
        other=self.claim('f0-m2-en');self.block('f3-m0-en')
        r=self.runtime.report();self.assertEqual(r['dispatch_block'],'owner_coverage_decision_required')
        for lane in ('candidate|m0|en|-','judge|m0|en|google','judge|m0|en|minimax'):
            self.assertEqual(r['lanes'][lane]['lost'],4);self.assertEqual(r['lanes'][lane]['planned'],36)
        with self.assertRaises(ValueError):self.claim('f4-m0-en')
        self.runtime.settle_known(other['id'],outcome='accepted',cost_micro=10,capture_sha256='e'*64,answer_text='synthetic answer')
        r=self.runtime.report();self.runtime.review_coverage(owner_evidence='synthetic owner accepts disclosed coverage',expected_coverage_hash=digest(policy.coverage(self.p['slots'],self.runtime.snapshot()['slots'],{})))
        self.assertIsNone(self.runtime.report()['dispatch_block']);self.block('f4-m0-en')
        self.assertEqual(self.runtime.report()['dispatch_block'],'owner_coverage_decision_required')
        self.assertTrue(self.runtime.verify()['hold_conservation'])
    def test_terminal_evidence_is_narrow_on_judge_and_candidate(self):
        self.good('f0-m0-en');self.block('f0-m0-en-minimax')
        r=self.claim('f1-m0-en');before=self.runtime.report()['held_micro']
        out=self.runtime.settle_wire_terminal(r['id'],status=400,raw=b'{"error":{"code":"content_blocked"},"usage":null}',complete=True)
        self.assertEqual(out,'unknown');self.assertEqual(self.runtime.report()['held_micro'],before)
        self.assertIn('UNKNOWN_delivery_or_accounting',self.runtime.report()['stop_reasons'])
        with self.assertRaises(ValueError):self.runtime.claim('f0-m0-en-minimax',request(self.p,'f0-m0-en-minimax',replacement=digest({'slot':'f0-m0-en-minimax','attempt':1})))
    def test_transport_is_three_new_and_lifetime_survives_new_batch(self):
        self.transport('f0-m0-en');self.good('f0-m1-en')
        self.transport('f1-m0-en');self.good('f1-m1-en')
        self.assertEqual(self.runtime.report()['counters']['google']['lifetime_transport_unknowns'],3)
        self.assertIsNone(self.runtime.report()['dispatch_block'])
        self.transport('f2-m0-en');r=self.runtime.report()
        self.assertIn('three_new_transport_unknowns:google',r['stop_reasons']);self.assertEqual(r['counters']['google']['lifetime_transport_unknowns'],4)
        p=plan(batch=3,lifetime_transport=4);rt=OfflineRuntime.create(Path(self.temp.name)/'batch3.sqlite',p,dict.fromkeys(policy.PROVIDERS,0),dict.fromkeys(policy.PROVIDERS,10_000_000))
        self.assertEqual(rt.report()['counters']['google']['lifetime_transport_unknowns'],4)
        self.assertEqual(rt.report()['counters']['google']['batch_transport_unknowns'],0)
    def test_E8_pending_is_not_lost_identical_wire_only_and_residual_counts(self):
        self.good('f0-m0-en');first=self.claim('f0-m0-en-minimax')
        # Synthetic policy injection; public format decoding is covered separately.
        with self.runtime._transaction() as (_,state):
            self.runtime._settle(state,first['id'],'format_reject',10,'e'*64)
        lane=self.runtime.report()['lanes']['judge|m0|en|minimax'];self.assertEqual(lane['lost'],0);self.assertEqual(lane['first_format_rejects'],1)
        bad=request(self.p,'f0-m0-en-minimax',replacement=first['id']);bad['wire_base64']=base64.b64encode(b'changed').decode();bad['payload_sha256']=hashlib.sha256(b'changed').hexdigest()
        with self.assertRaises(ValueError):self.runtime.claim('f0-m0-en-minimax',bad)
        second=request(self.p,'f0-m0-en-minimax',replacement=first['id']);self.runtime.claim('f0-m0-en-minimax',second)
        with self.runtime._transaction() as (_,state):
            self.runtime._settle(state,second['id'],'format_reject',10,'e'*64)
        lane=self.runtime.report()['lanes']['judge|m0|en|minimax'];self.assertEqual(lane['lost'],1);self.assertEqual(lane['E8_attempts'],1)
        with self.assertRaises(ValueError):self.runtime.claim('f0-m0-en-minimax',second)
        self.assertTrue(self.runtime.verify()['replay_equal'])
    def test_residual_E7_and_consecutive_transport_are_distinct(self):
        rows=[]
        for i in range(5):
            rows += [dict(slot_id=str(i),kind='judge',provider='minimax',replacement=False,outcome='format_reject',cost_micro=1,transport_error=False),
                     dict(slot_id=str(i),kind='judge',provider='minimax',replacement=True,outcome='format_reject',cost_micro=1,transport_error=False)]
        self.assertIn('five_residual_failures_latest_50_completed_slots:minimax',policy.stop_reasons(rows,1000))
        # First rejects alone do not enter the completed slot window.
        self.assertFalse(policy.stop_reasons([r for r in rows if not r['replacement']],1000))
        stream=[dict(slot_id=str(i),kind='candidate',provider='google',replacement=False,outcome='final_missing',cost_micro=1,transport_error=True) for i in range(3)]
        self.assertIn('three_consecutive_transport_errors:google',policy.stop_reasons(stream,1000))
        stream.append(dict(slot_id='4',kind='candidate',provider='google',replacement=False,outcome='accepted',cost_micro=1,transport_error=False))
        self.assertIn('three_consecutive_transport_errors:google',policy.stop_reasons(stream,1000))
    def test_atomic_claim_race_and_uncertain_intent_never_resend(self):
        req=request(self.p,'f0-m0-en')
        def claim_once(_):
            try:self.runtime.claim('f0-m0-en',req);return True
            except ValueError:return False
        with ThreadPoolExecutor(max_workers=2) as pool:self.assertEqual(sorted(pool.map(claim_once,range(2))),[False,True])
        before=self.runtime.report()['held_micro'];self.assertEqual(self.runtime.recover_uncertain_intents(),[req['id']])
        self.assertEqual(self.runtime.report()['held_micro'],before)
        with self.assertRaises(ValueError):self.runtime.claim('f0-m0-en',req)
        self.assertTrue(self.runtime.verify()['replay_equal'])
    def test_commit_fault_reconciliation_and_preserved_full_reserve(self):
        req=request(self.p,'f0-m0-en')
        def crash():raise OSError('synthetic crash')
        with self.assertRaises(OSError):self.runtime.claim('f0-m0-en',req,before_commit=crash)
        self.assertFalse(self.runtime.snapshot()['attempts'])
        with self.assertRaises(OSError):self.runtime.claim('f0-m0-en',req,after_commit=crash)
        self.assertIn(req['id'],self.runtime.snapshot()['attempts'])
        self.runtime.recover_uncertain_intents();self.assertTrue(self.runtime.verify()['hold_conservation'])
    def test_three_unit_checkpoint_does_not_use_scores_and_cannot_skip(self):
        # Pure replay-state fixture exercises the barrier without 756 fake calls.
        state=self.runtime.snapshot();specs=state['meta']['plan']['slots']
        for s in specs:
            if s['unit']<=3:state['slots'][s['id']].update(state='accepted',level=4 if s['kind']=='judge' else None)
        self.assertEqual(OfflineRuntime._dispatch_block(state),'three_unit_collection_validity_review_required')
        state['meta']['checkpoint_review']={'passed':True,'evidence':'synthetic Claude approval'}
        self.assertIsNone(OfflineRuntime._dispatch_block(state))
        state['meta']['stop_reasons']=['verified_collection_or_validity_defect_return_to_owner']
        self.assertTrue(OfflineRuntime._dispatch_block(state).startswith('stop:'))
        with self.assertRaises(ValueError):self.claim('f18-m0-en')
        with self.assertRaises(ValueError):self.runtime.review_checkpoint(claude_evidence='premature',source_identity_accounting_ok=True,verified_prompt_rubric_defect=False,unresolved_flags=[])
    def test_checkpoint_public_review_and_resume_with_ceiling_scores(self):
        # Four-unit synthetic scheduling keeps the three-unit transition small:
        # first three families each form a unit, the other 33 form unit four.
        # All 36 fixed-denominator families and 1512 planned slots remain.
        p=plan()
        for s in p['slots']:s['unit']=min(int(s['family_id'][1:])+1,4)
        rt=OfflineRuntime.create(Path(self.temp.name)/'checkpoint.sqlite',p,dict.fromkeys(policy.PROVIDERS,0),dict.fromkeys(policy.PROVIDERS,10_000_000))
        self.enterContext(rt.lease())
        for spec in p['slots']:
            if spec['unit']>3:continue
            req=request(p,spec['id']);rt.claim(spec['id'],req)
            if spec['kind']=='candidate':
                rt.settle_known(req['id'],outcome='accepted',cost_micro=10,capture_sha256='e'*64,answer_text='synthetic answer')
            else:
                with rt._transaction() as (_,state):
                    rt._settle(state,req['id'],'accepted',10,'e'*64,level=4,review_sha256='f'*64)
        self.assertEqual(rt.report()['dispatch_block'],'three_unit_collection_validity_review_required')
        with self.assertRaises(ValueError):rt.claim('f3-m0-en',request(p,'f3-m0-en'))
        with self.assertRaises(ValueError):rt.review_checkpoint(claude_evidence='synthetic pending',source_identity_accounting_ok=True,verified_prompt_rubric_defect=False,unresolved_flags=['suspected rubric issue'])
        rt.review_checkpoint(claude_evidence='synthetic reviewer cleared issue with source evidence',source_identity_accounting_ok=True,verified_prompt_rubric_defect=False,unresolved_flags=[])
        self.assertIsNone(rt.report()['dispatch_block'])
        rt.claim('f3-m0-en',request(p,'f3-m0-en'))
        rt.recover_uncertain_intents()
        self.assertIn('UNKNOWN_delivery_or_accounting',rt.report()['stop_reasons'])
        self.assertTrue(rt.verify()['replay_equal'])

    def test_every_judge_outcome_refuses_caller_declared_bypass(self):
        self.good('f0-m0-en');r=self.claim('f0-m0-en-minimax')
        for outcome in ('accepted','format_reject','final_missing'):
            with self.subTest(outcome=outcome), self.assertRaises(ValueError):
                self.runtime.settle_known(r['id'],outcome=outcome,cost_micro=10,capture_sha256='e'*64,level=4,review_sha256='f'*64,contract_validated=True)
            self.assertIsNone(self.runtime.snapshot()['attempts'][r['id']]['outcome'])
            self.assertEqual(self.runtime.snapshot()['slots']['f0-m0-en-minimax']['state'],'inflight')
        self.runtime.recover_uncertain_intents()
        self.assertIn('UNKNOWN_delivery_or_accounting',self.runtime.report()['stop_reasons'])

    def test_all_cause_coverage_and_nulls_keep_fixed_denominator(self):
        states=copy.deepcopy(self.runtime.snapshot()['slots']);slots=self.p['slots'];ids=[f'f{i}-m0-en-minimax' for i in range(4)]
        for i,reason in enumerate(('provider_content_block','transport_unknown','residual_format_failure','candidate_dependent:unknown')):
            states[ids[i]].update(state='lost',reason=reason)
        states['f4-m0-en-minimax'].update(state='replacement_pending')
        states['f5-m0-en-minimax'].update(state='accepted',level=None)
        r=policy.readout(slots,states,[])['lanes']['judge|m0|en|minimax']
        self.assertEqual((r['lost'],r['planned'],r['reviewed_null'],r['numeric']),(4,36,1,0));self.assertTrue(r['pause_required'])

if __name__=='__main__':unittest.main()
