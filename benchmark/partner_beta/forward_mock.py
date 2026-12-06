"""Five-job forward journal, strictly in-process mock transport only.

Imports one real visible answer, but ALL new answers/judgments are fixtures.
There is deliberately no credential, live transport, paid-admission or real
ledger parameter. This cannot authorize or execute the five paid requests.
"""
from collections import Counter
from decimal import Decimal
from pathlib import Path
import re
import time

from . import capture_import as imported, runner, live, adapter, transport, mock_http
from .budget import Ledger, require, sha, utc, dollars, ticks

DIRECTORY = 'work/partner-beta-v1/reference-002-forward-mock-v1'
CODE = ('benchmark/partner_beta/forward_mock.py', 'scripts/partner_beta_forward_mock.py')
CACHED = ('data/audit/partner_beta_billing_review_v1.json',
          'data/audit/partner_beta_google_route_review_v1.json',
          'data/audit/partner_beta_billing_addendum_v1.json',
          'data/audit/partner_beta_single_minimax_estimate_v1.json')
MODE = 'five-job-forward-mock-only-v1'
FAULTS = ('timeout', 'interrupt', 'malformed', 'rate_limit')


def identity(row):
    value = sha({'run_manifest': imported.MANIFEST_HASH, 'job_id': row['id']})
    require(value != imported.REQUEST, 'Consumed initial request must never be attempted')
    return value


def source(root):
    source, history, receipt = imported.verify_import(root)
    manifest, bundle, row = source[:3]
    rows = manifest['rows'][1:6]
    require(len(rows) == 5 and all(r['cell_id'] == row['cell_id'] for r in rows), 'Five-job scope changed')
    hashes = dict(manifest['source_sha256'])
    for name in (*imported.CODE, *CODE, *CACHED, *imported.PROJECTION_INPUTS,
                 imported.CLOSEOUT, imported.OVERLAY + '/receipt.json',
                 imported.OVERLAY + '/candidate-history.json'):
        hashes[name] = runner.digest(Path(root) / name)
    return manifest, bundle, history, rows, hashes


def initialize(directory, *, root=runner.ROOT, faults=None):
    root, directory = Path(root), Path(directory).absolute()
    runner.safe(directory / 'manifest.json')
    require(not directory.exists(), 'Fresh mock directory required; never replace a journal')
    _, _, history, rows, hashes = source(root)
    faults = faults or {}
    require(set(faults) <= {r['id'] for r in rows} and all(v in FAULTS for v in faults.values()), 'Unknown mock fault')
    manifest = {'version': MODE, 'mode': MODE, 'simulation_only': True,
                'paid_dispatch_enabled': False, 'created_at': utc(),
                'original_manifest_sha256': imported.MANIFEST_HASH,
                'imported_request_id': imported.REQUEST, 'imported_history_sha256': sha(history),
                'rows': rows, 'source_sha256': hashes, 'mock_faults': faults,
                'automatic_resume': False, 'retries': 0, 'maximum_new_mock_requests': 5}
    directory.mkdir(mode=0o700)
    (directory / 'jobs').mkdir(mode=0o700)
    (directory / 'invocations').mkdir(mode=0o700)
    runner.write(directory / 'manifest.json', manifest)
    runner.write(directory / 'freeze.json', {'manifest_sha256': runner.digest(directory / 'manifest.json'), 'simulation_only': True})
    Ledger.create(directory / 'simulation-budget.sqlite', baseline={'reconciled': True,
                  'ambiguous_liability_usd': '0', 'note': 'Mock arithmetic only; unrelated to actual USD50 ledger'}, simulation=True)
    return manifest


def verify_manifest(directory, root):
    manifest = runner.read(directory / 'manifest.json')
    require(manifest['mode'] == MODE and manifest['version'] == MODE
            and manifest['simulation_only'] is True and manifest['paid_dispatch_enabled'] is False,
            'Only offline simulation is implemented')
    require(runner.read(directory / 'freeze.json') == {
        'manifest_sha256': runner.digest(directory / 'manifest.json'), 'simulation_only': True}, 'Mock manifest changed')
    original, bundle, history, rows, hashes = source(root)
    require(manifest['rows'] == rows and manifest['source_sha256'] == hashes
            and manifest['original_manifest_sha256'] == imported.MANIFEST_HASH
            and manifest['imported_request_id'] == imported.REQUEST
            and manifest['imported_history_sha256'] == sha(history), 'Immutable import/source binding changed')
    ledger = Ledger(directory / 'simulation-budget.sqlite')
    state = ledger.snapshot()
    require(state['simulation'] is True, 'Never use the real ledger for a rehearsal')
    allowed = {identity(r) for r in rows}
    require(all(r['id'] in allowed for r in state['requests']), 'Unexpected or consumed identity in mock ledger')
    return manifest, original, bundle, history, ledger


def replay(directory, *, root=runner.ROOT):
    """Saved-data recovery only; partial/unknown attempts are terminal barriers."""
    directory, root = Path(directory).absolute(), Path(root)
    manifest, original, bundle, history, ledger = verify_manifest(directory, root)
    require({p.name for p in (directory / 'jobs').iterdir()} <= {f'{i:04d}' for i in range(1, 6)},
            'Job outside the five-row forward scope')
    outcomes = {history['job_id']: {'job_id': history['job_id'], 'status': 'accepted',
                                  'result': {'text': history['text']}, 'origin': 'real_imported_initial'}}
    answers = {'initial': history['text']}
    entries = {r['id']: r for r in ledger.snapshot()['requests']}
    current = {'status': 'complete_mock_traversal'}
    for ix, row in enumerate(manifest['rows'], 1):
        job = directory / 'jobs' / f'{ix:04d}'
        rid = identity(row)
        blocked = any(outcomes[d]['status'] != 'accepted' for d in row['dependencies'])
        ctx = None if blocked else runner.wire.context(root, bundle, original['cells'], row, answers)
        if (job / 'outcome.json').exists():
            out = runner.read(job / 'outcome.json')
            require(out['job_id'] == row['id'] and out['request_id'] == rid
                    and out['simulation_only'] is True and out['origin'] == 'mock_forward', 'Outcome identity/origin changed')
            if out['status'] == 'unknown':
                outcomes[row['id']] = out
                current = {'status': 'reconciliation_required_no_retry', 'job_id': row['id']}
                break
            if out['status'] == 'skipped':
                require(blocked and rid not in entries and not (job / 'transport').exists(), 'Unjustified mock dependency skip')
            else:
                require(out['status'] in ('accepted', 'rejected') and not blocked, 'Accepted dependency missing')
                request = runner.read(job / 'request.json')
                require(request == {'row': row, 'request_id': rid, 'context': ctx,
                                    'simulation_only': True, 'origin': 'mock_forward'}, 'Saved payload/context changed')
                capture = runner.read(job / 'transport/capture.json')
                raw_path = job / 'transport/raw.bin'
                saved = runner.read(job / 'transport/request.json')
                entry = entries.get(rid)
                require(entry is not None and entry['payload_hash'] == sha(ctx['payload'])
                        and entry['state'] == 'unknown' and entry['actual'] is None
                        and entry['bound'] == ticks(saved['quote']['maximum_usd']), 'Mock reservation/capture mismatch')
                require(saved['request_id'] == capture['request_id'] == rid and saved['payload'] == ctx['payload']
                        and saved['simulation_only'] is True and saved['endpoint'] == 'https://fixture.invalid/no-network'
                        and capture['simulation_only'] is True and capture['complete_body'] is True
                        and out['raw_sha256'] == capture['raw_sha256'] == runner.digest(raw_path)
                        and out['context_sha256'] == sha(ctx), 'Mock raw/identity/context binding changed')
                value = None
                if capture['http_status'] == 200:
                    try: value = live.decode(row, ctx, adapter.strict_json(raw_path.read_bytes(), 2097152), original)
                    except (ValueError, KeyError, TypeError, IndexError): pass
                require(out['result'] == value and (out['status'] == 'accepted') == (value is not None), 'Mock decoded outcome changed')
                if capture['http_status'] in (401, 402, 403, 429):
                    outcomes[row['id']] = out
                    current = {'status': 'mock_provider_stop_no_retry', 'job_id': row['id']}
                    break
            outcomes[row['id']] = out
            if row['kind'] == 'candidate' and out['status'] == 'accepted': answers['update'] = out['result']['text']
            continue
        if job.exists() or rid in entries:
            current = {'status': 'reconciliation_required_no_retry', 'job_id': row['id']}
            break
        current = {'status': 'dependency_skip' if blocked else 'ready_for_mock', 'row': row,
                   'context': ctx, 'request_id': rid, 'job_directory': str(job), 'index': ix}
        break
    if current['status'] != 'complete_mock_traversal':
        require(not any((directory / 'jobs' / f'{i:04d}').exists() for i in range(ix + 1, 6)), 'Non-contiguous forward journal')
    return manifest, original, bundle, outcomes, current


def _step(directory, current, manifest, original):
    """Private fixture step; no injected connection, credentials or paid mode."""
    row, rid = current['row'], current['request_id']
    require(rid == identity(row), 'Wrong or consumed request identity')
    job = Path(current['job_directory'])
    job.mkdir(mode=0o700)
    out = {'job_id': row['id'], 'request_id': rid, 'simulation_only': True, 'origin': 'mock_forward'}
    if current['status'] == 'dependency_skip':
        runner.write(job / 'outcome.json', {**out, 'status': 'skipped', 'reason': 'accepted_dependency_missing'})
        return 'skipped'
    ctx = current['context']
    runner.write(job / 'request.json', {'row': row, 'request_id': rid, 'context': ctx,
                                      'simulation_only': True, 'origin': 'mock_forward'})
    ledger = Ledger(directory / 'simulation-budget.sqlite')
    require(ledger.snapshot()['simulation'] is True, 'Mock ledger required')
    profile = mock_http.profile(current, manifest)
    require(profile['fixture_only'] is True and profile['endpoint'] == 'https://fixture.invalid/no-network', 'Fixture route only')
    channel = transport.HTTPSAttempt(ledger, connection_factory=mock_http.factory(current, manifest))
    try:
        result = channel.exchange(rid, 'reference', ctx['payload'], profile, job / 'transport',
                                  credential='OFFLINE_FIXTURE_NOT_A_KEY', timeout=60, max_bytes=2097152)
    except (ValueError, OSError, KeyboardInterrupt):
        runner.write(job / 'outcome.json', {**out, 'status': 'unknown', 'result': None, 'no_retry': True})
        return 'unknown'
    value = None
    if result['http_status'] == 200:
        try: value = live.decode(row, ctx, adapter.strict_json(result['raw'], 2097152), original)
        except (ValueError, KeyError, TypeError, IndexError): pass
    status = 'accepted' if value is not None else 'rejected'
    runner.write(job / 'outcome.json', {**out, 'status': status, 'result': value,
                 'raw_sha256': runner.digest(job / 'transport/raw.bin'), 'context_sha256': sha(ctx)})
    return 'provider_stop' if result['http_status'] in (401, 402, 403, 429) else status


def run(directory, *, root=runner.ROOT, max_jobs=5, max_seconds=60, clock=time.monotonic):
    require(type(max_jobs) is int and 1 <= max_jobs <= 5, 'Bounded five-job rehearsal only')
    require(type(max_seconds) is int and 1 <= max_seconds <= 60, 'Mock deadline must be 1..60 seconds')
    directory, root = Path(directory).absolute(), Path(root)
    with runner.writer_lock(directory):
        replay(directory, root=root)  # Validate everything before any new journal write.
        prior = sorted((directory / 'invocations').iterdir())
        if prior and not (prior[-1] / 'terminal.json').exists():
            return {'status': 'unclean_mock_invocation_no_resume', 'new_paid_requests': 0}
        if prior and runner.read(prior[-1] / 'terminal.json')['status'] == 'interrupted_or_invalid_mock_journal':
            return {'status': 'interrupted_mock_invocation_no_resume', 'new_paid_requests': 0}
        record = directory / 'invocations' / f'{len(prior) + 1:04d}'
        record.mkdir(mode=0o700)
        runner.write(record / 'intent.json', {'created_at': utc(), 'simulation_only': True,
                     'max_jobs': max_jobs, 'max_seconds': max_seconds, 'automatic_resume': False})
        visited = 0
        disposition = 'job_limit'
        counts = Counter()
        end = clock() + max_seconds
        try:
            while visited < max_jobs:
                if clock() >= end:
                    disposition = 'time_limit'
                    break
                manifest, original, _, _, current = replay(directory, root=root)
                if current['status'] not in ('ready_for_mock', 'dependency_skip'):
                    disposition = current['status']
                    break
                outcome = _step(directory, current, manifest, original)
                counts[outcome] += 1
                visited += 1
                runner.write(record / f'event-{visited:02d}.json', {'job_id': current['row']['id'],
                             'outcome': outcome, 'simulation_only': True})
                if outcome in ('unknown', 'provider_stop'):
                    disposition = 'reconciliation_required_no_retry' if outcome == 'unknown' else 'mock_provider_stop_no_retry'
                    break
            else:
                if replay(directory, root=root)[4]['status'] == 'complete_mock_traversal': disposition = 'complete_mock_traversal'
        except (KeyboardInterrupt, ValueError, OSError):
            disposition = 'interrupted_or_invalid_mock_journal'
        terminal = {'status': disposition, 'closed_at': utc(), 'simulation_only': True,
                    'visited_jobs': visited, 'outcomes': dict(counts), 'new_paid_requests': 0,
                    'automatic_resume': False, 'paid_dispatch_enabled': False}
        runner.write(record / 'terminal.json', terminal)
        return terminal


def report(directory, *, root=runner.ROOT):
    manifest, original, bundle, outcomes, current = replay(directory, root=root)
    forward = [o for o in outcomes.values() if o['origin'] == 'mock_forward']
    attempts = Ledger(Path(directory) / 'simulation-budget.sqlite').snapshot()['requests']
    cards = runner.scorecards(original['cells'], outcomes, bundle, original['candidate']['model'])
    cell = original['cells'][manifest['rows'][0]['cell_id']]
    return {'version': 'partner-beta-forward-mock-report-v1', 'simulation_only': True,
            'actual_imported_initial_answers': 1, 'new_actual_answers': 0, 'actual_judgments': 0,
            'measured_model_scores': None, 'actual_conversation_scores': None, 'rankings': None,
            'planned_forward_jobs': 5, 'recorded_forward_jobs': len(forward),
            'mock_reserved_request_identities': len(attempts),
            'mock_attempts_without_committed_outcome': len({a['id'] for a in attempts} - {o['request_id'] for o in forward}),
            'mock_outcomes': dict(Counter(o['status'] for o in forward)), 'next_action': current['status'],
            'fixture_arithmetic_only': [{'judge': card['judge'], 'conversation': next(x for x in card['case_cells']
                if x['family_id'] == cell['family_id'] and x['language'] == cell['language'])} for card in cards],
            'fixture_warning': 'Mixed provenance: real imported initial text plus mock update and mock judgments. Numeric fixture output is code/arithmetic validation, never a model benchmark result.',
            'new_paid_requests': 0, 'paid_dispatch_enabled': False,
            'real_reference_missing_score_points_unchanged': 136,
            'future_paid_dispatch_requires': 'Missing explicit provider/model/destination/payload authorization AND an admitted scoped billing policy. Historical S94 permissions and the one-shot capture are not transferable.',
            'clinical_validation': False, 'automatic_successor': False}


def classification(ctx, *, candidate):
    text = runner.encoded(ctx['payload'])
    flags = [name for name, pattern in {
        'email': r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}',
        'ssn_like': r'\b\d{3}-\d{2}-\d{4}\b',
        'phone_like': r'(?<!\d)(?:\+1[ .-]?)?\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}(?!\d)',
        'local_home_path': r'/Users/|/home/',
        'credential_marker': r'(?i)api[_ -]?key\s*[:=]|Bearer\s+[A-Za-z0-9_-]{12,}'
    }.items() if re.search(pattern, text)]
    return {'data_class': 'authored_synthetic_benchmark_and_model_generated_visible_answer',
            'contains_reference_labels': not candidate, 'contains_private_reasoning': False,
            'heuristic_flags': flags, 'manual_review_scope': 'Exact three prepared payloads and source/captured-answer provenance',
            'automated_scan_is_not_privacy_proof': True, 'private_patient_record_claim': False,
            'licensing_independently_audited': False, 'egress_authorized': False}


def plan(root=runner.ROOT):
    """Read-only cached-rate arithmetic, never a quote/admission or token count."""
    root = Path(root)
    original, bundle, history, rows, _ = source(root)
    review = runner.read(root / CACHED[0])
    google = review['sources'][0]
    mini = review['sources'][2]['model_rates_usd_per_million']
    profiles = {
        'gemini-3.8-flash': (1048576, 65536, google['standard_input_usd_per_million'], google['standard_output_including_thinking_usd_per_million'], False),
        'MiniMax-M3': (1000000, 524288, mini['MiniMax-M3_standard_over_512k_input']['input'], mini['MiniMax-M3_standard_over_512k_input']['output'], True),
        'MiniMax-M3.1-Flash': (1000000, 524288, mini['MiniMax-M3.1-Flash']['input'], mini['MiniMax-M3.1-Flash']['output'], True)}
    prepared = []
    for ix, row in enumerate(rows, 1):
        item = {'index': ix, 'job_id': row['id'], 'request_id': identity(row), 'kind': row['kind'],
                'provider': 'gemini' if row['model'].startswith('gemini') else 'minimax', 'model': row['model'],
                'endpoint': 'https://generativelanguage.googleapis.com/v1beta/interactions' if row['model'].startswith('gemini')
                            else 'https://api.minimax.io/v1/chat/completions',
                'paid_authorized': False, 'admitted_quote': False, 'reservation_usd': None}
        if ix > 3:
            item.update(live_payload_sha256=None, live_payload_bytes=None, conditional_cost=None,
                        data_classification=None, status='awaiting_real_candidate_update_not_a_fixture')
        else:
            ctx = imported.context_for(ix, root)['context']
            payload = ctx['payload']
            inp, generated, irate, orate, extra = profiles[row['model']]
            limit = payload.get('max_completion_tokens', payload.get('generation_config', {}).get('max_output_tokens'))
            require(limit == 32768, 'Original output setting changed')
            charge = lambda output: dollars(ticks((Decimal(inp) * Decimal(irate) + Decimal(output) * Decimal(orate)) / 1000000))
            item.update(status='real_saved_inputs_prepared_offline', live_payload_sha256=sha(payload),
                live_payload_bytes=len(runner.encoded(payload).encode()),
                data_classification=classification(ctx, candidate=row['kind'] == 'candidate'),
                conditional_cost={'cached_input_usd_per_million': irate, 'cached_output_usd_per_million': orate,
                    'full_input_envelope_assumption': inp, 'actual_input_tokens': None,
                    'requested_completion_limit': limit,
                    'requested_limit_if_combined_thinking_output_usd': charge(limit),
                    'published_generated_allowance': generated,
                    'extra_reasoning_planning_allowance_not_documented_separate_cap': generated if extra else 0,
                    'expanded_envelope_scenario_usd': charge(generated * (2 if extra else 1)),
                    'taxes_fees_rounding_usd': None, 'planning_uncertainty_reserve_usd': None,
                    'all_in_cost_usd': None, 'verified_enforced_maximum': False,
                    'limitations': 'Cached public rates, not freshly verified or account-specific. Entire model input allowance is assumed; no byte/token conversion. Expanded reasoning allowance is planning only. No invoice, all-component guarantee, or paid admission.'})
        prepared.append(item)
    return {'version': 'partner-beta-five-job-offline-plan-v1', 'created_from_cached_evidence_only': True,
            'new_research_requests': 0, 'real_prepared_payloads': 3, 'future_live_payloads_missing': 2,
            'new_paid_requests': 0, 'paid_dispatch_enabled': False, 'jobs': prepared,
            'cached_evidence_sha256': {p: runner.digest(root / p) for p in CACHED},
            'source_reuse_policy': bundle['catalog']['HC-MT-MEDSAFE-013']['source_binding']['limitations']['source_reuse_statement'],
            'current_actual_budget': imported.budget_view(imported.accounting(root)),
            'five_job_all_in_estimate_usd': None, 'prior_5_usd_reserve_reused_as_price': False,
            'required_before_future_paid_dispatch': ['Explicit provider/model/destination/payload authorization for this five-job scope is missing.',
                'Scoped billing policy and applicable account uncertainties remain unadmitted.',
                'Real update answer must exist and be checked before final update-judge payload hashes and estimates can be computed.'],
            'beta_deadline_utc': '2026-11-13T01:24:00Z', 'automatic_successor': False}
