"""Seal the already-closed run using saved evidence only; never sends requests."""
from datetime import datetime, timezone
import hashlib
import json
import sqlite3
import unittest
from unittest.mock import patch

from benchmark.partner_beta import semantic_result_report_v1 as original
from benchmark.partner_beta import semantic_terminal_readout_v1 as narrative

live, p, op = original.live, original.p, original.op
FOLDER = 'reports/semantic_native_v1_closeout'
RECEIPT = 'data/audit/semantic_native_v1_closeout.json'


def main():
    folder = p.ROOT/FOLDER
    p.require(not folder.exists() and not (p.ROOT/RECEIPT).exists(), 'Do not overwrite closeout')
    before = p.digest(p.ROOT/live.c.OWNED)
    initial = narrative.source()
    with patch('socket.socket', side_effect=AssertionError('Saved-data closeout: no network')), \
            patch('benchmark.local_settings.read_setting', side_effect=AssertionError('No credentials')):
        authenticated = original.build()
        p.require(authenticated == initial, 'Initial report differs from authenticated closed archive')
        value = narrative.project(authenticated)
        source = authenticated['experimental']['source']
        archive = p.ROOT/source['directory']/'execution.sqlite'
        p.require(p.digest(archive) == before == source['artifact_sha256']['execution.sqlite'], 'Current/archive mismatch')
        with sqlite3.connect(archive.resolve().as_uri()+'?mode=ro&immutable=1', uri=True) as db:
            rows = [json.loads(row[0]) for row in db.execute('SELECT data FROM requests')]
        requests = [r for r in rows if r['unit'] == live.UID]
        p.require(sorted(r['slot'] for r in requests) == [0, 1], 'Unexpected dispatch set')
        request = next(r for r in requests if r['slot'] == 1)
        raw_bytes = bytes.fromhex(request['outcome']['raw_hex'])
        raw = json.loads(raw_bytes)
        texts = [c['text'] for step in raw['steps'] if step.get('type') == 'model_output'
                 for c in step['content'] if c.get('type') == 'text']
        p.require(len(texts) == 1, 'Unexpected response shape')
        diagnosis = narrative.diagnose(texts[0], request['context']['item'])
        p.require(diagnosis['strict_json_error'] == 'Invalid response JSON' and
                  diagnosis['counterfactual_envelope_test']['validation_error'] == 'Citation does not match this answer',
                  'Saved diagnosis changed')
        diagnosis.update(run_id=live.UID, slot=1, raw_response_sha256=hashlib.sha256(raw_bytes).hexdigest(),
                         source_archive_sha256=before, no_new_requests=True,
                         classification='structured_output_and_exact_citation_failure_not_provider_transport_failure')
        names = ('tests.test_semantic_terminal_readout_v1', 'tests.test_beta_saved_scores_v1',
                 'tests.test_semantic_result_report_v1')
        tests = unittest.TextTestRunner(verbosity=2).run(unittest.TestLoader().loadTestsFromNames(names))
        p.require(tests.wasSuccessful() and tests.testsRun == 13, 'Offline closeout tests failed')
    receipt = live.h.read(p.ROOT, live.OFFLINE, '2d79ddfb7a8f06bc0ef9a246964cc8441d86464c384a61016dac5f083326456f')
    for name, digest in receipt['artifact_sha256'].items():
        p.require(p.digest(p.ROOT/name) == digest, 'Original acceptance source changed: '+name)
    prior = live.h.read(p.ROOT, receipt['previous_receipt']['path'], receipt['previous_receipt']['sha256'])
    for name, digest in prior['artifact_sha256'].items():
        p.require(p.digest(p.ROOT/name) == digest, 'Prior artifact changed: '+name)
    # One prior binding names the mutable real ledger. Its old bytes are in the
    # closed parent archive; compare all old rows and the exact journal prefix.
    old_archive = op.BASE/'triage-component-probe-v1-four-slots'/'execution.sqlite'
    p.require(p.digest(old_archive) == live.OLD_LEDGER_SHA, 'Closed parent snapshot changed')
    evolving = []
    for row in prior['preserved_prior_bindings']:
        if row['preserved_at'] == live.c.OWNED:
            p.require(row['path'] == live.c.OWNED and row['sha256'] == live.OLD_LEDGER_SHA,
                      'Unexpected evolving binding')
            evolving.append(row)
        else:
            p.require(p.digest(p.ROOT/row['preserved_at']) == row['sha256'], 'Prior preserved binding changed')
    p.require(len(evolving) == 1, 'Exactly one maintained ledger binding expected')
    old_counts = {}
    with sqlite3.connect(old_archive.resolve().as_uri()+'?mode=ro&immutable=1', uri=True) as old_db, \
            sqlite3.connect(archive.resolve().as_uri()+'?mode=ro&immutable=1', uri=True) as new_db:
        for table in ('meta', 'units', 'requests', 'operations', 'events'):
            old_rows = old_db.execute('SELECT * FROM '+table+' ORDER BY 1').fetchall()
            new_rows = new_db.execute('SELECT * FROM '+table+' ORDER BY 1').fetchall()
            p.require(set(old_rows) <= set(new_rows), 'Prior rows changed: '+table)
            if table == 'events':
                p.require(new_rows[:len(old_rows)] == old_rows, 'Prior journal prefix changed')
            old_counts[table] = len(old_rows)
    protected = {
        'BETA_START_HERE.md': 'f2b4187d7a6a3e3038e89e90ed4e39f388762b1358f5170ea71ebeaba939f1d3',
        'data/audit/triage_probe_live_v1_closeout.json': '90a796e298a39a84aa94861cecc3a4573f42ca7ced9330af482b675fcd0d5b26',
        original.BASE: original.BASE_SHA,
    }
    for name, digest in protected.items():
        p.require(p.digest(p.ROOT/name) == digest, 'Protected historical file changed: '+name)
    p.require(p.digest(p.ROOT/live.c.OWNED) == before, 'Closeout changed actual ledger')
    folder.mkdir(mode=0o700)
    op._new(folder/'readout.json', value)
    op._new(folder/'diagnosis.json', diagnosis)
    for language, name in (('en', 'REPORT_EN.md'), ('zh-Hans', 'REPORT_ZH.md')):
        with (folder/name).open('x', encoding='utf-8') as stream:
            stream.write(narrative.render(value, language))
    artifacts = ['benchmark/partner_beta/semantic_terminal_readout_v1.py',
                 'tests/test_semantic_terminal_readout_v1.py', 'scripts/closeout_semantic_native_v1.py',
                 'scripts/beta_saved_scores_v1.py', 'tests/test_beta_saved_scores_v1.py',
                 'benchmark/partner_beta/semantic_live_entry_v2.py',
                 'benchmark/partner_beta/semantic_live_entry_v2_binding.py',
                 'data/audit/semantic_live_entry_v2_verified.json',
                 'docs/BETA_LOCAL_WORKFLOW_V1_EN.md', 'docs/BETA_LOCAL_WORKFLOW_V1_ZH.md',
                 'CURRENT_STATUS_SEMANTIC_NATIVE_V1.md']
    artifacts += [str(path.relative_to(p.ROOT)) for path in folder.iterdir()]
    result = {'version': 'semantic-native-terminal-closeout-v1',
              'verified_at': datetime.now(timezone.utc).isoformat(), 'run_id': live.UID,
              'closed_verified': True, 'terminal_reason': value['execution']['terminal_reason'],
              'execution': value['execution'], 'allowance': value['budget_at_closeout'],
              'review_states': value['review_states'], 'review_coverage': value['review_coverage'],
              'original_report_generation_preserved': narrative.INITIAL,
              'original_acceptance_receipt_sha256': p.digest(p.ROOT/live.OFFLINE),
              'original_acceptance_artifacts_checked': len(receipt['artifact_sha256']),
              'prior_artifacts_checked': len(prior['artifact_sha256']),
              'prior_bindings_checked': len(prior['preserved_prior_bindings']),
              'prior_binding_verification': {'unchanged_byte_bindings': 68,
                  'evolving_ledger_bindings': 1, 'closed_parent_archive': str(old_archive.relative_to(p.ROOT)),
                  'closed_parent_sha256': live.OLD_LEDGER_SHA, 'old_exact_rows_preserved': old_counts,
                  'old_journal_exact_prefix_preserved': True},
              'protected_files': protected, 'actual_ledger_sha256_before_and_after': before,
              'archive': source, 'tests': {'passed': tests.testsRun, 'failures': 0, 'errors': 0, 'modules': names},
              'artifact_sha256': {name: p.digest(p.ROOT/name) for name in artifacts},
              'provider_calls_by_closeout': 0, 'secret_reads_by_closeout': 0,
              'historical_scores_changed': False, 'rejected_review_salvaged': False,
              'old_holds_released': False, 'new_paid_unit_or_retry': False}
    op._new(p.ROOT/RECEIPT, result)
    print(json.dumps({'receipt': RECEIPT, 'sha256': p.digest(p.ROOT/RECEIPT),
                      'execution': result['execution'], 'tests': result['tests'],
                      'new_remaining_usd': result['allowance']['new_remaining_usd']}, indent=2))


if __name__ == '__main__': main()
