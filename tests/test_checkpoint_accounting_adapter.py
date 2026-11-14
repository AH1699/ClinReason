"""Transaction-bound exact-body input tests; no financial or send authority."""
from copy import deepcopy
import unittest

from benchmark.partner_beta import checkpoint_accounting_adapter as adapter
from tests.test_parent_projection_checkpoint import ParentProjectionTests


class AccountingInputTests(unittest.TestCase):
    def setUp(self):
        self.fixture = ParentProjectionTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.db = self.fixture.db
        self.view = self.fixture.read()
        self.snapshot = {**self.fixture.snapshot, 'accounting': {
            'financial_uncertainty': {'held': {'settled': False}},
            'pending_acknowledgements': [], 'combined_usd': '3.200000'}}

    def enter(self, snapshot=None, recheck=lambda: None):
        return adapter.accounting_snapshot(self.db, self.view,
            snapshot or self.snapshot, recheck=recheck)

    def test_exact_original_bytes_and_risks_preserved_without_mutation(self):
        before = deepcopy(self.snapshot)
        with self.enter() as (value, lease):
            raw = value['events'][0]['body'].encode()
            self.assertEqual(raw, self.snapshot['events'][0]['body'].encode())
            self.assertEqual(value['accounting'], self.snapshot['accounting'])
            self.assertEqual(lease.body_reads, 1)
        self.assertEqual(self.snapshot, before)

    def test_body_reference_expires(self):
        with self.enter() as (value, _):
            ref = value['events'][0]['body']
        with self.assertRaisesRegex(ValueError, 'Expired'):
            ref.encode()

    def test_changed_native_hold_refused(self):
        changed = deepcopy(self.snapshot)
        changed['tables']['units']['old']['reserve'] -= 1
        with self.assertRaisesRegex(ValueError, 'rows/holds'):
            with self.enter(changed):
                self.fail('Changed hold accepted')

    def test_source_change_before_or_during_calculation_refused(self):
        changed = False
        def recheck():
            if changed:
                raise ValueError('source changed')
        with self.assertRaisesRegex(ValueError, 'source changed'):
            with self.enter(recheck=recheck):
                changed = True
        with self.assertRaisesRegex(ValueError, 'source changed'):
            with self.enter(recheck=recheck):
                self.fail('Source mismatch accepted')

    def test_changed_database_row_refused_before_result_escapes(self):
        with self.assertRaisesRegex(ValueError, 'journal/table'):
            with self.enter():
                self.db.execute("UPDATE units SET data='{}' WHERE id='old'")

    def test_body_tampering_refused_without_repair(self):
        with self.assertRaisesRegex(ValueError, 'Referenced original event bytes'):
            with self.enter() as (value, _):
                self.db.execute("UPDATE events SET body=body||' ' WHERE seq=1")
                value['events'][0]['body'].encode()

    def test_original_calculation_error_is_not_suppressed(self):
        with self.assertRaisesRegex(ValueError, 'unknown usage must stop'):
            with self.enter() as (value, _):
                self.assertIn('held', value['accounting']['financial_uncertainty'])
                raise ValueError('unknown usage must stop')

    def test_changed_accounting_input_refused_before_result_escapes(self):
        with self.assertRaisesRegex(ValueError, 'Pure accounting input changed'):
            with self.enter() as (value, _):
                value['accounting']['financial_uncertainty'] = {}

    def test_no_transcoding(self):
        with self.assertRaisesRegex(ValueError, 'transcoding'):
            with self.enter() as (value, _):
                value['events'][0]['body'].encode('ascii')


if __name__ == '__main__':
    unittest.main()
