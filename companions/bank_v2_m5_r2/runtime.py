"""Offline-only prospective M5 orchestration, with an atomic replayable journal.

No send function, credentials, price observation, release or paid CLI is present.
Every integration test uses synthetic requests and a temporary database. Known
results enter only after the upstream strict accounting/contract validator; the
terminal exception path independently rechecks the original C2 evidence class.
"""
import base64
from contextlib import contextmanager
import copy
import hashlib
import json
from pathlib import Path
import sqlite3
from companions.bank_v2_m5.admission import BudgetPolicy, canonical, digest, require, validate_plan
from companions.bank_v2_m5 import policy
from companions.bank_v2_m5.lease import SingleWriterLease
from companions.bank_v2_pilot_c2.content_blocks import evidence as block_evidence
from companions.bank_v2_pilot_c2.transport_unknowns import evidence as transport_evidence

FIELDS = ('id', 'logical', 'semantic', 'payload_sha256')


def valid_hash(value):
    return type(value) is str and len(value) == 64 and all(c in '0123456789abcdef' for c in value)


class OfflineRuntime:
    _validate_plan = staticmethod(validate_plan)

    def __init__(self, path):
        self.path = Path(path)
        self._writer_lease = None

    @classmethod
    def create(cls, path, plan, protected_by_provider, balances):
        """Exclusive new fixture book; no overwrite/relaunch of an existing path."""
        require(plan.get('offline_only') is True, 'No paid M5 implementation is enabled')
        admission = BudgetPolicy().admit_offline_fixture(plan, protected_by_provider, balances)
        blocked = plan.get('historical_blocked_identities')
        require(type(blocked) is dict and set(blocked) == set(FIELDS) and
                all(type(v) is list and all(valid_hash(x) for x in v) for v in blocked.values()),
                'Explicit historical identity protections required')
        path = Path(path)
        with path.open('xb'):
            pass
        runtime = cls(path)
        with runtime.lease():
            with runtime._db() as db:
                db.executescript('CREATE TABLE meta(k TEXT PRIMARY KEY,v TEXT);'
                                 'CREATE TABLE slots(id TEXT PRIMARY KEY,v TEXT);'
                                 'CREATE TABLE attempts(id TEXT PRIMARY KEY,v TEXT);'
                                 'CREATE TABLE events(seq INTEGER PRIMARY KEY,previous TEXT,body TEXT,hash TEXT);')
            with runtime._transaction() as (db, state):
                state['meta'] = {'plan': plan, 'plan_hash': digest(plan), 'admission': admission,
                                 'held_micro': plan['maximum_hold_micro'], 'stop_reasons': [],
                                 'coverage_accepted': {}, 'coverage_reviews': [],
                                 'checkpoint_review': None, 'closed': False}
                state['slots'] = {s['id']: {'state': 'pending', 'reason': None, 'level': None,
                                          'answer_sha256': None, 'review_sha256': None}
                                  for s in plan['slots']}
        return runtime

    @contextmanager
    def lease(self):
        """Hold for the entire writer/dispatch/recovery lifetime, not one call."""
        require(self._writer_lease is None, 'Runtime already has a writer lease context')
        with SingleWriterLease(self.path) as held:
            self._writer_lease = held
            try:
                yield self
            finally:
                self._writer_lease = None

    def _require_lease(self):
        require(self._writer_lease is not None, 'Explicit held writer lease required')
        self._writer_lease.require_held()

    @classmethod
    def _candidate_binding(cls, state, spec, request):
        candidate = state['slots'][spec['parent_slot']]
        require(candidate['state'] == 'accepted' and request.get('candidate_answer_sha256') == candidate['answer_sha256'],
                'Judge bound to accepted candidate answer')

    @contextmanager
    def _db(self, readonly=False):
        if not readonly:
            self._require_lease()
        uri = self.path.resolve().as_uri() + '?mode=ro' if readonly else str(self.path)
        db = sqlite3.connect(uri, uri=readonly, timeout=5, isolation_level=None)
        if not readonly:
            db.execute('PRAGMA synchronous=FULL')
            db.execute('PRAGMA journal_mode=DELETE')
        try:
            yield db
        finally:
            db.close()

    @staticmethod
    def _load(db):
        return {name: {row[0]: json.loads(row[1]) for row in db.execute('SELECT * FROM '+name)}
                for name in ('meta', 'slots', 'attempts')}

    @contextmanager
    def _transaction(self, before_commit=lambda: None, after_commit=lambda: None):
        self._require_lease()
        with self._db() as db:
            db.execute('BEGIN IMMEDIATE')
            try:
                before = self._load(db)
                state = copy.deepcopy(before)
                yield db, state
                delta = {name: {k: v for k, v in state[name].items() if k not in before[name] or before[name][k] != v}
                         for name in state}
                require(all(set(before[name]) <= set(state[name]) for name in state), 'Journal cannot delete history')
                for name, rows in delta.items():
                    db.executemany('INSERT OR REPLACE INTO '+name+' VALUES(?,?)',
                                   [(k, canonical(v).decode()) for k, v in rows.items()])
                previous = db.execute('SELECT seq,hash FROM events ORDER BY seq DESC LIMIT 1').fetchone()
                seq, prior = (1, '0'*64) if previous is None else (previous[0]+1, previous[1])
                body = {'seq': seq, 'previous': prior, 'delta': delta}
                db.execute('INSERT INTO events VALUES(?,?,?,?)', (seq, prior, canonical(body).decode(), digest(body)))
                before_commit()
                db.execute('COMMIT')
            except BaseException:
                if db.in_transaction:
                    db.execute('ROLLBACK')
                raise
            after_commit()

    def snapshot(self):
        with self._db(readonly=True) as db:
            return self._load(db)

    @staticmethod
    def _records(state):
        return sorted((a for a in state['attempts'].values() if a['outcome'] is not None), key=lambda a: a['completed_order'])

    @staticmethod
    def _specs(state):
        return {s['id']: s for s in state['meta']['plan']['slots']}

    @classmethod
    def _refresh(cls, state):
        plan = state['meta']['plan']
        reasons = policy.stop_reasons(cls._records(state), plan['forecast_micro'])
        state['meta']['stop_reasons'] = sorted(set(state['meta']['stop_reasons'] + reasons))

    @classmethod
    def _dispatch_block(cls, state):
        meta = state['meta']; plan = meta['plan']
        if meta['closed']:
            return 'closed_book'
        if meta['stop_reasons']:
            return 'stop:' + meta['stop_reasons'][0]
        cov = policy.coverage(plan['slots'], state['slots'], meta['coverage_accepted'])
        if any(x['pause_required'] for x in cov.values()):
            return 'owner_coverage_decision_required'
        if all(u in policy.completed_units(plan['slots'], state['slots']) for u in (1, 2, 3)) and not meta['checkpoint_review']:
            return 'three_unit_collection_validity_review_required'
        return None

    def claim(self, slot_id, request, before_commit=lambda: None, after_commit=lambda: None):
        """One durable dispatch intent. E8 is the sole eligible second attempt."""
        with self._transaction(before_commit, after_commit) as (_, state):
            require(self._dispatch_block(state) is None, 'Dispatch blocked: '+str(self._dispatch_block(state)))
            specs = self._specs(state); spec = specs[slot_id]; slot = state['slots'][slot_id]
            plan = state['meta']['plan']
            units = sorted({s['unit'] for s in plan['slots']})
            complete = policy.completed_units(plan['slots'], state['slots'])
            current = next((u for u in units if u not in complete), None)
            require(spec['unit'] == current, 'Complete each unit before automatic chaining')
            require(slot['state'] in ('pending', 'replacement_pending'), 'Terminal/in-flight slot cannot be resent')
            require(request.get('provider') == spec['provider'] and request.get('model') == spec['request_model'], 'Request lane binding')
            require(all(valid_hash(request.get(k)) for k in FIELDS), 'Exact request identity hashes')
            wire = base64.b64decode(request['wire_base64'], validate=True)
            require(hashlib.sha256(wire).hexdigest() == request['payload_sha256'], 'Exact serialized wire hash')
            require(all(request[k] not in plan['historical_blocked_identities'][k] for k in FIELDS), 'Historical no-resend protection')
            require(not any(a['provider'] == spec['provider'] and a['outcome'] is None for a in state['attempts'].values()), 'At most one in-flight request per provider')
            previous = [a for a in state['attempts'].values() if a['slot_id'] == slot_id]
            parent = request.get('replacement_of')
            if slot['state'] == 'replacement_pending':
                require(len(previous) == 1 and parent == previous[0]['id'] and spec['kind'] == 'judge', 'Exactly one E8 replacement')
                first = previous[0]
                require(first['outcome'] == 'format_reject' and first['cost_micro'] is not None, 'Known-charge format reject only')
                require(request['id'] != parent and all(request[k] == first['request'][k] for k in
                        ('logical', 'semantic', 'payload_sha256', 'wire_base64', 'provider', 'model', 'candidate_answer_sha256', 'compiled_review_sha256', 'contract_version')),
                        'E8 retains identical wire, source/answer and settings identities')
            else:
                require(not previous and parent is None, 'First attempt must be new')
            for field in FIELDS:
                matches = [a for a in state['attempts'].values() if a['request'][field] == request[field]]
                require(not matches or parent and field != 'id' and len(matches) == 1 and matches[0]['id'] == parent,
                        'Duplicate or uncertain '+field)
            if spec['kind'] == 'judge':
                self._candidate_binding(state, spec, request)
            attempt = {'id': request['id'], 'slot_id': slot_id, 'provider': spec['provider'], 'kind': spec['kind'],
                       'replacement': bool(parent), 'request': copy.deepcopy(request), 'outcome': None,
                       'cost_micro': None, 'transport_error': False, 'capture_sha256': None, 'completed_order': None}
            state['attempts'][request['id']] = attempt
            slot['state'] = 'inflight'
        return request['id']

    @classmethod
    def _settle(cls, state, ident, outcome, cost, capture_sha, *, transport_error=False,
                answer_text=None, level=None, review_sha256=None):
        attempt = state['attempts'][ident]
        require(attempt['outcome'] is None, 'Completed/uncertain attempt cannot settle twice')
        require(valid_hash(capture_sha), 'Immutable capture hash required')
        spec = cls._specs(state)[attempt['slot_id']]; slot = state['slots'][attempt['slot_id']]
        require(slot['state'] == 'inflight', 'Only dispatched intent can complete')
        require(outcome in {'accepted', 'format_reject', 'final_missing'} | policy.UNPROVEN, 'Declared outcome only')
        if outcome in policy.UNPROVEN:
            require(cost is None, 'Unknown charge must retain full attempt reserve')
        else:
            require(type(cost) is int and 0 <= cost <= spec['quote_micro'], 'Known accounted cost within quote')
            state['meta']['held_micro'] -= spec['quote_micro'] - cost
        if outcome == 'format_reject':
            require(spec['kind'] == 'judge' and cost is not None and not transport_error, 'E8 only for complete known-charge judge format reject')
        order = len(cls._records(state))+1
        attempt.update(outcome=outcome, cost_micro=cost, capture_sha256=capture_sha,
                       transport_error=transport_error, completed_order=order)
        if outcome == 'accepted':
            require(not transport_error, 'Accepted accounted response cannot also be a transport error')
            slot.update(state='accepted', reason=None)
            if spec['kind'] == 'candidate':
                require(type(answer_text) is str and bool(answer_text.strip()), 'Accepted candidate text required')
                slot['answer_sha256'] = hashlib.sha256(answer_text.encode()).hexdigest()
            else:
                require(level is None or type(level) is int and 0 <= level <= 4, 'Numeric/null review exactly as validated')
                require(valid_hash(review_sha256), 'Accepted review hash required')
                slot.update(level=level, review_sha256=review_sha256)
        elif outcome == 'format_reject' and not attempt['replacement']:
            slot.update(state='replacement_pending', reason=None)
        else:
            slot.update(state='lost', reason='residual_format_failure' if outcome == 'format_reject' else outcome)
            if spec['kind'] == 'candidate':
                for child in state['meta']['plan']['slots']:
                    if child.get('parent_slot') == spec['id']:
                        require(state['slots'][child['id']]['state'] == 'pending', 'Dependent review must not dispatch without answer')
                        state['slots'][child['id']].update(state='lost', reason='candidate_dependent:'+slot['reason'])
        cls._refresh(state)

    def settle_known(self, ident, *, outcome, cost_micro, capture_sha256,
                     answer_text=None, level=None, review_sha256=None, contract_validated=False,
                     transport_error=False, before_commit=lambda: None, after_commit=lambda: None):
        require(outcome in ('accepted', 'format_reject', 'final_missing'), 'Terminal exceptions require evidence path')
        require(type(transport_error) is bool, 'Transport flag is explicit')
        with self._transaction(before_commit, after_commit) as (_, state):
            a = state['attempts'][ident]
            require(a['kind'] != 'judge', 'Every judge outcome requires evidence-bound review or terminal capture; no caller-declared settlement')
            self._settle(state, ident, outcome, cost_micro, capture_sha256,
                         answer_text=answer_text, level=level, review_sha256=review_sha256,
                         transport_error=transport_error)

    def settle_review(self, ident, compiled, raw, *, cost_micro, capture_sha256,
                      http_capture_sha256=None, accounting=None,
                      before_commit=lambda: None, after_commit=lambda: None):
        """Run the declared strict adapter; never accept a caller-selected level.

The known-cost evidence is already verified by the provider accounting layer.
A source/contract mismatch is host-integrity failure, not a model format reject.
Only decoder rejection after exact binding permits the original E8 rule.
"""
        from . import keyed_contract
        from companions.output_reliability_v1 import protocol as flat
        require(type(raw) is bytes, 'Exact extracted review bytes required')
        require(capture_sha256 == hashlib.sha256(raw).hexdigest(), 'Review capture hash must bind the exact extracted bytes')
        require(http_capture_sha256 is None or valid_hash(http_capture_sha256), 'HTTP capture hash required')
        with self._transaction(before_commit, after_commit) as (_, state):
            a = state['attempts'][ident]; request = a['request']; spec=self._specs(state)[a['slot_id']]
            require(a['kind'] == 'judge', 'Review settlement only for judge requests')
            require(request.get('compiled_review_sha256') == digest(compiled), 'Compiled source/request binding drift')
            packet=compiled['compact_packet']; host=packet['parent']['host']
            require(hashlib.sha256(host['answer'].encode()).hexdigest() == request['candidate_answer_sha256'], 'Exact accepted answer binding')
            require(host['language'] == spec['language'] and host['scope']['judge'] == spec['provider'] and
                    host['scope']['model'] == request['model'], 'Judge/language/model scope binding')
            require(canonical(compiled['body']) == base64.b64decode(request['wire_base64'],validate=True), 'Compiled body equals claimed exact wire')
            declared=request.get('contract_version')
            require(declared == (keyed_contract.VERSION if spec['provider']=='minimax' else flat.VERSION), 'Native judge contract cannot silently switch or fall back')
            expected=keyed_contract.upgrade(packet['parent']) if spec['provider']=='minimax' else flat.upgrade(packet['parent'])
            require(packet == expected, 'Host contract/schema/instruction drift')
            a.update(review_raw_sha256=capture_sha256, review_raw_base64=base64.b64encode(raw).decode())
            if http_capture_sha256 is not None:
                a.update(http_capture_sha256=http_capture_sha256, accounting=copy.deepcopy(accounting),
                         accepted_review_receipt=None)
            if spec['provider']=='minimax':
                try:
                    receipt = keyed_contract.validate(compiled,raw)
                except keyed_contract.ContractError as error:
                    if error.code not in keyed_contract.MODEL_FORMAT_CODES:
                        raise
                    a['format_error_code'] = error.code
                    self._settle(state,ident,'format_reject',cost_micro,capture_sha256)
                    return None
            else:
                # The original flat Google decoder retains its reviewed handling.
                try:
                    receipt = flat.inspect(packet,raw,expected_binding=packet['binding_sha256'])
                except ValueError:
                    self._settle(state,ident,'format_reject',cost_micro,capture_sha256)
                    return None
            self._settle(state,ident,'accepted',cost_micro,capture_sha256,level=receipt['level'],review_sha256=digest(receipt))
            if http_capture_sha256 is not None:
                a['accepted_review_receipt'] = receipt
            return receipt

    def settle_wire_terminal(self, ident, *, status, raw, complete, witness=None,
                             http_capture_sha256=None,
                             before_commit=lambda: None, after_commit=lambda: None):
        """Same narrow C1/C2 classification for candidate and judge requests."""
        require(type(raw) is bytes, 'Captured bytes required')
        require(http_capture_sha256 is None or valid_hash(http_capture_sha256), 'HTTP capture hash required')
        with self._transaction(before_commit, after_commit) as (_, state):
            request = state['attempts'][ident]['request']
            content = block_evidence(request, status, raw, complete)
            transport = transport_evidence(request, status, raw, complete, witness)
            outcome = 'provider_content_block' if content else 'transport_unknown' if transport else 'unknown'
            capture = {'request_id': ident, 'status': status, 'raw_base64': base64.b64encode(raw).decode(),
                       'complete': complete, 'witness': witness, 'classified': outcome,
                       'evidence': content or transport}
            self._settle(state, ident, outcome, None, digest(capture), transport_error=bool(transport))
            if http_capture_sha256 is not None:
                state['attempts'][ident]['http_capture_sha256'] = http_capture_sha256
        return outcome

    def recover_uncertain_intents(self):
        """Crash recovery never re-dispatches; ambiguous intent becomes UNKNOWN."""
        with self._transaction() as (_, state):
            ids = [a['id'] for a in state['attempts'].values() if a['outcome'] is None]
            for ident in ids:
                self._settle(state, ident, 'unknown', None,
                             digest({'unreconciled_intent': ident}), transport_error=True)
        return ids

    def review_coverage(self, *, owner_evidence, expected_coverage_hash):
        with self._transaction() as (_, state):
            require(type(owner_evidence) is str and owner_evidence.strip(), 'Explicit owner decision evidence')
            require(not state['meta']['stop_reasons'] and not any(a['outcome'] is None for a in state['attempts'].values()),
                    'No coverage override of stop; in-flight work must drain')
            report = policy.coverage(state['meta']['plan']['slots'], state['slots'], state['meta']['coverage_accepted'])
            require(digest(report) == expected_coverage_hash and any(x['pause_required'] for x in report.values()), 'Exact disclosed coverage snapshot')
            state['meta']['coverage_accepted'] = {k: v['lost'] for k, v in report.items()}
            state['meta']['coverage_reviews'].append({'owner_evidence': owner_evidence, 'coverage_hash': expected_coverage_hash,
                                                     'accepted_loss_counts': copy.deepcopy(state['meta']['coverage_accepted'])})

    def review_checkpoint(self, *, claude_evidence, source_identity_accounting_ok,
                          verified_prompt_rubric_defect, unresolved_flags):
        with self._transaction() as (_, state):
            require(all(u in policy.completed_units(state['meta']['plan']['slots'], state['slots']) for u in (1,2,3)), 'Three completed units required')
            require(not any(a['outcome'] is None for a in state['attempts'].values()), 'Drain before collection review')
            require(state['meta']['checkpoint_review'] is None, 'Checkpoint review is single-use')
            require(type(claude_evidence) is str and claude_evidence.strip(), 'Claude review evidence required')
            require(type(source_identity_accounting_ok) is bool and type(verified_prompt_rubric_defect) is bool and
                    type(unresolved_flags) is list, 'Explicit collection/validity findings')
            if verified_prompt_rubric_defect or not source_identity_accounting_ok:
                state['meta']['stop_reasons'].append('verified_collection_or_validity_defect_return_to_owner')
                state['meta']['checkpoint_review'] = {'passed': False, 'evidence': claude_evidence}
            else:
                require(not unresolved_flags, 'Suspected defects need resolution; no silent regrading')
                require(not state['meta']['stop_reasons'], 'Checkpoint cannot override operational stop')
                state['meta']['checkpoint_review'] = {'passed': True, 'evidence': claude_evidence}

    def close(self):
        with self._transaction() as (_, state):
            require(not any(a['outcome'] is None for a in state['attempts'].values()), 'Drain or classify intents before close')
            require(not state['meta']['closed'], 'Book already closed')
            state['meta']['closed'] = True

    def report(self):
        state = self.snapshot(); meta = state['meta']
        report = policy.readout(meta['plan']['slots'], state['slots'], self._records(state), meta['coverage_accepted'], meta['plan']['lifetime_counters_before'])
        report.update(dispatch_block=self._dispatch_block(state), stop_reasons=meta['stop_reasons'],
                      held_micro=meta['held_micro'], known_cost_micro=sum(a['cost_micro'] or 0 for a in state['attempts'].values()),
                      checkpoint_review=meta['checkpoint_review'], closed=meta['closed'], offline_only=True)
        return report

    def verify(self):
        """Independent event replay plus hold conservation, without mutating book."""
        with self._db(readonly=True) as db:
            state = {'meta': {}, 'slots': {}, 'attempts': {}}; previous='0'*64; count=0
            for count, row in enumerate(db.execute('SELECT seq,previous,body,hash FROM events ORDER BY seq'),1):
                seq, prev, body, hashed = row; event=json.loads(body)
                require(seq == count == event['seq'] and previous == prev == event['previous'] and digest(event) == hashed, 'Journal chain integrity')
                for name, values in event['delta'].items():
                    require(name in state, 'Known journal section'); state[name].update(values)
                previous=hashed
            require(count > 0 and state == self._load(db), 'Independent replay equals tables')
        required=self._validate_plan(state['meta']['plan']); records=self._records(state)
        require(digest(state['meta']['plan']) == state['meta']['plan_hash'], 'Plan unchanged')
        quotes=self._specs(state)
        reductions=sum(quotes[a['slot_id']]['quote_micro']-a['cost_micro'] for a in records if a['cost_micro'] is not None)
        require(sum(required.values())-reductions == state['meta']['held_micro'], 'Full reserve and settled-cost conservation')
        require(all(a['cost_micro'] is None for a in records if a['outcome'] in policy.UNPROVEN), 'Unproven reserves untouched')
        for a in records:
            if 'review_raw_sha256' in a:
                raw = base64.b64decode(a['review_raw_base64'], validate=True)
                require(hashlib.sha256(raw).hexdigest() == a['review_raw_sha256'] == a['capture_sha256'],
                        'Extracted review evidence hash preserved')
        return {'events':count,'replay_equal':True,'hold_conservation':True,'plan_hash':state['meta']['plan_hash'],
                'event_head':previous,'offline_only':True}


def main():
    raise SystemExit('M5 offline engineering only. No paid launch, price refresh, release or cap change is enabled.')

if __name__ == '__main__':
    main()
