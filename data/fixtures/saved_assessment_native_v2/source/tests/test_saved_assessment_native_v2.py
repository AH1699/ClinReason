"""Finite native acceptance: a successful Google response, then a MiniMax fee stop.

Separate one-time acceptance lane. Copies the complete actual parent; never
uses real credentials, sockets or the actual ledger writer. No clinical labels
are invented: inert reviews leave every feature explicitly not reviewed.
"""
from contextlib import contextmanager, ExitStack
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
from types import MappingProxyType
import unittest
from unittest.mock import patch

from benchmark.partner_beta import saved_assessment_live as b
from tests.test_semantic_quote_provider_v3 import envelope
from tests import saved_assessment_native_support as support

c, op, p = b.c, b.op, b.p
LAST_EVIDENCE = None
PRESERVED = p.ROOT/'data/fixtures/saved_assessment_native_v2'


def preserve_closed_copy(result):
    """Keep the consumed fixture and its old source version even if an assertion fails."""
    seal = p.read(op.ORIGINS/b.UID/'closed.json')
    PRESERVED.mkdir(exist_ok=False)
    for name, sha in seal['artifact_sha256'].items():
        source=op.BASE/b.UID/name
        assert p.digest(source)==sha
        shutil.copyfile(source,PRESERVED/name)
        assert p.digest(source)==p.digest(PRESERVED/name)==sha
    assert p.read(op.BASE/b.UID/'analysis.json')==result
    shutil.copyfile(op.BASE/b.UID/'analysis.json',PRESERVED/'analysis.json')
    shutil.copyfile(op.ORIGINS/b.UID/'closed.json',PRESERVED/'original_closed.json')
    copied_sources={}
    for name in (b.SELF,b.context_binding.SELF,'tests/test_saved_assessment_native_v2.py'):
        target=PRESERVED/'source'/name;target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(p.ROOT/name,target)
        copied_sources[name]=p.digest(target)
    value={'native_copy_only':True,'real_provider_calls':0,'not_a_clinical_result':True,
        'original_closed_sha256':p.digest(PRESERVED/'original_closed.json'),
        'artifact_sha256':seal['artifact_sha256'],'source_versions_sha256':copied_sources,
        'analysis_sha256':p.digest(PRESERVED/'analysis.json')}
    with (PRESERVED/'PRESERVATION.json').open('x') as out:json.dump(value,out,indent=2)
    return str(PRESERVED.relative_to(p.ROOT))


@contextmanager
def native_copy():
    protected = p.digest(p.ROOT/c.OWNED)
    assert protected == b.PARENT_SHA
    plan = b.build(c._utc()); fixed = b.facts(); meta = fixed['metadata']
    with ExitStack() as stack:
        forbidden = [stack.enter_context(patch(name, side_effect=AssertionError('Offline native copy only')))
            for name in ('socket.socket', 'socket.create_connection', 'benchmark.local_settings.read_setting',
                         'benchmark.partner_beta.semantic_suppliers_v1._read_claimed')]
        root = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix='clinreason-assessment-native-'))).resolve()
        files = {**meta['baseline_snapshot']['actual_ledger_file_sha256'],
            **meta['baseline_snapshot']['evidence_sha256'], **meta['history']['sources_sha256'], c.OWNED: protected}
        for unit in fixed['parent']['tables']['units'].values():
            ref = unit['plan'].get('allowance_cutover')
            if ref: files[ref['path']] = ref['sha256']
        for path, digest in files.items():
            raw = c._read_file(p.ROOT, path); assert hashlib.sha256(raw).hexdigest() == digest
            target = root/path; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(raw)
        (root/c.LOCK).touch(exist_ok=False)
        base = stack.enter_context(b.parent_catalogue())
        plans = c._load(base.plans_json); assert b.UID not in plans; plans[b.UID] = plan
        encoded = p.encoded(plans); assert len(encoded.encode()) <= 64*1024*1024
        handles = {a['supplier_handle']: b.denied for v in plans.values() for a in v['accounts'].values()}
        for account in plan['accounts'].values(): handles[account['supplier_handle']] = support.inert_supplier
        marks = {path: op._marks(root if path == '.' else root/path)
                 for path in ('.', str(Path(c.OWNED).parent), c.OWNED, c.LOCK)}
        record = replace(base, root=root, clock=b._REAL_CLOCK, marks_json=p.encoded(marks),
            plans_json=encoded, source_json=p.encoded(b.sources()), handles=MappingProxyType(handles))
        c._ISOLATED_INSTALLATIONS[record.project_id] = record
        try:
            scope = stack.enter_context(b.hooks(record, plan, base, copy_test=True))
            scope['store'] = op.JoinedStore(record, c._ISOLATED_INSTALLATIONS)
            initial = scope['store'].snapshot()
            assert initial['tables'] == fixed['parent']['tables'] and len(initial['events']) == 444
            b.carry.check(initial, b.UID, record.clock(), reserve=b.ENVELOPE)
            def resolve(_, project):
                assert project == record.project_id and c._ISOLATED_INSTALLATIONS[project] is record
                return c.OwnedCoordinator(record, c._ISOLATED_INSTALLATIONS)
            stack.enter_context(patch.object(c.ApplicationResolver, 'resolve', resolve))
            for name in ('BASE', 'ORIGINS'):
                target = root/name.lower(); target.mkdir(); stack.enter_context(patch.object(op, name, target))
            entry = stack.enter_context(b.production_entry(scope))
            print('Exact 14-slot native copy ready; real clock, two inert suppliers.', flush=True)
            yield scope, entry
        finally:
            c._ISOLATED_INSTALLATIONS.pop(record.project_id, None)
        assert not op._RUNNING and not op._MUTEX.locked()
        assert all(mock.call_count == 0 for mock in forbidden)
    assert p.digest(p.ROOT/c.OWNED) == protected


class SavedAssessmentNativeV2Tests(unittest.TestCase):
    def test_both_roles_continue_then_fee_stop_with_archive_readback(self):
        global LAST_EVIDENCE
        self.assertFalse(PRESERVED.exists(),'Consumed native acceptance: never rerun')
        with native_copy() as (scope, entry):
            before = scope['store'].snapshot(); phases = set(); sites = set(); slots = []; requests = []
            latched_guard = None; original_credential = op.Runtime.credential_supplier
            original_blocking = b.native_policy.blocking
            def observed_blocking(native, actor, snapshot, plan, site, previous_predicate):
                result = original_blocking(native, actor, snapshot, plan, site, previous_predicate)
                for key, value in b.carry.facts()['risk'].items():
                    self.assertEqual(snapshot['accounting']['financial_uncertainty'][key], value)
                sites.add(site); return result
            def observed_guard(record, snapshot, plan, at, *, reserve=0):
                self.assertTrue(scope['store']._transaction_open)
                own = sorted((r for r in snapshot['tables']['requests'].values() if r['unit'] == b.UID),
                             key=lambda r: r['slot'])
                phase = 'admit' if reserve else own[-1]['state'] if own else 'before_claim'
                if phase not in phases: print('Native atomic phase: '+phase, flush=True)
                phases.add(phase); self.assertIsNotNone(latched_guard)
                return latched_guard(record, snapshot, plan, at, reserve=reserve)
            def fixture_supplier(runtime, profile):
                runtime.admit(); reg = runtime.registry
                claim = runtime.store.snapshot()['tables']['requests'][reg.pending_request]
                slot = claim['slot']; self.assertEqual(slot, len(slots)); self.assertLess(slot, 2)
                self.assertEqual(claim['state'], 'reserved')
                self.assertEqual(claim['account'], scope['plan']['accounts'][b.rows()[slot]['kind']])
                self.assertEqual(profile, b.s.profile(reg.manifest, reg.manifest['rows'][slot]))
                if slot == 0:
                    with self.assertRaises(ValueError): runtime.store.claim(reg.unit, slot, claim['context'], claim['account'])
                value = original_credential(runtime, profile); self.assertEqual(value, 'INERT-TEST-ONLY')
                slots.append(slot)
                print('Native inert claim '+str(slot)+' reserved; real credential lookup disabled.', flush=True)
                return value
            def inert_request(connection, method, path, body=None, headers=None, **kwargs):
                slot = len(requests); self.assertLess(slot, 2); self.assertEqual(slots[-1], slot)
                self.assertEqual(body, p.encoded(b.context(scope['plan'], b.rows()[slot])['payload']).encode())
                if slot % 2 == 0: self.assertEqual(headers['Api-Revision'], '2026-05-20')
                requests.append(slot)
            def inert_response(connection):
                slot = requests[-1]; ctx = b.context(scope['plan'], b.rows()[slot])
                authored = b.proposal.review.q.template(ctx['item'], ctx['reviewer_id'])
                response = envelope(ctx['provider'], ctx['model'], authored)
                if ctx['provider'] == 'google':
                    response['usage'].update(initial_input_tokens=10, total_cached_tokens=0,
                        total_tool_use_tokens=0, input_tokens_by_modality=[{'modality': 'text', 'tokens': 10}])
                else:
                    response['usage'].update(total_characters=0, prompt_tokens_details={'cached_tokens': 2},
                        completion_tokens_details={'reasoning_tokens': 5})
                    response['service_tier'] = 'standard'
                if slot == 1: response['fees_uncertain'] = True
                raw = b.proposal.review.wire.encoded(response)
                value, bill, failure, _ = b.evaluate(scope['plan']['manifest'], b.rows()[slot], ctx,
                                                    {'http_status': 200, 'raw': raw})
                self.assertIsNotNone(value); self.assertIsNone(failure)
                self.assertEqual(bill['unexpected'], slot == 1)
                return op.http.MockResponse(raw, 200, None)
            with self.assertRaises(ValueError):
                b.epoch.guard(scope['record'], before, scope['plan'], scope['record'].clock())
            archived_results=[]; original_report=b.archive.report
            def guarded_archive_readback(uid):
                self.assertFalse(op._RUNNING);self.assertFalse(op._MUTEX.locked())
                with patch.object(c.OwnedCoordinator,'_write',side_effect=AssertionError('Archive is read-only')), \
                     patch.object(op,'run',side_effect=AssertionError('Archive cannot execute')):
                    value=original_report(uid)
                archived_results.append(value)
                return value
            with support.archive_copy(scope, entry), patch.object(b.latch, 'native', b), b.latch.bind_writer(scope):
                latched_guard = b.epoch.guard
                with patch.object(b.epoch, 'guard', observed_guard), \
                     patch.object(b.native_policy, 'blocking', observed_blocking), \
                     patch.object(op.Runtime, 'credential_supplier', fixture_supplier), \
                     patch.object(b.archive,'report',guarded_archive_readback), \
                     patch.object(op._ORIGINAL_HTTPS, 'request', inert_request), \
                     patch.object(op._ORIGINAL_HTTPS, 'getresponse', inert_response):
                    result = op.run(entry.record.project_id, b.UID)
            preserved=preserve_closed_copy(result)
            LAST_EVIDENCE={'pre_assertion_report':result,'preserved_closed_copy':preserved,
                           'real_provider_calls':0,'not_yet_passed':True}
            self.assertEqual(slots, [0, 1]); self.assertEqual(requests, slots)
            self.assertEqual((result['accepted'], result['rejected'], result['unknown'], result['not_dispatched']), (2, 0, 0, 12))
            self.assertFalse(result['closed_verified']); self.assertTrue(result['copy_closed_verified'])
            self.assertTrue(result['offline_native_copy']); self.assertEqual(result['wire_entries'], 2)
            self.assertEqual(result['unclassified_or_unexpected_charge_requests'], 1)
            self.assertEqual(result['terminal_reason'], 'halted_uncertainty_or_rejection')
            self.assertEqual(result['budget']['allowance_epoch']['new_remaining_usd'], '46.800000')
            self.assertEqual(result['budget']['combined_usd'], '84.453258')
            self.assertIsNone(result['overall_score']); self.assertIsNone(result['category_scores'])
            self.assertTrue({'admit', 'before_claim', 'reserved', 'dispatched'} <= phases)
            self.assertEqual(sites, {'OwnedCoordinator._ready', 'OwnedCoordinator._advance',
                                    'Runtime.credential_supplier', 'Registry.next_slot'})
            after = scope['store'].snapshot()
            for table, old in before['tables'].items():
                self.assertEqual({key: after['tables'][table][key] for key in old}, old)
            self.assertEqual(after['tables']['units'][b.UID]['reserve'], b.ENVELOPE)
            self.assertEqual(after['tables']['units'][b.UID]['state'], 'closed_uncertain')
            self.assertNotIn('INERT-TEST-ONLY', (op.BASE/b.UID/'exchange-events.jsonl').read_text())
            self.assertEqual(archived_results,[result])
            with self.assertRaisesRegex(ValueError, 'Consumed'):
                op._execute(entry, transport=op._PRODUCTION_TRANSPORTS[(entry.record.project_id, b.UID)])
            LAST_EVIDENCE = {'offline_copy_only': True, 'real_provider_calls': 0, 'real_clock_used': True,
                'exact_catalogue_bytes': len(scope['record'].plans_json.encode()), 'reader_limit_bytes_unchanged': 64*1024*1024,
                'observed_atomic_phases': sorted(phases), 'named_policy_native_sites': sorted(sites),
                'original_controller_used': True, 'original_http_attempt_used': True, 'real_supplier_used': False,
                'continued_after_accepted_then_fee_stop': True, 'inert_requests': requests, 'all_parent_rows_preserved': True,
                'original_financial_map_retained': True, 'temporary_archive_readback_equal': True,
                'real_archive_acceptance': False, 'duplicate_claim_and_entry_refused': True,
                'archive_readback_writer_disabled':True,'preserved_closed_copy':preserved,'report': result}
            print('Native copy stopped at injected fee warning; independent archive read agrees.', flush=True)


if __name__ == '__main__': unittest.main()
