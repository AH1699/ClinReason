from copy import deepcopy
from pathlib import Path
import tempfile,unittest
from benchmark.partner_beta import budget_epoch_v1 as e


class BudgetEpochTests(unittest.TestCase):
    def fixture(self,root):
        source=root/'closed';source.write_text('old records and protected holds')
        lock=root/'lock';lock.touch()
        m={'format':'prospective-budget-epoch-v1','epoch_id':'fixture-only','effective_at':'fixture-boundary',
           'fresh_allowance_usd':'100.00','unused_old_balance_rolled_over_usd':'0.00','prior_holds_released':False,
           'actual_charges_unknown':True,'paid_runner_installed':False,'owner_authority':{'quote':'fixture','source_chat':'fixture'},
           'preceding_hold_inventory':[{'held_micro':67420000}], 'preceding_retained_usd':'67.42',
           'older_separate_liabilities_usd':'81.253258','combined_preceding_exposure_usd':'148.673258',
           'protected_source_hashes':{'closed':e.digest(source)}}
        return m,lock,source
    def test_install_preserves_old_bytes_and_refuses_second_grant(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);m,lock,source=self.fixture(root);sha=e.digest(source);p=root/'epoch.sqlite'
            v=e.install(p,m,root,[lock]);self.assertEqual(v['available_usd'],'100.00');self.assertEqual(e.digest(source),sha)
            self.assertEqual(v['combined_retained_exposure_usd'],'148.673258')
            with self.assertRaises(ValueError):e.install(p,m,root,[lock])
    def test_crash_before_publication_and_source_drift_fail_closed(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);m,lock,source=self.fixture(root);p=root/'epoch.sqlite'
            def fail():raise RuntimeError('injected crash')
            with self.assertRaises(RuntimeError):e.install(p,m,root,[lock],before_publish=fail)
            self.assertFalse(p.exists())
            with self.assertRaises(ValueError):e.install(p,m,root,[lock],before_publish=lambda:source.write_text('changed'))
            self.assertFalse(p.exists())
    def test_cap_rollover_release_or_erased_unknowns_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);m,lock,source=self.fixture(root)
            for k,v in [('fresh_allowance_usd','132.58'),('unused_old_balance_rolled_over_usd','32.58'),('actual_charges_unknown',False),('preceding_retained_usd','0'),('paid_runner_installed',True)]:
                x=deepcopy(m);x[k]=v
                with self.assertRaises(ValueError):e.validate(x,root)
