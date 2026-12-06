"""Concrete project coordinator/resolver. Actual installation is NOT enabled.

One SQLite coordinator owns all envelopes and request identities. The storage,
locking, transactions, acknowledgement handling and audit are the same code for
any trusted installation; the only installed authority factory currently creates
isolated temporary projects. A caller path, JSON flag or hash is not authority.
"""
from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass
from datetime import timedelta
import json
import os
from pathlib import Path
import sqlite3
import tempfile

from . import canonical_storage_v3 as prior

p, atomic = prior.p, prior.atomic
VERSION = 'concrete-project-store-v5'
SELF = 'benchmark/partner_beta/project_store_v5.py'
_INSTALLATIONS = {}


class RolledBack(ValueError): pass
CommitUncertain = atomic.CommitUncertain


@dataclass(eq=False)
class _Authority:
    project_id: str
    directory: Path
    metadata: dict
    marks: dict
    accounts: dict
    allowed_units: tuple
    clock: object
    unresolved: str | None = None


@dataclass(eq=False)
class _Permit:
    unit_id: str
    request_id: str | None
    phase: str


class ProjectResolver:
    """Application-owned installation lookup, with no caller filesystem input."""
    def resolve(self, project_id):
        authority = _INSTALLATIONS.get(project_id)
        if authority is None:
            raise PermissionError('No trusted project installation; actual activation denied before storage I/O')
        p.require(type(authority) is _Authority, 'Untrusted installation record')
        return ProjectStore(authority)


class ProjectStore:
    # These are the proven guarded lock/BEGIN IMMEDIATE/FULL-sync primitives,
    # not their FixtureStore-only constructor or their old baseline algorithm.
    locked = atomic.AdmissionWriter.locked
    transaction = atomic.AdmissionWriter.transaction
    event = staticmethod(atomic.AdmissionWriter.event)

    def __init__(self, authority):
        p.require(type(authority) is _Authority and _INSTALLATIONS.get(authority.project_id) is authority,
                  'Concrete store needs the exact trusted resolver authority')
        self.authority = authority; self.store = self
        self.directory = authority.directory; self.path = self.directory / 'project.sqlite'
        self.lock_path = self.directory / 'project.lock'; self.key = authority.metadata['installation_id']
        self.permits = {}
        self.guard()
        self.snapshot()

    def guard(self):
        a = self.authority
        p.require(_INSTALLATIONS.get(a.project_id) is a and self.directory == a.directory == self.directory.resolve(),
                  'Project authority expired or path substituted')
        for path in (self.directory, self.path, self.lock_path):
            p.require(not path.is_symlink() and path.exists(), 'Missing/linked project store; never recreate')
            st = path.stat()
            p.require((st.st_dev, st.st_ino) == a.marks[path.name] and st.st_uid == os.getuid(), 'Store identity/owner changed')
            if path != self.directory:
                p.require(path.is_file() and st.st_nlink == 1, 'Linked/nonregular coordinator file')
        for name, wanted in a.metadata['source_sha256'].items():
            p.require(p.digest(p.ROOT / name) == wanted, 'Trusted coordinator implementation changed')

    @staticmethod
    def validate_snapshot(value):
        meta = value['metadata']; p.require(meta['version'] == VERSION and meta['cap_usd'] == '50.000000', 'Wrong coordinator contract')
        p.require(p.sha(meta['history_exclusions']) == meta['history_exclusions_sha256'], 'Historical exclusion binding changed')
        prior.historical_snapshot(meta['baseline_snapshot'])
        bank = {name: {} for name in ('units', 'requests', 'operations')}; previous = 'genesis'
        for index, item in enumerate(value['events'], 1):
            body = item['body']; row = body['row']
            p.require(body['seq'] == index and body['previous'] == previous and body['action'] == 'set' and
                      p.sha(body) == item['hash'] and row['table'] in bank, 'Coordinator event chain changed')
            previous = item['hash']; bank[row['table']][row['key']] = row['value']
        p.require(bank == value['tables'], 'Durable rows and coordinator event history differ')
        units, requests, operations = (bank[k] for k in ('units', 'requests', 'operations'))
        p.require(all(x['state'] in ('pending_ack', 'acknowledged') for x in operations.values()), 'Invalid operation acknowledgement')
        logical = set(); allocations = {uid: 0 for uid in units}
        for uid, unit in units.items():
            p.require(unit['id'] == uid and unit['state'] in ('admitted', 'running', 'closed', 'closed_uncertain') and
                      type(unit['reserve']) is int and unit['reserve'] > 0 and
                      unit['contract_sha256'] == p.sha(unit['contract']), 'Invalid retained unit envelope')
            prior.historical_snapshot(unit['admission_snapshot'])
            p.require(unit['contract']['accounts'] == meta['accounts'] and
                      unit['contract']['project_identity'] == meta['installation_id'], 'Unit account/project substituted')
        for rid, request in requests.items():
            p.require(request['id'] == rid and request['unit'] in units and request['logical'] not in logical and
                      request['state'] in ('reserved', 'dispatched', 'accepted', 'rejected', 'unknown', 'not_sent') and
                      type(request['exposure']) is int and request['exposure'] >= 0 and
                      request['unit_contract_sha256'] == units[request['unit']]['contract_sha256'], 'Invalid or duplicate request claim')
            logical.add(request['logical']); allocations[request['unit']] += request['exposure']
            p.require(request['account'] == meta['accounts'][request['kind']], 'Request account changed')
        base = atomic.ticks(meta['baseline_snapshot']['cost']['estimated_reserved_total_usd'])
        total = base + sum(max(unit['reserve'], allocations[uid]) for uid, unit in units.items())
        return {'actual_baseline_usd': atomic.money(base), 'held_outer_usd': atomic.money(sum(u['reserve'] for u in units.values())),
            'child_allocations_usd': atomic.money(sum(allocations.values())), 'combined_usd': atomic.money(total),
            'remaining_usd': atomic.money(max(0, 50000000 - total)), 'cap_exceeded': total > 50000000,
            'child_counted_twice': False, 'unit_count': len(units), 'request_count': len(requests),
            'pending_acknowledgements': sorted(k for k, x in operations.items() if x['state'] == 'pending_ack'),
            'journal_tail': previous, 'scope': meta['scope'], 'invoice_verified': False}

    def _read(self, db):
        metadata = json.loads(db.execute('SELECT value FROM meta WHERE key=?', ('project',)).fetchone()[0])
        p.require(metadata == self.authority.metadata, 'Project baseline/identity changed; no reset')
        result = {'metadata': metadata, 'tables': {table: {row['id']: json.loads(row['data']) for row in
                  db.execute('SELECT id,data FROM ' + table + ' ORDER BY id')} for table in ('units', 'requests', 'operations')},
                  'events': [{'body': json.loads(row['body']), 'hash': row['hash']} for row in db.execute('SELECT body,hash FROM events ORDER BY seq')]}
        result['accounting'] = self.validate_snapshot(result)
        return result

    def snapshot(self):
        self.guard()
        with self.locked():
            with sqlite3.connect(self.path.as_uri() + '?mode=ro&immutable=1', uri=True) as db:
                db.row_factory = sqlite3.Row
                p.require(db.execute('PRAGMA integrity_check').fetchone()[0] == 'ok', 'Coordinator integrity failure')
                p.require(not db.execute("SELECT 1 FROM sqlite_master WHERE type IN ('trigger','view')").fetchone(), 'Unexpected executable schema')
                return self._read(db)

    def _set(self, db, table, key, value):
        p.require(table in ('units', 'requests', 'operations'), 'Unknown coordinator table')
        db.execute('INSERT INTO ' + table + ' VALUES (?,?) ON CONFLICT(id) DO UPDATE SET data=excluded.data', (key, p.encoded(value)))
        self.event(db, 'set', {'table': table, 'key': key, 'value': deepcopy(value)})

    def _ack(self, db, op_id):
        snap = self._read(db); op = deepcopy(snap['tables']['operations'][op_id])
        p.require(op['state'] == 'pending_ack', 'Operation already acknowledged')
        op['state'] = 'acknowledged'; self._set(db, 'operations', op_id, op); self._read(db)

    def _write(self, op_id, action, mutate, *, fault=None):
        self.guard()
        with self.locked():
            p.require(self.authority.unresolved is None, 'Commit uncertainty must be reconciled first')
            try:
                with self.transaction() as db:
                    before = self._read(db)
                    p.require(not before['accounting']['pending_acknowledgements'], 'Durable pending acknowledgement; reconcile before action')
                    p.require(op_id not in before['tables']['operations'], 'Consumed operation identity; no replay')
                    result = mutate(db, before)
                    self._set(db, 'operations', op_id, {'id': op_id, 'action': action, 'state': 'pending_ack'})
                    self._read(db)
                    if fault == 'before_commit': raise RolledBack('Declared pre-commit rollback')
                if fault == 'after_commit':
                    raise CommitUncertain('Declared lost commit acknowledgement; read back before further action')
                with self.transaction() as db: self._ack(db, op_id)
                return result
            except CommitUncertain:
                self.authority.unresolved = op_id
                raise

    def reconcile(self, op_id):
        """Explicit durable read-back; does not recreate a send or unit permit."""
        self.guard()
        with self.locked():
            with self.transaction() as db:
                snap = self._read(db); operation = snap['tables']['operations'].get(op_id)
                p.require(self.authority.unresolved in (None, op_id), 'Another operation still requires reconciliation')
                if operation and operation['state'] == 'pending_ack': self._ack(db, op_id)
            self.authority.unresolved = None
        return {'operation': op_id, 'outcome': 'committed_consumed' if operation else 'rolled_back_absent',
                'permit_recreated': False, 'resend': False, 'released_usd': '0.000000'}

    def _permit(self, permit, phase, uid=None):
        p.require(type(permit) is _Permit and self.permits.get(id(permit)) is permit and permit.phase == phase and
                  (uid is None or permit.unit_id == uid), 'No current exact resolver-owned permit')
        return permit

    def admit_unit(self, uid, contract, reserve_usd, *, fault=None):
        contract = deepcopy(contract)
        p.require(uid in self.authority.allowed_units and contract['project_identity'] == self.key and
                  contract['accounts'] == self.authority.accounts, 'Unit/account outside trusted project installation')
        record = contract['registration']; b = record['policy_binding']
        p.require(record['unit_id'] == uid and record['manifest_sha256'] == p.sha(record['manifest']) and
                  record['implementation_sha256'] == prior.g.sources() and b == prior.g.plan_binding(uid, record['manifest']) and
                  len(b['original_plan']) == 68 and len(record['manifest']['rows']) == 272 and
                  contract['producer_sources'] == self.authority.metadata['source_sha256'], 'Exact original plan/source/policy required')
        p.require(contract['history_exclusions_sha256'] == self.authority.metadata['history_exclusions_sha256'] and
                  contract['transport']['accounts'] == self.authority.accounts and contract['transport']['network'] is False,
                  'Exact installed history/account/transport binding required')
        policy = prior.g.operator.p
        reserve = atomic.ticks(reserve_usd)
        p.require(reserve > 0 and reserve == atomic.ticks(record['manifest']['operator_config']['unit_cap_usd']),
                  'Positive exact plan-bound retained unit envelope required')
        fresh = prior.current_snapshot()
        initial = self.authority.metadata['baseline_snapshot']
        p.require(fresh['cost'] == initial['cost'] and fresh['actual_ledger_file_sha256'] == initial['actual_ledger_file_sha256'],
                  'Current external liabilities changed; explicit reconciliation required')
        def apply(db, snap):
            p.require(uid not in snap['tables']['units'], 'Unit identity permanently consumed')
            p.require(atomic.ticks(snap['accounting']['combined_usd']) + reserve <= 50000000, 'Shared project cap exhausted')
            policy.validate_contract(record['manifest'], policy.fixture_binding(record['manifest']),
                                     self.authority.clock(), simulation=True)
            prior.verify_current(fresh)
            row = {'id': uid, 'contract': deepcopy(contract), 'contract_sha256': p.sha(contract), 'reserve': reserve,
                   'state': 'admitted', 'admission_snapshot': fresh, 'result_sha256': None}
            self._set(db, 'units', uid, row); return row
        self._write('admit:' + uid, 'admit_unit', apply, fault=fault)
        permit = _Permit(uid, None, 'unit'); self.permits[id(permit)] = permit
        return permit

    def start_unit(self, permit):
        self._permit(permit, 'unit')
        def apply(db, snap):
            row = deepcopy(snap['tables']['units'][permit.unit_id]); p.require(row['state'] == 'admitted', 'No unit resume')
            m = row['contract']['registration']['manifest']; at = self.authority.clock()
            row.update(state='running', started_at=at.isoformat(), deadline=min(
                at + timedelta(seconds=m['operator_config']['unit_seconds']),
                prior.g.operator.p.timestamp(m['deadline']), prior.g.operator.p.timestamp(m['prices']['expires_at'])).isoformat())
            self._set(db, 'units', permit.unit_id, row)
        self._write('start:' + permit.unit_id, 'start_unit', apply)

    def _eligibility(self, snap, uid, row, context, quote_usd):
        """Runs ONLY inside the exclusive claim transaction, before insertion.

        Derive payload and quote from authoritative accepted outcomes, never a
        caller readiness flag. The original controller remains an extra guard.
        """
        policy = prior.g.operator.p; unit = snap['tables']['units'][uid]
        contract = unit['contract']; m = contract['registration']['manifest']; cfg = m['operator_config']
        p.require(unit['state'] == 'running' and row in m['rows'], 'Request outside running original plan')
        at = self.authority.clock()
        policy.validate_contract(m, policy.fixture_binding(m), at, simulation=True)
        p.require(at + timedelta(seconds=policy.request_limits(m, row)['timeout_seconds']) < policy.timestamp(unit['deadline']),
                  'Authoritative request deadline risk')
        own = [r for r in snap['tables']['requests'].values() if r['unit'] == uid]
        intent = contract['registration']['manifest_sha256']
        same_intent = [r for r in snap['tables']['requests'].values() if r['intent'] == intent]
        p.require(len(own) < cfg['unit_max_calls'] and len(same_intent) < cfg['intent_max_calls'],
                  'Authoritative unit/intent request ceiling')
        p.require(not any(r['state'] in ('reserved', 'dispatched', 'unknown') for r in same_intent),
                  'Unresolved authoritative intent prevents next claim')
        slot = m['rows'].index(row); accepted = {r['job_id']: r for r in same_intent if r['state'] == 'accepted'}
        p.require(all(dep in accepted for dep in row['dependencies']), 'Authoritative unmet dependencies')
        p.require(all(m['rows'][index]['id'] in accepted for index in range(slot)), 'Authoritative original order')
        answers = {}
        for stage in policy.shared.runner.STAGES:
            key = 'candidate__' + row['cell_id'] + '__' + stage
            if key in accepted: answers[stage] = accepted[key]['value']['text']
        exact = policy.shared.context(m, policy.shared.runner.panel(), row, answers)
        p.require(context == exact, 'Authoritative exact payload/model/settings/source binding')
        logical = policy.logical_id(row['id']); rid = p.sha({'logical': logical, 'attempt': 0})
        history = self.authority.metadata['history_exclusions']
        p.require(logical not in history['blocked'] and rid not in history['blocked'] and
                  p.sha(context['payload']) not in history['payloads'], 'Authoritative historical identity/payload excluded')
        quote = policy.quote(m, row, context)
        p.require(quote_usd == quote['maximum_usd'], 'Authoritative exact pricing quote required')
        amount = atomic.ticks(quote_usd)
        p.require(sum(r['exposure'] for r in same_intent) + amount <= atomic.ticks(cfg['intent_cap_usd']),
                  'Authoritative intent budget ceiling')
        p.require(amount > 0 and sum(r['exposure'] for r in own) + amount <= unit['reserve'],
                  'Child allocation exceeds retained envelope')
        p.require(not snap['accounting']['cap_exceeded'], 'Project cap already exceeded')
        from .gated_http_v1 import profile
        return {'slot': slot, 'intent': intent, 'quote': quote, 'profile': profile(m, row)}

    def claim_request(self, permit, row, context, quote_usd, *, fault=None):
        self._permit(permit, 'unit'); uid = permit.unit_id
        row, context = deepcopy(row), deepcopy(context)
        logical = prior.g.operator.p.logical_id(row['id']); rid = p.sha({'logical': logical, 'attempt': 0})
        amount = atomic.ticks(quote_usd)
        def apply(db, snap):
            unit = snap['tables']['units'][uid]; contract = unit['contract']; registration = contract['registration']
            requests = snap['tables']['requests']; p.require(rid not in requests and not any(r['logical'] == logical for r in requests.values()), 'Request identity permanently consumed across project units')
            eligibility = self._eligibility(snap, uid, row, context, quote_usd)
            value = {'id': rid, 'logical': logical, 'unit': uid, 'kind': row['kind'], 'job_id': row['id'],
                'account': contract['accounts'][row['kind']], 'model': row['model'], 'state': 'reserved', 'exposure': amount,
                'context_sha256': p.sha(context), 'payload_sha256': p.sha(context['payload']),
                'unit_contract_sha256': unit['contract_sha256'], 'capture_sha256': None, 'outcome_sha256': None,
                'value': None, **eligibility}
            self._set(db, 'requests', rid, value); return value
        self._write('claim:' + rid, 'claim_request', apply, fault=fault)
        result = _Permit(uid, rid, 'request'); self.permits[id(result)] = result
        return result

    def dispatch(self, permit, account):
        self._permit(permit, 'request'); self.permits.pop(id(permit))
        def apply(db, snap):
            row = deepcopy(snap['tables']['requests'][permit.request_id])
            p.require(row['state'] == 'reserved' and row['account'] == account and
                      snap['tables']['units'][permit.unit_id]['state'] == 'running', 'Dispatch account/state differs')
            unit = snap['tables']['units'][permit.unit_id]; m = unit['contract']['registration']['manifest']
            policy = prior.g.operator.p; at = self.authority.clock()
            policy.validate_contract(m, policy.fixture_binding(m), at, simulation=True)
            p.require(at + timedelta(seconds=policy.request_limits(m, m['rows'][row['slot']])['timeout_seconds']) <
                      policy.timestamp(unit['deadline']), 'Authoritative dispatch deadline risk')
            row['state'] = 'dispatched'; self._set(db, 'requests', row['id'], row)
        self._write('dispatch:' + permit.request_id, 'dispatch', apply)
        result = _Permit(permit.unit_id, permit.request_id, 'send'); self.permits[id(result)] = result
        return result

    def consume_send(self, permit, account, wire):
        self._permit(permit, 'send')
        account, wire = deepcopy(account), deepcopy(wire)
        self.permits.pop(id(permit))  # Never reconstitute a consumed send capability.
        def apply(db, snap):
            row = deepcopy(snap['tables']['requests'][permit.request_id])
            contract = snap['tables']['units'][permit.unit_id]['contract']
            unit = snap['tables']['units'][permit.unit_id]; m = contract['registration']['manifest']
            policy = prior.g.operator.p; at = self.authority.clock()
            policy.validate_contract(m, policy.fixture_binding(m), at, simulation=True)
            p.require(at + timedelta(seconds=policy.request_limits(m, m['rows'][row['slot']])['timeout_seconds']) <
                      policy.timestamp(unit['deadline']), 'Authoritative send deadline risk')
            p.require(row['state'] == 'dispatched' and row['account'] == account and not row.get('send_consumed') and
                      wire['model'] == row['model'] and wire['profile'] == row['profile'] and
                      wire['protocol'] == contract['registration']['policy_binding']['protocol'],
                      'No acknowledged exact dispatch authority')
            row.update(send_consumed=True, wire_sha256=p.sha(wire))
            self._set(db, 'requests', row['id'], row)
            return row
        return self._write('send:' + permit.request_id, 'consume_send', apply)

    def outcome(self, unit_permit, record):
        self._permit(unit_permit, 'unit')
        record = deepcopy(record)
        def apply(db, snap):
            row = deepcopy(snap['tables']['requests'][record['id']])
            p.require(row['unit'] == unit_permit.unit_id and row['state'] == 'dispatched' and
                      record['state'] in ('accepted', 'rejected', 'unknown', 'not_sent'), 'Outcome state or origin differs')
            p.require(record['job_id'] == row['job_id'] and p.sha(record['context']) == row['context_sha256'], 'Outcome account/payload mismatch')
            row.update(state=record['state'], exposure=record['exposure'], value=deepcopy(record['value']), capture_sha256=p.sha(record['capture']),
                       outcome_sha256=p.sha(record))
            self._set(db, 'requests', row['id'], row)
        self._write('outcome:' + record['id'], 'outcome', apply)

    def finish_unit(self, permit, result_sha256):
        self._permit(permit, 'unit')
        def apply(db, snap):
            row = deepcopy(snap['tables']['units'][permit.unit_id])
            own = [r for r in snap['tables']['requests'].values() if r['unit'] == permit.unit_id]
            p.require(row['state'] == 'running' and not any(r['state'] in ('reserved', 'dispatched') for r in own), 'Pending claim cannot be presented as closed result')
            row.update(state='closed_uncertain' if any(r['state'] == 'unknown' for r in own) else 'closed', result_sha256=result_sha256)
            self._set(db, 'units', row['id'], row)
        self._write('finish:' + permit.unit_id, 'finish_unit', apply)
        self.permits.pop(id(permit))

    def seal_consumed_unit(self, uid):
        """After explicit reconciliation only: retain every liability, no resume."""
        def apply(db, snap):
            row = deepcopy(snap['tables']['units'][uid]); p.require(row['state'] in ('admitted', 'running'), 'Unit already terminal')
            row['state'] = 'closed_uncertain'; self._set(db, 'units', uid, row)
        self._write('seal:' + uid, 'seal_consumed_unit', apply)
        self.permits = {k: v for k, v in self.permits.items() if v.unit_id != uid}


@contextmanager
def isolated_project(project_id, sources, accounts, allowed_units, *, clock=None):
    """Installation boundary for tests only; NEVER installs an actual project."""
    p.require(type(project_id) is str and project_id.startswith('isolated-') and project_id not in _INSTALLATIONS,
              'Only a new isolated installation; no project reset')
    snapshot = prior.current_snapshot()
    # These are test-only clock/location choices. Real installation is absent.
    proven = prior.old.proven
    clock = clock or (lambda: proven.FIXTURE_TIME)
    reader = proven.CachedFixtureEvidence()
    old_policy = json.loads(reader.read(atomic.liability.POLICY)[0])
    reader.inventory = tuple(sorted(old_policy['ledger_inventory_sha256']))
    history_binding = atomic.liability.inspect(reader, clock())
    historical = atomic.evidence(history_binding, reader, clock)
    exclusions = {'blocked': sorted(historical['blocked']), 'payloads': sorted(historical['payloads']),
                  'evidence_sha256': p.sha(historical)}
    # The sealed failed unit is never adopted or resumed; its consumed physical
    # and logical identities are permanently excluded from this new project.
    seal_path = p.ROOT / 'data/audit/canonical_runtime_v4_failure_closeout.json'
    p.require(p.digest(seal_path) == '459fafacc7afab0096dd5876f574e88c2ecf1b8659b2c3eaee20868e2e630096', 'Sealed v4 failure changed')
    seal = p.read(seal_path)
    p.require(all(p.digest(p.ROOT / name) == wanted for name, wanted in seal['artifact_sha256'].items()), 'Sealed v4 bytes changed')
    sealed = p.read(p.ROOT / 'data/fixtures/canonical_runtime_v4/final-project-snapshot.json')
    exclusions['blocked'] = sorted(set(exclusions['blocked']) | {x for r in sealed['tables']['requests'].values()
                                                              for x in (r['id'], r['logical'])})
    with tempfile.TemporaryDirectory(prefix='clinreason-project-store-v5-') as folder:
        directory = Path(folder).resolve()
        p.require(not directory.is_relative_to(p.ROOT) and directory.is_relative_to(Path(tempfile.gettempdir()).resolve()), 'Isolated root required')
        metadata = {'version': VERSION, 'project_id': project_id, 'installation_id': os.urandom(24).hex(),
            'source_sha256': deepcopy(sources), 'accounts': deepcopy(accounts), 'baseline_snapshot': snapshot,
            'cap_usd': '50.000000', 'scope': 'isolated_synthetic_installation_no_real_authority',
            'history_exclusions': exclusions, 'history_exclusions_sha256': p.sha(exclusions)}
        path, lock = directory / 'project.sqlite', directory / 'project.lock'
        for file in (path, lock):
            fd = os.open(file, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600); os.close(fd)
        with sqlite3.connect(path) as db:
            db.executescript('PRAGMA journal_mode=DELETE; PRAGMA synchronous=FULL; CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);'
                'CREATE TABLE units(id TEXT PRIMARY KEY,data TEXT NOT NULL); CREATE TABLE requests(id TEXT PRIMARY KEY,data TEXT NOT NULL);'
                'CREATE TABLE operations(id TEXT PRIMARY KEY,data TEXT NOT NULL); CREATE TABLE events(seq INTEGER PRIMARY KEY,body TEXT NOT NULL,hash TEXT NOT NULL);')
            db.execute('INSERT INTO meta VALUES (?,?)', ('project', p.encoded(metadata)))
        authority = _Authority(project_id, directory, metadata,
            {x.name: (x.stat().st_dev, x.stat().st_ino) for x in (directory, path, lock)}, deepcopy(accounts), tuple(allowed_units), clock)
        _INSTALLATIONS[project_id] = authority
        try: yield ProjectResolver().resolve(project_id)
        finally: _INSTALLATIONS.pop(project_id, None)
