"""One read-only original-parent comparison; never a native write lifecycle."""
from contextlib import ExitStack
from dataclasses import replace
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import signal
import sqlite3
import time
import traceback
from types import MappingProxyType
from unittest.mock import patch

from benchmark.partner_beta import parent_projection_checkpoint as compact
from benchmark.partner_beta import saved_assessment_continuation as b

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'work/checkpoint-projection-v1'
RESULT = ROOT / 'data/audit/parent_projection_checkpoint_v1.json'


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def save(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False)
        stream.write('\n')


def run():
    started = time.monotonic()
    actual = ROOT / b.c.OWNED
    assert sha(actual) == sha(ROOT/b.PARENT) == b.PARENT_SHA
    assert not OUT.exists() and not RESULT.exists(), 'One finite proof; do not repeat'
    assert not b.op._RUNNING and not b.op._MUTEX.locked(), 'Native writer already active'
    OUT.mkdir()
    save(OUT/'STARTED.json', {'at': datetime.now(timezone.utc).isoformat(),
        'maximum_seconds': 600, 'original_native_parent_reads': 1,
        'no_writes_calls_lifecycle_or_auto_activation': True})
    def expired(*_):
        raise TimeoutError('Finite read-only proof reached 600 seconds')
    signal.signal(signal.SIGALRM, expired); signal.alarm(600)
    result = {'version': 'parent-projection-checkpoint-offline-1', 'state': 'incomplete',
        'native_activation_ready': False, 'complete_equivalent_safety_proven': False,
        'original_event340_cause_established': False}
    try:
        with ExitStack() as stack:
            forbidden = [stack.enter_context(patch(name, side_effect=b.denied)) for name in (
                'socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection.request',
                'benchmark.local_settings.read_setting',
                'benchmark.partner_beta.semantic_suppliers_v1._read_claimed')]
            forbidden += [stack.enter_context(patch.object(b.c.OwnedCoordinator, '_write', side_effect=b.denied)),
                          stack.enter_context(patch.object(b.op, 'run', side_effect=b.denied))]
            plan = b.build(b.c._utc())
            base = stack.enter_context(b.parent_catalogue())
            plans = b.c._load(base.plans_json); assert b.UID not in plans
            plans[b.UID] = plan
            handles = {a['supplier_handle']: b.denied for v in plans.values() for a in v['accounts'].values()}
            record = replace(base, plans_json=b.p.encoded(plans),
                source_json=b.p.encoded(b.sources()), handles=MappingProxyType(handles))
            stack.enter_context(patch.object(b.c, '_APPLICATION_INSTALLATIONS',
                MappingProxyType({record.project_id: record})))
            stack.enter_context(b.hooks(record, plan, base))
            snapshots = []
            original_snapshot = b.c.OwnedCoordinator.snapshot
            def capture_once(store):
                assert not snapshots, 'Do not repeat the original full parent read'
                value = original_snapshot(store)
                snapshots.append(value)
                return value
            print('Starting the sole original native read-only parent validation.', flush=True)
            read_started = time.monotonic()
            with patch.object(b.c.OwnedCoordinator, 'snapshot', capture_once):
                store = b.op.JoinedStore(record, b.c._APPLICATION_INSTALLATIONS)
            assert len(snapshots) == 1
            snapshot = snapshots[0]
            assert len(snapshot['events']) == 462 and snapshot['tables'] == b.facts()['parent']['tables']
            result['original_native_read_seconds'] = round(time.monotonic()-read_started, 3)
            print('Original parent validation passed; checking compact projection under the same native lock.', flush=True)
            context = b.p.sha({'metadata': record.metadata_json, 'sources': record.source_json,
                              'plans': record.plans_json, 'marks': record.marks_json,
                              'projection_source': sha(ROOT/'benchmark/partner_beta/parent_projection_checkpoint.py')})
            with store.locked():
                store.guard()
                assert sha(actual) == b.PARENT_SHA
                with sqlite3.connect(actual.as_uri()+'?mode=ro', uri=True) as db:
                    db.execute('PRAGMA query_only=ON'); db.execute('PRAGMA trusted_schema=OFF')
                    db.execute('BEGIN')
                    parent = compact.ParentProjection.bind_validated(db, snapshot,
                        parent_sha256=b.PARENT_SHA, context_sha256=context, allowed_new_unit=b.UID)
                    projection_started = time.monotonic()
                    view = parent.read(db, parent_sha256=sha(ROOT/b.PARENT), context_sha256=context)
                    result['compact_projection_seconds'] = round(time.monotonic()-projection_started, 3)
                    assert view.tables() == snapshot['tables']
                    assert json.loads(view.metadata_raw) == snapshot['metadata']
                    assert view.tail_count == 0 and len(view.event_identities) == 462
                    assert not store.permits and db.total_changes == 0
                    db.rollback()
                assert sha(actual) == b.PARENT_SHA
            result['parent_structural_equivalence'] = True
            result['original_full_parent_read_count'] = 1
            result['same_native_global_lock_used_for_projection'] = True
            result['projection_fingerprints'] = view.fingerprints()
            # Exact interface counterexample: correct tables/prefix identities
            # do not satisfy the EXISTING native cost validator's body replay.
            # No fake event bodies or checkpoint exception are supplied.
            index_only = {**snapshot, 'events': [{'seq': seq, 'hash': event_hash}
                          for seq, event_hash, _, _ in view.event_identities]}
            try:
                b.original_cost.classify(index_only, b.UID)
            except KeyError as error:
                assert error.args == ('body',)
                result['original_cost_consumer_boundary'] = {
                    'accepted_compact_projection': False, 'exception_type': 'KeyError',
                    'missing_field': 'body',
                    'source': 'benchmark/partner_beta/estimated_cost_admission.py',
                    'invariant': 'reconstruct all 423 historical parent events and compare derived tables',
                    'no_bypass_or_replacement_body': True}
            else:
                raise AssertionError('Unexpected native compact-input acceptance')
            result['original_verified_budget'] = {
                key: snapshot['accounting']['allowance_epoch'][key]
                for key in ('new_estimated_reserved_usd', 'new_remaining_usd')}
            assert result['original_verified_budget'] == {
                'new_estimated_reserved_usd': '3.200000', 'new_remaining_usd': '46.800000'}
            selected = b.facts()['selection']
            result['exact_unsent_selection_sha256'] = b.p.sha(selected)
            result['exact_unsent_original_slots'] = [x['original_slot'] for x in selected]
            assert result['exact_unsent_original_slots'] == list(range(1, 14))
            assert all(item.call_count == 0 for item in forbidden)
            result['state'] = 'structural_parent_equivalence_passed_native_accounting_consumer_unresolved'
            result['unresolved_invariants'] = [
                'The original conservative-cost and allowance consumers require actual historical bodies; their checkpoint equivalence is not implemented or proven.',
                'Structural transitions do not validate plan/envelope equality, request identities, all historical exclusions or outcome/usage accounting.',
                'No compact snapshot was installed in the original native _read/_ready/atomic admission path; ownership, budget and no-resend integration is unproven.',
            ]
    except BaseException as error:
        result['error_type'] = type(error).__name__
        result['failure'] = traceback.format_exc()
        raise
    finally:
        signal.alarm(0)
        pins_path = ROOT/'data/audit/saved_outcome_ack_real_v1_started.json'
        pins = json.loads(pins_path.read_text())['immutable_sha256']
        result.update({'finished_at': datetime.now(timezone.utc).isoformat(),
            'elapsed_seconds': round(time.monotonic()-started, 3),
            'actual_ledger_sha256': sha(actual), 'parent_sha256': sha(ROOT/b.PARENT),
            'protected_sources_unchanged': all(sha(ROOT/n)==h for n,h in pins.items()),
            'source_sha256': {name: sha(ROOT/name) for name in (
                'benchmark/partner_beta/parent_projection_checkpoint.py',
                'scripts/prove_parent_projection_checkpoint.py',
                'tests/test_parent_projection_checkpoint.py',
                'benchmark/partner_beta/saved_assessment_continuation.py',
                'benchmark/partner_beta/owned_coordinator_v1.py',
                'benchmark/partner_beta/estimated_cost_admission.py',
                'benchmark/partner_beta/allowance_epoch_v1.py')},
            'real_provider_calls': 0, 'real_admissions': 0, 'real_ledger_mutations': 0,
            'holds_released': False, 'retained_usd': '3.200000', 'available_usd': '46.800000',
            'actual_charges': 'unknown', 'prospective_new_cap_usd': '2.660000',
            'historical_scores_changed': False, 'checkpoint_authority_or_permit_created': False})
        save(RESULT, result)
    assert result['actual_ledger_sha256'] == result['parent_sha256'] == b.PARENT_SHA
    assert result['protected_sources_unchanged']
    print(json.dumps({key: result[key] for key in ('state', 'elapsed_seconds',
        'original_native_read_seconds', 'compact_projection_seconds',
        'native_activation_ready', 'retained_usd', 'available_usd')}))


if __name__ == '__main__':
    run()
