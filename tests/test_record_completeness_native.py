"""Finite native-copy acceptance: real controller/transactions, inert HTTP only.

No real supplier, network or actual-project write. This is a separate native
lane; the portable beta check does not run it. Does not activate a paid entry.
"""
from contextlib import contextmanager, ExitStack
from dataclasses import replace
import hashlib
from pathlib import Path
import tempfile
from types import MappingProxyType
import unittest
from unittest.mock import patch

from benchmark.partner_beta import record_completeness_live as b
from tests.test_action_observation_batch import envelope
from tests.test_record_completeness import fixture as fixtures
from tests import record_completeness_native_support as support
archive_copy = support.archive_copy

c, op, p = b.c, b.op, b.p
LAST_EVIDENCE = None


@contextmanager
def native_copy():
    protected = p.digest(p.ROOT / c.OWNED)
    assert protected == b.PARENT_SHA
    at = c._utc(); plan = b.build(at); fixed = b.facts(); meta = fixed['metadata']
    with ExitStack() as stack:
        forbidden = [stack.enter_context(patch(name, side_effect=AssertionError('Offline native copy only')))
            for name in ('socket.socket', 'socket.create_connection', 'benchmark.local_settings.read_setting',
                         'benchmark.partner_beta.semantic_suppliers_v1._read_claimed')]
        root = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix='clinreason-completeness-native-'))).resolve()
        files = {**meta['baseline_snapshot']['actual_ledger_file_sha256'],
            **meta['baseline_snapshot']['evidence_sha256'], **meta['history']['sources_sha256'], c.OWNED: protected}
        for unit in fixed['parent']['tables']['units'].values():
            ref = unit['plan'].get('allowance_cutover')
            if ref: files[ref['path']] = ref['sha256']
        for path, digest in files.items():
            raw = c._read_file(p.ROOT, path); assert hashlib.sha256(raw).hexdigest() == digest
            target = root / path; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(raw)
        (root / c.LOCK).touch(exist_ok=False)
        base = stack.enter_context(b.previous.installed(fixed['registration']['plan'], replay=True))['record']
        plans = c._load(base.plans_json); assert b.UID not in plans; plans[b.UID] = plan
        encoded = p.encoded(plans)
        assert len(encoded.encode()) < 64 * 1024 * 1024
        test_handles = {a['supplier_handle']: b.denied for v in plans.values() for a in v['accounts'].values()}
        test_handles[plan['accounts']['review_google']['supplier_handle']] = support.inert_supplier
        handles = MappingProxyType(test_handles)
        marks = {path: op._marks(root if path == '.' else root / path)
                 for path in ('.', str(Path(c.OWNED).parent), c.OWNED, c.LOCK)}
        record = replace(base, root=root, clock=lambda: at, marks_json=p.encoded(marks),
            plans_json=encoded, source_json=p.encoded(b.sources()), handles=handles)
        c._ISOLATED_INSTALLATIONS[record.project_id] = record
        try:
            stack.enter_context(patch.object(b, 'production_record', b._reuse(b.prototype.production_record)))
            scope = stack.enter_context(b.hooks(record, plan, base, copy_test=True))
            scope['store'] = op.JoinedStore(record, c._ISOLATED_INSTALLATIONS)
            initial = scope['store'].snapshot()
            assert initial['tables'] == fixed['parent']['tables'] and len(initial['events']) == 423
            b.carry.check(initial, b.UID, at, reserve=b.ENVELOPE)
            def resolve(_, project):
                assert project == record.project_id and c._ISOLATED_INSTALLATIONS[project] is record
                return c.OwnedCoordinator(record, c._ISOLATED_INSTALLATIONS)
            stack.enter_context(patch.object(c.ApplicationResolver, 'resolve', resolve))
            for name in ('BASE', 'ORIGINS'):
                target = root / name.lower(); target.mkdir(); stack.enter_context(patch.object(op, name, target))
            entry = stack.enter_context(b.production_entry(scope))
            print('Native copy ready; real ledger and suppliers untouched.', flush=True)
            yield scope, entry
        finally:
            c._ISOLATED_INSTALLATIONS.pop(record.project_id, None)
        assert not op._RUNNING and not op._MUTEX.locked()
        assert all(mock.call_count == 0 for mock in forbidden)
    assert p.digest(p.ROOT / c.OWNED) == protected


class RecordCompletenessNativeTests(unittest.TestCase):
    def test_real_controller_single_request_capture_closure_and_read_only_replay(self):
        global LAST_EVIDENCE
        with native_copy() as (scope, entry):
            before = scope['store'].snapshot(); phases = set(); sites = set(); latched_guard = None
            original_credential = op.Runtime.credential_supplier
            original_blocking = b.native_policy.blocking
            def observed_blocking(native, actor, snapshot, plan, site, previous_predicate):
                result = original_blocking(native, actor, snapshot, plan, site, previous_predicate)
                self.assertEqual(snapshot['accounting']['financial_uncertainty'], b.carry.facts()['risk'])
                sites.add(site)
                return result
            response = envelope(fixtures())
            response['usage'].update(initial_input_tokens=10, input_tokens_by_modality=[{'modality':'text','tokens':10}], total_cached_tokens=0, total_tool_use_tokens=0)
            raw = b.batch.wire.encoded(response)
            def observed_guard(record, snapshot, plan, at, *, reserve=0):
                self.assertTrue(scope['store']._transaction_open)
                own = [r for r in snapshot['tables']['requests'].values() if r['unit'] == b.UID]
                phase = 'admit' if reserve else own[0]['state'] if own else 'before_claim'
                if phase not in phases:
                    print('Native atomic phase: ' + phase, flush=True)
                phases.add(phase)
                self.assertIsNotNone(latched_guard)
                return latched_guard(record, snapshot, plan, at, reserve=reserve)
            def fixture_supplier(runtime, profile):
                # Explicit fake boundary; actual supplier remains denied. The
                # real controller has already made its durable atomic claim.
                runtime.admit(); reg = runtime.registry
                claim = runtime.store.snapshot()['tables']['requests'][reg.pending_request]
                self.assertEqual(claim['state'], 'reserved')
                self.assertEqual(claim['account'], scope['plan']['accounts']['review_google'])
                self.assertEqual(profile, b.s.profile(reg.manifest, reg.manifest['rows'][0]))
                with self.assertRaises(ValueError):
                    runtime.store.claim(reg.unit, 0, claim['context'], claim['account'])
                value = original_credential(runtime, profile)
                self.assertEqual(value, 'INERT-TEST-ONLY')
                print('Single native-copy claim recorded; no real credential lookup.', flush=True)
                return value
            def inert_request(connection, method, path, body=None, headers=None, **kwargs):
                self.assertEqual(body, p.encoded(b.context(scope['plan'], b.rows()[0])['payload']).encode())
                self.assertEqual(headers['Api-Revision'], '2026-05-20')
            with self.assertRaises(ValueError):
                b.epoch.guard(scope['record'], before, scope['plan'], scope['record'].clock())
            with archive_copy(scope, entry), patch.object(b.latch, 'native', b), b.latch.bind_writer(scope):
                # Capture AFTER installing the transaction latch. Trace calls
                # through it, never directly to the inner budget predicate.
                latched_guard = b.epoch.guard
                with patch.object(b.epoch, 'guard', observed_guard), \
                     patch.object(b.native_policy, 'blocking', observed_blocking), \
                     patch.object(op.Runtime, 'credential_supplier', fixture_supplier), \
                     patch.object(op._ORIGINAL_HTTPS, 'request', inert_request), \
                     patch.object(op._ORIGINAL_HTTPS, 'getresponse',
                                  return_value=op.http.MockResponse(raw, 200, None)):
                    result = op.run(entry.record.project_id, b.UID)
            self.assertEqual((result['accepted'], result['rejected'], result['unknown']), (1, 0, 0))
            self.assertFalse(result['closed_verified']); self.assertTrue(result['copy_closed_verified'])
            self.assertTrue(result['offline_native_copy'])
            self.assertEqual(result['observations']['coverage']['valid_records'], 8)
            self.assertEqual(result['budget']['allowance_epoch']['new_remaining_usd'], '49.460000')
            self.assertEqual(result['budget']['combined_usd'], '81.793258')
            self.assertEqual(result['wire_entries'], 1)
            self.assertTrue(result['budget']['allowance_epoch']['new_financial_uncertainty'])
            self.assertEqual(result['budget']['allowance_epoch']['estimated_cost_policy']['blocking_reasons'], ['consumed_unit'])
            self.assertIsNone(result['overall_score'])
            self.assertTrue({'admit', 'before_claim', 'reserved', 'dispatched'} <= phases)
            self.assertEqual(sites, {'OwnedCoordinator._ready', 'OwnedCoordinator._advance',
                                    'Runtime.credential_supplier', 'Registry.next_slot'})
            after = scope['store'].snapshot()
            for table, old in before['tables'].items():
                self.assertEqual({key: after['tables'][table][key] for key in old}, old)
            self.assertEqual(after['tables']['units'][b.UID]['reserve'], 180000)
            self.assertNotIn('INERT-TEST-ONLY', (op.BASE / b.UID / 'exchange-events.jsonl').read_text())
            with archive_copy(scope, entry), patch.object(op, 'run', side_effect=AssertionError('Replay must not run')):
                self.assertEqual(b.report(b.UID), result)
            with self.assertRaisesRegex(ValueError, 'Consumed'):
                op._execute(entry, transport=op._PRODUCTION_TRANSPORTS[(entry.record.project_id, b.UID)])
            LAST_EVIDENCE = {'offline_copy_only': True, 'real_provider_calls': 0,
                'exact_catalogue_bytes': len(scope['record'].plans_json.encode()),
                'reader_limit_bytes_unchanged': 64 * 1024 * 1024,
                'observed_atomic_phases': sorted(phases), 'original_controller_used': True,
                'named_policy_native_sites': sorted(sites), 'original_financial_map_retained': True,
                'original_http_attempt_used': True, 'real_supplier_used': False,
                'temporary_archive_readback_equal': True, 'real_archive_acceptance': False,
                'duplicate_claim_and_entry_refused': True,
                'all_parent_rows_preserved': True, 'report': result}
            print('Native-copy closeout and independent archive read agree; real calls = 0.', flush=True)


if __name__ == '__main__':
    unittest.main()
