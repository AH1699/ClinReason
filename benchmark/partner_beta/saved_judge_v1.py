"""Exact saved-answer v2 judges through a single sequential retained envelope.

Generic journal/HTTP primitives are reused, NOT finer-v3 scoring or data. The
default resolver denies. A separately sealed one-unit binding is required for
real execution; fixtures replace that lower enrollment/credential/HTTP seam.
"""
from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
import os
import sqlite3

from . import saved_judge_history_v1 as history
from . import failure_phase_v1 as phases
from .adapter import strict_json
from .budget import ticks, dollars

p = history.p
saved = history.saved
refs = saved.refs
atomic = history.atomic
base = phases.old
VERSION = 'saved-judge-v1-sequential'
ENDPOINT = 'https://generativelanguage.googleapis.com/v1beta/interactions'
CAP = ticks('50'); OUTER = ticks('2'); BASE = ticks('35.923258')
SOURCES = ('benchmark/partner_beta/saved_judge_v1.py',
           'benchmark/partner_beta/saved_judge_history_v1.py',
           'benchmark/partner_beta/saved_judge_report_v1.py',
           'benchmark/partner_beta/saved_judge_live_v1.py',
           'scripts/saved_judge_v1.py')


def now(): return datetime.now(timezone.utc)


def trusted_registration(identity):
    from .saved_judge_live_v1 import registration
    return registration(identity)


def secure_credential(profile):
    from .saved_judge_live_v1 import credential
    return credential(profile)


def evidence_reader(): return history.DiskHistory()


def sources(): return {name: p.digest(p.ROOT/name) for name in SOURCES}


def price_guard(price, clock, *, before_dispatch=True):
    p.require(price['model'] == refs.MODEL and price['endpoint'] == ENDPOINT and
              price['service_tier'] == 'standard' and price['tools'] is False and
              price['output_includes_thinking'] is True, 'Exact public pricing scope required')
    for key in ('input_usd_per_million', 'output_usd_per_million'):
        p.require(type(price[key]) is str and Decimal(price[key]).is_finite() and Decimal(price[key]) > 0,
                  'Positive exact public price required')
    start, end = map(datetime.fromisoformat, (price['observed_at'], price['valid_until']))
    p.require(start.tzinfo is not None and end.tzinfo is not None and
              start <= clock() < end and (not before_dispatch or clock()+timedelta(seconds=240) <= end) and
              end-start <= timedelta(hours=24), 'Public price/model evidence stale or unzoned')


def request_cost(payload, price):
    n = len(p.encoded(payload).encode()); inp = 4*n+8192; out = 65536
    token = (Decimal(inp)*Decimal(price['input_usd_per_million']) +
             Decimal(out)*Decimal(price['output_usd_per_million']))/1000000
    return {'input_scenario_tokens': inp, 'output_scenario_tokens': out,
            'proposed_request_reserve_usd': dollars(ticks(token*Decimal('1.30')+Decimal('.05'))),
            'not_a_billing_cap': True}


def compile_plan(price):
    snap = saved.load_saved()
    jobs = []
    for source in snap['prospective_judges']:
        ctx = source['context']
        p.require(ctx['model'] == refs.MODEL and ctx['payload'] == refs.payload(p.ROOT, ctx['packet']) and
                  p.sha(ctx['payload']) == source['payload_sha256'], 'Exact complete-input v2 payload required')
        jobs.append({'prospective_request_id': source['prospective_id'],
                     'payload': deepcopy(ctx['payload']), 'packet': deepcopy(ctx['packet']),
                     'payload_sha256': source['payload_sha256'], 'row': deepcopy(source['row']),
                     'candidate_source_identities': source['candidate_source_identities'],
                     'proposed_cost': request_cost(ctx['payload'], price)})
    p.require(len(jobs) == 12, 'Exactly twelve prospective judges; no candidate dispatch')
    return {'version': VERSION, 'import_receipt_sha256': history.PRIOR_SHA,
            'import_snapshot': snap, 'requests': jobs, 'provider': {'model': refs.MODEL, 'endpoint': ENDPOINT},
            'max_calls': 12, 'outer_usd': '2.000000', 'base_usd': '35.923258',
            'price': deepcopy(price), 'retry': False, 'resume': False, 'successor': False}


def decode(plan, job, status, body):
    raw = value = bill = None; reason = 'format_identity_or_provider'
    try:
        raw = strict_json(body, 2097152)
        p.require(raw['model'] == refs.MODEL, 'Wrong billed model')
        usage = raw['usage']; keys = ('total_input_tokens', 'total_output_tokens', 'total_thought_tokens', 'total_tokens')
        p.require(all(type(usage.get(k)) is int and usage[k] >= 0 for k in keys), 'Unknown usage')
        inp, out = usage[keys[0]], usage[keys[1]]+usage[keys[2]]
        p.require(inp+out == usage[keys[3]] and raw.get('fees_uncertain') is not True, 'Unknown charges')
        price = plan['price']; q = job['proposed_cost']
        token = (Decimal(inp)*Decimal(price['input_usd_per_million']) +
                 Decimal(out)*Decimal(price['output_usd_per_million']))/1000000
        amount = ticks(token*Decimal('1.30')+Decimal('.05'))
        bill = {'reported': {k: usage[k] for k in keys}, 'token_estimate_usd': dollars(ticks(token)),
                'estimated_reserved_usd': dollars(amount), 'invoice_verified': False,
                'unexpected': inp > q['input_scenario_tokens'] or out > q['output_scenario_tokens'] or
                              amount > ticks(q['proposed_request_reserve_usd']) or status != 200}
    except (ValueError, KeyError, TypeError, AttributeError): pass
    try:
        p.require(status == 200, 'Not HTTP 200')
        value = refs.decode(raw, job['packet']); reason = None
    except (ValueError, KeyError, TypeError, AttributeError): pass
    if bill is None or bill['unexpected']: reason = 'unknown_or_unexpected_usage'
    return value, bill, reason


def file_identity(path):
    st = path.stat()
    p.require(path.is_file() and not path.is_symlink() and st.st_nlink == 1 and
              st.st_uid == os.getuid() and st.st_mode & 0o077 == 0, 'Private regular owned file required')
    return st.st_dev, st.st_ino


class Store:
    """Exactly enrolled own files and a shared stable project-wide lock."""
    def __init__(self, record, *, replay_inodes=None):
        self.record = record; self.binding = record['storage']
        self.directory = Path(self.binding['directory']); self.path = self.directory/'claims.sqlite'
        self.lock_path = Path(self.binding['lock_path']); self.key = p.sha(self.binding)
        self.inodes = {} if replay_inodes is None else {k:tuple(v) for k,v in replay_inodes.items()}
        self.writes = set(); self.guard()

    def guard(self):
        d = self.directory; st = d.stat(); b = self.binding
        p.require(d.is_absolute() and d.is_dir() and not any(x.is_symlink() for x in (d, *d.parents)) and
                  d != p.ROOT and not p.ROOT.is_relative_to(d) and
                  (st.st_dev, st.st_ino, st.st_uid) == (b['device'], b['inode'], b['owner_uid']) and
                  st.st_uid == os.getuid() and st.st_mode & 0o077 == 0, 'Enrolled directory changed')
        p.require(file_identity(self.lock_path) == tuple(b['lock_inode']), 'Shared project lock changed')
        for name, inode in self.inodes.items():
            p.require(file_identity(d/name) == inode, 'Own file changed/missing; never recreate')
        permitted = set(self.inodes) | {name+'-journal' for name in self.writes}
        # A fixture lock can live in the temporary directory; production lock is external.
        if self.lock_path.parent == d: permitted.add(self.lock_path.name)
        p.require(set(x.name for x in d.iterdir()) <= permitted, 'Unknown own file or partial initialization')
        for name in self.writes:
            side = d/(name+'-journal')
            if side.exists(): file_identity(side)

    def own(self):
        self.guard()
        return tuple(str(x.relative_to(p.ROOT)) for x in self.directory.iterdir()
                     if history.liability.LEDGER_NAME.search(x.name) and x.is_relative_to(p.ROOT))

    def register(self, path):
        p.require(path.parent == self.directory and path.name in ('claims.sqlite', 'judge-execution.sqlite')
                  and path.name not in self.inodes, 'Exact new own file only')
        self.inodes[path.name] = file_identity(path); self.guard()

    @contextmanager
    def writing(self, name):
        p.require(name in self.inodes and name not in self.writes, 'Unregistered/concurrent own write')
        self.writes.add(name)
        try: yield
        finally:
            self.writes.remove(name); self.guard()

    def prepare(self):
        self.guard()
        fd = os.open(self.path, os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW, 0o600); os.close(fd)
        self.register(self.path)
        with self.writing(self.path.name), sqlite3.connect(self.path) as db:
            db.executescript('PRAGMA journal_mode=DELETE; PRAGMA synchronous=FULL; CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT NOT NULL); CREATE TABLE claims(unit_id TEXT PRIMARY KEY,request_id TEXT UNIQUE NOT NULL,logical_id TEXT UNIQUE NOT NULL,payload_sha256 TEXT UNIQUE NOT NULL,reserve INTEGER NOT NULL CHECK(reserve>0),state TEXT NOT NULL,data TEXT NOT NULL); CREATE TABLE events(seq INTEGER PRIMARY KEY,body TEXT NOT NULL,hash TEXT NOT NULL);')
            db.executemany('INSERT INTO meta VALUES (?,?)', [('version', atomic.VERSION), ('fixture_key', self.key)])


class Writer(atomic.AdmissionWriter):
    def __init__(self, rt): self.rt = rt; self.store = rt.store; self.clock = rt.clock

    @contextmanager
    def transaction(self):
        with self.store.writing(self.store.path.name), super().transaction() as db: yield db

    def claim_locked(self):
        rt = self.rt; rt.fresh(); history.check_jobs(rt.anchor, rt.plan['requests'])
        with self.transaction() as db:
            anchor, rows = self.audit(db)
            p.require(anchor is None and not rows, 'One admission only; consumed or partial store')
            db.execute('INSERT INTO meta VALUES (?,?)', ('anchor', p.encoded(rt.anchor)))
            row = {'unit_id': rt.uid, 'request_id': p.sha({'unit': rt.identity}),
                   'logical_id': p.sha([x['prospective_request_id'] for x in rt.plan['requests']]),
                   'payload_sha256': p.sha([x['payload_sha256'] for x in rt.plan['requests']]),
                   'reserve': OUTER, 'state': 'reserved', 'anchor_sha256': p.sha(rt.anchor),
                   'fixture_only': rt.record['test_only'], 'inspection_sha256': p.sha(rt.binding),
                   'admission_checked_at': rt.clock().isoformat(),
                   'inspection_issued_at': rt.binding['issued_at'], 'inspection_expires_at': rt.binding['expires_at']}
            p.require(BASE+OUTER <= CAP, 'Aggregate cap risk')
            db.execute('INSERT INTO claims VALUES (?,?,?,?,?,?,?)', tuple(row[k] for k in
                ('unit_id','request_id','logical_id','payload_sha256','reserve','state'))+(p.encoded(row),))
            self.event(db, 'admitted', row)
            claimed = self._transition(db, row, 'claimed', 'execution_claimed')
            self.audit(db); rt.fresh()
        rt.active = True
        return claimed


class Runtime:
    mode = 'production'
    def __init__(self, record, identity):
        p.require(record == trusted_registration(identity) and p.sha(record) == identity and
                  record['version'] == VERSION, 'Exact sealed registration required')
        self.record = deepcopy(record); self.identity = identity; self.clock = now
        self.plan = deepcopy(record['plan']); self.evidence = self.plan['price']
        self.implementation = deepcopy(record['implementation']); self.uid = record['unit_id']
        self.started = self.clock(); self.last_checked = self.started
        a = record['authorization']
        p.require(a['max_calls'] == 12 and a['reserve_usd'] == '2.000000' and a['cap_usd'] == '50.000000'
                  and a['unit_seconds'] == 3600 and a['no_successor'] is True, 'Exact finite authority required')
        self.deadline = min(self.started+timedelta(seconds=3600), datetime.fromisoformat(a['valid_until']),
                            datetime.fromisoformat(self.evidence['valid_until']))
        self.store = Store(record); self.reader = evidence_reader(); self.active = False
        self.outer = OUTER; self.outer_total = BASE+OUTER
        self.path = self.store.directory/'judge-execution.sqlite'; self.inode = None
        self.anchor = None; self.binding = None; self.checks = []
        self.transport_manifest = {'rows': [{'kind': 'judge_first', 'model': refs.MODEL} for _ in range(12)],
                                   'judge_endpoint': ENDPOINT, 'fixture_only': record['test_only']}
        self.fresh()

    def admit(self, manifest=None, *, before_dispatch=True):
        p.require(trusted_registration(self.identity) == self.record and p.sha(self.record) == self.identity and
                  self.plan == self.record['plan'], 'Frozen registration/plan drift')
        p.require(self.implementation == sources(), 'Implementation changed')
        p.require(manifest is None or manifest == self.transport_manifest, 'Transport manifest changed')
        p.require(len(self.plan['requests']) == 12 and self.plan['import_receipt_sha256'] == history.PRIOR_SHA,
                  'Exact imported source/dispatch count required')
        price_guard(self.evidence, self.clock, before_dispatch=before_dispatch)
        p.require(datetime.fromisoformat(self.record['authorization']['not_before']) <= self.clock(), 'Future authority')
        for job, source in zip(self.plan['requests'], self.plan['import_snapshot']['prospective_judges']):
            p.require(job['payload'] == source['context']['payload'] == refs.payload(p.ROOT, job['packet']) and
                      job['packet'] == source['context']['packet'] and
                      job['payload_sha256'] == p.sha(job['payload']) == source['payload_sha256'] and
                      job['prospective_request_id'] == source['prospective_id'] and job['row'] == source['row'] and
                      job['candidate_source_identities'] == source['candidate_source_identities'] and
                      job['proposed_cost'] == request_cost(job['payload'], self.evidence), 'Exact v2 judge binding changed')

    def fresh(self, *, before_dispatch=True):
        boundary_start = self.clock()
        self.admit(before_dispatch=before_dispatch); self.store.guard()
        anchor, binding = history.inspect(self.reader, self.clock, self.store.own())
        p.require(self.anchor is None or self.anchor == anchor, 'Current historical liabilities/identity drift')
        self.anchor, self.binding = anchor, binding
        history.check_jobs(anchor, self.plan['requests'])
        if self.active: self.execution_guard()
        self.last_checked = self.time_guard(before_dispatch=before_dispatch)
        self.checks.append({'at': self.last_checked.isoformat(), 'started_at':boundary_start.isoformat(),
                            'before_dispatch': before_dispatch,
                            'inspection_expires': binding['expires_at'], 'deadline': self.deadline.isoformat()})

    def time_guard(self, *, before_dispatch=True):
        current = self.clock()
        p.require(current.tzinfo is not None and current >= self.last_checked, 'Clock reversed/unzoned')
        expiry = datetime.fromisoformat(self.binding['expires_at'])
        p.require(datetime.fromisoformat(self.binding['issued_at']) <= current < expiry, 'Inspection expired')
        if before_dispatch:
            # A whole 240s provider timeout plus separate local pre/post work.
            # Inspection TTL applies to the next dispatch; unit/evidence expiry
            # additionally leaves conservative local-work room.
            room = self.record['authorization']['local_work_room_seconds']
            p.require(type(room) is int and room >= 60 and
                      current+timedelta(seconds=240) <= expiry and
                      current+timedelta(seconds=240+room) <= self.deadline, 'Insufficient request AND local-work deadline room')
        return current

    def storage_guard(self):
        self.store.guard()
        p.require(self.path == self.store.directory/'judge-execution.sqlite', 'Child path changed')
        if self.inode is not None: p.require(file_identity(self.path) == self.inode, 'Child identity changed')

    def execution_guard(self):
        p.require(self.active, 'Durable claim required')
        with Writer(self).transaction() as db:
            anchor, rows = Writer(self).audit(db)
            p.require(anchor == self.anchor and len(rows) == 1 and rows[self.uid]['state'] == 'claimed'
                      and rows[self.uid]['reserve'] == OUTER and
                      BASE+sum(x['reserve'] for x in rows.values()) == self.outer_total <= CAP, 'Own accounting drift')

    def credential(self, profile):
        self.fresh(); self.execution_guard()
        p.require(profile == {k: self.record['account'][k] for k in ('endpoint','auth_style','model')},
                  'Credential destination changed')
        return secure_credential(profile)


class Unit(base.Unit):
    @classmethod
    def create(cls, rt):
        rt.execution_guard(); rt.fresh(); rt.storage_guard()
        fd = os.open(rt.path, os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW, 0o600); os.close(fd)
        rt.store.register(rt.path); rt.inode = file_identity(rt.path)
        meta = {'manifest_sha256': p.sha(rt.plan), 'fixture': rt.record['test_only'], 'closed': False,
                'stop_reason': None, 'started_at': rt.started.isoformat(), 'deadline': rt.deadline.isoformat(),
                'registration_sha256': rt.identity, 'registration': deepcopy(rt.record)}
        with rt.store.writing(rt.path.name), sqlite3.connect(rt.path) as db:
            db.executescript('PRAGMA synchronous=FULL; CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT); CREATE TABLE requests(pos INTEGER PRIMARY KEY,id TEXT UNIQUE,data TEXT); CREATE TABLE events(seq INTEGER PRIMARY KEY,data TEXT,prev TEXT,hash TEXT);')
            db.execute('INSERT INTO meta VALUES (?,?)', ('unit', p.encoded(meta)))
        unit = cls(rt)
        with unit.transaction() as db: unit.event(db, 'admitted', meta)
        return unit

    @contextmanager
    def transaction(self):
        with self.rt.store.writing(self.path.name), super().transaction() as db: yield db

    def reserve(self, pos):
        p.require(type(pos) is int and 0 <= pos < 12, 'At most twelve judges; no refill')
        self.rt.execution_guard(); self.rt.fresh(); self.snapshot()
        with self.transaction() as db:
            meta, rows = self.meta(db), self.records(db)
            p.require(not meta['closed'] and pos == len(rows) and all(x['state'] == 'accepted' for x in rows),
                      'Closed/consumed/uncertain/order boundary')
            job = self.m['requests'][pos]; amount = ticks(job['proposed_cost']['proposed_request_reserve_usd'])
            p.require(sum(x['exposure'] for x in rows)+amount <= self.rt.outer, 'Next allocation cannot fit unit envelope')
            row = {'position': pos, 'id': job['prospective_request_id'], 'payload_sha256': job['payload_sha256'],
                   'state': 'reserved', 'exposure': amount, 'billing': None, 'value': None, 'capture': None, 'failure': None}
            db.execute('INSERT INTO requests VALUES (?,?,?)', (pos, row['id'], p.encoded(row)))
            self.event(db, 'reserved', row); self.rt.time_guard()
        return row

    def snapshot(self):
        value = super().snapshot()
        p.require(len(value['requests']) <= 12 and value['dispatches'] <= 12, 'Dispatch ceiling changed')
        value['planned'] = 12
        value['estimated_reserved_total_usd'] = value.pop('simulated_total_usd')
        value['remaining_usd'] = value.pop('simulated_remaining_usd')
        return value

    def transition(self, pos, state, **kwargs):
        row = super().transition(pos, state, **kwargs)
        if not self.rt.record['test_only']:
            emit('durable_dispatch_intent' if state == 'dispatched' else 'request_recorded',
                 self.rt, position=pos, request_id=row['id'], state=state,
                 estimated_exposure_usd=dollars(row['exposure']),
                 http_status=row['capture']['status'] if row['capture'] else None)
        return row


class Registry(phases.Registry):
    def reserve(self, iid, uid, slot, attempt, ctx):
        p.require(type(slot) is int and 0 <= slot < 12, 'Exact judge-only ceiling')
        return super().reserve(iid, uid, slot, attempt, ctx)

    def complete(self, rid, response, capture, dispatched_at):
        row = self.row(rid); rt = self.runtime; job = self.unit.m['requests'][row['position']]
        failure = None; phases.enter(self.trace, 'post_response_guard')
        try: rt.fresh(before_dispatch=False)
        except (ValueError, KeyError, TypeError, OSError) as exc:
            phases.fail(self.trace, exc); failure = 'post_response_integrity_failure'
        if rt.clock()-dispatched_at > timedelta(seconds=240) or rt.clock() > rt.deadline:
            if failure is None:
                phases.enter(self.trace, 'post_response_time_guard'); phases.fail(self.trace, category='time_limit')
            failure = failure or 'post_response_time_overrun'
        phases.enter(self.trace, 'output_validation')
        value, bill, issue = decode(self.unit.m, job, response['http_status'], response['raw'])
        if failure is None and issue is not None:
            phases.fail(self.trace, category='usage_unresolved' if issue == 'unknown_or_unexpected_usage' else 'output_rejected')
        failure = failure or issue
        phases.enter(self.trace, 'result_record')
        return self.unit.transition(row['position'], 'accepted' if failure is None else 'rejected',
            capture=base.normalize_capture(capture), value=value, bill=bill,
            failure=None if failure is None else phases.safe_failure(self.trace, failure))


class HTTPAttempt(phases.HTTPAttempt):
    def __init__(self, unit):
        p.require(type(unit) is Unit and type(unit.rt) is Runtime, 'Exact saved-judge runtime required')
        base.HTTPAttempt.__init__(self, Registry(unit, phases.Trace()))
        self.credential_supplier = self._credential

    def _credential(self, profile):
        phases.enter(self.registry.trace, 'pre_credential_guard'); self.runtime.fresh()
        p.require(profile == {k: self.runtime.record['account'][k] for k in ('endpoint','auth_style','model')},
                  'Credential destination changed')
        phases.enter(self.registry.trace, 'credential_lookup')
        return secure_credential(profile)


class ProductionResolver:
    def resolve(self, identity): return Runtime(trusted_registration(identity), identity)


def emit(event, rt, **fields):
    print(p.encoded({'event':event,'at':rt.clock().isoformat(),'unit_id':rt.uid,**fields}),flush=True)


def run_authorized(identity):
    rt = ProductionResolver().resolve(identity); writer = Writer(rt)
    with writer.locked():
        rt.fresh(); rt.store.prepare(); claimed = writer.claim_locked()
        if not rt.record['test_only']:emit('paid_admission', rt, reserve_usd='2.000000', estimated_reserved_usd='37.923258')
        unit = None
        try:
            unit = Unit.create(rt); reason = 'all_twelve_completed'
            for pos, job in enumerate(rt.plan['requests']):
                try:
                    row = HTTPAttempt(unit).exchange(identity, rt.uid, pos, 0, {'payload': job['payload']})
                except (ValueError, KeyError, TypeError, OSError):
                    reason = 'boundary_or_transport_stop'; break
                if row['state'] != 'accepted': reason = 'rejected_or_unresolved'; break
            unit.close(reason); result = unit.snapshot()
            with writer.transaction() as db:
                writer.audit(db)
                writer._transition(db, claimed, 'fixture_completed' if reason == 'all_twelve_completed' else 'uncertain',
                                   'callback_completed' if reason == 'all_twelve_completed' else 'callback_uncertain')
                writer.audit(db)
            if not rt.record['test_only']:emit('closed',rt,reason=reason,dispatches=result['dispatches'])
            return {'version': VERSION, 'unit_id': rt.uid, 'test_only': rt.record['test_only'],
                    'terminal_reason': reason, 'snapshot': result, 'checks': rt.checks,
                    'store_inodes':deepcopy(rt.store.inodes),
                    'no_resume': True, 'automatic_successor': False}
        except BaseException:
            try:
                with writer.transaction() as db:
                    _, rows = writer.audit(db)
                    if rows[rt.uid]['state'] == 'claimed': writer._transition(db, rows[rt.uid], 'uncertain', 'callback_uncertain')
            except BaseException: pass
            raise ValueError('Unit stopped; preserve claims and journal, no retry') from None
        finally: rt.active = False
