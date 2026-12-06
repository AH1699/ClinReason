"""Finite real persisted saved-answer integration; simulated transport only."""
from copy import deepcopy
from datetime import timedelta
import ast,base64,fcntl,inspect,json,os,sqlite3,unittest
from unittest.mock import patch
from benchmark.partner_beta import saved_answer_timing_v1 as n
from tests.saved_answer_timing_fixtures_v1 import Harness,history_fixture,preservation

RESULTS={}


class SavedTimingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before=preservation();cls.guard,cls.recording,cls.anchor=history_fixture()
        cls.plan=n.p.read(n.p.ROOT/n.e.PLAN)
    @classmethod
    def tearDownClass(cls):assert preservation()==cls.before
    def h(self,**kwargs):
        h=Harness(self.plan,self.recording,self.guard,**kwargs);h.__enter__()
        self.addCleanup(h.__exit__,None,None,None);return h
    def run_one(self,h):
        result=h.run();row=result['snapshot']['requests'][0]
        self.assertTrue(all(x.call_count==0 for x in h.forbidden.values()))
        self.assertEqual(result['snapshot']['outer_retained_reserve_usd'],'2.000000')
        self.assertFalse(result['snapshot']['child_counted_twice'])
        return result,row

    def test_default_denial_before_any_io_or_access(self):
        with patch.object(n,'load_registration',side_effect=AssertionError('No read')),patch.object(sqlite3,'connect',side_effect=AssertionError('No DB')):
            for call in (lambda:n.run_authorized('unbound'),lambda:n.Runtime('unbound'),
                         lambda:n.offline_connection('example'),lambda:n.offline_credential('example')):
                with self.assertRaises(PermissionError):call()
        self.assertIsNone(n.TRUSTED_BINDING);self.assertFalse(n.PRODUCTION_ENABLED)

    def test_persisted_initial_update_near_boundary_all_24_exact_wires(self):
        h=self.h(allow=2);loaded=n.load_registration(h.identity)
        self.assertEqual(loaded,h.record);self.assertEqual(loaded['plan'],self.plan)
        self.assertEqual(loaded['timing_protocol'],n.protocol())
        self.assertGreater(h.binding['credential_file']['mtime_ns'],2**53)
        self.assertEqual(n.exact.loads(n.exact.dumps(h.binding['credential_file'])),h.binding['credential_file'])
        h.transport_us=219757278;h.validation_us=32990442
        result,row=self.run_one(h);self.assertEqual(h.sent,[0,1])
        self.assertEqual([r['state'] for r in result['snapshot']['requests']],['accepted','accepted','not_sent'])
        self.assertEqual(h.wire,[n.p.encoded(j['payload']).encode() for j in self.plan['requests'][:2]])
        self.assertEqual(len(result['reconstitution']),24)
        for job,proof in zip(h.runtime.plan['requests'],result['reconstitution']):
            self.assertEqual(n.old.refs.payload(n.p.ROOT,job['packet']),job['payload'])
            self.assertEqual(proof['wire_bytes_sha256'],n.hashlib.sha256(n.p.encoded(job['payload']).encode()).hexdigest())
        for row in result['snapshot']['requests'][:2]:
            t=row['capture']['prospective_timing'];self.assertEqual(t['transport_ns'],'219757278000')
            self.assertEqual(t['local_validation_ns'],'32990442000');self.assertEqual(t['integration_version'],n.VERSION)
            raw=base64.b64decode(row['capture']['raw_base64']);job=h.runtime.plan['requests'][row['position']]
            value,bill,issue=n.old.decode(self.plan,job,200,raw)
            self.assertIsNone(issue);self.assertEqual((value,bill),(row['value'],row['billing']))
        self.assertEqual(h.unit.snapshot(),result['snapshot'])
        RESULTS['persisted_two_stages']={'fixture_only':True,'selected_wire_count':24,'inert_http_calls':2,
            'real_calls':0,'timing':result['snapshot']['requests'][0]['capture']['prospective_timing'],
            'registration_timing':loaded['timing_protocol'],'wire_reconstitution':result['reconstitution'],
            'forbidden_callback_counts':{k:v.call_count for k,v in h.forbidden.items()},
            'temporary_sql_calls':h.sql_calls,'states':['accepted','accepted','not_sent']}
        before=(len(h.sent),h.lookups)
        with self.assertRaises(ValueError):h.run()
        self.assertEqual((len(h.sent),h.lookups),before)

    def test_true_transport_overrun_rejected_known_bill_retained(self):
        h=self.h();h.transport_us=240000001;_,row=self.run_one(h)
        self.assertEqual(row['state'],'rejected');self.assertIsNotNone(row['billing'])
        self.assertEqual(row['capture']['prospective_timing']['decision'],'transport_time_exceeded')

    def test_unit_expiry_during_integrity_or_output_validation(self):
        for phase in ('validation_us','decode_us'):
            with self.subTest(phase=phase),Harness(self.plan,self.recording,self.guard) as h:
                setattr(h,phase,7201000000);_,row=self.run_one(h)
                self.assertEqual(row['state'],'rejected')
                self.assertEqual(row['capture']['prospective_timing']['decision'],'unit_deadline_exceeded')

    def test_invalid_wall_monotonic_or_missing_clocks_fail_closed(self):
        for fault in ('reverse','unzoned','skew','mono','missing'):
            with self.subTest(fault=fault),Harness(self.plan,self.recording,self.guard) as h:
                h.clock_fault=fault;_,row=self.run_one(h)
                self.assertEqual(row['state'],'rejected');self.assertTrue(row['capture']['complete'])
                self.assertFalse(row['capture']['prospective_timing']['clock_evidence_valid'])

    def test_exact_metadata_and_persisted_plan_tamper_before_key(self):
        for fault in ('metadata','plan','timing'):
            with self.subTest(fault=fault),Harness(self.plan,self.recording,self.guard) as h:
                if fault=='metadata':
                    h.binding['credential_file']['mtime_ns']+=1
                    result=h.run();self.assertEqual(result['snapshot']['requests'][0]['state'],'not_sent')
                elif fault=='plan':
                    h.binding['plan_sha256']='0'*64
                    with self.assertRaises(ValueError):h.run()
                else:
                    with patch.object(n,'protocol',return_value={'unbound':True}):
                        with self.assertRaises(ValueError):h.run()
                self.assertEqual(h.lookups,0);self.assertEqual(h.sent,[])

    def test_source_and_account_guards_preserved(self):
        for allow in (1,2):
            with self.subTest(drift_after_response=allow),Harness(self.plan,self.recording,self.guard,allow=allow) as h:
                source=n.sources;changed=[False]
                def sources():
                    value=source()
                    if changed[0]:value[n.SOURCE]='0'*64
                    return value
                h.after_response=lambda:changed.__setitem__(0,len(h.sent)==allow)
                # Preserve earlier accepted evidence and reject the drifted
                # response durably; no further dispatch or new acceptance.
                with patch.object(n,'sources',sources):
                    result=h.run();rows=result['snapshot']['requests']
                    self.assertEqual([r['state'] for r in rows],['accepted']*(allow-1)+['rejected'])
                    self.assertIsNotNone(rows[-1]['billing']);self.assertTrue(rows[-1]['capture']['complete'])
                    self.assertIn('post_response_integrity_failure',rows[-1]['failure'])
                    self.assertEqual(rows[-1]['capture']['prospective_timing']['integration_sources_sha256'][n.SOURCE],'0'*64)
                    if allow==2:
                        self.assertEqual(rows[0]['capture']['prospective_timing']['integration_sources_sha256'],
                            h.record['timing_protocol']['sources_sha256'])
                    self.assertEqual(h.unit.snapshot(),result['snapshot'])
                    with self.assertRaises(ValueError):h.runtime.fresh()
                    before=(len(h.sent),h.lookups)
                    with self.assertRaises(ValueError):h.run()
                    self.assertEqual((len(h.sent),h.lookups),before)
        h2=self.h();h2.binding['account']['model']='wrong'
        with self.assertRaises(ValueError):h2.run()
        self.assertEqual(h2.sent,[]);self.assertEqual(h2.lookups,0)

    def test_missing_or_contradictory_capture_timing_cannot_accept(self):
        complete=n.Registry.complete
        for fault in ('missing','hash','incomplete'):
            with self.subTest(fault=fault),Harness(self.plan,self.recording,self.guard) as h:
                def changed(registry,rid,response,saved):
                    if fault=='missing':registry._timing=None
                    elif fault=='hash':registry._timing.raw_sha256='0'*64
                    else:saved={**saved,'complete':False}
                    return complete(registry,rid,response,saved)
                with patch.object(n.Registry,'complete',changed):_,row=self.run_one(h)
                self.assertEqual(row['state'],'rejected');self.assertIsNotNone(row['billing'])

    def test_partial_unknown_and_unknown_usage_hold_allocation_no_resend(self):
        for fault,state in (('partial','unknown'),('request','unknown'),('usage','rejected')):
            with self.subTest(fault=fault),Harness(self.plan,self.recording,self.guard) as h:
                h.fail[0]=fault;_,row=self.run_one(h)
                self.assertEqual(row['state'],state);self.assertIsNone(row['billing'])
                self.assertEqual(row['exposure'],n.old.ticks(self.plan['requests'][0]['proposed_cost']['proposed_request_reserve_usd']))
                if fault=='partial':self.assertEqual(row['capture']['captured_bytes'],32)
                before=(len(h.sent),h.lookups)
                with self.assertRaises(ValueError):h.run()
                self.assertEqual((len(h.sent),h.lookups),before)

    def test_consumed_ids_and_payloads_excluded(self):
        for key in ('prospective_request_id','payload_sha256'):
            anchor=deepcopy(self.anchor);anchor['identity_tokens'].append(n.p.sha(self.plan['requests'][0][key]))
            with self.subTest(key=key),self.assertRaises(ValueError):n.history.check_jobs(anchor,self.plan['requests'])

    def test_own_budget_and_next_allocation_protections(self):
        h=self.h();rt=n.Runtime(h.identity);writer=n.Writer(rt)
        with writer.locked():
            rt.store.prepare();writer.claim_locked();unit=n.Unit.create(rt)
            rt.outer=1
            with self.assertRaises(ValueError):unit.reserve(0)
            self.assertEqual(unit.snapshot()['requests'],[])
            rt.outer_total+=1
            with self.assertRaises(ValueError):rt.execution_guard()
        self.assertEqual(h.sent,[])

    def test_shared_lock_excludes_concurrent_writer(self):
        h=self.h();fd=os.open(h.record['storage']['lock_path'],os.O_RDWR)
        try:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            with self.assertRaises(n.old.atomic.Busy):h.run()
            self.assertEqual(h.sent,[]);self.assertEqual(list(h.directory.iterdir()),[])
        finally:os.close(fd)

    def test_stored_timing_metadata_cannot_be_invented_or_changed(self):
        h=self.h();_,row=self.run_one(h)
        self.assertEqual(row['state'],'accepted')
        for fault in ('missing','raw','duration','numeric_clock','deadline'):
            altered=deepcopy(row);t=altered['capture']['prospective_timing']
            if fault=='missing':altered['capture'].pop('prospective_timing')
            elif fault=='raw':t['raw_sha256']='0'*64
            elif fault=='duration':t['transport_ns']='1'
            elif fault=='numeric_clock':t['points']['request_start']['monotonic_ns']=10000000000
            else:t['points']['validation_end']['wall']=(h.runtime.deadline+timedelta(seconds=1)).isoformat()
            with self.subTest(fault=fault),self.assertRaises((ValueError,KeyError)):n.accepted_timing(h.runtime,altered)

    def test_proven_timing_math_and_exchange_order_reused(self):
        for name in ('begin','capture','finish'):
            self.assertIs(getattr(n.Timing,name),getattr(n.timing.Timing,name))
        old=inspect.getsource(n.timing.HTTPAttempt.exchange)
        expected=old.replace('old.http_core','transport.http_core').replace(
            'http.client.HTTPSConnection(endpoint.hostname,port=443,timeout=limits[\'timeout_seconds\'])',
            'offline_connection(endpoint.hostname,port=443,timeout=limits[\'timeout_seconds\'])')
        self.assertEqual(inspect.getsource(n.HTTPAttempt.exchange),expected)
        self.assertEqual(len(self.before['ledgers']),24)
        self.assertEqual(self.before['cost']['estimated_reserved_total_usd'],'39.923258')


if __name__=='__main__':unittest.main()
