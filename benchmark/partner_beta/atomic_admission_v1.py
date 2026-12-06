"""Prospective atomic admission seam, enabled ONLY for temporary fixtures.

The public facade and fixture tests call the same AdmissionWriter. Production
resolution is disabled before I/O. An advisory project lock plus BEGIN IMMEDIATE
serializes cooperating writers; arbitrary external writers are not controlled.
All fixture claims remain reserved, including completed/failed callback probes.
"""
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
import fcntl
import json
import os
from pathlib import Path
import re
import sqlite3
import tempfile
from types import MappingProxyType

from . import partner_liability_binding_v1 as liability
from . import finer_pilot_v1 as p

VERSION = 'atomic-liability-admission-v1-prospective'
PRODUCTION_ENABLED = False
PRODUCTION_INTENTS = MappingProxyType({})
SECURE_CREDENTIAL_PROVIDERS = MappingProxyType({})
PRIOR = 'data/audit/prospective_contract_liability_v1_verified.json'
PRIOR_SHA = '1a189fb57ecea55c6785cd2f204561fdb317cf2461e3ee85e79033295d2ae06e'
EXCLUDED = 'data/audit/s94_window9_closed_readout.json'
EXCLUDED_SHA = '5e4e7ed24c3f206df04397e6856c9926a517e0ec3449a875f953a983ffe22ab9'
MANIFEST = 'work/partner-beta-gemini-v2/run-001/manifest.json'
PILOT_MANIFESTS = ('data/audit/finer_anchor_pilot_v1_manifest.json',
                   'data/audit/finer_representation_v2_execution_manifest.json')
_FIXTURES = {}


class AdmissionError(ValueError): pass
class Busy(AdmissionError): pass
class CommitUncertain(AdmissionError): pass


def require(ok, why):
    if not ok: raise AdmissionError(why)


def ticks(value):
    amount = liability.usd(value)
    require(amount <= Decimal('50.000000'), 'Amount outside project cap')
    return int(amount * 1000000)


def money(value): return p.money(Decimal(value) / 1000000)
def utc(): return datetime.now(timezone.utc)


def _bound_json(reader, rel, expected):
    raw, mark = reader.read(rel)
    require(liability.digest(raw) == expected, 'Bound evidence changed: ' + rel)
    return liability._json(raw), mark


def evidence(binding, reader, clock):
    """Reuses the current-liability preflight inside the writer's transaction."""
    base = binding['inspection']['liabilities']['estimated_reserved_usd']
    liability.verify_binding(binding, base, reader=reader, now=clock())
    previous, mark = _bound_json(reader, PRIOR, PRIOR_SHA)
    observed = {PRIOR: mark}
    for rel, expected in previous['artifact_sha256'].items():
        raw, mark = reader.read(rel)
        require(liability.digest(raw) == expected, 'Prior preflight/source changed: ' + rel)
        observed[rel] = mark
    excluded, mark = _bound_json(reader, EXCLUDED, EXCLUDED_SHA)
    observed[EXCLUDED] = mark
    hashes = binding['inspection']['evidence_sha256']
    manifest, mark = _bound_json(reader, MANIFEST, hashes[MANIFEST])
    observed[MANIFEST] = mark
    blocked = set(manifest['prior_banned_ids'])
    logical = lambda job: p.sha({'measurement_contract': 'frozen-partner-panel-v2', 'job_id': job})
    for row in manifest['rows']:
        blocked.update((row['id'], logical(row['id'])))
    for job in manifest['saved_candidates']: blocked.update((job, logical(job)))
    require(len(excluded['excluded_unknown']) == 1, 'Unknown history changed')
    for row in excluded['excluded_unknown']:
        require(row['reason'] == 'source_470_unresolved_never_resend', 'Unknown470 exclusion changed')
        blocked.update((row['job_id'], logical(row['job_id'])))
    payloads = set()
    for rel in (liability.BASE_TERMINAL, *(x[1] for x in liability.OVERLAYS)):
        record, mark = _bound_json(reader, rel, hashes[rel]); observed[rel] = mark
        rows = record['budget']['requests'] if rel == liability.BASE_TERMINAL else record['requests']
        for row in rows:
            blocked.add(row['id']); payloads.add(row.get('payload_hash', row.get('payload_sha256')))
    # Frozen unsent pilot identities are also excluded: this seam cannot reopen them.
    for rel in PILOT_MANIFESTS:
        record, mark = _bound_json(reader, rel, hashes[rel]); observed[rel] = mark
        for row in record['requests']:
            blocked.add(row['request_id']); payloads.add(row['payload_sha256'])
    require(None not in payloads, 'Unbound historical payload')
    return {'inspection': deepcopy(binding['inspection']), 'source_marks_sha256': p.sha(observed),
            'blocked': sorted(blocked), 'payloads': sorted(payloads)}


def plan(value):
    require(type(value) is dict and set(value) == {'unit_id', 'request_id', 'logical_id', 'payload_sha256', 'reserve_usd'},
            'Exact unit claim required')
    for key in ('unit_id', 'request_id', 'logical_id'):
        require(type(value[key]) is str and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:/-]{0,239}', value[key]), 'Invalid claim identity')
    require(type(value['payload_sha256']) is str and re.fullmatch(r'[a-f0-9]{64}', value['payload_sha256']), 'Payload hash required')
    require(ticks(value['reserve_usd']) > 0, 'Positive conservative fixture reservation required')
    return deepcopy(value)


@dataclass(frozen=True)
class FixtureStore:
    directory: Path
    key: str

    @property
    def path(self): return self.directory / 'claims.sqlite'
    @property
    def lock_path(self): return self.directory / 'project.lock'

    def guard(self):
        registered = _FIXTURES.get(str(self.directory))
        require(registered is not None and registered['key'] == self.key, 'Unregistered temporary fixture capability')
        require(self.directory.is_relative_to(Path(tempfile.gettempdir()).resolve())
                and not self.directory.is_relative_to(p.ROOT) and self.directory.resolve() == self.directory,
                'Fixture storage must stay outside project in isolated temporary storage')
        for path in (self.directory, self.path, self.lock_path):
            require(not path.is_symlink() and path.exists(), 'Missing or linked fixture storage; never recreate')
            require((path.stat().st_dev, path.stat().st_ino) == registered['inodes'][path.name], 'Fixture storage inode replaced')
        for path in (self.path, self.lock_path):
            require(path.is_file() and path.stat().st_nlink == 1, 'Nonregular/linked fixture file')


@contextmanager
def temporary_store():
    """The only factory for writable stores in this version."""
    temporary_root = Path(tempfile.gettempdir()).resolve()
    require(temporary_root != Path('/') and not temporary_root.is_relative_to(p.ROOT),
            'Temporary storage root must be outside the project before any creation')
    with tempfile.TemporaryDirectory(prefix='clinreason-atomic-admission-v1-', dir=temporary_root) as folder:
        directory = Path(folder).resolve()
        key = os.urandom(24).hex()
        try:
            store = FixtureStore(directory, key)
            for path in (store.path, store.lock_path):
                fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600); os.close(fd)
            _FIXTURES[str(directory)] = {'key':key, 'inodes':{
                path.name:(path.stat().st_dev,path.stat().st_ino) for path in (directory,store.path,store.lock_path)}}
            with sqlite3.connect(store.path) as db:
                db.executescript('''
                    PRAGMA journal_mode=DELETE;
                    PRAGMA synchronous=FULL;
                    CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);
                    CREATE TABLE claims(unit_id TEXT PRIMARY KEY, request_id TEXT UNIQUE NOT NULL,
                      logical_id TEXT UNIQUE NOT NULL, payload_sha256 TEXT UNIQUE NOT NULL,
                      reserve INTEGER NOT NULL CHECK(reserve>0), state TEXT NOT NULL, data TEXT NOT NULL);
                    CREATE TABLE events(seq INTEGER PRIMARY KEY, body TEXT NOT NULL, hash TEXT NOT NULL);
                ''')
                db.execute('INSERT INTO meta VALUES (?,?)', ('version', VERSION))
                db.execute('INSERT INTO meta VALUES (?,?)', ('fixture_key', key))
            yield store
        finally:
            _FIXTURES.pop(str(directory), None)


@dataclass
class FixtureRuntime:
    store: FixtureStore
    reader: object
    clock: object = utc

    def resolve(self):
        require(type(self.store) is FixtureStore, 'Exact fixture storage capability required')
        self.store.guard()
        return AdmissionWriter(self.store, self.reader, self.clock)


class ProductionRuntime:
    def resolve(self):
        # Deliberately unconditional; caller flags cannot enable production.
        raise PermissionError('Production activation disabled before storage, credentials or dispatch')


def _resolve(runtime):
    if runtime is None: return ProductionRuntime().resolve()
    require(type(runtime) is FixtureRuntime, 'Only registered temporary fixture runtime accepted')
    return runtime.resolve()


def admit_unit(binding, unit_plan, *, runtime=None, fault=None):
    """Prospective production facade; fixture and intended runtime share core."""
    return _resolve(runtime).admit(binding, unit_plan, fault=fault)


def exercise_callbacks(binding, unit_id, callbacks, *, runtime=None, fault=None):
    return _resolve(runtime).exercise(binding, unit_id, callbacks, fault=fault)


class FixtureCallbacks:
    """Inert callback stand-ins, never credentials or transport implementations."""
    def __init__(self, fail=None):
        require(fail in (None, 'credential', 'dispatch'), 'Unknown fixture callback fault')
        self.fail = fail; self.events = []
    def credential(self):
        self.events.append('fixture_credential')
        if self.fail == 'credential': raise RuntimeError('Fictional credential callback failure')
        return 'fixture-only-not-a-credential'
    def dispatch(self, value):
        require(value == 'fixture-only-not-a-credential', 'Wrong fixture callback input')
        self.events.append('fixture_dispatch')
        if self.fail == 'dispatch': raise RuntimeError('Fictional dispatch callback uncertainty')
        return {'fixture_only': True, 'provider_calls': 0}


class AdmissionWriter:
    """Shared integration seam: preflight, transactional claim, durable intent."""
    def __init__(self, store, reader, clock=utc):
        require(type(store) is FixtureStore, 'Writable production storage is not enabled')
        self.store, self.reader, self.clock = store, reader, clock
        store.guard()

    @contextmanager
    def locked(self):
        self.store.guard()
        fd = os.open(self.store.lock_path, os.O_RDWR | os.O_NOFOLLOW)
        try:
            require(liability.identity(os.fstat(fd)) == liability.identity(self.store.lock_path.stat()), 'Lock inode changed')
            try: fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc: raise Busy('Project admission already locked; no automatic retry') from exc
            self.store.guard()
            yield
        finally:
            os.close(fd)

    @contextmanager
    def transaction(self):
        self.store.guard()
        db = sqlite3.connect(self.store.path.as_uri() + '?mode=rw', uri=True, timeout=0.1, isolation_level=None)
        db.row_factory = sqlite3.Row
        try:
            db.execute('PRAGMA synchronous=FULL'); db.execute('PRAGMA trusted_schema=OFF')
            db.execute('BEGIN IMMEDIATE')
            yield db
            try: db.commit()
            except BaseException as exc: raise CommitUncertain('Commit outcome must be read back; never replay automatically') from exc
        except BaseException:
            if db.in_transaction: db.rollback()
            raise
        finally: db.close()

    @staticmethod
    def event(db, action, row):
        previous = db.execute('SELECT seq, hash FROM events ORDER BY seq DESC LIMIT 1').fetchone()
        value = {'seq': previous['seq'] + 1 if previous else 1, 'previous': previous['hash'] if previous else 'genesis',
                 'action': action, 'row': deepcopy(row)}
        db.execute('INSERT INTO events VALUES (?,?,?)', (value['seq'], p.encoded(value), p.sha(value)))

    def audit(self, db):
        meta = dict(db.execute('SELECT key,value FROM meta'))
        require(meta.get('version') == VERSION and meta.get('fixture_key') == self.store.key,
                'Wrong fixture ledger identity')
        anchor = json.loads(meta['anchor']) if 'anchor' in meta else None
        current, previous, sequence = {}, 'genesis', 0
        transitions = {'admitted': (None, 'reserved'), 'execution_claimed': ('reserved', 'claimed'),
                       'callback_completed': ('claimed', 'fixture_completed'), 'callback_uncertain': ('claimed', 'uncertain')}
        for item in db.execute('SELECT * FROM events ORDER BY seq'):
            e = json.loads(item['body']); sequence += 1
            require(e['seq'] == item['seq'] == sequence and e['previous'] == previous and p.sha(e) == item['hash'], 'Event chain corrupt')
            previous = item['hash']; row = e['row']; uid = row['unit_id']; prior = current.get(uid)
            require(e['action'] in transitions, 'Unknown transition')
            before, after = transitions[e['action']]
            require((prior['state'] if prior else None) == before and row['state'] == after, 'Invalid replay transition')
            if prior:
                require(all(row[k] == prior[k] for k in ('unit_id','request_id','logical_id','payload_sha256','reserve','anchor_sha256',
                            'inspection_sha256','admission_checked_at','inspection_issued_at','inspection_expires_at')),
                        'Claim identity or retained reserve changed')
            current[uid] = row
        actual = {}
        for item in db.execute('SELECT * FROM claims'):
            row = json.loads(item['data'])
            require(all(item[k] == row[k] for k in ('unit_id','request_id','logical_id','payload_sha256','reserve','state')), 'SQL/claim mismatch')
            require(type(row['reserve']) is int and row['reserve'] > 0, 'Invalid retained reserve')
            issued, checked, expires = (datetime.fromisoformat(row[k]) for k in
                ('inspection_issued_at','admission_checked_at','inspection_expires_at'))
            require(all(t.tzinfo is not None for t in (issued,checked,expires)) and issued <= checked < expires,
                    'Admission inspection time binding invalid')
            require(type(row['inspection_sha256']) is str and len(row['inspection_sha256']) == 64, 'Inspection binding absent')
            require(anchor is not None and row['anchor_sha256'] == p.sha(anchor), 'Claim baseline changed')
            actual[row['unit_id']] = row
        require(current == actual, 'Claims and audit history differ')
        require(set(meta) == {'version','fixture_key'} | ({'anchor'} if anchor else set()), 'Unexpected metadata')
        return anchor, actual

    @staticmethod
    def _fault(fault, phase, db):
        if fault is not None: fault(phase, db)  # Fixture fault injection only.

    def _bind(self, db, binding):
        self.audit(db)
        fresh = evidence(binding, self.reader, self.clock)
        anchor, rows = self.audit(db)
        if anchor is None:
            db.execute('INSERT INTO meta VALUES (?,?)', ('anchor', p.encoded(fresh)))
        else: require(anchor == fresh, 'Liability baseline changed; separate reconciliation required')
        return fresh, rows

    def admit(self, binding, unit_plan, fault=None):
        unit_plan = plan(unit_plan)
        with self.locked():
            with self.transaction() as db:
                self._fault(fault, 'transaction_started', db)
                anchor, rows = self._bind(db, binding)
                self._fault(fault, 'after_preflight', db)
                require(unit_plan['unit_id'] not in rows, 'Unit identity permanently consumed')
                require(unit_plan['request_id'] not in anchor['blocked'] and unit_plan['logical_id'] not in anchor['blocked']
                        and unit_plan['payload_sha256'] not in anchor['payloads'], 'Historical completed, uncertain or frozen identity excluded')
                for row in rows.values():
                    require(all(unit_plan[k] != row[k] for k in ('request_id','logical_id','payload_sha256')), 'Cross-unit request replay forbidden')
                require(not any(r['state'] in ('claimed','uncertain') for r in rows.values()), 'Uncertain callback claim blocks new admission')
                budget = anchor['inspection']['liabilities']
                amount = ticks(unit_plan['reserve_usd'])
                total = ticks(budget['estimated_reserved_usd']) + sum(r['reserve'] for r in rows.values()) + amount
                require(total <= ticks(budget['aggregate_cap_usd']), 'Aggregate exposure would exceed cap')
                row = {k:v for k,v in unit_plan.items() if k != 'reserve_usd'}
                row.update(reserve=amount, state='reserved', anchor_sha256=p.sha(anchor), fixture_only=True,
                           inspection_sha256=p.sha(binding), admission_checked_at=self.clock().isoformat(),
                           inspection_issued_at=binding['issued_at'], inspection_expires_at=binding['expires_at'])
                db.execute('INSERT INTO claims VALUES (?,?,?,?,?,?,?)',
                           tuple(row[k] for k in ('unit_id','request_id','logical_id','payload_sha256','reserve','state')) + (p.encoded(row),))
                self.event(db, 'admitted', row)
                self._fault(fault, 'before_final_revalidation', db)
                self._fault(fault, 'before_commit', db)
                require(evidence(binding, self.reader, self.clock) == anchor, 'Evidence changed before commit')
                self.audit(db); self.store.guard()
            self._fault(fault, 'after_commit', None)
        return deepcopy(row)

    def _transition(self, db, row, state, action):
        saved = db.execute('SELECT data FROM claims WHERE unit_id=?', (row['unit_id'],)).fetchone()
        require(saved is not None and json.loads(saved[0]) == row, 'Transition source changed')
        updated = deepcopy(row); updated['state'] = state
        db.execute('UPDATE claims SET state=?, data=? WHERE unit_id=?', (state, p.encoded(updated), row['unit_id']))
        self.event(db, action, updated)
        return updated

    def exercise(self, binding, uid, callbacks, fault=None):
        require(type(callbacks) is FixtureCallbacks, 'Only inert fixture callbacks are permitted')
        with self.locked():
            with self.transaction() as db:
                anchor, rows = self._bind(db, binding)
                require(uid in rows and rows[uid]['state'] == 'reserved', 'No repeat or recovery dispatch')
                require(not any(r['state'] in ('claimed','uncertain') for r in rows.values()), 'Another uncertain claim blocks callbacks')
                row = self._transition(db, rows[uid], 'claimed', 'execution_claimed')
                require(evidence(binding, self.reader, self.clock) == anchor, 'Evidence changed before execution claim commit')
                self.audit(db); self.store.guard()
            # Durable intent BEFORE any callback. A crash here consumes this unit.
            try:
                self._fault(fault, 'after_execution_claim', None)
                require(evidence(binding, self.reader, self.clock) == anchor, 'Evidence changed before fixture credential callback')
                credential = callbacks.credential()
                self._fault(fault, 'after_fixture_credential', None)
                require(evidence(binding, self.reader, self.clock) == anchor, 'Evidence changed before fixture dispatch callback')
                result = callbacks.dispatch(credential)
                self._fault(fault, 'after_fixture_dispatch', None)
                with self.transaction() as db:
                    self.audit(db); self._transition(db, row, 'fixture_completed', 'callback_completed'); self.audit(db)
                return result
            except BaseException:
                # If this reconciliation fails, the already durable 'claimed'
                # state still retains the full envelope and forbids another try.
                try:
                    with self.transaction() as db:
                        _, saved = self.audit(db)
                        if saved[uid]['state'] == 'claimed':
                            self._transition(db, saved[uid], 'uncertain', 'callback_uncertain')
                        self.audit(db)
                except BaseException:
                    pass  # Preserve the original error; durable claim still blocks replay.
                raise

    def recover(self, unit_id=None):
        """Read back only; SQLite may recover its hot journal in temporary storage."""
        with self.locked():
            self.store.guard()
            db = sqlite3.connect(self.store.path.as_uri() + '?mode=rw', uri=True, timeout=0.1)
            db.row_factory = sqlite3.Row
            try:
                db.execute('BEGIN'); anchor, rows = self.audit(db)
            finally: db.close()
        budget = anchor['inspection']['liabilities'] if anchor else None
        extra = sum(r['reserve'] for r in rows.values())
        return {'fixture_only': True, 'unit': deepcopy(rows.get(unit_id)) if unit_id else None,
                'claims': len(rows), 'retained_fixture_reserve_usd': money(extra),
                'reviewed_base_usd': budget['estimated_reserved_usd'] if budget else None,
                'simulated_total_usd': money(ticks(budget['estimated_reserved_usd']) + extra) if budget else None,
                'automatic_retry': False, 'release_performed': False, 'production_authorized': False,
                'current_liabilities_reverified': False, 'base_is_saved_snapshot': True}
