"""One bounded storage/validation acceptance. No runner or HTTP dispatch."""
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile
from types import MappingProxyType
import unittest
from unittest.mock import patch

from benchmark.partner_beta import owned_coordinator_v1 as c

CONTEXT = None
ROOTS = []
RESULTS = {}
NOW = datetime(2026, 11, 9, 15, 0, tzinfo=timezone.utc)
DOMAIN = 'isolated-synthetic-no-real-novelty'


def _write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as stream: stream.write(c.p.encoded(value))


class Environment:
    """Private trusted installer for TEST roots only; not an application API."""
    def __init__(self, number, *, reserves=('2.000000','2.000000'), history_change=None, aliases=False):
        assert CONTEXT is not None
        self.root = Path(tempfile.mkdtemp(prefix='clinreason-owned-core-v1-')).resolve(); ROOTS.append(self.root)
        self.project = 'isolated-owned-' + number
        self.ids = ('owned-'+number+'-a', 'owned-'+number+'-b')
        self.at = [NOW]
        anchor = deepcopy(CONTEXT['snapshot'])
        for name in (*anchor['actual_ledger_file_sha256'], *anchor['evidence_sha256']):
            target = self.root/name; target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(c.p.ROOT/name, target)
        evidence = 'data/audit/isolated-exclusions.json'
        _write(self.root/evidence, {'domain':DOMAIN,'independent_synthetic_namespace':number,'complete':True})
        history = {'version':c.VERSION,'domain':DOMAIN,'complete':True,
            'sources_sha256':{evidence:c.p.digest(self.root/evidence)},'blocked_logical':[],'blocked_payload':[],'blocked_semantic':[]}
        source = {**c.coverage.sources(), c.SELF:c.p.digest(c.p.ROOT/c.SELF)}
        self.plans = {}; model_aliases = {}
        for index, uid in enumerate(self.ids):
            candidate = {'api_shape':'chat_completions','endpoint':'https://synthetic-provider.invalid/v1/chat/completions',
                'model':'synthetic-owned-'+uid,'credentials_env':'OPAQUE_HANDLE_NOT_AN_ENV_LOOKUP',
                'max_output_tokens':32768,'timeout_seconds':240,'max_response_bytes':2097152}
            cfg = {'version':c.policy.VERSION,'mode':'production','candidate':candidate,'intent_cap_usd':reserves[index],
                   'unit_cap_usd':reserves[index],'intent_max_calls':272,'unit_max_calls':272,'unit_seconds':3600,'intent_seconds':3600}
            bundle = c.policy.shared.runner.panel(); config = {'adapter':candidate}
            cells, rows = c.policy.shared.schedule(bundle,config)
            prices = {'fixture_only':False,'observed_at':NOW.isoformat(),'expires_at':(NOW+timedelta(hours=1)).isoformat(),
                'candidate':['0.20','0.80'],'judge_first':['0.75','3.75'],'reserve_multiplier':'1.30',
                'reserve_fee_usd':'0.10','usage_fee_usd':'0.01','fees_uncertainty_addressed':True,
                'source':'https://synthetic-evidence.invalid/pricing'}
            accounts = {'candidate':{'account_ref':'synthetic-candidate','provider':'synthetic-provider','endpoint':candidate['endpoint'],
                'model':candidate['model'],'api_shape':'chat_completions','supplier_handle':'candidate-opaque'},
                'judge_first':{'account_ref':'synthetic-judge','provider':'synthetic-google','endpoint':c.policy.shared.v2.five_live.GOOGLE,
                'model':c.policy.shared.refs.MODEL,'api_shape':'google_interactions','supplier_handle':'judge-opaque'}}
            identities = {'candidate':'canonical-test-'+('a' if aliases else str(index)), 'judge_first':'canonical-test-judge'}
            for kind,a in accounts.items(): model_aliases[a['provider']+'::'+a['model']]=identities[kind]
            m = {'version':c.policy.VERSION,'fixture_only':False,'config':config,'operator_config':cfg,'cells':cells,'rows':rows,
                'anchor_sha256':anchor['snapshot_sha256'],'measurement_sha256':c.p.sha({'candidate':candidate,'judge':c.policy.shared.refs.VERSION,'panel':bundle['source_sha256']}),
                'created_at':NOW.isoformat(),'deadline':(NOW+timedelta(hours=1)).isoformat(),'prices':prices,
                'account':{'fixture_only':False,'provider_ready':True,'account_ref':c.p.sha(accounts)},
                'judge_model':c.policy.shared.refs.MODEL,'judge_endpoint':c.policy.shared.v2.five_live.GOOGLE,
                'judge_contract':c.policy.shared.refs.VERSION,'coverage_proposal_effective':False,'max_recoveries':6,'saved_answers_imported':0}
            price = {'scope':DOMAIN,'profile_sha256':c.p.sha(prices),'recipients':{kind:{'provider':a['provider'],'model':a['model'],
                'source_url':'https://synthetic-evidence.invalid/pricing','evidence_sha256':c.p.sha({'fictional':a})} for kind,a in accounts.items()}}
            binding = {'fixture_only':False,'manifest_sha256':c.p.sha(m),'anchor_sha256':m['anchor_sha256'],
                'baseline_usd':c.policy.dollars(c.policy.BASE),'cap_usd':'50.000000','authority_scope':'existing_owner_project_authority',
                'price_profile_sha256':c.p.sha(prices),'account_sha256':c.p.sha(m['account']),
                'published_price_evidence_sha256':c.p.sha(price),'fees_uncertainty_addressed':True,
                'valid_until':m['deadline'],'ledger_path':str(c.policy.PRODUCTION_LEDGER)}
            self.plans[uid] = {'version':c.VERSION,'run_id':uid,'project_id':self.project,'data_scope':list(c.DATA_SCOPE),
                'manifest':m,'binding':binding,'coverage':c.coverage.plan_binding(uid,m),'accounts':accounts,'model_identities':identities,
                'published_price_evidence':price,'sources_sha256':source,'history_sha256':None,'retries':0,'fallback':False,'resume':False}
        if history_change: history_change(history,self.plans[self.ids[0]])
        for plan in self.plans.values(): plan['history_sha256']=c.p.sha(history)
        meta = {'version':c.VERSION,'project_id':self.project,'cap_usd':'50.000000','baseline_snapshot':anchor,
                'history':history,'model_aliases':model_aliases}
        path, lock = self.root/c.OWNED, self.root/c.LOCK; path.parent.mkdir(parents=True)
        for f in (path,lock):
            fd=os.open(f,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600);os.close(fd)
        with sqlite3.connect(path) as db:
            db.executescript('PRAGMA journal_mode=DELETE; PRAGMA synchronous=FULL;'
                'CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);'
                'CREATE TABLE units(id TEXT PRIMARY KEY,data TEXT NOT NULL);'
                'CREATE TABLE requests(id TEXT PRIMARY KEY,data TEXT NOT NULL);'
                'CREATE TABLE operations(id TEXT PRIMARY KEY,data TEXT NOT NULL);'
                'CREATE TABLE events(seq INTEGER PRIMARY KEY,body TEXT NOT NULL,hash TEXT NOT NULL);')
            db.execute('INSERT INTO meta VALUES (?,?)',('project',c.p.encoded(meta)))
        rels = ('.',str(Path(c.OWNED).parent),c.OWNED,c.LOCK)
        marks={rel:[(self.root/rel).stat().st_dev,(self.root/rel).stat().st_ino,(self.root/rel).stat().st_uid] for rel in rels}
        self.record=c._Installation(self.project,self.root,os.getuid(),c.p.encoded(marks),c.p.encoded(meta),c.p.encoded(self.plans),
            c.p.encoded(source),MappingProxyType({'candidate-opaque':object(),'judge-opaque':object()}),lambda:self.at[0],DOMAIN)
        c._ISOLATED_INSTALLATIONS[self.project]=self.record

    def resolve(self): return c._resolve(c._ISOLATED_INSTALLATIONS,self.project)

    def start(self,index=0):
        store=self.resolve();uid=self.ids[index];unit=store.admit(uid,self.plans[uid]);store.start(unit);return store,unit

    def args(self,index=0,slot=0,answers=None):
        plan=self.plans[self.ids[index]];m=plan['manifest'];row=m['rows'][slot]
        return slot,c.policy.shared.context(m,c.policy.shared.runner.panel(),row,answers or {}),plan['accounts'][row['kind']]

    def accepted(self,store,unit,index=0,huge=False):
        slot,ctx,account=self.args(index);request=store.claim(unit,slot,ctx,account);send=store.dispatch(request,account)
        store.consume_send(send,account)
        count=10000000 if huge else 100
        raw=c.p.encoded({'model':account['model'],'choices':[{'finish_reason':'stop','message':{'content':'SYNTHETIC STORAGE TEST ONLY'}}],
            'usage':{'prompt_tokens':count,'completion_tokens':count,'total_tokens':2*count}}).encode()
        store.record_outcome(unit,request.request_id,raw,200);return request


class OwnedCoordinatorTests(unittest.TestCase):
    def setUp(self): self.environments=[]
    def env(self,**kwargs):
        e=Environment(self._testMethodName.split('_')[1],**kwargs);self.environments.append(e);return e
    def tearDown(self):
        RESULTS[self._testMethodName]={'isolated_roots':[str(e.root) for e in self.environments],
            'production_catalogue_empty':not c._APPLICATION_INSTALLATIONS}
        for e in self.environments:c._ISOLATED_INSTALLATIONS.pop(e.project,None)

    def test_01_production_denied_before_io(self):
        with patch.object(c,'_read_file') as read,patch.object(c.sqlite3,'connect') as sql:
            with self.assertRaises(PermissionError):c.ApplicationResolver().resolve('ClinReason')
            read.assert_not_called();sql.assert_not_called()

    def test_02_caller_catalogue_cannot_create_authority(self):
        with self.assertRaisesRegex(ValueError,'code-owned'):c._resolve({},'invented')
        with self.assertRaisesRegex(ValueError,'Caller-created'):c.OwnedCoordinator(None,{})

    def test_03_same_core_uses_production_validation(self):
        e=self.env();s=e.resolve();uid=e.ids[0]
        self.assertNotIsInstance(s,c.atomic.FixtureStore)
        with patch.object(c.policy,'validate_contract',wraps=c.policy.validate_contract) as validate:
            token=s.admit(uid,e.plans[uid]);s.start(token)
            self.assertTrue(validate.call_args_list)
            self.assertTrue(all(call.kwargs=={'simulation':False} for call in validate.call_args_list))
        self.assertEqual(s.snapshot()['accounting']['combined_usd'],'41.923258')

    def test_04_exact_plan_scope(self):
        e=self.env();s=e.resolve();plan=deepcopy(e.plans[e.ids[0]]);plan['data_scope'].append('private_records')
        with self.assertRaises(ValueError):s.admit(e.ids[0],plan)
        self.assertEqual(s.snapshot()['tables']['units'],{})

    def test_05_owner_identity(self):
        e=self.env();c._ISOLATED_INSTALLATIONS[e.project]=replace(e.record,owner=os.getuid()+1)
        with self.assertRaisesRegex(ValueError,'owner/file'):e.resolve()

    def test_06_store_inode_identity(self):
        e=self.env();path=e.root/c.OWNED;replacement=path.with_name('replacement')
        shutil.copyfile(path,replacement);os.replace(replacement,path)
        with self.assertRaisesRegex(ValueError,'owner/file'):e.resolve()

    def test_07_unresolved_and_unknown_sidecars(self):
        e=self.env()
        for suffix in ('-wal','-shm','-journal','.unknown'):
            path=Path(str(e.root/c.OWNED)+suffix);path.touch()
            with self.assertRaises(ValueError):e.resolve()
            path.unlink()

    def test_08_inventory_unknown_ledger(self):
        e=self.env();path=e.root/'work/unknown.sqlite';path.touch()
        with self.assertRaisesRegex(ValueError,'Unknown/missing'):e.resolve()

    def test_09_legacy_changed(self):
        e=self.env();name=next(iter(CONTEXT['snapshot']['actual_ledger_file_sha256']))
        with (e.root/name).open('ab') as stream:stream.write(b'corrupt-copy')
        with self.assertRaisesRegex(ValueError,'legacy ledger changed'):e.resolve()

    def test_10_legacy_missing(self):
        e=self.env();name=next(iter(CONTEXT['snapshot']['actual_ledger_file_sha256']));(e.root/name).unlink()
        with self.assertRaisesRegex(ValueError,'Unknown/missing'):e.resolve()

    def test_11_no_empty_store_baseline_reset(self):
        e=self.env()
        with sqlite3.connect(e.root/c.OWNED) as db:db.execute('DELETE FROM meta')
        with self.assertRaisesRegex(ValueError,'baseline changed'):e.resolve()

    def test_12_event_chain_corruption(self):
        e=self.env();s,u=e.start()
        with sqlite3.connect(e.root/c.OWNED) as db:db.execute("UPDATE events SET hash='broken' WHERE seq=1")
        with self.assertRaisesRegex(ValueError,'Event chain'):s.snapshot()

    def test_13_unrecognized_row(self):
        e=self.env()
        with sqlite3.connect(e.root/c.OWNED) as db:db.execute('INSERT INTO operations VALUES (?,?)',('orphan','{}'))
        with self.assertRaisesRegex(ValueError,'event/table'):e.resolve()

    def test_14_owned_envelopes_count_once(self):
        e=self.env();s=e.resolve()
        for uid in e.ids:s.admit(uid,e.plans[uid])
        a=s.snapshot()['accounting'];self.assertEqual((a['baseline_usd'],a['outer_usd'],a['combined_usd']),('39.923258','4.000000','43.923258'))
        again=e.resolve();self.assertEqual(again.snapshot(),s.snapshot());self.assertEqual(again.permits,{})

    def test_15_shared_cap_atomic_refusal(self):
        e=self.env(reserves=('8.000000','3.000000'));s=e.resolve();s.admit(e.ids[0],e.plans[e.ids[0]])
        before=s.snapshot()
        with self.assertRaisesRegex(ValueError,'Shared project cap'):s.admit(e.ids[1],e.plans[e.ids[1]])
        self.assertEqual(s.snapshot(),before)

    def test_16_concurrent_lock_and_transaction(self):
        e=self.env();s=e.resolve()
        with s.locked():
            with self.assertRaises(c.atomic.Busy):e.resolve()
        with s.transaction():
            with self.assertRaises(sqlite3.OperationalError):
                with s.transaction():self.fail('Second writer admitted')

    def test_17_order_dependency_before_claim(self):
        e=self.env();s,u=e.start();slot,ctx,a=e.args(slot=2,answers={'initial':'SYNTHETIC STORAGE TEST ONLY'})
        with self.assertRaisesRegex(ValueError,'order/dependencies'):s.claim(u,slot,ctx,a)
        self.assertEqual(s.snapshot()['tables']['requests'],{})

    def test_18_account_and_payload_before_claim(self):
        e=self.env();s,u=e.start();slot,ctx,a=e.args();wrong={**a,'account_ref':'synthetic-wrong'}
        with self.assertRaisesRegex(ValueError,'Payload/settings/account'):s.claim(u,slot,ctx,wrong)
        altered=deepcopy(ctx);altered['payload']['model']='substitute'
        with self.assertRaisesRegex(ValueError,'Payload/settings/account'):s.claim(u,slot,altered,a)

    def test_19_incomplete_history_before_sql(self):
        e=self.env(history_change=lambda h,p:h.update(complete=False))
        with patch.object(c.sqlite3,'connect') as sql:
            with self.assertRaisesRegex(ValueError,'Incomplete'):e.resolve()
            sql.assert_not_called()

    def test_20_historical_logical_exclusion(self):
        e=self.env(history_change=lambda h,p:h['blocked_logical'].append(c.policy.logical_id(p['manifest']['rows'][0]['id'])))
        s,u=e.start()
        with self.assertRaisesRegex(ValueError,'Consumed/uncertain'):s.claim(u,*e.args())

    def test_21_canonical_payload_exclusion(self):
        def block(h,p):
            m=p['manifest'];ctx=c.policy.shared.context(m,c.policy.shared.runner.panel(),m['rows'][0],{})
            h['blocked_payload'].append(c.p.sha(ctx['payload']))
        e=self.env(history_change=block);s,u=e.start();slot,ctx,a=e.args();ctx['payload']=dict(reversed(list(ctx['payload'].items())))
        with self.assertRaisesRegex(ValueError,'Consumed/uncertain'):s.claim(u,slot,ctx,a)

    def test_22_alias_and_new_unit_cannot_erase_consumed(self):
        e=self.env(aliases=True);s,u=e.start();e.accepted(s,u)
        v=s.admit(e.ids[1],e.plans[e.ids[1]]);s.start(v)
        with self.assertRaisesRegex(ValueError,'Consumed/uncertain'):s.claim(v,*e.args(index=1))

    def test_23_single_use_dispatch_permission(self):
        e=self.env();s,u=e.start();slot,ctx,a=e.args();r=s.claim(u,slot,ctx,a);send=s.dispatch(r,a)
        with self.assertRaises(ValueError):s.dispatch(r,a)
        s.consume_send(send,a)
        with self.assertRaises(ValueError):s.consume_send(send,a)

    def test_24_lost_outer_ack_retains_no_permit(self):
        e=self.env();s=e.resolve();uid=e.ids[0]
        with self.assertRaises(c.atomic.CommitUncertain):s.admit(uid,e.plans[uid],fault='after_commit')
        self.assertEqual(s.permits,{})
        with self.assertRaises(ValueError):s.admit(e.ids[1],e.plans[e.ids[1]])
        result=s.reconcile_acknowledgement('admit:'+uid);self.assertFalse(result['permit_recreated'])
        with self.assertRaises(ValueError):s.admit(uid,e.plans[uid])
        self.assertEqual(s.snapshot()['accounting']['outer_usd'],'2.000000')

    def test_25_lost_request_ack_never_resends(self):
        e=self.env();s,u=e.start()
        with self.assertRaises(c.atomic.CommitUncertain):s.claim(u,*e.args(),fault='after_commit')
        before=s.snapshot();s.reconcile_acknowledgement('claim:'+u.unit_id+':0')
        with self.assertRaises(ValueError):s.claim(u,*e.args())
        self.assertEqual(s.snapshot()['tables']['requests'],before['tables']['requests'])

    def test_26_unknown_retains_envelope_blocks_new_work(self):
        e=self.env();s,u=e.start();r=s.claim(u,*e.args());s.retain_unknown(u,r.request_id)
        with self.assertRaisesRegex(ValueError,'Unresolved delivery'):s.admit(e.ids[1],e.plans[e.ids[1]])
        a=s.snapshot()['accounting'];self.assertEqual(a['combined_usd'],'41.923258');self.assertGreater(c.atomic.ticks(a['child_usd']),0)

    def test_27_expired_deadline_before_claim(self):
        e=self.env();s,u=e.start();e.at[0]=NOW+timedelta(hours=2)
        with self.assertRaisesRegex(ValueError,'expired'):s.claim(u,*e.args())
        self.assertEqual(s.snapshot()['tables']['requests'],{})

    def test_28_child_excess_retained_once_and_halts(self):
        e=self.env();s,u=e.start();e.accepted(s,u,huge=True)
        a=s.snapshot()['accounting'];self.assertEqual((a['child_usd'],a['child_excess_usd'],a['combined_usd']),('13.010000','11.010000','52.933258'))
        self.assertTrue(a['cap_exceeded']);self.assertFalse(a['child_counted_twice'])
        with self.assertRaisesRegex(ValueError,'cap exceeded'):s.admit(e.ids[1],e.plans[e.ids[1]])

    def test_29_closed_origin_no_invented_numeric_report(self):
        e=self.env();s,u=e.start()
        with self.assertRaisesRegex(ValueError,'Active'):s.report_origin(u.unit_id)
        s.close_uncertain(u);result=s.report_origin(u.unit_id)
        self.assertEqual(len(result['coverage_binding']['original_plan']),68)
        self.assertFalse(result['numeric_report_allowed']);self.assertFalse(result['archive_verified'])
        self.assertEqual(result['plan_sha256'],c.p.sha(e.plans[u.unit_id]))

    def test_30_malformed_history_and_sources_refused(self):
        e=self.env(history_change=lambda h,p:h['blocked_payload'].append('bad'))
        with self.assertRaisesRegex(ValueError,'Malformed'):e.resolve()
        # Same exact code-owned record may not be replaced by a caller descriptor.
        with self.assertRaises(ValueError):c._resolve(dict(c._ISOLATED_INSTALLATIONS),e.project)
        plan=e.plans[e.ids[0]]; changed=deepcopy(plan);changed['model_identities']['judge_first']='another-judge'
        candidate,judge=plan['manifest']['rows'][:2]
        self.assertEqual(c.semantic_id(plan,candidate),c.semantic_id(changed,candidate))
        self.assertNotEqual(c.semantic_id(plan,judge),c.semantic_id(changed,judge))
        metadata=c._load(e.record.metadata_json);metadata['history']['blocked_payload']=[]
        source=c._load(e.record.source_json);source[c.SELF]='0'*64
        c._ISOLATED_INSTALLATIONS[e.project]=replace(e.record,metadata_json=c.p.encoded(metadata),source_json=c.p.encoded(source))
        with self.assertRaisesRegex(ValueError,'sources changed'):e.resolve()
