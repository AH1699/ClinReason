"""One explicitly approved five-request unit. No retry, replacement or successor.

Full unit planning commitments enter the existing aggregate ledger atomically.
Future judge slots stay payload-pending until a real update is inspected. Only
proven never-dispatched NEW slots may close at zero; captured liabilities stay.
"""
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal
import json
from pathlib import Path
from urllib.parse import urlsplit
import uuid

from . import capture_import as imported, forward_mock as forward, runner, live, adapter, transport
from .budget import Ledger, require, sha, utc, ticks, dollars, encoded, CAP, ALLOCATIONS
from benchmark.local_settings import read_setting

DIRECTORY = 'work/partner-beta-v1/reference-002-forward-live-v1'
AUTHORITY = 'data/audit/partner_beta_five_live_authority_v1.json'
ESTIMATES = 'data/audit/partner_beta_five_live_estimates_v1.json'
CODE = ('benchmark/partner_beta/five_live.py', 'scripts/partner_beta_five_live.py')
OWNER = 'Sentinel_09abdbe879e081918593c7c54952272c'
UNIT = 'five_live_unit_v1'
GOOGLE = 'https://generativelanguage.googleapis.com/v1beta/interactions'
MINIMAX = 'https://api.minimax.io/v1/chat/completions'
AMOUNTS = ('3.000000', '5.000000', '2.000000', '3.000000', '5.000000')
BUCKETS = ('reference', 'contingency', 'contingency', 'reference', 'calibration')


def policy(root, *, current=True):
    a, e = runner.read(root / AUTHORITY), runner.read(root / ESTIMATES)
    require(a['owner_message_id'] == OWNER and a['maximum_paid_requests'] == 5
            and a['aggregate_cap_usd'] == '50.000000' and a['retries'] == 0
            and a['initial_request_must_not_be_resent'] == imported.REQUEST
            and a['destinations'] == [GOOGLE, MINIMAX]
            and a['family_id'] == 'HC-MT-MEDSAFE-013' and a['language'] == 'en'
            and a['candidate_model'] == 'MiniMax-M3.1-Flash'
            and a['judge_models'] == ['gemini-3.8-flash', 'MiniMax-M3']
            and a['sixth_call'] is False and a['fallback'] is False, 'Wrong five-job authority')
    require(e['review_status'] == 'practical_conservative_planning_not_verified_contractual_maximum'
            and e['account_specific_terms_verified'] is False and e['usage_release_supported'] is False
            and e['unit_new_commitment_usd'] == '18.000000'
            and tuple(e['per_job_bucket']) == BUCKETS, 'Estimate policy changed')
    if current:
        now = datetime.now(timezone.utc)
        require(datetime.fromisoformat(e['reviewed_at']) <= now < datetime.fromisoformat(e['valid_until'])
                <= datetime.fromisoformat(a['operational_deadline_at'].replace('Z', '+00:00')), 'Expired/not-current evidence')
    for model, p in e['models'].items():
        value = (Decimal(p['input_allowance']) * Decimal(p['input_usd_per_million']) +
                 Decimal(p['generated_allowance'] + p['extra_reasoning_planning_allowance']) * Decimal(p['output_usd_per_million'])) / 1000000
        require(dollars(ticks(value)) == p['rounded_token_scenario_usd'] and
                Decimal(p['rounded_token_scenario_usd']) + Decimal(p['uncertainty_allowance_usd']) == Decimal(p['commitment_usd']), 'Estimate arithmetic drift')
    return a, e


def prepare(root=runner.ROOT, *, fixture=False):
    root = Path(root); directory = root / DIRECTORY
    require(not directory.exists(), 'Existing unit cannot be replaced')
    original, _, history, rows, hashes = forward.source(root)
    a, e = policy(root)
    for p in (*CODE, AUTHORITY, ESTIMATES): hashes[p] = runner.digest(root / p)
    manifest = {'version': 'partner-beta-five-live-v1', 'unit_id': str(uuid.uuid4()),
        'created_at': utc(), 'fixture_only': fixture, 'rows': rows, 'source_sha256': hashes,
        'original_manifest_sha256': imported.MANIFEST_HASH, 'imported_history_sha256': sha(history),
        'initial_payloads': {str(i): sha(imported.context_for(i, root)['context']['payload']) for i in (1, 2, 3)},
        'max_new_paid_requests': 5, 'maximum_new_planning_commitment_usd': '18.000000',
        'automatic_retry': False, 'automatic_successor': False}
    runner.safe(directory / 'manifest.json'); directory.mkdir(mode=0o700)
    (directory / 'jobs').mkdir(mode=0o700)
    runner.write(directory / 'manifest.json', manifest)
    runner.write(directory / 'freeze.json', {'manifest_sha256': runner.digest(directory / 'manifest.json')})
    return manifest


def verify(root):
    directory = root / DIRECTORY
    m = runner.read(directory / 'manifest.json')
    require(runner.read(directory / 'freeze.json')['manifest_sha256'] == runner.digest(directory / 'manifest.json'), 'Unit manifest changed')
    for p, h in m['source_sha256'].items(): require(runner.digest(root / p) == h, 'Frozen unit source changed: ' + p)
    original, bundle, history, rows, _ = forward.source(root)
    require(m['rows'] == rows and m['imported_history_sha256'] == sha(history)
            and m['original_manifest_sha256'] == imported.MANIFEST_HASH, 'Imported context/schedule changed')
    ledger = Ledger(directory / 'simulation-budget.sqlite' if m['fixture_only'] else root / 'work/partner-beta-v1/budget.sqlite')
    require(ledger.snapshot()['simulation'] == m['fixture_only'], 'Wrong real/fixture ledger')
    return m, original, bundle, history, ledger


def planning_quote(root, m, index, payload_hash, pending):
    a, e = policy(root)
    row = m['rows'][index - 1]; p = e['models'][row['model']]
    require(p['commitment_usd'] == AMOUNTS[index - 1], 'Per-job amount changed')
    return {'policy': 'five-practical-unit-v1', 'maximum_usd': p['commitment_usd'],
            'amount_interpretation': 'planning_commitment_not_verified_contractual_maximum',
            'payload_sha256': payload_hash, 'payload_pending': pending, 'model': row['model'],
            'endpoint': GOOGLE if row['model'].startswith('gemini') else MINIMAX,
            'valid_until': e['valid_until'], 'covers_all_billable_components': False,
            'authority_sha256': sha(a), 'bound_evidence_sha256': sha(e), 'simulation': m['fixture_only']}


def validate_settings(payload, model):
    require(payload['model'] == model, 'Model changed')
    if model.startswith('gemini'):
        require(set(payload) == {'model', 'input', 'system_instruction', 'response_format', 'service_tier', 'store', 'generation_config'}
                and payload['store'] is False and payload['service_tier'] == 'standard'
                and payload['generation_config'] == {'max_output_tokens': 32768, 'thinking_level': 'medium'}
                and isinstance(payload['input'], str) and isinstance(payload['system_instruction'], str), 'Google settings/features changed')
    else:
        keys = {'model', 'messages', 'max_completion_tokens', 'reasoning_split', 'thinking'}
        keys.add('reasoning_effort' if model == 'MiniMax-M3.1-Flash' else 'service_tier')
        require(set(payload) == keys and payload['max_completion_tokens'] == 32768
                and payload['reasoning_split'] is True and payload['thinking'] == {'type': 'adaptive'}
                and (payload.get('reasoning_effort') == 'max' if model == 'MiniMax-M3.1-Flash' else payload.get('service_tier') == 'standard')
                and all(set(msg) == {'role', 'content'} and isinstance(msg['content'], str) for msg in payload['messages']), 'MiniMax settings/features changed')
    require(len(encoded(payload).encode()) <= 65536, 'Payload byte guard exceeded')


def admit(root=runner.ROOT):
    root = Path(root); directory = root / DIRECTORY
    with runner.writer_lock(directory):
        m, _, _, _, ledger = verify(root); a, _ = policy(root)
        with ledger.transaction() as db:
            meta = ledger.meta(db)
            require(UNIT not in meta and not meta['halted'] and meta['cap'] == CAP
                    and meta['allocations'] == ALLOCATIONS and meta['baseline']['reconciled']
                    and meta['baseline']['approval_at'] == a['budget_boundary'], 'Unit already used or wrong budget')
            used = ledger.totals(db); additions = Counter()
            for bucket, amount in zip(BUCKETS, AMOUNTS): additions[bucket] += ticks(amount)
            total = sum(used.values()) + ticks(meta['baseline'].get('ambiguous_liability_usd', '0')) + ticks('18')
            require(total <= CAP and CAP - total >= ticks('25'), 'Aggregate/partner headroom insufficient')
            require(all(used[b] + additions[b] <= ALLOCATIONS[b] for b in ALLOCATIONS), 'Internal allocation exceeded')
            quotes = meta.get('admitted_quotes', {})
            for ix, row in enumerate(m['rows'], 1):
                rid = forward.identity(row)
                require(not db.execute('SELECT 1 FROM requests WHERE id=?', (rid,)).fetchone(), 'Consumed forward request; never resend')
                ph = m['initial_payloads'].get(str(ix)) or sha({'pending_real_update_for': rid})
                q = planning_quote(root, m, ix, ph, ix > 3)
                db.execute('INSERT INTO requests VALUES (?,?,?,?,?,?,?)',
                    (rid, BUCKETS[ix - 1], ph, ticks(AMOUNTS[ix - 1]), 'reserved', None, encoded(q)))
                quotes[rid] = {'quote_sha256': sha(q), 'authority_sha256': sha(a), 'authority_expires_at': q['valid_until'], 'policy': 'five_unit_only'}
                ledger.event(db, rid, 'five_unit_planning_reserved', {'unit_id': m['unit_id'], 'payload_pending': ix > 3, 'amount_usd': AMOUNTS[ix - 1]})
            db.execute('INSERT OR REPLACE INTO meta VALUES (?,?)', ('admitted_quotes', encoded(quotes)))
            db.execute('INSERT INTO meta VALUES (?,?)', (UNIT, encoded({'unit_id': m['unit_id'],
                'manifest_sha256': runner.digest(directory / 'manifest.json'), 'closed': False})))
            # The old general runner remains closed; this is not blanket admission.
        receipt = {'status': 'five_slots_reserved_no_dispatch', 'unit_id': m['unit_id'], 'at': utc(),
                   'new_commitment_usd': '18.000000', 'budget': ledger.snapshot(), 'new_requests_sent': 0}
        runner.write(directory / 'admission.json', receipt)
        return receipt


def usage(raw, model, root):
    p = policy(root, current=False)[1]['models'][model]; u = raw.get('usage', {})
    if model.startswith('gemini'):
        keys = ('total_input_tokens', 'total_output_tokens', 'total_thought_tokens', 'total_tokens')
        require(all(type(u.get(k)) is int and u[k] >= 0 for k in keys), 'Usage missing')
        inp, output = u[keys[0]], u[keys[1]] + u[keys[2]]
        require(inp + output == u[keys[3]], 'Unexplained billable usage')
    else:
        keys = ('prompt_tokens', 'completion_tokens', 'total_tokens')
        require(all(type(u.get(k)) is int and u[k] >= 0 for k in keys), 'Usage missing')
        inp, output = u[keys[0]], u[keys[1]]
        require(inp + output == u[keys[2]], 'Unexplained billable usage')
    amount = (Decimal(inp) * Decimal(p['input_usd_per_million']) + Decimal(output) * Decimal(p['output_usd_per_million'])) / 1000000
    return {'reported': {k: u[k] for k in keys}, 'token_estimate_before_fees_usd': dollars(ticks(amount)),
            'invoice_verified': False, 'reservation_released': False,
            'unexpected': inp > p['input_allowance'] or output > p['generated_allowance'] + p['extra_reasoning_planning_allowance']
                          or amount > Decimal(p['commitment_usd'])}


def replay(root=runner.ROOT):
    root = Path(root); directory = root / DIRECTORY
    m, original, bundle, history, ledger = verify(root)
    outcomes = {history['job_id']: {'job_id': history['job_id'], 'status': 'accepted', 'result': {'text': history['text']}}}
    answers = {'initial': history['text']}; current = {'status': 'complete'}
    entries = {r['id']: r for r in ledger.snapshot()['requests']}
    require({p.name for p in (directory / 'jobs').iterdir()} <= {f'{i:04d}' for i in range(1, 6)}, 'Extra job')
    for ix, row in enumerate(m['rows'], 1):
        job = directory / 'jobs' / f'{ix:04d}'; rid = forward.identity(row)
        blocked = any(outcomes[d]['status'] != 'accepted' for d in row['dependencies'])
        ctx = None if blocked else runner.wire.context(root, bundle, original['cells'], row, answers)
        if (job / 'outcome.json').exists():
            out = runner.read(job / 'outcome.json')
            require(out['job_id'] == row['id'] and out['request_id'] == rid, 'Outcome identity drift')
            if out['status'] == 'unknown':
                outcomes[row['id']] = out; current = {'status': 'uncertain_no_retry'}; break
            if out['status'] == 'skipped': require(blocked, 'Unjustified dependency skip')
            else:
                require(not blocked, 'Missing accepted dependency')
                request = runner.read(job / 'request.json'); capture = runner.read(job / 'transport/capture.json')
                raw_path = job / 'transport/raw.bin'
                require(request == {'row': row, 'request_id': rid, 'context': ctx, 'fixture_only': m['fixture_only']}, 'Saved request changed')
                require(out['raw_sha256'] == capture['raw_sha256'] == runner.digest(raw_path)
                        and capture['request_id'] == rid and capture['complete_body'] is True
                        and capture['simulation_only'] == m['fixture_only'], 'Raw capture identity changed')
                require(entries[rid]['payload_hash'] == sha(ctx['payload']) and entries[rid]['state'] == 'unknown'
                        and entries[rid]['bound'] >= ticks(AMOUNTS[ix - 1]), 'Captured commitment changed')
                parsed_raw = None
                try: parsed_raw = adapter.strict_json(raw_path.read_bytes(), 2097152)
                except (ValueError, TypeError): pass
                value = None
                if capture['http_status'] == 200:
                    try: value = live.decode(row, ctx, parsed_raw, original)
                    except (ValueError, KeyError, TypeError, IndexError): pass
                require(out['result'] == value and (out['status'] == 'accepted') == (value is not None), 'Parsed outcome drift')
                expected_usage = None
                try: expected_usage = usage(parsed_raw, ctx['model'], root)
                except (ValueError, KeyError, TypeError, AttributeError): pass
                require(runner.read(job / 'billing.json') == {'usage': expected_usage,
                    'full_commitment_retained_usd': AMOUNTS[ix - 1], 'invoice_verified': False}, 'Usage/cost evidence changed')
            outcomes[row['id']] = out
            if row['kind'] == 'candidate' and out['status'] == 'accepted': answers['update'] = out['result']['text']
            continue
        if job.exists() or entries.get(rid, {}).get('state') in ('dispatched', 'unknown', 'settled'):
            current = {'status': 'partial_or_consumed_no_retry'}; break
        current = {'status': 'dependency_skip' if blocked else 'ready', 'index': ix, 'row': row,
                   'request_id': rid, 'context': ctx, 'job_directory': str(job)}; break
    if current['status'] != 'complete':
        require(not any((directory / 'jobs' / f'{i:04d}').exists() for i in range(ix + 1, 6)), 'Journal gap')
    return m, original, bundle, outcomes, current, ledger


def inspect_update(root=runner.ROOT, *, expected_text_sha256):
    root = Path(root); directory = root / DIRECTORY
    m, _, _, outcomes, _, _ = replay(root)
    value = outcomes[m['rows'][2]['id']]
    require(value['status'] == 'accepted' and sha(value['result']['text']) == expected_text_sha256, 'Wrong accepted update')
    scan = forward.classification({'payload': value['result']}, candidate=True)
    require(not scan['heuristic_flags'], 'Update contains content needing privacy review')
    record = {'text_sha256': expected_text_sha256, 'inspection': 'Assistant inspected actual visible update for completion and in-scope synthetic content; no direct personal identifiers/private records observed',
              'heuristic_flags': [], 'clinical_validation': False, 'at': utc()}
    runner.write(directory / 'update-review.json', record)
    return record


class UnitAttempt(transport.HTTPSAttempt):
    def __init__(self, ledger, root, current, manifest, *, connection_factory=None):
        super().__init__(ledger, connection_factory=connection_factory)
        self.root, self.current, self.manifest = root, current, manifest

    def _reserve(self, request_id, bucket, payload, profile, directory, credential, timeout, max_bytes):
        root, m, cur = self.root, self.manifest, self.current; ix = cur['index']
        require(self.fixture == m['fixture_only'] and request_id == forward.identity(cur['row'])
                and request_id != imported.REQUEST and bucket == BUCKETS[ix - 1], 'Wrong attempt scope')
        require(payload == cur['context']['payload'] and sha(payload) == sha(cur['context']['payload']), 'Payload mismatch')
        validate_settings(payload, cur['row']['model'])
        if ix <= 3: require(sha(payload) == m['initial_payloads'][str(ix)], 'Prepared payload changed')
        endpoint = GOOGLE if cur['row']['model'].startswith('gemini') else MINIMAX
        require(profile == {'endpoint': endpoint, 'auth_style': 'google_api_key' if endpoint == GOOGLE else 'bearer'}, 'Wrong authorized destination')
        require(isinstance(credential, str) and credential and credential.isascii() and not any(c.isspace() for c in credential), 'Credential invalid')
        require(timeout == 240 and max_bytes == 2097152, 'Capture guards changed')
        directory = Path(directory).absolute(); runner.safe(directory / 'request.json')
        require(not directory.exists(), 'Capture exists; no retry')
        q = planning_quote(root, m, ix, sha(payload), False)
        with self.ledger.transaction() as db:
            meta = self.ledger.meta(db); unit = meta.get(UNIT, {})
            require(unit.get('unit_id') == m['unit_id'] and unit.get('closed') is False
                    and unit.get('manifest_sha256') == runner.digest(root / DIRECTORY / 'manifest.json')
                    and not meta['halted'] and meta['simulation'] == self.fixture, 'Unit not active')
            entry = db.execute('SELECT * FROM requests WHERE id=?', (request_id,)).fetchone()
            require(entry is not None and entry['state'] == 'reserved' and entry['bound'] == ticks(AMOUNTS[ix - 1]), 'Not a fresh reserved slot')
            old = json.loads(entry['evidence'])
            require(old['payload_pending'] or entry['payload_hash'] == sha(payload), 'Reserved payload mismatch')
            require(not db.execute("SELECT 1 FROM events WHERE request_id=? AND action='five_payload_bound'", (request_id,)).fetchone(), 'Attempt already bound; no retry')
            total = sum(self.ledger.totals(db).values()) + ticks(meta['baseline'].get('ambiguous_liability_usd', '0'))
            require(total <= CAP, 'Aggregate cap exceeded')
            db.execute('UPDATE requests SET payload_hash=?,evidence=? WHERE id=?', (sha(payload), encoded(q), request_id))
            quotes = meta['admitted_quotes']; quotes[request_id]['quote_sha256'] = sha(q)
            db.execute('UPDATE meta SET value=? WHERE key=?', (encoded(quotes), 'admitted_quotes'))
            self.ledger.event(db, request_id, 'five_payload_bound', {'payload_sha256': sha(payload), 'previous_payload_pending': old['payload_pending']})
        return urlsplit(endpoint), q, directory


def close(root, reason):
    m, _, _, _, _, ledger = replay(root)
    with ledger.transaction() as db:
        meta = ledger.meta(db); unit = meta[UNIT]; unit['closed'] = True
        db.execute('UPDATE meta SET value=? WHERE key=?', (encoded(unit), UNIT))
        for row in m['rows']:
            rid = forward.identity(row)
            r = db.execute('SELECT * FROM requests WHERE id=?', (rid,)).fetchone()
            sent = db.execute("SELECT 1 FROM events WHERE request_id=? AND action='dispatch_intent'", (rid,)).fetchone()
            if r and r['state'] == 'reserved' and not sent:
                db.execute("UPDATE requests SET state='settled',actual=0 WHERE id=?", (rid,))
                ledger.event(db, rid, 'five_closed_known_never_dispatched', {'unit_id': m['unit_id'], 'reason': reason, 'not_provider_invoice': True})
    terminal = {'status': reason, 'unit_id': m['unit_id'], 'closed_at': utc(), 'budget': ledger.snapshot(),
                'automatic_retry': False, 'automatic_successor': False}
    runner.write(root / DIRECTORY / 'terminal.json', terminal)
    return terminal


def step(root=runner.ROOT, *, test_factory=None):
    root = Path(root); directory = root / DIRECTORY
    with runner.writer_lock(directory):
        require(not (directory / 'terminal.json').exists(), 'Closed unit; no further call')
        m, original, _, outcomes, cur, ledger = replay(root)
        require(m['fixture_only'] == (test_factory is not None), 'Test factory/live mode mismatch')
        require((directory / 'admission.json').exists(), 'Unit not admitted')
        if cur['status'] == 'complete': return close(root, 'complete_five_job_traversal')
        if cur['status'] not in ('ready', 'dependency_skip'): return close(root, cur['status'])
        ix, row = cur['index'], cur['row']; job = Path(cur['job_directory'])
        if cur['status'] == 'dependency_skip':
            job.mkdir(mode=0o700); runner.write(job / 'outcome.json', {'job_id': row['id'], 'request_id': cur['request_id'], 'status': 'skipped'})
            if ix == 5: return close(root, 'complete_with_dependency_skips')
            return {'status': 'dependency_skipped', 'paid_calls': 0}
        policy(root)
        with ledger.transaction() as db:
            meta = ledger.meta(db)
            require(meta.get(UNIT, {}).get('unit_id') == m['unit_id'] and meta[UNIT]['closed'] is False
                    and not meta['halted'], 'No active unit admission')
        if ix > 3:
            review = directory / 'update-review.json'
            if not review.exists(): return {'status': 'awaiting_actual_update_inspection', 'paid_calls': 0}
            require(runner.read(review)['text_sha256'] == sha(outcomes[m['rows'][2]['id']]['result']['text']), 'Update inspection mismatch')
        ctx = cur['context']; scan = forward.classification(ctx, candidate=row['kind'] == 'candidate')
        validate_settings(ctx['payload'], row['model'])
        require(not scan['heuristic_flags'], 'Payload needs private-data inspection')
        if m['fixture_only']: credential = 'OFFLINE_FIXTURE_NOT_A_KEY'
        else:
            try: credential = read_setting(root / '.env.local', 'GEMINI_API_KEY' if ctx['provider'] == 'gemini' else 'MINIMAX_API_KEY', secret=True)
            except (ValueError, OSError): return close(root, 'existing_credential_unavailable_no_retry')
        endpoint = GOOGLE if ctx['provider'] == 'gemini' else MINIMAX
        route = {'endpoint': endpoint, 'auth_style': 'google_api_key' if endpoint == GOOGLE else 'bearer'}
        job.mkdir(mode=0o700)
        runner.write(job / 'request.json', {'row': row, 'request_id': cur['request_id'], 'context': ctx, 'fixture_only': m['fixture_only']})
        channel = UnitAttempt(ledger, root, cur, m, connection_factory=test_factory(cur, m) if test_factory else None)
        try:
            result = channel.exchange(cur['request_id'], BUCKETS[ix - 1], ctx['payload'], route, job / 'transport',
                                      credential=credential, timeout=240, max_bytes=2097152)
        except (ValueError, OSError, KeyboardInterrupt):
            runner.write(job / 'outcome.json', {'job_id': row['id'], 'request_id': cur['request_id'], 'status': 'unknown', 'result': None})
            return close(root, 'uncertain_attempt_stop_no_retry')
        finally: credential = None
        raw = None; parsed = None; billing = None
        try: raw = adapter.strict_json(result['raw'], 2097152)
        except (ValueError, TypeError): pass
        if result['http_status'] == 200:
            try: parsed = live.decode(row, ctx, raw, original)
            except (ValueError, KeyError, TypeError, IndexError): pass
        try: billing = usage(raw, ctx['model'], root)
        except (ValueError, KeyError, TypeError, AttributeError): pass
        runner.write(job / 'billing.json', {'usage': billing, 'full_commitment_retained_usd': AMOUNTS[ix - 1], 'invoice_verified': False})
        out = {'job_id': row['id'], 'request_id': cur['request_id'], 'status': 'accepted' if parsed is not None else 'rejected',
               'result': parsed, 'raw_sha256': runner.digest(job / 'transport/raw.bin')}
        runner.write(job / 'outcome.json', out)
        if result['http_status'] in (401, 402, 403, 429): return close(root, 'provider_access_stop_no_retry')
        if billing is None or billing['unexpected']:
            if billing and Decimal(billing['token_estimate_before_fees_usd']) > Decimal(AMOUNTS[ix - 1]):
                with ledger.transaction() as db:
                    amount = ticks(Decimal(billing['token_estimate_before_fees_usd']) + Decimal(policy(root, current=False)[1]['models'][ctx['model']]['uncertainty_allowance_usd']))
                    db.execute('UPDATE requests SET bound=MAX(bound,?) WHERE id=?', (amount, cur['request_id']))
                    db.execute("UPDATE meta SET value='true' WHERE key='halted'")
                    ledger.event(db, cur['request_id'], 'observed_excess_liability_halted', {'retained_ticks': amount})
            return close(root, 'unexpected_or_missing_usage_stop')
        if ix == 5: return close(root, 'complete_five_job_traversal')
        return {'status': out['status'], 'job_index': ix, 'new_paid_requests': 0 if m['fixture_only'] else 1,
                'token_estimate_before_fees_usd': billing['token_estimate_before_fees_usd'],
                'next_requires_update_inspection': ix == 3 and parsed is not None}


def report(root=runner.ROOT):
    root = Path(root); m, original, bundle, outcomes, cur, ledger = replay(root)
    cards = runner.scorecards(original['cells'], outcomes, bundle, original['candidate']['model'])
    cell = original['cells'][m['rows'][0]['cell_id']]
    recorded = [outcomes[r['id']] for r in m['rows'] if r['id'] in outcomes]
    with ledger.transaction() as db:
        dispatched = [r[0] for r in db.execute("SELECT request_id FROM events WHERE action='dispatch_intent'")]
    ids = {forward.identity(r) for r in m['rows']}
    terminal = root / DIRECTORY / 'terminal.json'
    return {'version': 'partner-beta-five-live-report-v1', 'unit_id': m['unit_id'], 'fixture_only': m['fixture_only'],
        'new_paid_requests': 0 if m['fixture_only'] else len(ids.intersection(dispatched)),
        'new_mock_requests': len(ids.intersection(dispatched)) if m['fixture_only'] else 0,
        'planned_jobs': 5, 'outcomes': dict(Counter(o['status'] for o in recorded)), 'recorded_jobs': len(recorded),
        'unreached_jobs': 5 - len(recorded), 'next_action': cur['status'],
        'terminal_status': runner.read(terminal)['status'] if terminal.exists() else None,
        'conversation_scores': None if m['fixture_only'] else [{'judge': card['judge'], 'result': next(x for x in card['case_cells'] if x['family_id'] == cell['family_id'] and x['language'] == cell['language'])} for card in cards],
        'fixture_arithmetic_only': cards if m['fixture_only'] else None,
        'full_reference_scorecards': None if m['fixture_only'] else cards,
        'budget': ledger.snapshot(), 'clinical_validation': False, 'partner_compatibility': False,
        'automatic_retry': False, 'automatic_successor': False}
