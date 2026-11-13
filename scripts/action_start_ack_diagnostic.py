"""One native-copy start/ack investigation; no request claim or model lifecycle.

Retains only local diagnostic evidence. It never changes the actual project,
repairs a journal, continues a stopped test, or grants paid authority.
"""
from contextlib import ExitStack
from datetime import datetime, timezone
import hashlib
import inspect
import json
from pathlib import Path
import sqlite3
import time
from unittest.mock import patch

from tests.test_action_observation_native import b, native_copy


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def describe(raw):
    value = {'bytes': len(raw), 'sha256': digest(raw)}
    try:
        parsed = b.c.strict_json(raw, 32 * 1024 * 1024)
        value.update(strict_json_valid=True, canonical_sha256=b.p.sha(parsed))
    except (ValueError, TypeError) as exc:
        value.update(strict_json_valid=False, error_type=type(exc).__name__)
    return value


def retain_comparison(folder, db, observed, checked_raw, archive):
    """Read the SAME live transaction before unwind; never repair its data."""
    seq = observed['seq']
    current = db.execute('SELECT body,CAST(body AS BLOB),hash FROM events WHERE seq=?', (seq,)).fetchone()
    if current is None:
        return {'seq': seq, 'same_transaction_row_missing': True}
    with sqlite3.connect(archive.as_uri() + '?mode=ro&immutable=1', uri=True) as saved:
        expected = saved.execute('SELECT CAST(body AS BLOB),hash FROM events WHERE seq=?', (seq,)).fetchone()
    values = {'snapshot_checked_raw': checked_raw, 'snapshot_reencoded': observed['body'].encode(),
              'same_transaction_text': current[0].encode(), 'same_transaction_blob': current[1],
              'immutable_archive_blob': expected[0]}
    results = {}
    for name, raw in values.items():
        if raw is None: continue
        mark = describe(raw); path = folder / (mark['sha256'] + '.bin')
        if not path.exists():
            with path.open('xb') as stream: stream.write(raw)
        results[name] = {**mark, 'local_file': path.name}
    reference = expected[0]
    differences = {}
    for name, raw in values.items():
        if raw is None: continue
        first = next((i for i, (left, right) in enumerate(zip(reference, raw)) if left != right), None)
        if first is None and len(reference) != len(raw): first = min(len(reference), len(raw))
        differences[name] = {'equal_to_archive': raw == reference, 'first_differing_byte': first}
    return {'seq': seq, 'db_in_transaction': db.in_transaction,
        'snapshot_event_hash': observed['hash'], 'same_transaction_event_hash': current[2],
        'archive_event_hash': expected[1], 'representations': results, 'comparisons': differences,
        'no_body_printed': True, 'no_repair': True}


def failed_event(exc):
    """Find the exact check input retained by this exception's own traceback."""
    frames = []; trace = exc.__traceback__
    while trace:
        frames.append(trace.tb_frame); trace = trace.tb_next
    for frame in reversed(frames):
        local = frame.f_locals
        if frame.f_code.co_name == 'check' and isinstance(local.get('observed'), dict):
            return local['observed'], local.get('raw')
        if frame.f_code.co_name in ('_read', '_assess'):
            item = local.get('item', local.get('event'))
            if item is not None:
                try:
                    observed = dict(item)
                    if {'seq', 'body', 'hash'} <= set(observed):
                        return observed, observed['body'].encode()
                except (TypeError, ValueError): pass
    return None, None


class DiagnosticComplete(Exception):
    pass


def run(output):
    output = output.resolve()
    b.p.require(output.is_relative_to(b.p.ROOT / 'work') and not output.exists(),
                'New local work output required; no overwrite or resume')
    output.mkdir(mode=0o700)
    start = time.monotonic(); before = b.p.digest(b.p.ROOT / b.c.OWNED)
    b.p.require(before == b.PARENT_SHA, 'Actual closed cutover changed')
    archive = b.p.ROOT / b.PARENT_DIR / 'execution.sqlite'
    reads = []; comparisons = []; stage = 'native_copy_setup'; startup = False
    original_read = b.c.OwnedCoordinator._read
    source_files = [__file__, b.p.ROOT / b.SELF,
        b.p.ROOT / 'benchmark/partner_beta/journal_prefix_identity.py',
        b.p.ROOT / 'benchmark/partner_beta/exact_journal_bytes.py',
        b.p.ROOT / 'tests/test_action_observation_native.py']
    pins = {str(Path(p).relative_to(b.p.ROOT)): digest(Path(p).read_bytes()) for p in source_files}

    def read(store, db):
        b.p.require(store.record.root != b.p.ROOT, 'Diagnostic must not enter actual writer')
        index = len(reads) + 1
        caller = inspect.currentframe().f_back
        location = {'caller': caller.f_code.co_name, 'operation_id': caller.f_locals.get('op_id')}
        del caller
        try:
            result = original_read(store, db)
            reads.append({'index': index, 'stage': stage, 'in_transaction': db.in_transaction,
                          'passed': True, **location})
            return result
        except ValueError as exc:
            reads.append({'index': index, 'stage': stage, 'in_transaction': db.in_transaction,
                          'passed': False, 'exception': type(exc).__name__, 'message': str(exc), **location})
            observed, raw = failed_event(exc)
            if observed is not None:
                comparisons.append(retain_comparison(output, db, observed, raw, archive))
            raise

    def start_only(reg, iid, uid, **kwargs):
        nonlocal stage, startup
        stage = 'admit_and_start_ack'
        reg.start_unit(iid, uid)
        stage = 'post_start_read'
        snap = reg.store.snapshot()
        b.p.require(not any(r['unit'] == uid for r in snap['tables']['requests'].values()),
                    'Startup must not create a request')
        startup = True
        raise DiagnosticComplete('Bounded startup complete; deliberately no request or closure lifecycle')

    error = None
    with ExitStack() as stack:
        forbidden = [stack.enter_context(patch(target, side_effect=b.denied)) for target in (
            'socket.socket', 'socket.create_connection', 'benchmark.local_settings.read_setting',
            'benchmark.partner_beta.shared_operator_v1.Runtime.credential_supplier',
            'benchmark.partner_beta.shared_operator_v1.Registry.reserve',
            'benchmark.partner_beta.owned_coordinator_v1.OwnedCoordinator.claim')]
        stack.enter_context(patch.object(b.c.OwnedCoordinator, '_read', read))
        try:
            with native_copy() as (scope, entry):
                with patch.object(b.latch, 'native', b), b.latch.bind_writer(scope), \
                     patch.object(b.op.controller, 'execute_unit', start_only):
                    b.op.run(entry.record.project_id, b.UID)
        except DiagnosticComplete: pass
        except Exception as exc:
            error = {'type': type(exc).__name__, 'message': str(exc)}
        b.p.require(all(mock.call_count == 0 for mock in forbidden), 'Forbidden diagnostic boundary reached')
    b.p.require(b.p.digest(b.p.ROOT / b.c.OWNED) == before == b.PARENT_SHA and
                b.p.digest(archive) == before, 'Diagnostic changed actual or archived ledger')
    result = {'version': 'action-start-ack-diagnostic-1', 'checked_at': datetime.now(timezone.utc).isoformat(),
        'seconds': round(time.monotonic() - start, 3), 'startup_completed': startup,
        'error': error, 'reads': reads, 'comparisons': comparisons, 'source_sha256': pins,
        'full_lifecycle_run': False, 'real_provider_calls': 0, 'request_claims': 0,
        'actual_ledger_sha256': before, 'actual_ledger_unchanged': True,
        'fresh_estimated_reserved_usd': '0.000000', 'native_readiness_established': False}
    with (output / 'result.json').open('x') as stream:
        json.dump(result, stream, indent=2); stream.write('\n')
    return result


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', required=True, type=Path)
    result = run(parser.parse_args().output_dir)
    print(json.dumps({k: v for k, v in result.items() if k not in ('source_sha256', 'reads')}, indent=2))
