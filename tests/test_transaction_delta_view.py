"""Finite synthetic delta checks; no installation, provider or real ledger."""
from unittest.mock import patch
from benchmark.partner_beta import transaction_delta_view as view
from tests.test_parent_projection_checkpoint import ParentProjectionTests


class TransactionDeltaTests(ParentProjectionTests):
    def delta(self, recheck=lambda: None):
        return view.transaction_delta(self.db, self.cp, parent_sha256='fixed-parent',
            context_sha256='fixed-context', recheck=recheck)

    def test_only_new_rows_are_exposed_and_old_hold_is_preserved(self):
        self.append('units', 'new', self.unit())
        with self.delta() as delta:
            self.assertEqual(set(delta.rows['units']), {'new'})
            self.assertEqual(delta.rows['units']['new']['reserve'], 2660000)
            self.assertIs(delta.parent, self.cp)
            self.assertFalse(delta.is_native_authority)
            with self.assertRaises(TypeError): delta.rows['units']['new']['reserve'] = 0

    def test_parent_only_view_does_not_decode_historical_json(self):
        with patch.object(view.cp.native, 'strict_json', side_effect=AssertionError('No history parse')):
            with self.delta() as delta:
                self.assertTrue(all(not v for v in delta.rows.values()))

    def test_pending_ack_is_exposed_not_silently_cleared(self):
        self.append('units', 'new', self.unit())
        self.append('operations', 'admit:new', {'id':'admit:new','action':'admit','state':'pending_ack'})
        with self.delta() as delta:
            self.assertEqual(delta.pending_acknowledgements, ('admit:new',))

    def test_changed_view_at_exit_refused(self):
        with self.assertRaisesRegex(ValueError, 'changed during use'):
            with self.delta(): self.append('units', 'new', self.unit())

    def test_source_context_checked_twice(self):
        calls=[]
        with self.delta(lambda: calls.append(True)): pass
        self.assertEqual(len(calls),2)

    def test_expired_transaction_refused(self):
        with self.assertRaisesRegex(ValueError, 'transaction ended'):
            with self.delta(): self.db.rollback()

    def test_actual_native_row_factory_preserves_bytes(self):
        import sqlite3
        self.db.row_factory = sqlite3.Row
        self.append('units', 'new', self.unit())
        with self.delta() as delta:
            self.assertEqual(delta.rows['units']['new']['reserve'], 2660000)
        raw = self.db.execute('SELECT CAST(data AS BLOB) FROM units WHERE id=?', ('old',)).fetchone()[0]
        self.assertEqual(raw, view.cp._encode(self.parent))

    def test_row_factory_does_not_hide_prefix_corruption(self):
        import sqlite3
        self.db.row_factory = sqlite3.Row
        self.db.execute('UPDATE events SET body=body || ? WHERE seq=1', (' ',))
        with self.assertRaisesRegex(ValueError, 'prefix bytes'):
            with self.delta(): pass

    def test_projection_adapter_refuses_writes(self):
        with self.assertRaisesRegex(ValueError, 'only permits reads'):
            view._TupleReadConnection(self.db).execute('DELETE FROM events')
