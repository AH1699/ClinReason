"""Repeatable draft-review behavior tests; native books/network never used."""
from copy import deepcopy
from pathlib import Path
import json,sqlite3,tempfile,unittest
from unittest.mock import patch
from benchmark.partner_beta import three_to_five_review_native_v2 as n
from benchmark.partner_beta import three_to_five_review_bridge_v2 as b
from benchmark.partner_beta.unified_epoch_store_v1 import EpochStore,FIELDS


def alter_reply(r,d,fn):
    v=json.loads(b.old.usage.original_wire._text(r['provider'],d));fn(v)
    if r['provider']=='google':d['steps'][0]['content'][0]['text']=b.encoded(v).decode()
    else:d['choices'][0]['message']['content']=b.encoded(v).decode()
    return d


class RewriteReviewBridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.bundle=n.read(n.WORK/'PREPARATION.json')['bundles'][0]
    def test_all_eight_exact_contracts_and_hidden_author_labels(self):
        for r in self.bundle['requests']:
            c=b.capture(self.bundle,r['id'],200,b.encoded(b.software_envelope(r)))
            self.assertTrue(c['evaluation']['can_continue']);self.assertEqual(c['evaluation']['outcome'],'accepted')
            text=b.encoded(r['body']).decode()
            for forbidden in ('expected_draft_level','declared_observations','level0','mention_only','declared_features'):
                self.assertNotIn(forbidden,text)
            self.assertEqual(len(r['packet']['payload']['examples']),10)
            self.assertNotIn('candidate_prompt',r['packet']['payload'])
    def test_identity_completeness_and_exact_evidence_fail_without_repair(self):
        r=self.bundle['requests'][0]
        changes=[lambda v:v.update(review_token='wrong'),lambda v:v.pop('review_token'),
                 lambda v:v.update(whole_packet_reviewed=False),lambda v:v['examples'].pop('e0'),
                 lambda v:v['critique'].pop('source_fidelity'),lambda v:v['examples']['e0'].update(quotes=['fabricated']),
                 lambda v:v['examples']['e0'].update(level=True),lambda v:v['examples']['e0'].update(level=5),
                 lambda v:v['examples']['e0'].update(quotes=[]),lambda v:v['examples']['e0'].update(status='unresolved'),
                 lambda v:v['examples']['e0'].update(rationale='x'*1201),lambda v:v.update(extra='field')]
        for fn in changes:
            e=b.capture(self.bundle,r['id'],200,b.encoded(alter_reply(r,b.software_envelope(r),fn)))['evaluation']
            self.assertEqual(e['outcome'],'rejected');self.assertFalse(e['can_continue']);self.assertIsNotNone(e['accounting'])
    def test_null_and_disagreement_are_accepted_observations_not_target_fitted(self):
        captures=[b.capture(self.bundle,r['id'],200,b.encoded(b.software_envelope(r,None if i==0 else 0 if i==1 else 4))) for i,r in enumerate(self.bundle['requests'])]
        v=b.replay(self.bundle,captures);self.assertEqual(len(v['records']),8)
        self.assertIsNone(v['records'][0]['review']['examples']['e0']['level'])
        self.assertEqual(v['records'][1]['review']['examples']['e0']['level'],0)
        self.assertFalse(v['drafts_adopted']);self.assertEqual(v['planned_example_observations'],80)
    def test_raw_swap_duplicate_and_host_map_tampering_fail(self):
        r=self.bundle['requests'][0];c=b.capture(self.bundle,r['id'],200,b.encoded(b.software_envelope(r)))
        with self.assertRaises(ValueError):b.replay(self.bundle,[c,c])
        bad=deepcopy(c);bad['request_id']=self.bundle['requests'][1]['id']
        with self.assertRaises(ValueError):b.replay(self.bundle,[bad])
        bad=deepcopy(self.bundle);bad['host_only_maps'][r['id']]['e0']['expected_draft_level']=99
        with self.assertRaises(ValueError):b.verify(bad)
    def test_unknown_fees_usage_timeout_wrong_model_and_truncation_stop(self):
        r=self.bundle['requests'][0]
        for field in ('usage','unexpected_fee','model'):
            d=b.software_envelope(r)
            if field=='usage':d['usage']['total_tokens']+=1
            elif field=='model':d['model']='wrong'
            else:d[field]=1
            e=b.capture(self.bundle,r['id'],200,b.encoded(d))['evaluation'];self.assertFalse(e['can_continue'])
        self.assertEqual(b.capture(self.bundle,r['id'],599,b'',False)['evaluation']['outcome'],'unknown')
        self.assertFalse(b.capture(self.bundle,r['id'],200,b'{')['evaluation']['can_continue'])
    def test_missing_capture_denominator_is_preserved(self):
        v=b.replay(self.bundle,[]);self.assertEqual(v['records'],[])
        self.assertEqual(v['planned_example_observations'],80);self.assertEqual(v['planned_critique_observations'],56)
    def test_short_chinese_and_chunked_targets_are_screened_without_padding(self):
        target={'answer_sha256':b.digest('核查来源'.encode()),'text':'核查来源'}
        for payload in ('需要核查来源。',json.dumps({'answer':'核查来源'}),
                        {'role':'assistant','chunks':[['a','核查'],['b','来源']]}):
            self.assertIn(target['answer_sha256'],n.history_matches(payload,[target]))
        self.assertEqual(n.history_matches('unrelated',[target]),{})
        with self.assertRaises(ValueError):n.history_matches('x',[{'answer_sha256':'x','text':''}])


class Baseline(EpochStore):
    def state(self,db):
        v=super().state(db)
        for r in v['epoch']:r['authority']=n.sha(json.loads(r['authority']))
        return v


class RewriteReviewNativeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.book=self.root/'book.sqlite';self.run=self.root/'run'
        self.m=n.read(n.WORK/'PREPARATION.json');self.now=self.m['spec']['started_at'];self.mono=100.;self.sent=[]
        self.source=self.root/'protected';self.source.write_text('untouched history')
        locks=[self.root/'one.lock',self.root/'two.lock']
        for p in locks:p.touch()
        a={'simulation_only':True,'fresh_cap_micro':100000000,'prior_retained_micro':67420000,'older_separate_liabilities_usd':'81.253258',
           'protected_files':{str(self.source):n.old.binding.digest(self.source)},'shared_lock_paths':[str(p) for p in locks],'blocked':{f:[] for f in FIELDS}}
        baseline=Baseline(self.book,a,clock=lambda:self.now);row={f:n.sha('prior-'+f) for f in FIELDS}|{'quote_micro':100000}
        spec={'unit':'prior-fixture','hold_micro':11500000,'maximum_calls':1,'deadline':self.now+60,'evidence_expires_at':self.now+60,'window_seconds':60,'plan_sha256':n.sha('prior'),'requests_sha256':n.sha([row])}
        with baseline.lease():baseline.create();baseline.admit(spec,[row]);baseline.claim(spec['unit']);baseline.settle(row['id'],'accepted',866668,n.sha('prior-receipt'));baseline.claim(spec['unit'])
        self.m['test_only']=True;self.m['source_pins']={};self.m['prior']=n.prior.book_snapshot(self.book);self.rehash();self.store=n.Store(self.book,self.m,clock=lambda:self.now)
    def rehash(self):
        self.m.pop('manifest_sha256',None);self.m['spec']['runtime_contract_sha256']=n.contract(self.m);self.m['manifest_sha256']=n.sha(self.m)
    def tearDown(self):self.tmp.cleanup()
    def fake(self,r):self.sent.append(r['id']);self.now+=.01;self.mono+=.01;return 200,b.encoded(b.software_envelope(r)),True
    def execute(self,sender=None,hook=lambda v:None):
        with self.store.lease():return n.execute(self.store,sender or self.fake,self.run,hook=hook,monotonic=lambda:self.mono)
    def test_full_scope_preserves_prior_rows_hold_prefix_and_missing(self):
        with patch('socket.socket',side_effect=AssertionError('Offline')):self.execute();v=n.replay(self.run,self.book)
        self.assertEqual(v['request_outcomes'],{'accepted':8});self.assertEqual(len(set(self.sent)),8)
        self.assertEqual((v['fresh_retained_micro'],v['fresh_available_micro']),(12500000,87500000))
        self.assertEqual(sum(len(g['records'])*10 for g in v['groups']),80)
        self.assertEqual(sum(g['planned_example_observations'] for g in v['groups']),80)
        self.assertTrue(v['prior_rows_and_audit_prefix_equal'])
        for g in v['groups']:self.assertFalse(g['drafts_adopted'])
        with self.store.lease(),self.assertRaises(ValueError):self.store.admit(self.m['spec'],self.m['requests'])
    def test_rejection_stops_and_does_not_refill(self):
        def bad(r):return 200,b.encoded(alter_reply(r,b.software_envelope(r),lambda v:v.update(review_token='wrong'))),True
        self.execute(bad);v=n.replay(self.run,self.book);self.assertEqual(v['request_outcomes'],{'rejected':1,'not_dispatched':7})
    def test_timeout_preserves_unknown_and_forbids_resume(self):
        def fail(r):self.sent.append(r['id']);raise TimeoutError('do not leak this')
        self.execute(fail);v=n.replay(self.run,self.book);self.assertEqual(v['request_outcomes'],{'unknown':1,'not_dispatched':7});self.assertEqual(v['fresh_retained_micro'],12500000)
        other=n.Store(self.book,self.m,clock=lambda:self.now)
        with other.lease(),self.assertRaises(ValueError):other.claim(n.UNIT)
    def test_inconsistent_usage_stops_as_unknown(self):
        def bad(r):d=b.software_envelope(r);d['usage']['total_tokens']+=1;return 200,b.encoded(d),True
        self.execute(bad);self.assertEqual(n.replay(self.run,self.book)['request_outcomes'],{'unknown':1,'not_dispatched':7})
    def test_disk_failure_retains_intent_and_replay_refuses(self):
        write=n.write_new
        def fail(p,v):
            if p.name.startswith('capture-'):raise OSError('disk full')
            return write(p,v)
        with patch.object(n,'write_new',side_effect=fail),self.assertRaises(OSError):self.execute()
        self.assertEqual(len(self.sent),1)
        with self.store.lease(),self.assertRaises(ValueError):self.store.claim(n.UNIT)
        with self.assertRaises((ValueError,FileNotFoundError)):n.replay(self.run,self.book)
    def test_atomic_rollback_and_competing_owner(self):
        h=n.old.binding.digest(self.book)
        with self.store.lease():
            def fail():raise RuntimeError('rollback')
            with self.assertRaises(RuntimeError):self.store.admit(self.m['spec'],self.m['requests'],before_commit=fail)
            self.assertEqual(n.old.binding.digest(self.book),h)
            with self.assertRaises(BlockingIOError):
                with n.Store(self.book,self.m).lease():pass
            with self.assertRaises(ValueError):self.store.create()
    def rebase_fixture(self,edit):
        with sqlite3.connect(self.book) as db:
            db.row_factory=sqlite3.Row;edit(db);db.execute('DELETE FROM events');a=json.loads(db.execute('SELECT authority FROM epoch').fetchone()[0]);Baseline(self.book,a).event(db,'fixture-rebase')
        self.m['prior']=n.prior.book_snapshot(self.book);self.rehash();self.store=n.Store(self.book,self.m,clock=lambda:self.now)
    def test_cap_and_consumed_semantic_block_before_dispatch(self):
        self.rebase_fixture(lambda db:db.execute('UPDATE units SET held=99500000'))
        with self.store.lease(),self.assertRaisesRegex(ValueError, 'Fresh allowance exhausted'):
            self.store.admit(self.m['spec'],self.m['requests'])
        self.tearDown();self.setUp()
        semantic=self.m['requests'][0]['semantic']
        def block(db):
            a=json.loads(db.execute('SELECT authority FROM epoch').fetchone()[0]);a['blocked']['semantic'].append(semantic);db.execute('UPDATE epoch SET authority=?',(json.dumps(a,sort_keys=True),))
        self.rebase_fixture(block)
        with self.store.lease(),self.assertRaises(ValueError):self.store.admit(self.m['spec'],self.m['requests'])
        self.assertEqual(self.sent,[])
    def test_stale_evidence_source_drift_changed_prior_or_receipt_refused(self):
        with self.assertRaises(ValueError):n.prepare(self.m['spec']['evidence_expires_at'])
        self.source.write_text('changed')
        with self.assertRaises(ValueError):
            with self.store.lease():pass
        self.source.write_text('untouched history');self.execute();p=self.run/'capture-00.json';v=n.read(p);v['capture']['http_status']=500;p.write_bytes(b.encoded(v))
        with self.assertRaises(ValueError):n.replay(self.run,self.book)
    def test_rehashed_manifest_cannot_replace_admitted_contract(self):
        self.execute();p=self.run/'MANIFEST.json';v=n.read(p);v['source_pins']['absent']='0'*64;v['spec']['runtime_contract_sha256']=n.contract(v);v.pop('manifest_sha256');v['manifest_sha256']=n.sha(v);p.write_bytes(b.encoded(v))
        with self.assertRaises((ValueError,FileNotFoundError)):n.replay(self.run,self.book)
    def test_deadline_and_clock_regression_close_without_extra_request(self):
        for mode in ('time','regression'):
            if mode=='regression':self.tearDown();self.setUp()
            def hook(v):
                if v['phase']=='settled':
                    if mode=='time':self.now+=n.WINDOW;self.mono+=n.WINDOW
                    else:self.now-=10
            self.execute(hook=hook);self.assertEqual(n.replay(self.run,self.book)['request_outcomes'],{'accepted':1,'not_dispatched':7})
    def test_full8_actual_http_adapters_and_duplicate_send_refused(self):
        active={};seen=[]
        class Reply:
            status=200
            def read(self,limit):self.data=b.encoded(b.software_envelope(active['r']));return self.data
            def getheader(self,k):return str(len(self.data))
        class Connection:
            def __init__(self,host,timeout):pass
            def request(self,method,path,body,headers):
                r=active['r'];assert method=='POST' and body==b.encoded(r['body']);seen.append(r['id'])
            def getresponse(self):return Reply()
            def close(self):pass
        t=n.Transport(Connection,lambda p:'fixture-key');auth=t.authorize
        def authorize(r,claim):active['r']=r;auth(r,claim)
        t.authorize=authorize
        with patch('socket.socket',side_effect=AssertionError('Offline')):
            self.execute(t);v=n.replay(self.run,self.book)
            with self.assertRaises(ValueError):t(active['r'])
        self.assertEqual(v['request_outcomes'],{'accepted':8});self.assertEqual(len(set(seen)),8)

    def test_pre_send_deadline_records_intent_as_never_sent(self):
        claim=self.store.claim
        def late(unit):
            r=claim(unit);self.now+=n.WINDOW;self.mono+=n.WINDOW;return r
        self.store.claim=late
        self.execute();v=n.replay(self.run,self.book)
        self.assertEqual(self.sent,[]);self.assertEqual(v['request_outcomes'],{'not_dispatched':8})
        self.assertEqual(v['fresh_retained_micro'],12500000)
    def test_inherited_row_and_audit_mutations_fail(self):
        for mode in ('hold','event'):
            if mode=='event':self.tearDown();self.setUp()
            with sqlite3.connect(self.book) as db:
                db.execute("UPDATE units SET held=1" if mode=='hold' else "UPDATE events SET digest='tampered' WHERE seq=1")
            with self.store.lease(),self.assertRaises(ValueError):self.store.snapshot()


class RewritePacketRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.bundle=n.read(n.WORK/'PREPARATION.json')['bundles'][0]
    def test_exact_task_scope_equivalence_and_no_author_level_leak(self):
        for r in self.bundle['requests']:
            p=r['packet']['payload'];binding=r['source_binding'];text=b.encoded(r['body']).decode()
            self.assertEqual(p['original_prompt'],binding['original_prompt'])
            self.assertEqual(p['prospective_prompt'],binding['prospective_prompt'])
            self.assertEqual(p['original_anchor'],binding['original_anchor'])
            self.assertEqual(p['equivalence_rule'],binding['original_anchor']['acceptable_equivalent'])
            self.assertEqual(bool(p['prompt_addition']),'REASON-029' in r['criterion_id'])
            for forbidden in ('expected_draft_level','declared_features','declared_stance','review_complete','contradiction','level0','level4','alternate2','not_reviewed','verbose1'):
                # 'contradiction' is a necessary rubric instruction; the metadata key is forbidden.
                self.assertNotIn('"'+forbidden+'":',text)
            self.assertEqual(set(p['examples']),{f'e{i}' for i in range(10)})
            self.assertIn('not automatically missing',r['packet']['instruction'])
            self.assertIn('does not endorse',r['packet']['instruction'])
    def test_quote_bounds_are_shared_and_fifth_literal_quote_is_rejected(self):
        for r in self.bundle['requests']:
            spec=r['packet']['output_schema']['properties']['examples']['properties']['e0']['properties']
            self.assertEqual(spec['quotes']['maxItems'],4)
            self.assertTrue(spec['quotes']['uniqueItems'])
            self.assertEqual(spec['rationale']['maxLength'],1200)
            text=r['packet']['payload']['examples']['e0'];qs=[text[:i] for i in range(1,6)]
            d=alter_reply(r,b.software_envelope(r),lambda v:v['examples']['e0'].update(quotes=qs))
            self.assertEqual(b.capture(self.bundle,r['id'],200,b.encoded(d))['evaluation']['outcome'],'rejected')
    def test_source_or_task_expansion_drift_cannot_be_rehashed_into_protocol(self):
        for key in ('original_prompt','prospective_prompt','prompt_addition'):
            bad=deepcopy(self.bundle);bad['config']['drafts'][0]['source_bindings'][0][key]+=' extra task'
            with self.assertRaises(ValueError):b.verify(bad)
        bad=deepcopy(self.bundle);bad['config']['drafts'][0]['active']=True
        with self.assertRaises(ValueError):b.verify(bad)
