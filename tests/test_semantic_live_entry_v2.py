from contextlib import ExitStack
import unittest
from unittest.mock import patch
from benchmark.partner_beta import semantic_live_entry_v2 as entry


class EntryTests(unittest.TestCase):
    def test_real_fixed_origin_order_without_admission(self):
        l=entry.live;before=l.p.digest(l.p.ROOT/l.c.OWNED)
        with ExitStack() as stack:
            forbidden=[stack.enter_context(patch(n,side_effect=AssertionError('Offline only')))
                for n in ('socket.socket','socket.create_connection','benchmark.local_settings.read_setting')]
            ready=entry.check()
            with l.installed(ready):
                self.assertEqual(l.op.paths(l.UID),(l.op.BASE/l.UID,l.op.ORIGINS/l.UID))
                self.assertTrue(all(not x.exists() for x in l.op.paths(l.UID)))
            self.assertFalse(any(x.call_count for x in forbidden))
        self.assertEqual(l.p.digest(l.p.ROOT/l.c.OWNED),before)
        self.assertFalse(l.c._APPLICATION_INSTALLATIONS)
        self.assertFalse(l.op._PRODUCTION_OPERATORS);self.assertFalse(l.op._PRODUCTION_TRANSPORTS)


if __name__=='__main__': unittest.main()
