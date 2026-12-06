"""Finite source, persisted route and bounded accounting checks, all offline."""
from copy import deepcopy
from datetime import timedelta
import fcntl,json,os,sqlite3,unittest
from unittest.mock import patch
from benchmark.partner_beta import saved_extension_v1 as e
from tests.saved_extension_v1_fixtures import Harness,RecordingHistory

RESULTS={}


class ExtensionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.guard=e.source.protected();cls.plan=e.p.read(e.p.ROOT/e.PLAN)
        cls.recording=RecordingHistory();cls.anchor,_=e.history.inspect(cls.recording,e.now)
    @classmethod
    def tearDownClass(cls):assert e.source.protected()==cls.guard
    def h(self,plan=None,**kw):
        obj=Harness(self.plan if plan is None else plan,self.recording,self.guard,**kw)
        obj.__enter__();self.addCleanup(obj.__exit__,None,None,None);return obj

    def test_default_denial_before_io(self):
        with patch.object(e,'load_registration',side_effect=AssertionError('No file reads')),patch.object(sqlite3,'connect',side_effect=AssertionError('No DB')):
            with self.assertRaises(PermissionError):e.run_authorized('not-enrolled')

    def test_predeclared_balanced_selection_and_denominators(self):
        snap=self.plan['import_snapshot']
        self.assertEqual([x['family_id'] for x in snap['selected']],['HC-MT-REASON-014','HC-MT-REASON-015',
            'HC-MT-MEDSAFE-013','HC-MT-MEDSAFE-014','HC-MT-TRIAGE-017','HC-MT-TRIAGE-018'])
        self.assertEqual((snap['families_per_category'],snap['conversations'],snap['candidate_answers'],snap['criterion_language_units']),(2,12,24,72))
        self.assertFalse(snap['historical_grades_used_for_selection']);self.assertFalse(snap['candidate_generation'])
        self.assertEqual(len({j['payload_sha256'] for j in self.plan['requests']}),24)
        self.assertEqual([j['row']['stage'] for j in self.plan['requests']],['initial','update']*12)

    def test_original_constructor_and_legacy_identity_are_exact(self):
        restored,proof=e.reconstitute(self.plan,self.anchor)
        self.assertEqual(restored,self.plan);self.assertEqual(len(proof),24)
        self.assertTrue(all(e.old.refs.payload(e.p.ROOT,j['packet'])==j['payload'] for j in restored['requests']))
        legacy=[x for x in restored['import_snapshot']['candidates'] if 'identity_basis' in x['source']]
        self.assertTrue(any(x['source']['identity_basis'].startswith('original_event_path') for x in legacy))
        for x in legacy:
            event=x['source']['event'];reservation=e.p.read(e.p.ROOT/event/'reservation.json')
            if 'job_attempt' not in reservation:
                self.assertNotIn('cumulative_sequence',reservation)
                self.assertIn('#reservation-sha256:',x['request_identity'])

    def test_source_bytes_and_wrong_candidate_context_fail_closed(self):
        frozen=self.plan['import_snapshot'];path=next(iter(frozen['source_file_sha256']));digest=e.p.digest
        with patch.object(e.p,'digest',side_effect=lambda p:'0'*64 if p==e.p.ROOT/path else digest(p)):
            with self.assertRaises(ValueError):e.reconstitute(self.plan,self.anchor)
        for key in ('payload','packet','row','candidate_source_identities'):
            plan=deepcopy(self.plan);plan['requests'][0][key]={}
            with self.subTest(key=key),self.assertRaises(ValueError):e.reconstitute(plan,self.anchor)

    def test_current_liability_and_previous_envelope_once(self):
        self.assertEqual(len(self.anchor['ledger_inventory']),22)
        self.assertEqual(self.anchor['budget']['estimated_reserved_total_usd'],'37.923258')
        self.assertEqual(self.anchor['budget']['remaining_usd'],'12.076742')
        self.assertEqual(self.anchor['retained_prior_comparison_claim']['reserve'],e.OUTER)
        self.assertFalse(self.anchor['prior_unit_child_counted_twice']);self.assertFalse(self.anchor['historical_holds_released'])
        self.assertGreaterEqual(e.CAP-e.BASE-e.OUTER,e.HEADROOM)

    def test_consumed_unknown_id_and_payload_blocked(self):
        for key in ('prospective_request_id','payload_sha256'):
            a=deepcopy(self.anchor);a['identity_tokens'].append(e.p.sha(self.plan['requests'][0][key]))
            with self.subTest(key=key),self.assertRaises(ValueError):e.history.check_jobs(a,self.plan['requests'])

    def test_actual_persisted_route_all_24_and_no_resume(self):
        h=self.h(test_only=False);loaded=e.load_registration(h.identity)
        self.assertEqual(loaded['plan'],self.plan)
        result=h.run();self.assertEqual(result['terminal_reason'],'all_planned_completed')
        self.assertEqual(h.sent,list(range(24)));self.assertEqual(h.lookups,24)
        self.assertEqual(h.wire,[e.p.encoded(j['payload']).encode() for j in self.plan['requests']])
        self.assertEqual(result['snapshot']['planned'],24)
        self.assertTrue(all(x['state']=='accepted' for x in result['snapshot']['requests']))
        self.assertEqual(result['snapshot']['estimated_reserved_total_usd'],'39.923258')
        self.assertEqual(result['snapshot']['remaining_usd'],'10.076742')
        self.assertFalse(result['snapshot']['child_counted_twice'])
        self.assertEqual(result['snapshot']['unit']['registration'],loaded)
        before=(h.lookups,len(h.sent))
        with self.assertRaises(ValueError):h.run()
        self.assertEqual((h.lookups,len(h.sent)),before)
        RESULTS['persisted_24']={'mechanical_fixture_only':True,'provider_calls':0,'accepted_inert':24,
            'actual_loader_runtime_credential_HTTP_code':True,'wire_hashes':[x['wire_bytes_sha256'] for x in result['reconstitution']]}

    def test_ambiguous_transport_stops_and_retains_claim(self):
        h=self.h();h.fail[0]='request';result=h.run()
        self.assertEqual(h.sent,[0]);self.assertEqual(result['snapshot']['requests'][0]['state'],'unknown')
        self.assertEqual(result['snapshot']['outer_retained_reserve_usd'],'2.000000')
        self.assertEqual(result['snapshot']['estimated_reserved_total_usd'],'39.923258')
        with self.assertRaises(ValueError):h.run()
        self.assertEqual(h.sent,[0])

    def test_usage_uncertainty_stops_with_allocation_retained(self):
        h=self.h();h.fail[0]='usage';result=h.run();row=result['snapshot']['requests'][0]
        self.assertEqual(h.sent,[0]);self.assertEqual(row['state'],'rejected')
        self.assertEqual(row['exposure'],e.old.ticks(self.plan['requests'][0]['proposed_cost']['proposed_request_reserve_usd']))

    def test_next_allocation_must_fit_and_no_refill(self):
        h=self.h();rt=e.Runtime(h.identity);writer=e.Writer(rt)
        with writer.locked():
            rt.store.prepare();writer.claim_locked();unit=e.Unit.create(rt)
            # Private fixture only: simulate less remaining own envelope.
            rt.outer=1
            with self.assertRaises(ValueError):unit.reserve(0)
            self.assertEqual(unit.snapshot()['requests'],[])
        self.assertEqual(h.sent,[])

    def test_shared_project_lock_blocks_second_writer(self):
        h=self.h();lock=os.open(h.record['storage']['lock_path'],os.O_RDWR)
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            with self.assertRaises(e.old.atomic.Busy):h.run()
            self.assertEqual(h.sent,[]);self.assertEqual(list(h.directory.iterdir()),[])
        finally:os.close(lock)

    def test_fixed_deadline_and_post_intent_room(self):
        h=self.h();h.time+=timedelta(seconds=7200-419)
        with self.assertRaises(ValueError):h.run()
        self.assertEqual(h.sent,[])
        h2=self.h()
        h2.after_constructor=lambda:setattr(h2,'time',h2.time+timedelta(seconds=7200))
        result=h2.run()
        self.assertEqual(h2.sent,[]);self.assertEqual(result['snapshot']['requests'][0]['state'],'unknown')

    def test_persisted_plan_or_exact_metadata_drift_before_key(self):
        h=self.h();binding=deepcopy(h.binding);binding['credential_file']['mtime_ns']+=112
        with patch.object(e,'TRUSTED_BINDING',binding):
            result=h.run()
        self.assertEqual(h.lookups,0);self.assertEqual(h.sent,[])
        self.assertEqual(result['snapshot']['requests'][0]['state'],'not_sent')
        h2=self.h();h2.binding['plan_sha256']='0'*64
        with self.assertRaises(ValueError):h2.run()
        self.assertEqual(h2.lookups,0)

    def test_new_ledger_or_old_claim_drift_is_not_headroom(self):
        h=self.h();h.reader.extra=('work/unbound.sqlite',)
        with self.assertRaises(ValueError):h.run()
        self.assertEqual(h.sent,[])
        h2=self.h();h2.reader.tables=deepcopy(h2.reader.tables)
        claim=next(iter(h2.reader.tables[e.history.CLAIMS]['_audited']['claims'].values()))
        claim['reserve']=1
        with self.assertRaises(ValueError):h2.run()
        self.assertEqual(h2.sent,[])


if __name__=='__main__':unittest.main()
