"""Recovery protocol tests: no credentials or provider requests; temporary DBs."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path
import socket
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from benchmark.partner_beta import recovery_plan as r, capture_import as c, runner


class RecoveryPlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = runner.digest(runner.ROOT / r.LEDGER)
        with patch.object(socket.socket, 'connect', side_effect=AssertionError('Network forbidden')):
            cls.plan = r.inspect()
        cls.manifest = runner.read(runner.ROOT / r.CLOSED / 'manifest.json')
        cls.terminal = runner.read(runner.ROOT / r.CLOSED / 'terminal.json')
        cls.accounting = c.accounting(runner.ROOT)

    @classmethod
    def tearDownClass(cls):
        assert runner.digest(runner.ROOT / r.LEDGER) == cls.before, 'Production ledger changed'

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='clinreason-recovery-test-')
        self.addCleanup(self.temp.cleanup)
        self.sim = r.Rehearsal.clone(Path(self.temp.name), deepcopy(self.plan))
        self.expiry = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()

    def admit(self): return self.sim.admit(expires_at=self.expiry)

    def claim(self, index):
        j = self.plan['jobs'][index - 1]
        return self.sim.claim_once(j['logical_request_id'], j['payload_sha256'] or r.sha({'fixture_only_payload': index}))

    def finish(self, index, status='accepted'):
        self.claim(index)
        self.sim.record_fixture_result(self.plan['jobs'][index - 1]['logical_request_id'], status,
                                       result_hash=r.sha({'fixture_only_result': index}))

    def test_saved_evidence_all_five_unsent_first_completed_excluded(self):
        self.assertEqual(len(self.plan['jobs']), 5)
        self.assertTrue(all(j['never_dispatched'] for j in self.plan['jobs']))
        self.assertNotIn(c.REQUEST, [j['logical_request_id'] for j in self.plan['jobs']])
        self.assertEqual(self.plan['budget']['remaining_usd'], '45.000000')
        self.assertFalse(self.plan['paid_ready'])

    def test_empty_journal_alone_not_enough_dispatch_event_blocks(self):
        account = deepcopy(self.accounting)
        account['events'].append({'request_id': self.plan['jobs'][0]['logical_request_id'], 'action': 'dispatch_intent'})
        with self.assertRaisesRegex(ValueError, 'Attempted'):
            r.verify_never_dispatched(self.manifest, self.terminal, account)

    def test_bound_before_send_or_missing_closure_is_not_recoverable(self):
        rid = self.plan['jobs'][0]['logical_request_id']
        for replacement in ('five_payload_bound', 'unknown'):
            account = deepcopy(self.accounting)
            next(e for e in account['events'] if e['request_id'] == rid)['action'] = replacement
            with self.assertRaises(ValueError): r.verify_never_dispatched(self.manifest, self.terminal, account)

    def test_nonzero_closed_or_unknown_row_blocks(self):
        for field, value in [('actual', 1), ('state', 'unknown')]:
            account = deepcopy(self.accounting)
            next(x for x in account['requests'] if x['id'] == self.plan['jobs'][0]['logical_request_id'])[field] = value
            with self.assertRaises(ValueError): r.verify_never_dispatched(self.manifest, self.terminal, account)

    def test_completed_first_reservation_and_original_audit_protected(self):
        self.admit()
        with self.sim.ledger.transaction() as db:
            db.execute("UPDATE requests SET actual=0,state='settled' WHERE id=?", (c.REQUEST,))
        with self.assertRaisesRegex(ValueError, 'Original request'): self.claim(1)

    def test_all_funds_reserved_atomically_on_same_aggregate_ledger(self):
        snapshot = self.admit()
        self.assertEqual(snapshot['committed_usd'], '23.000000')
        self.assertEqual(snapshot['remaining_usd'], '27.000000')
        self.assertEqual(snapshot['allocation_committed_usd']['partner'], '0.000000')
        self.assertFalse(snapshot['paid_admission'])
        self.assertEqual(len(snapshot['requests']), 11)  # Six unchanged original rows + five attempt rows.
        with self.sim.ledger.transaction() as db:
            for old in self.accounting['requests']:
                self.assertEqual(dict(db.execute('SELECT * FROM requests WHERE id=?', (old['id'],)).fetchone()), old)

    def test_repeat_admission_no_double_reservation_or_new_identity(self):
        self.admit()
        with self.assertRaises(ValueError): self.admit()
        restarted = r.Rehearsal(Path(self.temp.name), self.plan)
        with self.assertRaises(ValueError): restarted.admit(expires_at=self.expiry)
        self.assertEqual(len(self.sim.ledger.snapshot()['requests']), 11)

    def test_concurrent_workers_only_one_claim_succeeds(self):
        self.admit()
        def contender(_):
            try: self.claim(1); return True
            except ValueError: return False
        with ThreadPoolExecutor(max_workers=4) as executor:
            self.assertEqual(sum(executor.map(contender, range(4))), 1)
        with self.sim.ledger.transaction() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM events WHERE action='offline_dispatch_barrier'").fetchone()[0], 1)

    def test_crash_after_claim_no_replay_and_no_next_request(self):
        self.admit(); self.claim(1)
        with self.assertRaises(ValueError): self.claim(1)
        with self.assertRaises(ValueError): self.claim(2)
        self.assertEqual(self.sim.ledger.snapshot()['committed_usd'], '23.000000')

    def test_unknown_charge_and_delivery_halt_no_resend(self):
        self.admit(); self.finish(1, 'unknown')
        with self.assertRaisesRegex(ValueError, 'Uncertain'): self.claim(2)
        self.assertEqual(self.sim.ledger.snapshot()['unresolved_reserved_usd'], '23.000000')

    def test_original_id_and_unlisted_sixth_request_denied(self):
        self.admit()
        for identity in (c.REQUEST, 'sixth-job'):
            with self.assertRaises(ValueError): self.sim.claim_once(identity, 'a' * 64)

    def test_order_and_prepared_payload_hash_are_enforced(self):
        self.admit()
        with self.assertRaises(ValueError): self.claim(2)
        with self.assertRaisesRegex(ValueError, 'payload'):
            self.sim.claim_once(self.plan['jobs'][0]['logical_request_id'], '0' * 64)

    def test_real_update_inspection_dependency_and_success_path(self):
        self.admit()
        for ix in (1, 2, 3): self.finish(ix)
        with self.assertRaises(ValueError): self.claim(4)
        with self.assertRaises(ValueError): self.sim.inspect_fixture_update('0' * 64)
        self.sim.inspect_fixture_update(r.sha({'fixture_only_result': 3}))
        self.finish(4); self.finish(5)
        with self.assertRaises(ValueError): self.claim(5)
        self.assertEqual(self.sim.ledger.snapshot()['committed_usd'], '23.000000')

    def test_rejected_update_skips_two_judges_without_refill(self):
        self.admit(); self.finish(1); self.finish(2); self.finish(3, 'rejected')
        with self.assertRaises(ValueError): self.claim(4)
        with self.sim.ledger.transaction() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM recovery_claims WHERE state='skipped'").fetchone()[0], 2)
        self.assertEqual(self.sim.ledger.snapshot()['committed_usd'], '15.000000')

    def test_expiry_before_admission_and_before_claim_blocks(self):
        with self.assertRaises(ValueError): self.sim.admit(expires_at='2000-01-01T00:00:00+00:00')
        self.admit()
        with self.sim.ledger.transaction() as db:
            db.execute("UPDATE meta SET value=? WHERE key='recovery_fixture_admitted'", (r.encoded({'expires_at': '2000-01-01T00:00:00+00:00'}),))
        with self.assertRaisesRegex(ValueError, 'Expired'): self.claim(1)

    def test_new_liability_rolls_back_whole_reservation(self):
        with self.sim.ledger.transaction() as db:
            baseline = self.sim.ledger.meta(db)['baseline']; baseline['ambiguous_liability_usd'] = '30'
            db.execute("UPDATE meta SET value=? WHERE key='baseline'", (r.encoded(baseline),))
        with self.assertRaisesRegex(ValueError, 'cap'): self.admit()
        self.assertEqual(len(self.sim.ledger.snapshot()['requests']), 6)

    def test_partial_admission_failure_rolls_back_all_added_rows(self):
        # Inject storage failure on the fifth insert, after four provisional inserts.
        last = self.plan['jobs'][-1]['recovery_attempt_id']
        with self.sim.ledger.transaction() as db:
            db.execute("CREATE TRIGGER storage_fault BEFORE INSERT ON requests WHEN NEW.id='" + last + "' BEGIN SELECT RAISE(ABORT,'simulated storage fault'); END")
        with self.assertRaises(sqlite3.IntegrityError): self.admit()
        self.assertEqual(len(self.sim.ledger.snapshot()['requests']), 6)
        with self.sim.ledger.transaction() as db:
            self.assertIsNone(db.execute("SELECT name FROM sqlite_master WHERE name='recovery_claims'").fetchone())

    def test_live_flag_and_production_path_cannot_enter_prototype(self):
        with self.assertRaises(ValueError): r.Rehearsal(runner.ROOT / 'work/partner-beta-v1', self.plan)
        with self.assertRaises(ValueError): r.Rehearsal.clone(runner.ROOT / 'work/partner-beta-v1', self.plan)
        with self.sim.ledger.transaction() as db: db.execute("UPDATE meta SET value='false' WHERE key='simulation'")
        with self.assertRaisesRegex(ValueError, 'production mutation'): self.admit()

    def test_duplicate_original_logical_key_unique_constraint(self):
        self.admit()
        with self.assertRaises(sqlite3.IntegrityError):
            with self.sim.ledger.transaction() as db:
                db.execute('INSERT INTO recovery_claims VALUES (?,?,?,?,?,?)',
                    (self.plan['jobs'][0]['logical_request_id'], 'new-attempt-id', 6, 'reserved', None, None))

    def test_no_network_during_full_protocol_rehearsal(self):
        with patch.object(socket.socket, 'connect', side_effect=AssertionError('Network forbidden')):
            self.admit()
            for ix in (1, 2, 3): self.finish(ix)
            self.sim.inspect_fixture_update(r.sha({'fixture_only_result': 3}))
            self.finish(4); self.finish(5)


if __name__ == '__main__': unittest.main()
