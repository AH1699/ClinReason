"""Atomic operator bridge; delivered public route, temporary mock enrollment only.

The outer atomic claim owns the entire unit envelope. The request ledger is a
child allocation ledger, NOT another project liability. Neither is enrolled in
production. Shared candidate/judge transport, codecs and scoring are unchanged.
"""
from contextlib import contextmanager
from copy import deepcopy
from datetime import timedelta
from pathlib import Path
from types import MappingProxyType
import json
import os
import sqlite3

from . import atomic_admission_v1 as atomic
from . import gated_controller_v3 as shared
from .intent_ledger_v1 import Registry as PriorRegistry
from .budget import require, sha, encoded, ticks, dollars, CAP

p = shared.p
VERSION = 'atomic-partner-operator-v1'
PRODUCTION_ENABLED = False
PRODUCTION_INTENTS = MappingProxyType({})
SECURE_CREDENTIAL_PROVIDERS = MappingProxyType({})
_ENROLLED = {}
_EXECUTING = {}


class ProductionResolver:
    def resolve(self, intent_digest):
        # Deliberately first: no file/config/DB/credential/provider I/O.
        raise PermissionError('Production operator disabled: no reviewed evidence/storage/provider enrollment')


class FixtureResolver:
    def __init__(self, key): self.key = key

    def resolve(self, intent_digest):
        record = _ENROLLED.get(self.key)
        require(record is not None and record['digest'] == intent_digest, 'Exact registered fixture enrollment required')
        require(record['resolver'] is self, 'Resolver substitution forbidden')
        return record['runtime']


@contextmanager
def fixture_enrollment(reader, clock, config):
    """Explicit fixture factory: isolated temp storage, no production bindings."""
    cfg = p.configuration(config)
    binding = atomic.liability.inspect(reader, clock())
    anchor = atomic.evidence(binding, reader, clock)
    base = ticks(anchor['inspection']['liabilities']['estimated_reserved_usd'])
    require(ticks(cfg['intent_cap_usd']) <= CAP-base, 'Current liabilities, not the legacy baseline, limit this intent')
    with atomic.temporary_store() as store:
        resolver = FixtureResolver(store.key)
        runtime = FixtureRuntime(store, reader, clock, binding, anchor)
        runtime.manifest = p.manifest(cfg, runtime.anchor, clock())
        runtime.digest = sha(runtime.manifest)
        _ENROLLED[store.key] = {'resolver':resolver, 'runtime':runtime, 'digest':runtime.digest,
                              'manifest':deepcopy(runtime.manifest)}
        try: yield resolver, runtime
        finally: _ENROLLED.pop(store.key, None)


class FixtureRuntime:
    mode = 'mock_http'

    def __init__(self, store, reader, clock, binding, evidence):
        self.store, self.reader, self.clock = store, reader, clock
        self.binding, self.evidence = deepcopy(binding), deepcopy(evidence)
        budget = evidence['inspection']['liabilities']
        self.anchor = {'version':VERSION, 'baseline_usd':budget['estimated_reserved_usd'],
                      'cap_usd':budget['aggregate_cap_usd'], 'historical_holds_usd':budget['historical_holds_usd'],
                      'original_5_hold_preserved':True, 'blocked':evidence['blocked'],
                      'evidence_sha256':sha(evidence)}
        self.path = store.directory/'execution.sqlite'
        self.inode = None
        self.active = False
        self.outer_reserve = None
        self.outer_total = None

    def admit(self, m=None):
        require(type(self) is FixtureRuntime, 'Only the concrete temporary runtime is enrolled')
        record = _ENROLLED.get(self.store.key)
        require(record is not None and record['runtime'] is self, 'Fixture enrollment expired')
        self.store.guard()
        require(sha(self.manifest) == self.digest == record['digest'] and self.manifest == record['manifest'],
                'Manifest/enrollment changed')
        if m is not None: require(m == self.manifest, 'Exact enrolled manifest required')
        t = self.clock()
        require(p.timestamp(self.manifest['created_at']) <= t < min(p.timestamp(self.manifest['deadline']),
                    p.timestamp(self.manifest['prices']['expires_at'])), 'Intent/price fixture expired')

    def fresh(self):
        self.admit()
        require(atomic.evidence(self.binding, self.reader, self.clock) == self.evidence,
                'Current liability/history evidence changed')

    def storage_path(self, path):
        self.admit()
        require(Path(path) == self.path and self.path.parent == self.store.directory, 'Exact child storage binding required')
        if self.inode is not None:
            require(not self.path.is_symlink() and self.path.exists(), 'Child ledger missing or symlinked')
            st = self.path.stat()
            require((st.st_dev,st.st_ino) == self.inode and st.st_nlink == 1, 'Child ledger identity changed')
        return self.path

    def execution_guard(self):
        uid = _EXECUTING.get(self.store.key)
        require(self.active and uid is not None, 'No bypass of atomic execution claim/project lock')
        writer = atomic.AdmissionWriter(self.store,self.reader,self.clock)
        with writer.transaction() as db:
            _, rows = writer.audit(db)
            require(uid in rows and rows[uid]['state']=='claimed' and rows[uid]['reserve']==self.outer_reserve,
                    'Durable execution claim missing or changed')
            require(ticks(self.anchor['baseline_usd'])+sum(r['reserve'] for r in rows.values())==self.outer_total,
                    'Outer liability allocation changed')


class Registry(PriorRegistry):
    """Reuse the frozen event audit/HTTP state machine; replace stale-base seams."""
    def __init__(self, runtime):
        runtime.admit()
        self.runtime, self.path, self.anchor = runtime, runtime.storage_path(runtime.path), deepcopy(runtime.anchor)
        self.bundle = p.shared.runner.panel()
        with self.connection() as db: self.guard(db)

    @classmethod
    def create(cls, runtime):
        runtime.admit(); path = runtime.storage_path(runtime.path)
        runtime.execution_guard()
        fd = os.open(path, os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW, 0o600)
        st = os.fstat(fd); os.close(fd); runtime.inode = (st.st_dev,st.st_ino)
        with sqlite3.connect(path) as db:
            db.execute('PRAGMA synchronous=FULL')
            db.executescript('''CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
                CREATE TABLE intents(id TEXT PRIMARY KEY,measurement TEXT UNIQUE NOT NULL,manifest TEXT NOT NULL);
                CREATE TABLE units(id TEXT PRIMARY KEY,intent TEXT NOT NULL,data TEXT NOT NULL);
                CREATE TABLE requests(id TEXT PRIMARY KEY,logical TEXT NOT NULL,attempt INTEGER NOT NULL,
                    intent TEXT NOT NULL,unit TEXT NOT NULL,data TEXT NOT NULL,UNIQUE(logical,attempt));
                CREATE TABLE banned(id TEXT PRIMARY KEY);
                CREATE TABLE events(seq INTEGER PRIMARY KEY,at TEXT,action TEXT,details TEXT,prev TEXT,hash TEXT);''')
            db.executemany('INSERT INTO meta VALUES (?,?)', [('anchor',encoded(runtime.anchor)),
                ('anchor_sha256',sha(runtime.anchor)), ('halted','false'), ('runtime_mode',runtime.mode)])
            db.executemany('INSERT INTO banned VALUES (?)', [(x,) for x in runtime.anchor['blocked']])
        return cls(runtime)

    def intent(self, config):
        require(config == self.runtime.manifest['operator_config'], 'Exact enrolled configuration required')
        return self.bind_exact_intent(self.runtime.manifest)

    def reserve(self, iid, uid, slot, attempt, ctx):
        rt = self.runtime
        rt.execution_guard()
        with self.connection(True) as db:
            rt.fresh(); self.guard(db, True); m = self.get_manifest(iid, db); rt.admit(m)
            require(type(slot) is int and 0 <= slot < 272 and type(attempt) is int and attempt in (0,1), 'Invalid logical attempt')
            row = m['rows'][slot]; logical = p.logical_id(row['id']); rid = sha({'logical':logical,'attempt':attempt})
            require(not db.execute('SELECT 1 FROM banned WHERE id IN (?,?)',(logical,rid)).fetchone(), 'Historical completed/uncertain identity blocked')
            require(not db.execute('SELECT 1 FROM requests WHERE id=?',(rid,)).fetchone(), 'Physical identity permanently consumed')
            require(ctx == self.context(m,slot,db), 'Exact payload/config/catalog binding failed')
            require(sha(ctx['payload']) not in rt.evidence['payloads'], 'Historical completed/uncertain/frozen payload blocked')
            allrows = self.requests(db); prior = [r for r in allrows if r['intent']==iid]
            require(not any(r['state'] in ('reserved','dispatched','unknown') for r in allrows), 'Pending liability blocks new requests')
            require(all(any(r['slot']==s and r['state']=='accepted' for r in prior) for s in range(slot)), 'Original order required')
            same = [r for r in allrows if r['logical']==logical]
            if attempt:
                require(row['kind']=='judge_first' and len(same)==1 and same[0]['attempt']==0 and same[0]['state']=='malformed'
                        and same[0]['recoverable'] and same[0]['context']==ctx and same[0]['intent']==iid, 'Only linked malformed judge recovery')
                require(sum(r['attempt'] for r in prior)<6, 'Whole-intent recovery ceiling')
                require(not any(r['slot']==slot-1 and r['attempt']==0 and r['state']=='malformed' for r in prior), 'Consecutive malformed judgments')
            else: require(not same, 'Logical request consumed across units')
            ur = db.execute('SELECT data FROM units WHERE id=? AND intent=?',(uid,iid)).fetchone()
            require(ur is not None, 'Unit binding absent'); unit = json.loads(ur[0]); require(unit['state']=='active', 'Unit closed')
            require(rt.clock()+timedelta(seconds=p.request_limits(m,row)['timeout_seconds']) < p.timestamp(unit['deadline']), 'Unit deadline risk')
            q = p.quote(m,row,ctx); amount = ticks(q['maximum_usd']); own = [r for r in prior if r['unit']==uid]
            require(len(prior)<m['operator_config']['intent_max_calls'] and len(own)<unit['max_calls'], 'Intent/unit request ceiling')
            require(sum(r['exposure'] for r in own)+amount <= ticks(unit['cap_usd']), 'Unit budget ceiling')
            require(sum(r['exposure'] for r in prior)+amount <= ticks(m['operator_config']['intent_cap_usd']), 'Intent budget ceiling')
            # Allocations are inside the already retained outer reserve, not
            # added to it again. The outer core owns the cumulative cap test.
            require(sum(r['exposure'] for r in allrows)+amount <= rt.outer_reserve and rt.outer_total <= CAP, 'Atomic envelope exhausted')
            r = {'id':rid,'logical':logical,'attempt':attempt,'intent':iid,'unit':uid,'slot':slot,'job_id':row['id'],
                 'context':ctx,'quote':q,'state':'reserved','exposure':amount,'estimate':None,'recoverable':False,
                 'linked':same[0]['id'] if attempt else None,'value':None,'capture':None,'billing':None,'failure':None}
            db.execute('INSERT INTO requests VALUES (?,?,?,?,?,?)',(rid,logical,attempt,iid,uid,encoded(r)))
            self.events(db,'reserved',{'request_id':rid,'request_sha256':sha(r)})
            rt.fresh()  # Revalidate inside the same claim transaction before commit.
        return rid

    def dispatch(self, rid):
        self.runtime.execution_guard()
        # Inert credential callback has occurred, but no fixture socket exists.
        with self.connection(True) as db:
            self.runtime.fresh(); self.guard(db,True); r=self.get_request(rid,db)
            m=self.get_manifest(r['intent'],db);self.runtime.admit(m)
            unit=json.loads(db.execute('SELECT data FROM units WHERE id=?',(r['unit'],)).fetchone()[0])
            require(r['state']=='reserved' and unit['state']=='active','Dispatch consumed or unit closed')
            require(self.runtime.clock()+timedelta(seconds=p.request_limits(m,m['rows'][r['slot']])['timeout_seconds'])
                    < p.timestamp(unit['deadline']),'Deadline before socket')
            r['state']='dispatched';self.update(db,r,'dispatch_intent')
            self.runtime.fresh()

    def snapshot(self):
        # Reuse complete audit replay, then replace every legacy budget field.
        snap = super().snapshot()
        base = ticks(self.anchor['baseline_usd']); total = self.runtime.outer_total
        require(total is not None, 'No outer envelope')
        # Unexpected measured overage is visible, never hidden by an envelope.
        excess = max(0,ticks(snap['simulated_additional_exposure_usd'])-self.runtime.outer_reserve)
        total += excess
        snap.update(baseline_usd=dollars(base), real_remaining_usd=dollars(CAP-base),
                    simulated_combined_exposure_usd=dollars(total), simulated_remaining_usd=dollars(CAP-total),
                    available_for_new_dispatch_usd=dollars(0 if snap['halted'] else max(0,self.runtime.outer_reserve-
                        ticks(snap['simulated_additional_exposure_usd']))), cap_exceeded=total>CAP,
                    outer_retained_reserve_usd=dollars(self.runtime.outer_reserve),
                    child_excess_over_envelope_usd=dollars(excess),
                    child_allocations_counted_again=False, accounting='base_plus_all_outer_envelopes_once')
        return snap


def run_authorized(intent_digest, uid, *, resolver=None, faults=None, fault=None):
    """Public operator entrypoint: default closed; fixtures traverse delivered core."""
    if resolver is None:
        rt = ProductionResolver().resolve(intent_digest)
    else:
        require(type(resolver) is FixtureResolver, 'Only registered concrete fixture resolver accepted')
        rt = resolver.resolve(intent_digest)
    # Resolution always converges here; a production resolver is not currently
    # enrolled. Tests substitute its result, never its execution/controller path.
    require(type(rt) is FixtureRuntime and rt.digest==intent_digest, 'Exact resolved runtime/intent required')
    rt.admit(); rt.fresh()
    m = rt.manifest
    core_runtime = atomic.FixtureRuntime(rt.store, rt.reader, rt.clock)
    writer = core_runtime.resolve()
    envelope = {'unit_id':uid, 'request_id':sha({'intent':intent_digest,'unit':uid}),
                'logical_id':sha({'operator':VERSION,'measurement':m['measurement_sha256']}),
                'payload_sha256':sha({'operator':VERSION,'rows':m['rows'],'config':m['config']}),
                'reserve_usd':m['operator_config']['unit_cap_usd']}
    atomic.admit_unit(rt.binding,envelope,runtime=core_runtime,fault=fault)
    with writer.locked():
        with writer.transaction() as db:
            anchor, rows = writer._bind(db,rt.binding)
            require(rows[uid]['state']=='reserved' and not any(r['state'] in ('claimed','uncertain') for r in rows.values()), 'No repeat/uncertain execution')
            row = writer._transition(db,rows[uid],'claimed','execution_claimed')
            rt.outer_reserve = row['reserve']
            rt.outer_total = ticks(rt.anchor['baseline_usd']) + sum(r['reserve'] for r in rows.values())
            rt.fresh(); writer.audit(db)
        try:
            writer._fault(fault,'after_execution_claim',None)
            rt.fresh(); rt.active = True; _EXECUTING[rt.store.key] = uid
            reg = Registry.create(rt); iid = reg.intent(m['operator_config'])
            reason = shared.execute_unit(reg,iid,uid,faults=faults)
            report = shared.report_registry(reg)
            state = 'uncertain' if report['budget']['halted'] else 'fixture_completed'
            with writer.transaction() as db:
                writer.audit(db); writer._transition(db,row,state,'callback_uncertain' if state=='uncertain' else 'callback_completed'); writer.audit(db)
            report.update(operator=VERSION, terminal_reason=reason, fixture_only=True,
                          production_enabled=False, provider_calls=0, real_budget=deepcopy(anchor['inspection']['liabilities']),
                          outer_state=state, outer_envelope_usd=dollars(rt.outer_reserve),
                          simulated_total_usd=report['budget']['simulated_combined_exposure_usd'], new_real_estimate_usd='0.000000',
                          new_real_reservation_usd='0.000000', own_production_overlay_enrolled=False)
            return report
        except BaseException:
            try:
                with writer.transaction() as db:
                    _, saved = writer.audit(db)
                    if saved[uid]['state']=='claimed': writer._transition(db,saved[uid],'uncertain','callback_uncertain')
            except BaseException: pass  # Durable claimed state already forbids replay.
            raise
        finally:
            rt.active = False
            _EXECUTING.pop(rt.store.key,None)
