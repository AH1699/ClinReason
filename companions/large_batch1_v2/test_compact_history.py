import json,sqlite3,unittest
from . import test_native, compact_history


class CompactHistoryTests(test_native.PanelTests):
    def test_compact_snapshot_keeps_exact_prior_rows_and_detects_tamper(self):
        self.execute()
        before=compact_history.snapshot(self.book)
        self.assertNotIn('events',before['tables'])
        self.assertGreater(before['event_prefix']['count'],100)
        self.assertEqual(len(before['tables']['requests']),84)
        self.assertLess(len(json.dumps(before)),150000)
        with sqlite3.connect(self.book) as db:
            db.row_factory=sqlite3.Row
            compact_history.verify_prefix(db,before['event_prefix'])
            db.execute("UPDATE events SET body=body||' ' WHERE seq=1")
            db.commit()
            with self.assertRaisesRegex(ValueError,'prefix changed'):compact_history.verify_prefix(db,before['event_prefix'])
        with self.assertRaisesRegex(ValueError,'chain mismatch'):compact_history.snapshot(self.book)


if __name__=='__main__':unittest.main()
