"""Recovery executor integration; isolated SQLite and in-process HTTP only."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import socket
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from benchmark.partner_beta import recovery_live as u, recovery_plan as proof
from benchmark.partner_beta import runner, mock_http, capture_import as c


class RecoveryLiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before=runner.digest(runner.ROOT/proof.LEDGER)
        cls.closed=proof.tree(runner.ROOT/proof.CLOSED)

    @classmethod
    def tearDownClass(cls):
        assert runner.digest(runner.ROOT/proof.LEDGER)==cls.before
        assert proof.tree(runner.ROOT/proof.CLOSED)==cls.closed

    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='clinreason-live-recovery-test-');self.addCleanup(self.temp.cleanup)
        self.directory=Path(self.temp.name).resolve()/'run'
        self.m=u.prepare(directory=self.directory,fixture=True)
        self.ledger=u.verify(runner.ROOT,self.directory)[-1]

    def admit(self):return u.admit(directory=self.directory)

    def step(self,fault=None):
        def factory(cur,m):return mock_http.factory(cur,{**m,'mock_faults':{cur['row']['id']:fault} if fault else {}})
        return u.step(directory=self.directory,test_factory=factory)

    def review(self):
        result=runner.read(self.directory/'jobs/0003/outcome.json')['result']
        return u.inspect_update(directory=self.directory,expected_text_sha256=u.sha(result['text']))

    def test_atomic_reservation_old_rows_and_budget_preserved(self):
        result=self.admit();self.assertEqual(result['budget']['committed_usd'],'23.000000')
        self.assertEqual(result['budget']['remaining_usd'],'27.000000')
        self.assertFalse(result['budget']['paid_admission'])
        with self.ledger.transaction() as db:
            for old in self.m['origin_requests']:
                self.assertEqual(dict(db.execute('SELECT * FROM requests WHERE id=?',(old['id'],)).fetchone()),old)
            self.assertTrue(self.ledger.meta(db)[u.prior.UNIT]['closed'])

    def test_full_five_fixture_strict_decode_and_no_sixth(self):
        self.admit()
        for _ in range(3):self.assertEqual(self.step()['status'],'accepted')
        self.assertEqual(self.step()['status'],'awaiting_actual_update_inspection')
        self.review();self.step()
        self.assertEqual(self.step()['status'],'complete_five_job_traversal')
        report=u.report(directory=self.directory)
        self.assertEqual(report['mock_requests'],5);self.assertEqual(report['new_provider_requests'],0)
        self.assertEqual(report['outcomes'],{'accepted':5});self.assertIsNone(report['conversation_scores'])
        self.assertEqual(report['budget']['committed_usd'],'23.000000')
        with self.assertRaisesRegex(ValueError,'Closed'):self.step()

    def test_timeout_retains_attempt_and_old_five_releases_only_unsent(self):
        self.admit();self.assertEqual(self.step('timeout')['status'],'uncertain_or_interrupted_stop_no_retry')
        report=u.report(directory=self.directory)
        self.assertEqual(report['mock_requests'],1);self.assertEqual(report['budget']['committed_usd'],'8.000000')
        with self.assertRaises(ValueError):self.step()

    def test_interrupt_no_retry(self):
        self.admit();self.step('interrupt')
        self.assertEqual(u.report(directory=self.directory)['mock_requests'],1)
        with self.assertRaises(ValueError):self.step()

    def test_access_failure_no_retry(self):
        self.admit();self.assertEqual(self.step('rate_limit')['status'],'provider_access_stop_no_retry')
        self.assertEqual(u.report(directory=self.directory)['outcomes'],{'rejected':1})

    def test_missing_usage_preserves_capture_but_stops(self):
        self.admit();self.assertEqual(self.step('missing_usage')['status'],'unexpected_or_missing_usage_stop')
        result=u.report(directory=self.directory)
        self.assertEqual(result['outcomes'],{'accepted':1});self.assertEqual(result['budget']['committed_usd'],'8.000000')

    def test_rejected_update_skips_two_without_refill(self):
        self.admit();self.step();self.step();self.step('malformed');self.step();self.step()
        result=u.report(directory=self.directory)
        self.assertEqual(result['mock_requests'],3)
        self.assertEqual(result['outcomes'],{'accepted':2,'rejected':1,'skipped':2})
        self.assertEqual(result['budget']['committed_usd'],'15.000000')

    def test_rejected_initial_judge_does_not_block_candidate_update(self):
        self.admit();self.step('malformed');self.step()
        self.assertEqual(self.step()['status'],'accepted')

    def test_no_secret_or_network_in_fixture(self):
        with patch.object(socket.socket,'connect',side_effect=AssertionError('Network forbidden')):
            with patch.object(u,'read_setting',side_effect=AssertionError('No credential reads')):
                self.admit();self.step()

    def test_attempt_identity_stable_original_never_replayed(self):
        ids=[j['recovery_attempt_id'] for j in self.m['plan']['jobs']]
        self.assertEqual(len(set(ids)),5);self.assertNotIn(c.REQUEST,ids)
        self.admit();self.step()
        with self.ledger.transaction() as db:
            dispatch=[r[0] for r in db.execute("SELECT request_id FROM events WHERE action='dispatch_intent'")]
            self.assertEqual(dispatch.count(c.REQUEST),1)
            self.assertEqual(dispatch.count(ids[0]),1)

    def test_duplicate_admission_and_cross_worker_claim_barrier(self):
        self.admit()
        with self.assertRaises(ValueError):self.admit()
        m,_,_,_,cur,ledger=u.replay(directory=self.directory)
        route={'endpoint':u.prior.GOOGLE,'auth_style':'google_api_key'}
        def contender(_):
            channel=u.RecoveryAttempt(ledger,runner.ROOT,self.directory,m,cur,connection_factory=lambda *a,**k:None)
            try:
                channel._reserve(cur['request_id'],proof.BUCKETS[0],cur['context']['payload'],route,
                    Path(cur['job_directory'])/'transport','FIXTURE',240,2097152)
                return True
            except ValueError:return False
        with ThreadPoolExecutor(max_workers=4) as pool:self.assertEqual(sum(pool.map(contender,range(4))),1)
        self.assertEqual(u.replay(directory=self.directory)[4]['status'],'partial_or_claimed_no_retry')
        self.step()
        self.assertEqual(u.report(directory=self.directory)['mock_requests'],0)
        self.assertEqual(self.ledger.snapshot()['committed_usd'],'8.000000')

    def test_payload_drift_blocks_before_binding(self):
        self.admit();m,_,_,_,cur,ledger=u.replay(directory=self.directory)
        channel=u.RecoveryAttempt(ledger,runner.ROOT,self.directory,m,cur,connection_factory=lambda *a,**k:None)
        payload={**cur['context']['payload'],'model':'different'}
        with self.assertRaises(ValueError):channel._reserve(cur['request_id'],proof.BUCKETS[0],payload,
            {'endpoint':u.prior.GOOGLE,'auth_style':'google_api_key'},Path(cur['job_directory'])/'transport','FIXTURE',240,2097152)
        self.assertEqual(u.replay(directory=self.directory)[4]['status'],'ready')

    def test_final_payload_only_after_exact_actual_update_review(self):
        self.admit();self.step();self.step();self.step()
        with self.assertRaises(ValueError):u.inspect_update(directory=self.directory,expected_text_sha256='0'*64)
        self.review();self.step()
        with self.ledger.transaction() as db:
            r=db.execute(f'SELECT * FROM {u.TABLE} WHERE position=4').fetchone()
            self.assertEqual(r['payload_hash'],u.sha(runner.read(self.directory/'jobs/0004/request.json')['context']['payload']))

    def test_tampered_raw_is_not_accepted_on_replay(self):
        self.admit();self.step()
        (self.directory/'jobs/0001/transport/raw.bin').write_bytes(b'changed fixture')
        with self.assertRaisesRegex(ValueError,'Capture'):u.report(directory=self.directory)

    def test_partial_journal_never_causes_automatic_resend(self):
        self.admit();(self.directory/'jobs/0001').mkdir()
        self.assertEqual(self.step()['status'],'partial_or_claimed_no_retry')
        self.assertEqual(u.report(directory=self.directory)['mock_requests'],0)

    def test_extra_liability_prevents_atomic_admission(self):
        with self.ledger.transaction() as db:
            base=self.ledger.meta(db)['baseline'];base['ambiguous_liability_usd']='30'
            db.execute("UPDATE meta SET value=? WHERE key='baseline'",(u.encoded(base),))
        with self.assertRaisesRegex(ValueError,'Budget'):self.admit()
        self.assertEqual(len(self.ledger.snapshot()['requests']),6)

    def test_failed_last_insert_rolls_back_all_five_and_claims(self):
        last=self.m['plan']['jobs'][-1]['recovery_attempt_id']
        with self.ledger.transaction() as db:
            db.execute("CREATE TRIGGER fail_last BEFORE INSERT ON requests WHEN NEW.id='"+last+"' BEGIN SELECT RAISE(ABORT,'fixture storage failure'); END")
        with self.assertRaises(sqlite3.IntegrityError):self.admit()
        self.assertEqual(len(self.ledger.snapshot()['requests']),6)

    def test_mixed_fixture_live_transport_is_denied(self):
        self.admit()
        with self.assertRaisesRegex(ValueError,'Fixture/live'):u.step(directory=self.directory)

    def test_expired_policy_blocks_before_new_attempt(self):
        self.admit()
        with patch.object(u,'policy',side_effect=ValueError('Evidence/authority expired')):
            with self.assertRaises(ValueError):self.step()
        self.assertEqual(u.report(directory=self.directory)['mock_requests'],0)

    def test_direct_unknown_or_sixth_attempt_cannot_dispatch(self):
        self.admit()
        for rid in (c.REQUEST,'sixth'):
            with self.assertRaises((ValueError,TypeError)):self.ledger.dispatched(rid)

    def test_existing_initial_liability_cannot_be_released(self):
        self.admit()
        with self.ledger.transaction() as db:db.execute("UPDATE requests SET state='settled',actual=0 WHERE id=?",(c.REQUEST,))
        with self.assertRaises(ValueError):self.step()

    def test_observed_excess_liability_retained_and_halts(self):
        self.admit()
        actual=u.prior.usage
        def excess(raw,model,root):
            value=actual(raw,model,root)
            value.update(token_estimate_before_fees_usd='4.000000',unexpected=True)
            return value
        with patch.object(u.prior,'usage',side_effect=excess):
            self.assertEqual(self.step()['status'],'unexpected_or_missing_usage_stop')
        self.assertTrue(self.ledger.snapshot()['halted'])
        self.assertEqual(self.ledger.snapshot()['committed_usd'],'10.967808')
        with self.assertRaises(ValueError):self.step()

    def test_forged_manifest_or_original_claim_identity_fails(self):
        self.admit()
        path=self.directory/'manifest.json'
        value=runner.read(path);value['plan']['jobs'][0]['recovery_attempt_id']=c.REQUEST
        path.write_text(u.encoded(value))
        with self.assertRaisesRegex(ValueError,'manifest changed'):self.step()


if __name__=='__main__':unittest.main()
