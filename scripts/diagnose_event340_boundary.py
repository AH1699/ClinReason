"""One offline single-row boundary observation; never native activation/proof.

The original bytes codec, parser, canonical hash and prefix check are used.
Only the SQL row range is narrowed to event 340. No full journal replay, native
installation, transaction mutation, credential lookup or provider call occurs.
The output directory is exclusive: this diagnostic never repeats itself.
"""
from contextlib import ExitStack
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import signal
import sqlite3
import sys
import time
from unittest.mock import patch

from benchmark.partner_beta import owned_coordinator_v1 as original
from benchmark.partner_beta.exact_journal_bytes import (
    BLOB_QUERY, EVENT_QUERY, JournalReadConnection,
)
from benchmark.partner_beta.journal_prefix_identity import JournalPrefix, PrefixMismatch

ROOT = Path(__file__).resolve().parents[1]
ACTUAL = ROOT / 'work/partner-beta-project-ledger-v3/aggregate.sqlite'
PARENT = ROOT / 'data/fixtures/saved_outcome_ack_real_v1/after_acknowledgement.sqlite'
PARENT_SHA = 'a8300b0ba1285dbfccc9a22987d42b532cf3388e0a772483dbbde77727c5ddd3'
EXPECTED = 'dc9042e90204190c20f121ad10a6598a262793dec5ace157af6436a01ed88264'
OUT = ROOT / 'work/event340-boundary-v1'
RECEIPT = ROOT / 'data/audit/event340_boundary_v1.json'


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def save_json(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False)
        stream.write('\n')


def capture(name, raw):
    path = OUT / name
    with path.open('xb') as stream:
        stream.write(raw)
    value = {'path': str(path.relative_to(ROOT)), 'bytes': len(raw),
             'sha256': hashlib.sha256(raw).hexdigest()}
    assert digest(path) == value['sha256']
    return value


def readonly(path):
    # mode=ro is deliberate: do not assume a live path cannot have a journal.
    db = sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA query_only=ON')
    db.execute('PRAGMA trusted_schema=OFF')
    allowed = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_TRANSACTION}
    db.set_authorizer(lambda action, *_: sqlite3.SQLITE_OK
                      if action in allowed else sqlite3.SQLITE_DENY)
    db.execute('BEGIN')
    return db


class SingleEventQuery:
    """Explicit diagnostic slice, not a replacement native reader."""
    def __init__(self, db):
        self.db = db
        self.calls = 0

    def execute(self, sql, *args):
        assert sql == BLOB_QUERY and not args and self.calls == 0
        self.calls += 1
        return self.db.execute(
            'SELECT seq,CAST(body AS BLOB) AS body,hash FROM events WHERE seq=340')


def run():
    started = time.monotonic()
    assert sys.version_info[:3] == (3, 11, 13)
    assert not OUT.exists() and not RECEIPT.exists(), 'One finite observation only'
    assert digest(ACTUAL) == digest(PARENT) == PARENT_SHA
    pins_path = ROOT / 'data/audit/saved_outcome_ack_real_v1_started.json'
    pins = json.loads(pins_path.read_text())['immutable_sha256']
    assert len(pins) == 571 and all(digest(ROOT / n) == h for n, h in pins.items())
    OUT.mkdir()
    save_json(OUT / 'STARTED.json', {
        'at': datetime.now(timezone.utc).isoformat(), 'maximum_seconds': 120,
        'maximum_original_prefix_calls': 1, 'event': 340,
        'no_repeat_native_lifecycle_admission_or_provider_request': True,
    })
    signal.signal(signal.SIGALRM, lambda *_: (_ for _ in ()).throw(TimeoutError('Finite diagnostic deadline')))
    signal.alarm(120)
    result = {'version': 'event340-boundary-diagnostic-1', 'state': 'incomplete',
              'native_readiness_established': False, 'root_cause_established': False}
    try:
        with ExitStack() as stack:
            blocked = [stack.enter_context(patch(name, side_effect=AssertionError('Offline only')))
                       for name in ('socket.socket', 'socket.create_connection',
                                    'http.client.HTTPSConnection.request',
                                    'benchmark.local_settings.read_setting')]
            archive = readonly(PARENT); stack.callback(archive.close)
            expected = archive.execute('SELECT seq,CAST(body AS BLOB),hash FROM events WHERE seq=340').fetchone()
            assert expected[0] == 340 and expected[2] == EXPECTED
            assert hashlib.sha256(expected[1]).hexdigest() == EXPECTED
            assert len(expected[1]) == 31376426
            result['archive_input'] = capture('archive_blob.bin', expected[1])

            db = readonly(ACTUAL); stack.callback(db.close)
            adapter = SingleEventQuery(db)
            events = list(JournalReadConnection(adapter).execute(EVENT_QUERY))
            assert len(events) == 1 and adapter.calls == 1
            event = events[0]
            result['reader_input'] = capture('reader_input.bin', event['body'])
            parsed = original._load(event['body'])
            result['original_parser_and_canonical_check'] = {
                'seq': parsed['seq'], 'canonical_sha256': original.p.sha(parsed),
                'declared_hash': event['hash'], 'previous': parsed['previous']}
            assert parsed['seq'] == 340 and original.p.sha(parsed) == event['hash'] == EXPECTED
            # Retain the exact wrapper through original parse/hash, as in _read.
            witness = JournalPrefix(PARENT_SHA, ((340, EXPECTED, EXPECTED, 31376426),))
            observations = []

            def trace(frame, kind, arg):
                if frame.f_code is not JournalPrefix.check.__code__:
                    return None
                local = frame.f_locals
                if kind == 'line' and 'digest' in local and not observations:
                    raw = local['raw']
                    same = db.execute('SELECT seq,CAST(body AS BLOB),hash FROM events WHERE seq=340').fetchone()
                    observation = {
                        'prefix_input': capture('exact_prefix_input.bin', raw),
                        'same_transaction_blob': capture('same_transaction_blob.bin', same[1]),
                        'expected_tuple': list(local['expected']),
                        'digest_computed_by_original_check': local['digest'],
                        'observed_seq': local['observed']['seq'],
                        'observed_declared_hash': local['observed']['hash'],
                        'body_type': type(local['text']).__name__, 'raw_type': type(raw).__name__,
                        'same_transaction': db.in_transaction,
                        'input_equals_same_transaction_blob': raw == same[1],
                        'input_equals_preserved_archive_blob': raw == expected[1],
                    }
                    observations.append(observation)
                return trace

            assert sys.gettrace() is None
            try:
                sys.settrace(trace)
                checked = witness.check(events)  # Exactly one original check.
                result['prefix_check'] = {'passed': True, 'checked_rows': checked}
            except PrefixMismatch as error:
                result['prefix_check'] = {'passed': False, 'details': error.details}
            finally:
                sys.settrace(None)
            assert len(observations) == 1
            result['boundary'] = observations[0]
            result['safe_reader_context'] = {
                'python': sys.version, 'sqlite': sqlite3.sqlite_version,
                'query': 'SELECT seq,CAST(body AS BLOB) AS body,hash FROM events WHERE seq=340',
                'transaction_phase': 'read_only_single_event_after_original_parse_and_canonical_hash',
                'sqlite_uri_mode': 'ro', 'query_only': True, 'trusted_schema': False,
                'authorizer': 'SELECT/READ/TRANSACTION only', 'row_factory': 'sqlite3.Row',
                'original_parser_prefix_and_bytes_codec_unchanged': True,
                'full_native_installation_or_post_mutation_context_reproduced': False,
                'tracing_observer_may_change_timing': True,
            }
            assert all(item.call_count == 0 for item in blocked)
            result['state'] = ('not_reproduced_single_boundary_observation'
                               if result['prefix_check']['passed'] else 'prefix_mismatch_captured')
            result['sqlite_writes'] = db.total_changes + archive.total_changes
            db.rollback(); archive.rollback()
    except BaseException as error:
        result['diagnostic_error_type'] = type(error).__name__
        # Avoid arbitrary exception bodies or journal data in terminal output.
        raise
    finally:
        signal.alarm(0)
        result.update({
            'finished_at': datetime.now(timezone.utc).isoformat(),
            'elapsed_seconds': round(time.monotonic() - started, 3),
            'actual_ledger_sha256': digest(ACTUAL), 'parent_sha256': digest(PARENT),
            'protected_sources_unchanged': all(digest(ROOT / n) == h for n, h in pins.items()),
            'source_sha256': {n: digest(ROOT / n) for n in (
                'scripts/diagnose_event340_boundary.py',
                'benchmark/partner_beta/exact_journal_bytes.py',
                'benchmark/partner_beta/journal_prefix_identity.py',
                'benchmark/partner_beta/owned_coordinator_v1.py',
                'benchmark/partner_beta/adapter.py')},
            'real_provider_calls': 0, 'admissions': 0, 'holds_released': False,
            'retained_usd': '3.200000', 'available_usd': '46.800000',
            'actual_charges': 'unknown', 'historical_scores_changed': False,
            'limits': [
                'One row under a read-only transaction; not the failed post-mutation native read.',
                'No full catalogue, transition replay or memory-lifetime reproduction.',
                'Attempt02 failing raw input was not retained; its hash cannot reconstruct it.',
                'A good read is not a repair, readiness proof or demonstrated cause.',
                'No production corruption or prior acknowledgement cause is inferred.',
            ],
        })
        save_json(RECEIPT, result)
    assert result['actual_ledger_sha256'] == result['parent_sha256'] == PARENT_SHA
    assert result['protected_sources_unchanged'] and result['sqlite_writes'] == 0
    print(json.dumps({key: result[key] for key in (
        'state', 'elapsed_seconds', 'prefix_check', 'real_provider_calls',
        'retained_usd', 'available_usd', 'root_cause_established')}))


if __name__ == '__main__':
    run()
