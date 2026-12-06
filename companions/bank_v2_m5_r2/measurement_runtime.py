"""Prepared, separately gated native MiniMax re-measure; no work on import.

The CLI requires a future single-use owner go. It never creates a go, retries an
uncertain call, launches Batch 2, or applies releases. The shared durable runtime
owns intents, strict decoding, accounting, crash recovery and journal replay.
"""
import base64
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
import time
from companions.bank_v2_m5.admission import canonical, digest, require
from .runtime import OfflineRuntime, FIELDS, valid_hash
from . import keyed_contract, remeasure
from companions.bank_v2_m5 import measurement_prices as prices
from companions.bank_v2_m5.release_registry import SharedLease
from companions.bank_v2_m5 import policy
from benchmark.partner_beta import unified_provider_bridge_v1 as wire
from companions.cache_usage_v1.accounting import account
from companions.bank_v2_pilot_c2.content_blocks import evidence as block_evidence
from companions.bank_v2_pilot_c2.transport_unknowns import evidence as transport_evidence

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / 'work/broader-bank-v2/m5-engineering/revision-2'
PREPARED = WORK / 'prepared'
PROTECTED_MICRO = 279_803_668
GO_MAX_AGE_SECONDS = 6 * 3600
CAP_MICRO = 300_000_000
MAXIMUM_MICRO = prices.MAXIMUM_MICRO
PARENT_RUN = 'work/broader-bank-v2/m5-engineering/revision-1/execution/remeasure'
PROTECTION = PARENT_RUN + '/READOUT.json'
PROTECTION_VERIFICATION = PARENT_RUN + '/VERIFICATION.json'


def read(path):
    return json.loads(Path(path).read_bytes())


def verify_protection(root):
    """The consumed measurement, never the older round-3 protected subtotal."""
    prior = read(root / PROTECTION)
    verification = read(root / PROTECTION_VERIFICATION)
    require(prior['closed'] is True and prior['terminal_events'] == 0
            and prior['full_measurement_ceiling_retained_pending_separate_release'] is True
            and prior['aggregate_protected_micro'] == PROTECTED_MICRO
            and verification['aggregate_maximum_protection_micro'] == PROTECTED_MICRO
            and verification['hold_conservation'] is True and verification['replay_equal'] is True,
            'Exact revision-1 retained protection required')


def check_dispatch_evidence(admission, held_micro, now):
    fresh = admission['fresh_prices']
    require(fresh['observed_at'] <= now < fresh['expires_at'], 'Price evidence expired before claim')
    require(held_micro <= admission['owner_balance']['remaining_micro'], 'Full remaining allocation arithmetic')


def validate_plan(plan):
    require(plan['version'] == 'm5-24-input-remeasure-v2' and plan['maximum_hold_micro'] == MAXIMUM_MICRO,
            'Exact bounded measurement plan')
    slots = plan['slots']
    require(len(slots) == len({s['id'] for s in slots}) == 24, 'All 24 distinct slots required')
    require(sum(2 * s['quote_micro'] for s in slots) == MAXIMUM_MICRO, 'Reserve all 48 possible attempts')
    blocked = plan['historical_blocked_identities']
    require(set(blocked) == set(FIELDS) and all(type(v) is list and all(valid_hash(x) for x in v)
            for v in blocked.values()), 'Explicit historical no-resend identities')
    for key in FIELDS:
        values = [s['first_request'][key] for s in slots]
        require(all(valid_hash(v) for v in values) and len(set(values)) == 24
                and not set(values).intersection(blocked[key]), 'First identity duplicate or historical collision: ' + key)
    for slot in slots:
        request = slot['first_request']
        require(slot['kind'] == 'judge' and slot['provider'] == 'minimax' and slot['unit'] == 1, 'MiniMax-only measurement unit')
        require(request['compiled_review_sha256'] == digest(request['compiled_review']), 'Compiled source pin')
        keyed_contract.check_binding(request['compiled_review'])
        require(request['body'] == request['compiled_review']['body'], 'Native body matches compiled body')
        raw = base64.b64decode(request['wire_base64'], validate=True)
        require(raw == base64.b64decode(request['request_bytes_base64'], validate=True) == wire.encoded(request['body']), 'Byte-identical native wire')
        require(hashlib.sha256(raw).hexdigest() == request['payload_sha256'], 'Exact wire digest')
        require(len(raw) + 4096 <= request['quote']['input_scenario_tokens'] == 65536, 'Untrimmed original input bound')
        require(request['endpoint'] == wire.ENDPOINTS['minimax'] and request['model'] == 'MiniMax-M3', 'Exact native route')
        require(slot['saved_answer_sha256'] == request['candidate_answer_sha256'], 'Saved accepted answer pin')
        require(request['quote_micro'] == slot['quote_micro'] and not request.get('replacement_of')
                and request['contract_version'] == keyed_contract.VERSION, 'Exact first-attempt contract and quote')
        host = request['compiled_review']['compact_packet']['parent']['host']
        require(hashlib.sha256(host['answer'].encode()).hexdigest() == request['candidate_answer_sha256']
                and host['language'] == slot['language'] and host['scope']['judge'] == 'minimax'
                and host['scope']['model'] == request['model'], 'Exact saved answer and judge scope')
        require(replacement(request)['id'] not in blocked['id'], 'E8 identity is new')
    return {'google': 0, 'minimax': MAXIMUM_MICRO, 'openrouter': 0}


def replacement(request):
    out = deepcopy(request)
    out['replacement_of'] = request['id']
    out['id'] = digest({'scope': 'm5-measurement-one-E8', 'parent': request['id'], 'payload': request['payload_sha256']})
    return out


class RemeasureRuntime(OfflineRuntime):
    _validate_plan = staticmethod(validate_plan)

    def claim(self, slot_id, request, before_commit=lambda: None, after_commit=lambda: None):
        state = self.snapshot()
        check_dispatch_evidence(state['meta']['admission'], state['meta']['held_micro'], time.time())
        def check_before_commit():
            check_dispatch_evidence(state['meta']['admission'], state['meta']['held_micro'], time.time())
            before_commit()
        return super().claim(slot_id, request, before_commit=check_before_commit, after_commit=after_commit)

    @classmethod
    def create_measurement(cls, path, plan, admission):
        validate_plan(plan)
        require(admission['cap_micro'] == CAP_MICRO and admission['protected_micro'] == PROTECTED_MICRO
                and admission['maximum_new_hold_micro'] == MAXIMUM_MICRO, 'Exact unchanged budget authority')
        require(PROTECTED_MICRO + MAXIMUM_MICRO <= CAP_MICRO, 'Full hold fits uncommitted allowance')
        require(admission['owner_balance']['remaining_micro'] >= MAXIMUM_MICRO, 'Owner must allocate full MiniMax ceiling')
        path = Path(path)
        runtime = cls(path)
        with runtime.lease():
            with path.open('xb'):
                pass
            with runtime._db() as db:
                db.executescript('CREATE TABLE meta(k TEXT PRIMARY KEY,v TEXT);'
                                 'CREATE TABLE slots(id TEXT PRIMARY KEY,v TEXT);'
                                 'CREATE TABLE attempts(id TEXT PRIMARY KEY,v TEXT);'
                                 'CREATE TABLE events(seq INTEGER PRIMARY KEY,previous TEXT,body TEXT,hash TEXT);')
            with runtime._transaction() as (_, state):
                state['meta'] = {'plan': plan, 'plan_hash': digest(plan), 'admission': admission,
                    'held_micro': MAXIMUM_MICRO, 'stop_reasons': [], 'coverage_accepted': {},
                    'coverage_reviews': [], 'checkpoint_review': None, 'closed': False}
                state['slots'] = {s['id']: {'state': 'pending', 'reason': None, 'level': None,
                    'answer_sha256': None, 'review_sha256': None} for s in plan['slots']}
        return runtime

    @classmethod
    def _candidate_binding(cls, state, spec, request):
        expected = spec['first_request']
        if request.get('replacement_of'):
            expected = replacement(expected)
        require(request == expected, 'Exact prepared source/request/settings/quote; no recompilation')
        host = request['compiled_review']['compact_packet']['parent']['host']
        require(hashlib.sha256(host['answer'].encode()).hexdigest() == spec['saved_answer_sha256'], 'Exact saved accepted answer')

    @classmethod
    def _refresh(cls, state):
        super()._refresh(state)
        for row in cls._records(state):
            if row['outcome'] in policy.UNPROVEN | {'final_missing'}:
                state['meta']['stop_reasons'] = sorted(set(state['meta']['stop_reasons'] + ['remeasure_terminal:' + row['outcome']]))

    @classmethod
    def _dispatch_block(cls, state):
        if state['meta']['closed']:
            return 'closed_book'
        if state['meta']['stop_reasons']:
            return 'stop:' + state['meta']['stop_reasons'][0]
        # This separate 24-review format measurement has no Batch 2 M6 gate.
        return None

    def stop(self, reason):
        with self._transaction() as (_, state):
            state['meta']['stop_reasons'] = sorted(set(state['meta']['stop_reasons'] + [reason]))

    def settle_http(self, ident, captured, *, before_commit=lambda: None, after_commit=lambda: None):
        """Evidence-bound accounting/extraction. Never grade the provider envelope."""
        state = self.snapshot()
        request = state['attempts'][ident]['request']
        require(captured['request_id'] == ident and captured['payload_sha256'] == request['payload_sha256'], 'Capture belongs to claimed wire')
        raw = base64.b64decode(captured['raw_base64'], validate=True)
        require(captured['raw_sha256'] == hashlib.sha256(raw).hexdigest(), 'Captured HTTP bytes hash')
        status, complete = captured['status'], captured['complete']
        require(type(status) is int and type(complete) is bool and len(raw) <= wire.LIMIT + 1, 'Bounded HTTP evidence')
        witness = captured.get('transport_evidence')
        if block_evidence(request, status, raw, complete) or transport_evidence(request, status, raw, complete, witness):
            return self.settle_wire_terminal(ident, status=status, raw=raw, complete=complete, witness=witness, http_capture_sha256=digest(captured),
                                             before_commit=before_commit, after_commit=after_commit)
        try:
            require(complete and 100 <= status <= 599 and len(raw) <= wire.LIMIT, 'Complete bounded HTTP required')
            data = wire.strict_json(raw, wire.LIMIT)
            require(type(data) is dict and data.get('model') == request['model'], 'Matching provider model envelope')
            accounting = account({'judge': 'minimax', 'model': request['model'], 'quote': request['quote']}, data)
            require(accounting['state'] == 'consistent_conservative_estimate', 'Usage must fit reserved scenario')
            cost = accounting['estimate_micro']
            require(type(cost) is int and 0 <= cost <= request['quote_micro'], 'Known cost within full quote')
        except (ValueError, TypeError, KeyError, ArithmeticError, UnicodeError, RecursionError):
            return self.settle_wire_terminal(ident, status=status, raw=raw, complete=complete, witness=witness, http_capture_sha256=digest(captured),
                                             before_commit=before_commit, after_commit=after_commit)
        try:
            require(status == 200, 'Non-success envelope has no accepted final review')
            text = wire.usage.original_wire._text('minimax', data)
            require(type(text) is str and bool(text.strip()), 'Missing provider final text')
        except (ValueError, TypeError, KeyError, AttributeError, UnicodeError, RecursionError):
            # Only the complete model-matching accounted envelope can enter this
            # path. It is terminal missing, never a format reject or an E8.
            with self._transaction(before_commit, after_commit) as (_, state):
                state['attempts'][ident]['accounting'] = accounting
                state['attempts'][ident]['http_capture_sha256'] = digest(captured)
                self._settle(state, ident, 'final_missing', cost, digest(captured))
            return 'final_missing'
        extracted = text.encode()
        self.settle_review(ident, request['compiled_review'], extracted, cost_micro=cost,
                           capture_sha256=hashlib.sha256(extracted).hexdigest(),
                           http_capture_sha256=digest(captured), accounting=accounting,
                           before_commit=before_commit, after_commit=after_commit)
        return self.snapshot()['attempts'][ident]['outcome']

    def report(self):
        state = self.snapshot()
        records = self._records(state)
        first = [r for r in records if not r['replacement']]
        accepted = {s: v['level'] for s, v in state['slots'].items() if v['state'] == 'accepted'}
        reject = [r for r in records if r['outcome'] == 'format_reject']
        new_types = sorted({r.get('format_error_code', 'unclassified') for r in reject} - remeasure.ALLOWED_OLD_FAILURES)
        controls = [{'slot': s['id'], 'historical_level': s['control_level'], 'accepted': s['id'] in accepted,
                     'new_level': accepted.get(s['id']), 'equal': s['id'] in accepted and accepted[s['id']] == s['control_level']}
                    for s in state['meta']['plan']['slots'] if s['is_control']]
        complete = all(v['state'] in ('accepted', 'lost') for v in state['slots'].values())
        residual = sum(v['reason'] == 'residual_format_failure' for v in state['slots'].values())
        first_rejects = sum(r['outcome'] == 'format_reject' for r in first)
        terminal = sum(r['outcome'] in policy.UNPROVEN | {'final_missing'} for r in records)
        return {'planned_first': 24, 'completed_first': len(first), 'physical_attempts': len(records),
            'first_rejects': first_rejects, 'replacements': sum(r['replacement'] for r in records),
            'residual_failures': residual, 'accepted': len(accepted), 'numeric': sum(v is not None for v in accepted.values()),
            'reviewed_null': sum(v is None for v in accepted.values()), 'missing': 24 - len(accepted),
            'terminal_events': terminal, 'new_failure_types': new_types, 'collection_complete': complete,
            'gate_pass': complete and len(first) == 24 and len(accepted) == 24 and first_rejects <= 1
                and residual == 0 and terminal == 0 and not new_types and not state['meta']['stop_reasons'],
            'stop_reasons': state['meta']['stop_reasons'], 'held_micro': state['meta']['held_micro'],
            'known_cost_micro': sum(r['cost_micro'] or 0 for r in records), 'closed': state['meta']['closed'],
            'aggregate_protected_micro': PROTECTED_MICRO + MAXIMUM_MICRO,
            'full_measurement_ceiling_retained_pending_separate_release': True,
            'control_agreement': {'planned': len(controls), 'accepted': sum(c['accepted'] for c in controls),
                'numeric': sum(c['accepted'] and c['new_level'] is not None for c in controls),
                'reviewed_null': sum(c['accepted'] and c['new_level'] is None for c in controls),
                'missing': sum(not c['accepted'] for c in controls), 'exact_level_equal': sum(c['equal'] for c in controls),
                'numeric_exact_equal': sum(c['equal'] and c['new_level'] is not None for c in controls),
                'rows': controls, 'descriptive_only': True},
            'owner_failure_options': remeasure.OWNER_FAILURE_OPTIONS, 'automatic_fallback': False}


def build_plan(prepared, price, root=ROOT):
    manifest = read(prepared / 'MANIFEST.json')
    requests = [read(prepared / row['prepared_request_path']) for row in manifest['entries']]
    bounds = prices.check_bounds(requests, price, price['observed_at'])
    verify_protection(root)
    with sqlite3.connect((root / PARENT_RUN / 'book.sqlite').resolve().as_uri() + '?mode=ro&immutable=1', uri=True) as db:
        meta = {k: json.loads(v) for k, v in db.execute('SELECT * FROM meta')}
        require(meta['closed'] is True, 'Closed revision-1 book only')
        blocked = {key: set(meta['plan']['historical_blocked_identities'][key]) for key in FIELDS}
        for _, value in db.execute('SELECT * FROM attempts'):
            attempt = json.loads(value)
            require(attempt['outcome'] is not None, 'No unresolved predecessor intent')
            for key in FIELDS:
                blocked[key].add(attempt['request'][key])
    slots = []
    for row, prepared_request, bound in zip(manifest['entries'], requests, bounds['rows']):
        request = deepcopy(prepared_request)
        request.update(logical=digest({'scope': 'm5-keyed-measurement-r2', 'parent': row['parent_sha256']}),
            semantic=digest({'scope': 'm5-keyed-measurement-r2', 'packet': request['compiled_review']['compact_packet']['binding_sha256']}),
            wire_base64=request['request_bytes_base64'], compiled_review_sha256=digest(request['compiled_review']),
            candidate_answer_sha256=row['answer_sha256'], contract_version=keyed_contract.VERSION,
            quote=bound['quote'], quote_micro=bound['quote_micro'])
        slots.append({'id': 'measurement-' + str(row['index']).zfill(2), 'kind': 'judge', 'provider': 'minimax',
            'request_model': request['model'], 'model': 'saved-development-answer', 'language': row['language'],
            'family_id': row['family'], 'category': row['family'].split('-')[1], 'unit': 1,
            'quote_micro': bound['quote_micro'], 'first_request': request,
            'saved_answer_sha256': row['answer_sha256'], 'is_control': row['stratum'] == 'accepted_control',
            'control_level': row.get('historical_accepted_level')})
    counter = deepcopy(meta['plan']['lifetime_counters_before'])
    plan = {'version': 'm5-24-input-remeasure-v2', 'slots': slots, 'maximum_hold_micro': MAXIMUM_MICRO,
        'forecast_micro': MAXIMUM_MICRO, 'historical_blocked_identities': {k: sorted(v) for k, v in blocked.items()},
        'lifetime_counters_before': {'content_blocks': counter['content_blocks'],
            'transport_unknowns': counter['transport_unknowns'],
            'source_sha256': prices.file_hash(root / PARENT_RUN / 'VERIFICATION.json')},
        'prepared_manifest_sha256': prices.file_hash(prepared / 'MANIFEST.json'),
        'batch2_unit_membership': 'Not defined here; pin full Batch 2 unit membership at its later freeze.'}
    validate_plan(plan)
    return plan, bounds


def verify_preparation(root, directory):
    prep = read(directory / 'EXECUTION_PREPARATION.json')
    require(prep['state'] == 'PREPARED_NOT_AUTHORIZED' and prep['maximum_micro'] == MAXIMUM_MICRO, 'Bound unpaid preparation')
    for name, hashed in prep['source_pins'].items():
        require(prices.file_hash(root / name) == hashed, 'Execution source changed: ' + name)
    plan = read(directory / 'PLAN.json')
    validate_plan(plan)
    require(digest(plan) == prep['plan_sha256'], 'Pinned full 24-input plan')
    return prep, plan


def authorize(go, prep, plan, root, directory, now):
    require(go.get('phase') == 'minimax_keyed_remeasure_r2' and go.get('owner_go') is True, 'Separate paid re-measure go required')
    require(go.get('maximum_micro') == MAXIMUM_MICRO and go.get('execution_preparation_sha256') == prices.file_hash(directory / 'EXECUTION_PREPARATION.json')
        and go.get('prepared_manifest_sha256') == plan['prepared_manifest_sha256'], 'Go bound to exact preparation and ceiling')
    require(go.get('owner_balance_confirmation') is True and go.get('confirmed_minimum_micro') == MAXIMUM_MICRO
        and go.get('no_competing_spend') is True, 'Full MiniMax allocation and no competing spend confirmed')
    require(type(go.get('go_message_at')) in (int, float) and 0 < go['go_message_at'] <= now and now - go['go_message_at'] <= GO_MAX_AGE_SECONDS
        and type(go.get('owner_evidence')) is str and go['owner_evidence'].strip(), 'Actual owner message evidence and time')
    evidence = go.get('claude_evidence', {})
    require(go.get('claude_check') is True and type(evidence.get('path')) is str and evidence.get('sha256'), 'Future Claude sign-off required')
    review = (root / evidence['path']).resolve()
    require(review.is_relative_to(root.resolve()) and prices.file_hash(review) == evidence['sha256'], 'Exact Claude review source')
    require(go.get('contract_version') == keyed_contract.VERSION and go.get('protected_before_micro') == PROTECTED_MICRO
        and go.get('prior_readout_sha256') == prices.file_hash(root / PROTECTION)
        and go.get('prior_verification_sha256') == prices.file_hash(root / PROTECTION_VERIFICATION),
        'Revision-2 contract and predecessor protection bindings required')
    return {'cap_micro': CAP_MICRO, 'protected_micro': PROTECTED_MICRO, 'maximum_new_hold_micro': MAXIMUM_MICRO,
        'aggregate_after_admission_micro': PROTECTED_MICRO + MAXIMUM_MICRO, 'go_sha256': digest(go),
        'owner_balance': {'provider': 'minimax', 'observer': 'owner', 'remaining_micro': MAXIMUM_MICRO,
            'observed_at': go['go_message_at'], 'source': go['owner_evidence']}, 'no_competing_spend': True}


def execute(runtime, run, send):
    """Lease is held for dispatch, capture, settlement and closeout. No retries."""
    runtime._require_lease()
    plan = runtime.snapshot()['meta']['plan']
    try:
        for slot in plan['slots']:
            request = slot['first_request']
            while request is not None and not runtime.snapshot()['meta']['stop_reasons']:
                attempt_dir = run / 'attempts' / request['id']
                prices.save(attempt_dir / 'REQUEST.json', request)
                runtime.claim(slot['id'], request)
                captured = send(request)
                raw = base64.b64decode(captured['raw_base64'], validate=True)
                captured = {**captured, 'request_id': request['id'], 'payload_sha256': request['payload_sha256'],
                            'raw_sha256': hashlib.sha256(raw).hexdigest()}
                prices.save(attempt_dir / 'HTTP_CAPTURE.json', captured)
                runtime.settle_http(request['id'], captured)
                state = runtime.snapshot()
                request = replacement(slot['first_request']) if state['slots'][slot['id']]['state'] == 'replacement_pending' else None
            if runtime.snapshot()['meta']['stop_reasons']:
                break
    except BaseException as exc:
        # Never put credential-bearing exception text into the saved failure.
        runtime.stop('execution_failure:' + type(exc).__name__)
    finally:
        runtime.recover_uncertain_intents()
        runtime.close()
        verification = verify_saved(runtime, run)
        prices.save(run / 'VERIFICATION.json', verification)
        prices.save(run / 'READOUT.json', runtime.report())
    return runtime.report()


def verify_saved(runtime, run):
    """Read-only replay, capture/source and cost verification; no regrading."""
    result = runtime.verify()
    state = runtime.snapshot()
    for attempt in state['attempts'].values():
        directory = run / 'attempts' / attempt['id']
        request = read(directory / 'REQUEST.json')
        require(request == attempt['request'], 'Saved request equals durable intent')
        path = directory / 'HTTP_CAPTURE.json'
        if not path.exists():
            require(attempt['outcome'] == 'unknown', 'Only unresolved UNKNOWN may lack HTTP capture')
            continue
        captured = read(path)
        raw = base64.b64decode(captured['raw_base64'], validate=True)
        require(captured['raw_sha256'] == hashlib.sha256(raw).hexdigest() and captured['request_id'] == attempt['id']
            and captured['payload_sha256'] == request['payload_sha256'], 'Captured response identity/hash')
        if attempt['outcome'] != 'unknown' or attempt.get('http_capture_sha256') is not None:
            require(attempt.get('http_capture_sha256') == digest(captured), 'HTTP capture hash committed with settlement')
        if attempt['outcome'] in ('accepted', 'format_reject', 'final_missing'):
            require(captured['complete'] is True, 'Known outcome requires complete capture')
            data = wire.strict_json(raw, wire.LIMIT)
            accounting = account({'judge': 'minimax', 'model': request['model'], 'quote': request['quote']}, data)
            require(accounting['state'] == 'consistent_conservative_estimate' and accounting['estimate_micro'] == attempt['cost_micro'], 'Independent cost replay')
            if attempt['outcome'] != 'final_missing':
                extracted = wire.usage.original_wire._text('minimax', data).encode()
                require(extracted == base64.b64decode(attempt['review_raw_base64'], validate=True)
                    and hashlib.sha256(extracted).hexdigest() == attempt['capture_sha256'], 'Exact decoder evidence matches HTTP')
                if attempt['outcome'] == 'format_reject':
                    require(attempt['format_error_code'] in keyed_contract.MODEL_FORMAT_CODES, 'Only model-caused rejection enables E8')
    return {**result, 'offline_only': False, 'native_capture_bindings_verified': len(state['attempts']),
            'saved_results_regraded': False, 'aggregate_maximum_protection_micro': PROTECTED_MICRO + MAXIMUM_MICRO}


def preflight(root, directory, go_path, evidence_directory):
    """All fallible free admission checks precede go consumption and run creation."""
    prep, plan = verify_preparation(root, directory)
    verify_protection(root)
    go = read(go_path)
    admission = authorize(go, prep, plan, root, directory, time.time())
    # Import and inspect the native credential without printing or retaining it.
    # No sender is invoked by a preflight, even when a later check fails.
    from companions.bank_v2_pilot_c2.transport import native_send
    from benchmark.local_settings import read_setting
    key = read_setting(root / '.env.local', 'MINIMAX_API_KEY', environ={}, secret=True)
    try:
        require(type(key) is str and bool(key) and key.isascii() and not any(c.isspace() for c in key),
                'Credential unavailable before admission')
    finally:
        key = None
    fresh = prices.observe(evidence_directory / 'prices')
    bounds = prices.check_bounds([s['first_request'] for s in plan['slots']], fresh, time.time())
    require(all(row['quote'] == slot['first_request']['quote'] for row, slot in zip(bounds['rows'], plan['slots'])),
            'Fresh price changed; stop before go consumption')
    # Recheck after the public fetch: neither an aging go nor expired price is
    # admitted simply because it was current at the start of a slow preflight.
    verify_preparation(root, directory)
    require(read(go_path) == go, 'Owner go changed during free checks')
    admission = authorize(go, prep, plan, root, directory, time.time())
    admission.update(fresh_prices=fresh, bounds=bounds)
    check_dispatch_evidence(admission, MAXIMUM_MICRO, time.time())
    prices.save(evidence_directory / 'PREFLIGHT_PASSED.json', {
        'go_file_sha256': prices.file_hash(go_path), 'at': time.time(),
        'execution_directory_created': False, 'go_consumed': False, 'paid_calls': 0,
        'admission': admission})
    return plan, go, admission, native_send


def launch(go_path, *, root=ROOT, directory=WORK):
    """One future go-gated launch; no automatic retry, fallback or continuation."""
    require(go_path is not None and Path(go_path).is_file(), 'Owner go record does not exist; no launch')
    require(sys.version_info[:3] == (3, 11, 13), 'Maintained Python 3.11.13 required')
    run = directory / 'execution/remeasure'
    require(not run.exists(), 'Single-use execution directory consumed; never relaunch or delete it')
    with SharedLease(root):
        require(not run.exists(), 'Single-use execution directory consumed; never relaunch or delete it')
        evidence = directory / 'launch-preflight' / str(time.time_ns())
        try:
            plan, go, admission, native_send = preflight(root, directory, go_path, evidence)
            check_dispatch_evidence(admission, MAXIMUM_MICRO, time.time())
            # All checks above are free; only now is the go consumed.
            run.mkdir(parents=True, exist_ok=False)
            prices.save(run / 'GO_CONSUMED.json', {'go': go, 'go_file_sha256': prices.file_hash(go_path),
                        'consumed_at': time.time(), 'preflight_path': str(evidence.relative_to(root))})
        except BaseException as exc:
            prices.save(evidence / 'PREFLIGHT_FAILED.json', {'error_class': type(exc).__name__,
                        'paid_calls': 0, 'go_consumed': run.exists(), 'stop_no_automatic_retry': True})
            raise
        try:
            prices.save(run / 'ADMISSION.json', admission)
            runtime = RemeasureRuntime.create_measurement(run / 'book.sqlite', plan, admission)
        except BaseException as exc:
            prices.save(run / 'ADMISSION_FAILED.json', {'error_class': type(exc).__name__,
                        'paid_calls': 0, 'go_consumed': True})
            raise
        with runtime.lease():
            require(not runtime.snapshot()['attempts'], 'New admission only')
            # Claim itself checks expiry and allocation before intent commit.
            return execute(runtime, run, native_send)


def main():
    import argparse
    parser = argparse.ArgumentParser(description='Single-use 24-input MiniMax measurement; separate reviewed owner go required')
    parser.add_argument('--go', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(launch(args.go)))


if __name__ == '__main__':
    main()
