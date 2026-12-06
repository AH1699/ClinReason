"""Single fail-fast acceptance; emits evidence for additive apply_patch delivery.

No artifact, database, journal or credential writes. A failing invocation is
terminal for this milestone; do not repair and rerun it under the same intent.
"""
from contextlib import ExitStack
from datetime import datetime, timezone
from decimal import Decimal
import ast
import io
import json
import sys
import time
import traceback
import unittest
from unittest.mock import patch

from benchmark.partner_beta import m3_import_compatibility_v1 as m
from benchmark.partner_beta.partner_liability_binding_v1 import DiskEvidence

INTENT = 'data/audit/m3_import_compatibility_v1_acceptance_intent.json'
FILES = ('benchmark/partner_beta/m3_import_compatibility_v1.py', 'scripts/m3_import_compatibility_v1.py',
         'tests/test_m3_import_compatibility_v1.py', 'scripts/verify_m3_import_compatibility_v1.py',
         'docs/M3_ACCEPTED_IMPORT_COMPATIBILITY_EN.md', 'docs/M3_ACCEPTED_IMPORT_COMPATIBILITY_ZH.md')
BOUNDARIES = ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection', 'sqlite3.connect',
              'benchmark.local_settings.read_setting', 'benchmark.providers.http_json.post_json',
              'benchmark.scoring_s36.combine', 'benchmark.partner_beta.gemini_primary_refs_v2.decode',
              'benchmark.partner_beta.runner.write')
OUTPUTS = ('data/audit/m3_import_compatibility_v1_verified.json',
           'data/audit/m3_import_compatibility_v1_readout.json',
           'data/audit/m3_legacy_exclusion_v1_manifest.json',
           'data/audit/m3_import_compatibility_v1_tests.txt')


def file_hash(name):
    return m.digest(m.read_bytes(name))


def preservation():
    parent = m.bound_json(m.PARENT, m.PARENT_SHA); walk = m.bound_json(m.WALK, m.WALK_SHA)
    pins = {**parent['inherited_protected_sha256'], **parent['artifact_sha256'], m.PARENT: m.PARENT_SHA,
            **walk['source_sha256'], m.WALK: m.WALK_SHA}
    for lang, expected in walk['document_sha256'].items():
        pins['docs/OFFLINE_SCORING_WALKTHROUGH_' + lang.upper() + '.md'] = expected
    for path, expected in pins.items():
        m.require(file_hash(path) == expected, 'Protected source changed: ' + path)
    ledgers = {path: file_hash(path) for path in DiskEvidence().ledgers()}
    m.require(len(ledgers) == 24 and ledgers == parent['actual_ledger_inventory_sha256'], 'Actual ledger inventory changed')
    tree = m.verify_tree('work/partner-beta-gemini-v2/run-001', parent['original_candidate_tree'][1])
    m.require(len(tree) == 1659, 'Original candidate tree count changed')
    relocation = m.bound_json('data/audit/portable_saved_v1_relocation_verified.json',
        'c3e76f68e9f3b543e7662db758446ae1bd4074986a6f9f8b5d5fbece7a16b9f4')
    destination = m.ROOT / relocation['destination']; names = relocation['relative_file_sha256']; marks = {}
    entries = list(destination.rglob('*'))
    m.require(not any(x.is_symlink() for x in entries) and len(names) == 13 and
              {x.relative_to(destination).as_posix() for x in entries if x.is_file()} == set(names), 'Recovered package inventory changed')
    for name, expected in names.items():
        path = relocation['destination'] + '/' + name; st = (m.ROOT / path).stat()
        m.require(file_hash(path) == expected, 'Recovered package bytes changed')
        marks[name] = {'sha256': expected, 'device': st.st_dev, 'inode': st.st_ino, 'size': st.st_size, 'mtime_ns': st.st_mtime_ns}
    m.require(marks == relocation['destination_marks'], 'Recovered 13-file identity changed')
    # Freshly read pinned actual records; no runtime import, DB connection or invoice claim.
    terminal_path = 'data/audit/saved_extension_v1_terminal.json'
    closed_path = 'data/audit/saved_extension_v1_verified.json'
    terminal = m.bound_json(terminal_path, pins[terminal_path]); closed = m.bound_json(closed_path, pins[closed_path])
    snap = terminal['snapshot']; reg = snap['unit']['registration']
    m.require(terminal['no_resume'] is True and terminal['test_only'] is False and snap['unit']['closed'] is True
              and snap['all_outer_claims_included'] is True and snap['child_counted_twice'] is False
              and len(snap['requests']) == snap['dispatches'] == 24, 'Unresolved actual budget provenance')
    base = Decimal(reg['plan']['base_usd']); outer = Decimal(reg['authorization']['reserve_usd'])
    child = Decimal(sum(x['exposure'] for x in snap['requests'])) / 1000000
    total = base + max(outer, child); remaining = Decimal(reg['authorization']['cap_usd']) - total
    cost = closed['cost']
    m.require(reg['authorization']['cap_usd'] == '50.000000' and cost == parent['actual_cost']
              and format(total, '.6f') == cost['estimated_reserved_total_usd']
              and format(remaining, '.6f') == cost['remaining_usd']
              and cost['original_five_dollar_reservation_retained'] is True, 'Actual budget drift')
    m.require(not any('local_producer_witness' in name or 'closed_outcome_report' in name for name in sys.modules),
              'Stopped implementation imported')
    return {'protected_sha256': pins, 'actual_ledger_inventory_sha256': ledgers,
            'original_candidate_tree': [len(tree), m.sha(tree)], 'recovered_file_identity_count': len(marks),
            'cost': cost, 'read_only_actual_budget': True}


def compact_artifacts(view):
    idx = view['exclusions']; first = view['imports'][0]
    selected = [x for x in idx['records'] if x['row']['id'] == m.UNCERTAIN or
                (x['family_id'], x['language'], x['candidate_model']) == (m.FAMILY, m.LANGUAGE, m.MODEL)]
    manifest = {k: v for k, v in idx.items() if k not in ('records', 'blocked', 'payloads')}
    manifest.update(source_authority=view['source_authority'], builder='benchmark/partner_beta/m3_import_compatibility_v1.py',
        builder_sha256=file_hash('benchmark/partner_beta/m3_import_compatibility_v1.py'),
        materialization='Deterministically rebuild full in-memory inventory from these anchored sources; no live consumer enrolled',
        full_inventory_sha256=m.sha(idx), records_sha256=m.sha(idx['records']), record_count=len(idx['records']),
        blocked_sha256=m.sha(idx['blocked']), blocked_count=len(idx['blocked']),
        payloads_sha256=m.sha(idx['payloads']), payload_count=len(idx['payloads']),
        focused_provenance_records=selected)
    readout = {k: v for k, v in view.items() if k != 'exclusions'}
    readout['exclusion_manifest'] = {'path': OUTPUTS[2], 'canonical_sha256': m.sha(manifest)}
    readout['summary'] = m.summary(view)
    return readout, manifest


def main():
    evidence = {'version': m.VERSION, 'native_turn': '01a1c081-0be6-78a3-859c-b32c1e6c9a35',
        'tests_planned': 28, 'tests_run': 0, 'passed': False, 'one_acceptance_invocation': True,
        'new_calls': 0, 'new_lifecycles': 0, 'new_cost_usd': '0.000000', 'new_reservations_usd': '0.000000',
        'holds_released': False, 'automatic_successor': False, 'historical_scores_changed': False}
    log = io.StringIO(); readout = manifest = None; guards = {}; before = None
    started = time.monotonic()
    try:
        intent = m.parse(m.read_bytes(INTENT))
        m.require(intent['test_count'] == 28 and tuple(intent['outputs']) == OUTPUTS and
                  intent['native_turn'] == evidence['native_turn'], 'Exact finite intent required')
        m.require(not any((m.ROOT / name).exists() for name in OUTPUTS), 'Acceptance already delivered; no rerun')
        source_hashes = {name: file_hash(name) for name in FILES}
        m.require(source_hashes == intent['source_sha256'], 'Acceptance source changed after declaration')
        for name in FILES:
            if name.endswith('.py'): ast.parse(m.read_bytes(name), filename=name)
        with ExitStack() as stack:
            guards = {name: stack.enter_context(patch(name, side_effect=AssertionError('Offline boundary used: ' + name)))
                      for name in BOUNDARIES}
            before = preservation()
            suite = unittest.defaultTestLoader.loadTestsFromName('tests.test_m3_import_compatibility_v1')
            m.require(suite.countTestCases() == 28, 'Declared suite size differs')
            result = unittest.TextTestRunner(stream=log, verbosity=2, failfast=True).run(suite)
            evidence.update(tests_run=result.testsRun, failures=len(result.failures), errors=len(result.errors), skipped=len(result.skipped))
            if result.wasSuccessful() and not result.skipped:
                from tests.test_m3_import_compatibility_v1 import M3ImportCompatibilityTests
                readout, manifest = compact_artifacts(M3ImportCompatibilityTests.view)
            after = preservation()
            m.require(before == after and source_hashes == {name: file_hash(name) for name in FILES}, 'Acceptance changed sources/history')
            saved_preservation = {k: v for k, v in after.items() if k != 'protected_sha256'}
            saved_preservation.update(protected_file_count=len(after['protected_sha256']),
                                      protected_map_sha256=m.sha(after['protected_sha256']))
            evidence.update(passed=result.wasSuccessful() and not result.skipped,
                preservation=saved_preservation, source_sha256=source_hashes, history_unchanged=True,
                current_budget_observed_at=datetime.now(timezone.utc).isoformat(),
                parent_receipt_sha256=m.PARENT_SHA, walkthrough_receipt_sha256=m.WALK_SHA)
    except Exception as exc:
        evidence.update(passed=False, unexpected_failure={'type': type(exc).__name__, 'message': str(exc)})
        log.write(traceback.format_exc())
    counts = {name: mock.call_count for name, mock in guards.items()}
    evidence.update(forbidden_callback_counts=counts, seconds=round(time.monotonic() - started, 3))
    if any(counts.values()): evidence['passed'] = False
    if not evidence['passed']:
        readout = manifest = None
        evidence['status'] = 'STOPPED_FIRST_UNEXPECTED_FAILURE_NO_REPAIR_OR_RERUN'
    else:
        evidence['status'] = 'OFFLINE_COMPATIBILITY_VERIFIED_NO_NEW_MEASUREMENT_CERTIFIED'
        evidence['summary'] = readout['summary']
        evidence['artifact_canonical_sha256'] = {OUTPUTS[1]: m.sha(readout), OUTPUTS[2]: m.sha(manifest)}
    print(json.dumps({'evidence': evidence, 'test_log': log.getvalue(), 'readout': readout, 'exclusion_manifest': manifest}, ensure_ascii=False))
    if not evidence['passed']: raise SystemExit(1)


if __name__ == '__main__':
    main()
