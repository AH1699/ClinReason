from pathlib import Path
import tempfile
import unittest
from benchmark.partner_beta import unified_provider_bridge_v1 as b, unified_scoring_v1 as s
from benchmark.partner_beta.unified_epoch_store_v1 import EpochStore, FIELDS
from tests.test_unified_provider_bridge_v1 import fixture, envelope

class UnifiedProviderEpochTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.bundle = fixture()
    def capture(self, data):
        r = self.bundle['requests'][0]
        return b.capture(self.bundle, r['id'], 200, b.encoded(data))

    def test_disposable_epoch_stops_on_usage_failure_preserving_accepted_review(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); old = root / 'protected'; old.write_text('old holds')
            locks = [root / 'a.lock', root / 'b.lock']
            for p in locks: p.touch()
            authority = {'simulation_only': True, 'fresh_cap_micro': 100000000,
                         'prior_retained_micro': 67420000, 'older_separate_liabilities_usd': '81.253258',
                         'blocked': {k: [] for k in FIELDS}, 'protected_files': {str(old): b.digest(old.read_bytes())},
                         'shared_lock_paths': list(map(str, locks))}
            store = EpochStore(root / 'disposable.sqlite', authority, clock=lambda: 101)
            rows = [{**{k: r[k] for k in FIELDS}, 'quote_micro': r['quote_micro']} for r in self.bundle['requests']]
            hold = self.bundle['reservation_scenario_micro']
            spec = {'unit': 'software-fixture', 'hold_micro': hold, 'maximum_calls': len(rows),
                    'deadline': 201, 'evidence_expires_at': 1000, 'window_seconds': 100,
                    'plan_sha256': self.bundle['plan']['plan_sha256'], 'requests_sha256': s.sha(rows)}
            with store.lease():
                store.create(); store.admit(spec, rows); req = store.claim(spec['unit'])
                data = envelope(self.bundle['requests'][0]); data['usage']['total_tokens'] += 1
                saved = self.capture(data=data); self.assertEqual(saved['evaluation']['outcome'], 'accepted')
                store.settle(req['id'], 'unknown', None, s.sha(saved), usage_consistent=False)
                snap = store.snapshot()
                self.assertEqual(snap['new_held_micro'], hold)
                self.assertEqual(sum(r['state'] == 'not_dispatched' for r in snap['state']['requests']), 23)
                self.assertEqual(snap['state']['units'][0]['reason'], 'uncertain_delivery_or_accounting')
                with self.assertRaises(ValueError): store.claim(spec['unit'])
