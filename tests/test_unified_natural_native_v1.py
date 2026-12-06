"""Disposable repeatable append behavior; never a sealed historical acceptance run."""
from copy import deepcopy
from pathlib import Path
import json
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from benchmark.partner_beta import unified_natural_native_v1 as n
from benchmark.partner_beta.unified_epoch_store_v1 import EpochStore,FIELDS


class Baseline(EpochStore):
    def state(self,db):
        v=super().state(db)
        for r in v['epoch']:r['authority']=n.sha(json.loads(r['authority']))
        return v


def envelope(request):
    if request['kind']=='judge':return n.bridge.software_envelope(request)
    text='Authored software candidate fixture, not model evidence. '+request['slot_id']
    return {'model':request['model'],'service_tier':'standard','status':'completed',
        'steps':[{'type':'model_output','content':[{'type':'text','text':text}]}],
        'usage':{'total_tokens':140,'total_input_tokens':100,'total_output_tokens':30,'total_thought_tokens':10,
                 'total_cached_tokens':0,'total_tool_use_tokens':0,'input_tokens_by_modality':[{'modality':'text','tokens':100}]}}


class NaturalNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prices=n.read(n.WORK/'PRICE_EVIDENCE.json')
        cls.base=n.prepare(prices['observed_at']+60)

    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.book=self.root/'book.sqlite';self.run=self.root/'run'
        self.now=self.base['spec']['started_at'];self.mono=100.;self.sent=[]
        source=self.root/'protected';source.write_text('protected prior records')
        self.source=source
        locks=[self.root/'one.lock',self.root/'two.lock']
        for p in locks:p.touch()
        a={'simulation_only':True,'fresh_cap_micro':100000000,'prior_retained_micro':67420000,
           'older_separate_liabilities_usd':'81.253258','protected_files':{str(source):n.old.binding.digest(source)},
           'shared_lock_paths':[str(p) for p in locks],'blocked':{f:[] for f in FIELDS}}
        baseline=Baseline(self.book,a,clock=lambda:self.now)
        row={f:n.sha('old-'+f) for f in FIELDS}|{'quote_micro':100000}
        spec={'unit':'prior-closed-fixture','hold_micro':2500000,'maximum_calls':1,'deadline':self.now+60,
              'evidence_expires_at':self.now+100,'window_seconds':60,'plan_sha256':n.sha('old-plan'),'requests_sha256':n.sha([row])}
        with baseline.lease():
            baseline.create();baseline.admit(spec,[row]);baseline.claim(spec['unit'])
            baseline.settle(row['id'],'accepted',10400,n.sha('old-receipt'));baseline.claim(spec['unit'])
        self.m=deepcopy(self.base);self.m['prior']=n.book_snapshot(self.book);self.m['test_only']=True;self.m['source_pins']={}
        self.rehash();self.store=n.Store(self.book,self.m,clock=lambda:self.now)

    def tearDown(self):self.tmp.cleanup()
    def rehash(self):
        self.m.pop('manifest_sha256',None);self.m['spec']['runtime_contract_sha256']=n.contract(self.m);self.m['manifest_sha256']=n.sha(self.m)
    def fake(self,r):
        self.sent.append(r['id']);self.now+=.01;self.mono+=.01
        return 200,n.bridge.encoded(envelope(r)),True
    def execute(self,sender=None,hook=lambda v:None):
        with self.store.lease():return n.execute(self.store,sender or self.fake,self.run,hook=hook,monotonic=lambda:self.mono)

    def test_full40_append_preserves_old_rows_prefix_budget_and_missing_scores(self):
        with patch('socket.socket',side_effect=AssertionError('No network in proof')):
            self.execute();result=n.replay(self.run,self.book)
        self.assertEqual(result['request_outcomes'],{'accepted':40})
        self.assertEqual((result['accepted_candidates'],result['review_captures']),(16,24))
        self.assertEqual(len(set(self.sent)),40)
        self.assertEqual((result['fresh_retained_micro'],result['fresh_available_micro']),(7500000,92500000))
        self.assertEqual(sum(g['collector']['planned_criterion_observations'] for g in result['groups']),112)
        self.assertEqual(sum(g['collector']['numeric_criterion_observations'] for g in result['groups']),32)
        self.assertTrue(result['prior_rows_and_audit_prefix_equal'])
        for g in result['groups']:
            self.assertIsNone(g['collector']['result']['raw_overall']['score'])
            self.assertTrue(all(x['score'] is None for x in g['collector']['result']['six_groups'].values()))
        with self.store.lease(),self.assertRaises(ValueError):self.store.admit(self.m['spec'],self.m['requests'])

    def test_timeout_preserves_hold_unknown_and_no_resume_or_replacement(self):
        def timeout(r):self.sent.append(r['id']);raise TimeoutError('private exception text')
        self.execute(timeout);result=n.replay(self.run,self.book)
        self.assertEqual(result['request_outcomes'],{'unknown':1,'not_dispatched':39})
        self.assertEqual(result['fresh_retained_micro'],7500000)
        self.assertNotIn('private exception text',''.join(p.read_text() for p in self.run.iterdir()))
        other=n.Store(self.book,self.m,clock=lambda:self.now)
        with other.lease(),self.assertRaises(ValueError):other.claim_bound(0,n.read(self.run/'request-00.json'))

    def test_complete_answer_inconsistent_usage_retained_but_stops(self):
        def bad(r):
            d=envelope(r);d['usage']['total_tokens']+=1;return 200,n.bridge.encoded(d),True
        self.execute(bad);result=n.replay(self.run,self.book)
        self.assertEqual(result['request_outcomes'],{'unknown':1,'not_dispatched':39})
        self.assertEqual(result['accepted_candidates'],1)
        self.assertEqual(result['new_known_conservative_estimate_micro'],0)

    def test_first_judge_rejection_does_not_zero_or_resend(self):
        def bad(r):
            self.sent.append(r['id']);d=envelope(r)
            if r['kind']=='judge':d['steps'][0]['content'][0]['text']='{}'
            return 200,n.bridge.encoded(d),True
        self.execute(bad);result=n.replay(self.run,self.book)
        self.assertEqual(result['request_outcomes'],{'accepted':16,'rejected':1,'not_dispatched':23})
        self.assertEqual(len(self.sent),17)
        self.assertEqual(sum(g['collector']['numeric_criterion_observations'] for g in result['groups']),0)

    def test_bad_candidate_model_and_unknown_fees_stop(self):
        for field,val in [('model','different-model'),('unexpected_fee',1)]:
            with self.subTest(field=field):
                if self.run.exists():self.tearDown();self.setUp()
                def bad(r):
                    d=envelope(r);d[field]=val;return 200,n.bridge.encoded(d),True
                self.execute(bad);result=n.replay(self.run,self.book)
                self.assertEqual(result['request_outcomes']['unknown'],1)

    def test_outside_quote_stops_even_with_global_headroom(self):
        def bad(r):
            d=envelope(r);d['usage'].update(total_input_tokens=17000,total_tokens=17040,input_tokens_by_modality=[{'modality':'text','tokens':17000}])
            return 200,n.bridge.encoded(d),True
        self.execute(bad);result=n.replay(self.run,self.book)
        self.assertEqual(result['request_outcomes'],{'accepted':1,'not_dispatched':39})
        self.assertEqual(result['stop_reason'],'provider_or_output_guard')

    def test_prior_row_or_event_mutation_is_refused(self):
        for table in ('units','events'):
            with self.subTest(table=table):
                if table=='events':self.tearDown();self.setUp()
                with sqlite3.connect(self.book) as db:
                    db.execute("UPDATE units SET held=1" if table=='units' else "UPDATE events SET digest='changed' WHERE seq=1")
                with self.store.lease(),self.assertRaises(ValueError):self.store.snapshot()

    def test_atomic_admission_and_competing_owner(self):
        before=n.old.binding.digest(self.book)
        with self.store.lease():
            def fail():raise RuntimeError('injected rollback')
            with self.assertRaises(RuntimeError):self.store.admit(self.m['spec'],self.m['requests'],before_commit=fail)
            self.assertEqual(n.old.binding.digest(self.book),before)
            other=n.Store(self.book,self.m,clock=lambda:self.now)
            with self.assertRaises(BlockingIOError):
                with other.lease():pass
            with self.assertRaises(ValueError):self.store.create()

    def test_dynamic_consumed_identity_is_rejected_before_transport(self):
        request=n.collection.candidate_request(self.m['plan']['candidate_slots'][0],{},self.m['prices'])
        # Fixture inherited exclusions are part of the unchanged existing authority.
        a=json.loads(self.m['prior']['tables']['epoch'][0]['authority']);a['blocked']['semantic'].append(request['semantic'])
        # This deliberately changes the fixture BEFORE the append; rebuild its authority audit consistently.
        with sqlite3.connect(self.book) as db:
            db.row_factory=sqlite3.Row
            db.execute('UPDATE epoch SET authority=?',(json.dumps(a,sort_keys=True),));db.execute('DELETE FROM events')
            fixture=Baseline(self.book,a,clock=lambda:self.now);fixture.event(db,'fixture_initialized_with_blocked_identity')
        self.m['prior']=n.book_snapshot(self.book);self.rehash();self.store=n.Store(self.book,self.m,clock=lambda:self.now)
        self.execute();result=n.replay(self.run,self.book)
        self.assertEqual(self.sent,[])
        self.assertEqual(result['request_outcomes'],{'not_dispatched':40})
        self.assertEqual(result['stop_reason'],'identity_or_admission_guard')

    def test_crash_after_claim_and_failed_receipt_never_resume(self):
        write=n.write_new
        def fail(path,value):
            if Path(path).name.startswith('capture-'):raise OSError('injected disk error')
            return write(path,value)
        with patch.object(n,'write_new',side_effect=fail),self.assertRaises(OSError):self.execute()
        self.assertEqual(len(self.sent),1)
        with self.store.lease():
            state=self.store.snapshot();self.assertEqual(state['new_held_micro'],7500000)
            with self.assertRaises(ValueError):self.store.claim_bound(0,n.read(self.run/'request-00.json'))
        with self.assertRaises((ValueError,FileNotFoundError)):n.replay(self.run,self.book)

    def test_changed_receipt_or_own_predecessor_refused_on_replay(self):
        self.execute();p=self.run/'request-01.json';v=n.read(p);v['body']['input']+='tamper';p.write_bytes(n.bridge.encoded(v))
        with self.assertRaises(ValueError):n.replay(self.run,self.book)

    def test_rehashed_manifest_cannot_replace_admitted_source_contract(self):
        self.execute();p=self.run/'MANIFEST.json';v=n.read(p)
        v['source_pins']['unused-proposed-source']='0'*64
        v['spec']['runtime_contract_sha256']=n.contract(v);v.pop('manifest_sha256');v['manifest_sha256']=n.sha(v)
        p.write_bytes(n.bridge.encoded(v))
        with self.assertRaises((ValueError,FileNotFoundError)):n.replay(self.run,self.book)

    def test_time_and_clock_regression_stop_between_requests(self):
        for mode in ('deadline','regression'):
            with self.subTest(mode=mode):
                if mode=='regression':self.tearDown();self.setUp()
                def hook(v):
                    if v['phase']=='settled':
                        if mode=='deadline':self.now+=n.WINDOW;self.mono+=n.WINDOW
                        else:self.now-=10
                self.execute(hook=hook);result=n.replay(self.run,self.book)
                self.assertEqual(result['request_outcomes'],{'accepted':1,'not_dispatched':39})

    def test_pre_send_deadline_records_unsent_intent(self):
        claim=self.store.claim_bound
        def late(pos,r):
            result=claim(pos,r);self.now+=n.WINDOW;self.mono+=n.WINDOW;return result
        self.store.claim_bound=late
        self.execute();result=n.replay(self.run,self.book)
        self.assertEqual(self.sent,[]);self.assertEqual(result['request_outcomes'],{'not_dispatched':40})

    def test_source_drift_and_stale_price_block_admission(self):
        self.source.write_text('drift')
        with self.assertRaises(ValueError):
            with self.store.lease():pass
        with self.assertRaises(ValueError):n.prepare(self.base['prices']['expires_at'])

    def test_candidate_target_history_matches_or_duplicate_texts_cannot_clear(self):
        bank={str(i):{'answer_sha256':n.sha(i),'text':'A complete newly generated candidate answer for fixed slot number '+str(i)} for i in range(16)}
        target=bank['0']['text']
        payload={'input':json.dumps({'transcript':[{'role':'assistant','chunks':[['a',target[:25]],['b',target[25:]]]}]})}
        with patch.object(n,'prior_payloads',return_value=iter([('old-consumed',payload)])):
            result=n.target_screen(bank)
        self.assertFalse(result['clear']);self.assertEqual(len(result['matches']),1)
        bank['1']=deepcopy(bank['0'])
        with self.assertRaises(ValueError):n.target_screen(bank)

    def test_total_retained_cap_checked_atomically_before_new_hold(self):
        with sqlite3.connect(self.book) as db:
            db.row_factory=sqlite3.Row;db.execute('UPDATE units SET held=96000000');db.execute('DELETE FROM events')
            a=json.loads(db.execute('SELECT authority FROM epoch').fetchone()[0]);fixture=Baseline(self.book,a,clock=lambda:self.now)
            fixture.event(db,'fixture_existing_retained_96')
        self.m['prior']=n.book_snapshot(self.book);self.rehash();store=n.Store(self.book,self.m,clock=lambda:self.now)
        before=n.old.binding.digest(self.book)
        with store.lease(),self.assertRaises(ValueError):store.admit(self.m['spec'],self.m['requests'])
        self.assertEqual(n.old.binding.digest(self.book),before)

    def test_full40_through_exact_http_adapter_and_no_duplicate_post(self):
        seen=[];active={}
        class Reply:
            status=200
            def read(self,limit):
                if limit!=n.bridge.LIMIT+1:raise AssertionError('Unbounded read')
                self.data=n.bridge.encoded(envelope(active['request']));return self.data
            def getheader(self,k):return str(len(self.data))
        class Connection:
            def __init__(self,host,timeout):active['host']=host
            def request(self,method,path,body,headers):
                r=active['request']
                if method!='POST' or body!=n.bridge.encoded(r['body']):raise AssertionError('Changed method/body')
                if r['provider']=='google' and headers['Api-Revision']!='2026-05-20':raise AssertionError('Revision')
                seen.append(r['id'])
            def getresponse(self):return Reply()
            def close(self):pass
        transport=n.Transport(Connection,lambda p:'fixture-key');authorize=transport.authorize
        def auth(r,claimed):active['request']=r;authorize(r,claimed)
        transport.authorize=auth
        with patch('socket.socket',side_effect=AssertionError('Offline test')):
            self.execute(transport);result=n.replay(self.run,self.book)
            with self.assertRaises(ValueError):transport(active['request'])
        self.assertEqual(result['request_outcomes'],{'accepted':40});self.assertEqual(len(set(seen)),40)
