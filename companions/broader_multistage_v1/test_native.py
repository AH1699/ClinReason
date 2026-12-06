"""Disposable native transaction lane; never contacts a provider or real ledger."""
from copy import deepcopy
from pathlib import Path
import json
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from . import native as n
from .test_review import fixture_reply
from benchmark.partner_beta.unified_epoch_store_v1 import EpochStore,FIELDS


class Baseline(EpochStore):
    def state(self,db):
        state=super().state(db)
        for r in state['epoch']:r['authority']=n.sha(json.loads(r['authority']))
        return state


def envelope(r):
    text='Software fixture only, not a model assessment.' if r['kind']=='candidate' else n.bridge.encoded(fixture_reply(r['compiled_review'])).decode()
    data={'model':r['model'],'service_tier':'standard'}
    if r['provider']=='google':
        data.update(status='completed',steps=[{'type':'model_output','content':[{'type':'text','text':text}]}],
            usage={'total_tokens':140,'total_input_tokens':100,'total_output_tokens':30,'total_thought_tokens':10,
                   'total_cached_tokens':0,'total_tool_use_tokens':0,'input_tokens_by_modality':[{'modality':'text','tokens':100}]})
    else:data.update(object='chat.completion',choices=[{'finish_reason':'stop','message':{'role':'assistant','content':text}}],
                     usage={'prompt_tokens':100,'completion_tokens':40,'total_tokens':140,'completion_tokens_details':{'reasoning_tokens':10}})
    return data


def overload(r):
    return 529,n.bridge.encoded({'type':'error','error':{'type':'overloaded_error','message':'Overloaded','http_code':'529'},'request_id':'fixture-'+r['id'][:12]}),True


class NativeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.book=self.root/'book.sqlite';self.run=self.root/'run'
        self.prices=n.read(n.WORK/'PRICE_EVIDENCE_REFERENCE.json');self.now=self.prices['observed_at']+20;self.mono=100.;self.sent=[]
        source=self.root/'protected';source.write_text('old protected source')
        locks=[self.root/'one.lock',self.root/'two.lock']
        for lock in locks:lock.touch()
        self.a={'simulation_only':True,'fresh_cap_micro':100000000,'prior_retained_micro':67420000,
                'older_separate_liabilities_usd':'81.253258','protected_files':{str(source):n.old.binding.digest(source)},
                'shared_lock_paths':[str(p) for p in locks],'blocked':{f:[] for f in FIELDS}}
        baseline=Baseline(self.book,self.a,clock=lambda:self.now)
        row={f:n.sha('old-'+f) for f in FIELDS}|{'quote_micro':100000}
        spec={'unit':'prior','hold_micro':2500000,'maximum_calls':1,'deadline':self.now+60,
              'evidence_expires_at':self.now+100,'window_seconds':60,'plan_sha256':n.sha('old-plan'),'requests_sha256':n.sha([row])}
        with baseline.lease():
            baseline.create();baseline.admit(spec,[row]);baseline.claim('prior')
            baseline.settle(row['id'],'accepted',10400,n.sha('old-receipt'));baseline.claim('prior')
        self.before=n.book_snapshot(self.book)
        self.m=n.assemble(n.FIXED_PLAN,self.prices,self.before,self.now,{},True)
        self.store=n.Store(self.book,self.m,clock=lambda:self.now)

    def tearDown(self):self.tmp.cleanup()

    def fake(self,r):
        self.sent.append(r['id']);self.now+=.01;self.mono+=.01
        return 200,n.bridge.encoded(envelope(r)),True

    def execute(self,sender=None,hook=lambda v:None):
        with patch('socket.socket',side_effect=AssertionError('No network in proof')),self.store.lease():
            return n.execute(self.store,sender or self.fake,self.run,hook=hook,monotonic=lambda:self.mono)

    def test_full56_preserves_old_book_rows_and_all_denominators(self):
        self.execute();r=n.replay(self.run,self.book)
        self.assertEqual(r['request_outcomes'],{'accepted':56})
        self.assertEqual((r['accepted_new_candidates'],r['accepted_review_packets']),(24,32))
        self.assertEqual((r['fresh_retained_micro'],r['fresh_available_micro']),(12500000,87500000))
        self.assertEqual(r['planned_criterion_judgments'],208)
        self.assertIsNone(r['overall_score']);self.assertEqual(len(set(self.sent)),56)
        with self.store.lease(),self.assertRaises(ValueError):self.store.admit(self.m['spec'],self.m['requests'])

    def test_two_overloads_protect_reserves_skip14_and_continue_google(self):
        def send(r):
            if r['provider']=='minimax':self.sent.append(r['id']);return overload(r)
            return self.fake(r)
        self.execute(send);r=n.replay(self.run,self.book)
        self.assertEqual(r['request_outcomes'],{'accepted':40,'unknown':2,'not_dispatched':14})
        self.assertEqual((r['accepted_new_candidates'],r['accepted_review_packets']),(24,16))
        self.assertEqual(len(self.sent),42);self.assertEqual(len(r['skips']),14)
        unit=next(u for u in r['retained_exposure']['units'] if u['unit']==n.UNIT)
        self.assertEqual(unit['unresolved_reserve_inside_hold_micro'],326710)
        self.assertEqual(unit['retained_micro'],10000000)
        self.assertFalse(r['retained_exposure']['double_counted_estimates'])

    def test_known_invalid_candidate_skips_only_dependencies_without_refill(self):
        first=next(t for t in self.m['templates'] if t['kind']=='candidate' and '/initial/' in t['slot_id'])
        def send(r):
            if r['slot_id']==first['slot_id']:
                self.sent.append(r['id']);v=envelope(r);v['steps'][0]['content'][0]['text']=''
                return 200,n.bridge.encoded(v),True
            return self.fake(r)
        self.execute(send);r=n.replay(self.run,self.book)
        self.assertEqual(r['request_outcomes'],{'accepted':50,'rejected':1,'not_dispatched':5})
        self.assertEqual((r['accepted_new_candidates'],r['accepted_review_packets']),(22,28))
        self.assertEqual(r['planned_criterion_judgments'],208)

    def test_accounted_invalid_review_remains_missing_and_next_distinct_proceeds(self):
        bad=next(t for t in self.m['templates'] if t['kind']=='judge')
        def send(r):
            if r['slot_id']==bad['slot_id']:
                self.sent.append(r['id']);v=envelope(r);v['steps'][0]['content'][0]['text']='{}'
                return 200,n.bridge.encoded(v),True
            return self.fake(r)
        self.execute(send);r=n.replay(self.run,self.book)
        self.assertEqual(r['request_outcomes'],{'accepted':55,'rejected':1})
        self.assertEqual(r['accepted_review_packets'],31)
        self.assertEqual(len(set(self.sent)),56)

    def test_uncertain_delivery_and_bad_usage_stop_without_resume(self):
        def timeout(r):self.sent.append(r['id']);raise TimeoutError('private transport text')
        self.execute(timeout);r=n.replay(self.run,self.book)
        self.assertEqual(r['request_outcomes'],{'unknown':1,'not_dispatched':55})
        self.assertEqual(r['fresh_retained_micro'],12500000)
        self.assertNotIn('private transport text',''.join(p.read_text() for p in self.run.iterdir()))
        with self.store.lease(),self.assertRaises(ValueError):self.store.claim_bound(0,n.read(self.run/'request-00.json'))

    def test_inconsistent_usage_stops_and_is_not_accepted_for_dependencies(self):
        def send(r):
            self.sent.append(r['id']);v=envelope(r);v['usage']['total_tokens']+=1
            return 200,n.bridge.encoded(v),True
        self.execute(send);r=n.replay(self.run,self.book)
        self.assertEqual(r['request_outcomes'],{'unknown':1,'not_dispatched':55})
        self.assertEqual(r['accepted_new_candidates'],0)

    def test_atomic_admission_rollback_and_competing_writer(self):
        before=n.old.binding.digest(self.book)
        with self.store.lease():
            def fail():raise RuntimeError('rollback')
            with self.assertRaises(RuntimeError):self.store.admit(self.m['spec'],self.m['requests'],before_commit=fail)
            self.assertEqual(n.old.binding.digest(self.book),before)
            other=n.Store(self.book,self.m,clock=lambda:self.now)
            with self.assertRaises(BlockingIOError):
                with other.lease():pass

    def test_deadline_stops_between_requests(self):
        def hook(v):
            if v['phase']=='settled':self.now+=n.WINDOW;self.mono+=n.WINDOW
        self.execute(hook=hook);r=n.replay(self.run,self.book)
        self.assertEqual(r['request_outcomes'],{'accepted':1,'not_dispatched':55})
        self.assertEqual(r['stop_reason'],'time_limit')

    def test_receipt_write_failure_leaves_protected_intent_and_no_replay(self):
        original=n.write_new
        def fail(path,value):
            if Path(path).name.startswith('capture-'):raise OSError('disk fixture failure')
            return original(path,value)
        with patch.object(n,'write_new',side_effect=fail),self.assertRaises(OSError):self.execute()
        self.assertEqual(len(self.sent),1)
        with self.assertRaises((ValueError,FileNotFoundError)):n.replay(self.run,self.book)
        with sqlite3.connect(self.book) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM requests WHERE state='intent'").fetchone()[0],1)
            self.assertEqual(db.execute('SELECT held FROM units WHERE id=?',(n.UNIT,)).fetchone()[0],10000000)

    def test_saved_skip_tamper_fails_replay(self):
        def send(r):
            if r['provider']=='minimax':self.sent.append(r['id']);return overload(r)
            return self.fake(r)
        self.execute(send)
        sp=next(self.run.glob('skip-*.json'));v=n.read(sp);v['reason']='skip_missing_dependency_no_refill';sp.write_text(json.dumps(v))
        with self.assertRaises(ValueError):n.replay(self.run,self.book)


if __name__=='__main__':unittest.main()
