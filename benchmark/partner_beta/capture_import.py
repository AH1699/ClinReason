"""One captured initial answer -> additive, read-only candidate history.

No dispatch, credential lookup, billing settlement or original-journal writes.
This consumer intentionally handles only the exact closed capture below. It is
not a replacement live runner or permission to continue a conversation.
"""
from collections import Counter
from contextlib import closing
import json
from pathlib import Path
import sqlite3

from . import adapter, live, runner
from .budget import require, sha, utc, safe, dollars, ticks, ALLOCATIONS

REFERENCE = 'work/partner-beta-v1/reference-002'
CAPTURE = 'work/partner-beta-v1/reference-002-initial-operational-001'
OVERLAY = 'work/partner-beta-v1/reference-002-import-v1'
CLOSEOUT = 'data/audit/partner_beta_single_minimax_closeout_v1.json'
CLOSEOUT_HASH = 'b9e77b7d7a2bfc49367501175ecd777d83ba212434ab754f419f7e0853fa4eae'
MANIFEST_HASH = '4ef3b84d6b4b08e7703db1abb7455520cd62e9cccdabafe6ed04429f4bb7ff41'
REQUEST = '2b1c934016444298efd35ff76b0fa9f6764bdce292189d92eca90cdfa0d84eae'
PAYLOAD = '8b5e04b6d9e2c945b29f0925a3eb1ed3719ca26e019005f09fe8cf9c591c2ccc'
RAW = '7d2dbb2060349db4db5fa16e45e28cbeccf229b611698a4a855fe84dae5f68fa'
CODE = ('benchmark/partner_beta/capture_import.py', 'scripts/partner_beta_import.py')
FILES = {'intent.json', 'candidate-history.json', 'receipt.json'}
# Existing S85-frozen judge prose, additionally bound for offline projections;
# no wording change and no rewrite of the original 59-source manifest.
PROJECTION_INPUTS = {'config/scoring_s36_common_judge.txt':
                     'e6267533220c944bf82fe4dba086070bb46f7433ff76d0fc440f98be2e1d0f2a'}


def accounting(root):
    """Read-only SQLite, including the event trail; never opens a writer."""
    path = safe(Path(root) / 'work/partner-beta-v1/budget.sqlite')
    with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)) as db:
        db.row_factory = sqlite3.Row
        meta = {r['key']: json.loads(r['value']) for r in db.execute('SELECT * FROM meta')}
        requests = [dict(r) for r in db.execute('SELECT * FROM requests ORDER BY id')]
        events = [dict(r) for r in db.execute('SELECT * FROM events ORDER BY seq')]
    return {'meta': meta, 'requests': requests, 'events': events,
            'ledger_sha256': runner.digest(path)}


def verify_source(root=runner.ROOT):
    """Authenticate the saved bytes and independently replay the visible answer."""
    root = Path(root).absolute()
    require(runner.digest(safe(root / CLOSEOUT)) == CLOSEOUT_HASH, 'Closeout anchor changed')
    closeout = runner.read(root / CLOSEOUT)
    require(runner.digest(safe(root / REFERENCE / 'manifest.json')) == MANIFEST_HASH,
            'Frozen reference manifest changed')
    for path, expected in PROJECTION_INPUTS.items():
        require(runner.digest(safe(root / path)) == expected, 'Existing judge instruction changed')
    for path, expected in closeout['artifact_sha256'].items():
        require(runner.digest(safe(root / path)) == expected, 'Capture artifact changed: ' + path)
    expected_paths = set(closeout['artifact_sha256'])
    actual_paths = {str(p.relative_to(root)) for p in (root / CAPTURE).rglob('*') if p.is_file()}
    require(actual_paths == expected_paths, 'Unexpected or incomplete capture tree')
    manifest, bundle, outcomes, current = live.inspect(root / REFERENCE, root)
    require(not outcomes and current['status'] == 'prepared_not_admitted'
            and current['request_id'] == REQUEST, 'Original journal changed; separate reconciliation needed')
    row, ctx = current['row'], current['context']
    require(row == manifest['rows'][0] and row['kind'] == 'candidate' and row['stage'] == 'initial'
            and row['id'] == closeout['logical_job'] and sha(ctx['payload']) == PAYLOAD,
            'Case, stage, settings or request identity changed')
    bound = runner.read(root / CAPTURE / 'binding.json')
    require(bound['row'] == row and bound['context'] == ctx and bound['request_id'] == REQUEST
            and bound['reference_manifest_sha256'] == MANIFEST_HASH, 'Captured context mismatch')
    for key, path in [('authority_file_sha256', closeout['authorization']),
                      ('estimate_file_sha256', closeout['estimate_policy']),
                      ('execution_source_sha256', 'scripts/partner_beta_single_minimax.py')]:
        require(runner.digest(safe(root / path)) == bound[key], 'Capture provenance changed')
    saved = runner.read(root / CAPTURE / 'transport/request.json')
    capture = runner.read(root / CAPTURE / 'transport/capture.json')
    terminal = runner.read(root / CAPTURE / 'terminal.json')
    require(saved['request_id'] == capture['request_id'] == terminal['request_id'] == REQUEST
            and saved['payload'] == ctx['payload'] and saved['quote'] == bound['quote']
            and saved['endpoint'] == closeout['endpoint'] and saved['simulation_only'] is False,
            'Request/capture identity mismatch')
    raw_bytes = (root / CAPTURE / 'transport/raw.bin').read_bytes()
    require(capture['raw_sha256'] == RAW and len(raw_bytes) == capture['response_bytes']
            and capture['complete_body'] is True and capture['http_status'] == 200
            and capture['simulation_only'] is False, 'Not a complete real HTTP200 capture')
    require(terminal['status'] == 'accepted_single_candidate_capture'
            and terminal['payload_sha256'] == PAYLOAD and terminal['judge_calls'] == 0
            and terminal['unexpected_usage_halted'] is False, 'Terminal not accepted/ungraded')
    raw = adapter.strict_json(raw_bytes, 2097152)
    value = live.decode(row, ctx, raw, manifest)
    require(value == runner.read(root / CAPTURE / 'visible-answer.json')
            and sha(value) == terminal['visible_answer_sha256'], 'Visible answer replay mismatch')
    require(set(value) == {'text'}, 'Unexpected decoded fields')
    ledger = accounting(root)
    matching = [r for r in ledger['requests'] if r['id'] == REQUEST]
    require(len(matching) == 1, 'Consumed request missing or ambiguous')
    entry = matching[0]
    require(entry['bucket'] == 'reference' and entry['payload_hash'] == PAYLOAD
            and entry['state'] == 'unknown' and entry['bound'] == 5000000
            and entry['actual'] is None and json.loads(entry['evidence']) == saved['quote'],
            'Unresolved full commitment changed; import is not billing reconciliation')
    events = [{'action': e['action'], 'at': e['at'], 'details': json.loads(e['details'])}
              for e in ledger['events'] if e['request_id'] == REQUEST]
    require(events == closeout['ledger_events'], 'Dispatch/accounting event trail changed')
    authority = runner.read(root / 'data/audit/partner_beta_authority_v1.json')
    meta = ledger['meta']
    require(meta['simulation'] is False and meta['cap'] == 50000000 and meta['allocations'] == ALLOCATIONS
            and meta['baseline']['reconciled'] is True
            and meta['baseline']['owner_message_id'] == authority['owner_message_id']
            and meta['baseline']['approval_at'] == authority['owner_original_receipt_at'],
            'Unexpected ledger authority or budget policy')
    return manifest, bundle, row, ctx, value, ledger


def history(row, ctx, value):
    # Deliberately no raw response, hidden reasoning, usage or synthetic grading.
    return {'version': 'partner-beta-imported-candidate-v1', 'request_id': REQUEST,
            'job_id': row['id'], 'cell_id': row['cell_id'], 'stage': 'initial',
            'context_sha256': sha(ctx), 'payload_sha256': PAYLOAD, 'raw_sha256': RAW,
            'text': value['text'], 'delivery': 'captured_complete_http200',
            'grading': 'ungraded', 'score': None}


def verify_import(root=runner.ROOT):
    root = Path(root).absolute()
    source = verify_source(root)
    folder = root / OVERLAY
    require(folder.exists() and not folder.is_symlink(), 'Import not present')
    require({p.name for p in folder.iterdir()} == FILES, 'Partial/extra import; no automatic recovery')
    receipt = runner.read(folder / 'receipt.json')
    intent = runner.read(folder / 'intent.json')
    expected = history(source[2], source[3], source[4])
    require(runner.read(folder / 'candidate-history.json') == expected, 'Imported candidate changed')
    require(intent['request_id'] == REQUEST and intent['closeout_sha256'] == CLOSEOUT_HASH
            and intent['reference_manifest_sha256'] == MANIFEST_HASH and intent['raw_sha256'] == RAW,
            'Import intent mismatch')
    code = {p: runner.digest(safe(root / p)) for p in CODE}
    expected_receipt = make_receipt(root, intent, code)
    require(receipt == expected_receipt, 'Import receipt changed or incomplete')
    # The immutable checkpoint is historical. Later independent reservations may
    # change the aggregate ledger; verify_source still checks this consumed row,
    # its exact dispatch events and the unreleased USD5 on every read.
    return source, expected, receipt


def make_receipt(root, intent, code):
    folder = root / OVERLAY
    return {'version': 'partner-beta-capture-import-receipt-v1',
            'status': 'committed_offline_import_ungraded_billing_unresolved',
            'import_started_at': intent['created_at'], 'request_id': REQUEST,
            'reference_manifest_sha256': MANIFEST_HASH, 'closeout_sha256': CLOSEOUT_HASH,
            'payload_sha256': PAYLOAD, 'raw_sha256': RAW,
            'additional_existing_projection_input_sha256': PROJECTION_INPUTS,
            'original_journal_modified': False, 'new_provider_requests': 0,
            'candidate_history_imported': 1, 'judgments_imported': 0, 'score': None,
            'billing_state': 'unresolved_not_uncertain_delivery', 'commitment_retained_usd': '5.000000',
            'ledger_before_sha256': intent['ledger_sha256'], 'ledger_after_sha256': intent['ledger_sha256'],
            'code_sha256': code, 'artifact_sha256': {
                name: runner.digest(safe(folder / name)) for name in ('intent.json', 'candidate-history.json')},
            'no_dispatch_entrypoint': True, 'automatic_resume': False}


def import_once(root=runner.ROOT):
    root = Path(root).absolute()
    # Use the same existing lock as default callers without rewriting journal bytes.
    with runner.writer_lock(root / REFERENCE):
        if (root / OVERLAY).exists():
            _, _, receipt = verify_import(root)
            return {'status': 'already_imported_verified_no_write', 'receipt': receipt}
        manifest, _, row, ctx, value, ledger = verify_source(root)
        require(ledger['ledger_sha256'] == runner.read(root / CLOSEOUT)['real_budget']['ledger_sha256'],
                'Accounting changed since approved capture closeout')
        folder = root / OVERLAY
        safe(folder / 'receipt.json')
        folder.mkdir(mode=0o700)
        intent = {'version': 'partner-beta-import-intent-v1', 'created_at': utc(),
                  'request_id': REQUEST, 'closeout_sha256': CLOSEOUT_HASH,
                  'reference_manifest_sha256': MANIFEST_HASH, 'raw_sha256': RAW,
                  'ledger_sha256': ledger['ledger_sha256']}
        runner.write(folder / 'intent.json', intent)
        runner.write(folder / 'candidate-history.json', history(row, ctx, value))
        # Commit marker is last and exclusive. Any interrupted/partial directory
        # is rejected, never silently resumed or treated as a new API request.
        require(verify_source(root)[5] == ledger, 'Accounting changed during import')
        code = {p: runner.digest(safe(root / p)) for p in CODE}
        runner.write(folder / 'receipt.json', make_receipt(root, intent, code))
        return {'status': 'imported_without_dispatch', 'receipt': verify_import(root)[2]}


def context_for(index, root=runner.ROOT):
    source, imported, _ = verify_import(root)
    manifest, bundle = source[:2]
    require(type(index) is int and 1 <= index <= 5, 'Only the five remaining conversation jobs may be projected')
    row = manifest['rows'][index]
    require(all(dep == imported['job_id'] for dep in row['dependencies']), 'Missing accepted dependency')
    answers = {'initial': imported['text']} if row['cell_id'] == imported['cell_id'] else {}
    ctx = runner.wire.context(Path(root), bundle, manifest['cells'], row, answers)
    return {'status': 'prepared_offline_not_dispatched', 'row': row, 'context': ctx,
            'request_id': sha({'run_manifest': MANIFEST_HASH, 'job_id': row['id']}),
            'imported_history_request_id': REQUEST, 'paid_calls': 0}


def report(root=runner.ROOT):
    source, imported, receipt = verify_import(root)
    manifest, bundle, row, _, value, ledger = source
    outcomes = {row['id']: {'job_id': row['id'], 'status': 'accepted', 'result': value}}
    cards = runner.scorecards(manifest['cells'], outcomes, bundle, manifest['candidate']['model'])
    remaining = manifest['rows'][1:]
    unit = [r for r in remaining if r['cell_id'] == row['cell_id']]
    return {'version': 'partner-beta-import-analysis-v1', 'capture': 'complete_http200',
            'candidate_history': 'imported_usable_visible_text', 'grading': 'ungraded',
            'billing': 'unresolved_full_commitment_retained', 'commitment_usd': '5.000000',
            'available_usd_at_import': '45.000000', 'current_budget': budget_view(ledger),
            'ledger_sha256_at_import': receipt['ledger_before_sha256'],
            'current_ledger_sha256': ledger['ledger_sha256'],
            'original_reference_journal_modified': False, 'new_provider_requests': 0,
            'imported_candidate_stages': 1, 'accepted_judgments': 0, 'qualified_score_points': 0,
            'missing_score_points': 136, 'planned_score_points': 136,
            'scorecards': cards, 'clinical_validation': False, 'rankings': None,
            'import_receipt_sha256': runner.digest(Path(root) / OVERLAY / 'receipt.json'),
            'remaining_requests': {'total': len(remaining), 'by_kind': dict(Counter(r['kind'] for r in remaining))},
            'next_conversation': {'cell_id': row['cell_id'], 'total_new_requests': len(unit),
                'by_kind': dict(Counter(r['kind'] for r in unit)), 'rows': unit,
                'order': 'Original schedule: initial Gemini judge, initial MiniMax judge, candidate update, update Gemini judge, update MiniMax judge',
                'initial_history_available': True, 'update_judgments_require_accepted_update': True,
                'outcome': 'At most two conversation-level scores, one per judge; not full category/overall coverage'},
            'budget_implication': 'No scoped estimate yet. The USD5 reserve belongs only to the consumed initial request, not each future call. Keep it until supported billing reconciliation. Future payload-specific commitments must fit existing allocation and aggregate headroom.',
            'next_step': 'Prepare the five existing conversation jobs and their scoped cost policy; do not dispatch from this offline importer.',
            'legacy_runner': 'Not overlay-aware: original first slot remains empty, but consumed identity is blocked by the same ledger. Use this versioned offline consumer, never recreate or reset the ledger.'}


def budget_view(ledger):
    """Current aggregate, separate from immutable import-time accounting."""
    rows, meta = ledger['requests'], ledger['meta']
    settled = sum(r['actual'] for r in rows if r['state'] == 'settled')
    opened = sum(r['bound'] for r in rows if r['state'] != 'settled')
    liability = ticks(meta['baseline'].get('ambiguous_liability_usd', '0'))
    committed = {bucket: sum((r['actual'] if r['state'] == 'settled' else r['bound'])
                            for r in rows if r['bucket'] == bucket) for bucket in ALLOCATIONS}
    return {'request_count': len(rows), 'settled_accounting_usd': dollars(settled),
            'open_commitments_usd': dollars(opened),
            'remaining_usd': dollars(meta['cap'] - settled - opened - liability),
            'allocation_remaining_usd': {b: dollars(meta['allocations'][b] - used) for b, used in committed.items()},
            'paid_admission': meta['paid_admission'], 'account_invoice_verified': False}
