"""Prospective finer-v3 execution facade, temporary fixture enrollment ONLY.

The delivered facade uses the existing atomic liability/identity writer and
frozen journal primitives. Production resolution is unconditional denial before
I/O. Child allocations belong inside one retained envelope, never on top of it.
"""
from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime, timedelta
from decimal import Decimal
from types import MappingProxyType
import hashlib
import base64
import os
import sqlite3

from . import atomic_admission_v1 as atomic
from . import finer_validation_plan_v3 as proposal
from . import finer_pilot_live_v1 as journal
from .adapter import strict_json
from .budget import ticks, dollars

p = proposal.p
VERSION = 'finer-atomic-v3-readiness-v1'
PLAN = 'data/proposals/finer_stage_v3_validation_plan_v1.json'
PLAN_SHA = '3ddfea3c08b5a044250677c379fa7a6ee45312d5cdab30d5c18115c4bce4a2b0'
EVIDENCE = 'data/audit/finer_v3_public_evidence_v1.json'
EVIDENCE_SHA = '393f5273c7897a553efb818fdb86d92f674e4bf2c07ab68668c20d60760024ab'
PRODUCTION_ENABLED = False
PRODUCTION_INTENTS = MappingProxyType({})
SECURE_CREDENTIAL_PROVIDERS = MappingProxyType({})
_ENROLLED = {}
IMPLEMENTATION = (
    'benchmark/partner_beta/finer_atomic_v3.py', 'scripts/finer_atomic_v3.py',
    'benchmark/partner_beta/atomic_admission_v1.py', 'benchmark/partner_beta/partner_liability_binding_v1.py',
    'benchmark/partner_beta/finer_validation_plan_v3.py', 'benchmark/partner_beta/finer_pilot_live_v1.py',
    'benchmark/partner_beta/adapter.py', 'benchmark/partner_beta/budget.py',
    'benchmark/partner_beta/prospective_reporting_v1.py')


class ProductionResolver:
    def resolve(self, identity):
        raise PermissionError('Production finer-v3 disabled before evidence, storage, credentials or dispatch')


class FixtureResolver:
    def __init__(self, key): self.key = key
    def resolve(self, identity):
        rt = _ENROLLED.get(self.key)
        p.require(rt is not None and rt.resolver is self and rt.identity == identity,
                  'Exact fictional enrollment required')
        return rt


def read_inputs():
    p.require(p.digest(p.ROOT/PLAN) == PLAN_SHA and p.digest(p.ROOT/EVIDENCE) == EVIDENCE_SHA,
              'Frozen proposal or refreshed evidence changed')
    return p.read(p.ROOT/PLAN)['plan'], p.read(p.ROOT/EVIDENCE)


@contextmanager
def fixture_enrollment(reader, clock):
    plan, evidence = read_inputs()
    binding = atomic.liability.inspect(reader, clock())
    anchor = atomic.evidence(binding, reader, clock)
    p.require(plan == proposal.build(anchor['inspection']['liabilities']), 'Exact source/price/budget plan required')
    p.require(evidence['model'] == plan['provider']['model'] and evidence['endpoint'] == plan['provider']['endpoint']
              and evidence['generation_config'] == plan['provider']['generation_config'], 'Provider/settings mismatch')
    for key in ('input_usd_per_million', 'output_including_thinking_usd_per_million'):
        p.require(evidence[key] == plan['price_evidence']['saved'][key], 'Reprice changed rates offline')
    for row in plan['requests']:
        p.require(row['prospective_request_id'] not in anchor['blocked']
                  and row['payload_sha256'] not in anchor['payloads'], 'Closed or uncertain pilot identity/payload blocked')
    with atomic.temporary_store() as store:
        rt = FixtureRuntime(store, reader, clock, plan, evidence, anchor)
        _ENROLLED[store.key] = rt
        try:
            rt.fresh()
            yield rt.resolver, rt
        finally:
            _ENROLLED.pop(store.key, None)


class FixtureRuntime:
    def __init__(self, store, reader, clock, plan, evidence, anchor):
        self.store, self.reader, self.clock = store, reader, clock
        self.plan, self.evidence, self.anchor = deepcopy(plan), deepcopy(evidence), deepcopy(anchor)
        self.identity = p.sha({'version':VERSION, 'plan':PLAN_SHA, 'evidence':EVIDENCE_SHA})
        self.plan_hash = p.sha(plan)
        self.evidence_hash = p.sha(evidence)
        self.implementation = {path:p.digest(p.ROOT/path) for path in IMPLEMENTATION}
        self.resolver = FixtureResolver(store.key)
        self.started = clock()
        self.deadline = min(self.started+timedelta(seconds=3600), datetime.fromisoformat(evidence['valid_until']))
        self.last_checked = self.started
        self.binding = None
        self.path = store.directory/'finer-execution.sqlite'
        self.inode = None
        self.active = False
        self.outer = None
        self.outer_total = None
        self.uid = None
        self.checks = []

    def fresh(self, *, before_dispatch=True):
        p.require(_ENROLLED.get(self.store.key) is self, 'Fixture enrollment expired')
        self.store.guard()
        p.require(p.sha(self.plan) == self.plan_hash, 'Exact frozen plan required')
        p.require(p.sha(self.evidence) == self.evidence_hash, 'Exact evidence record required')
        p.require(p.digest(p.ROOT/PLAN) == PLAN_SHA and p.digest(p.ROOT/EVIDENCE) == EVIDENCE_SHA,
                  'Bound plan/evidence changed')
        for path, expected in self.plan['source_sha256'].items():
            p.require(p.digest(p.ROOT/path) == expected, 'Bound source changed')
        for path, expected in self.implementation.items():
            p.require(p.digest(p.ROOT/path) == expected, 'Prospective implementation changed')
        now = self.clock()
        p.require(now.tzinfo is not None and now >= self.last_checked, 'Clock reversed or unzoned')
        p.require(datetime.fromisoformat(self.evidence['observed_at']) <= now, 'Evidence not yet observed')
        if before_dispatch:
            p.require(now+timedelta(seconds=240) <= self.deadline, 'Whole timeout must fit unit/evidence deadline')
        # New read-only inspection under the execution lock at each boundary.
        # It has the SAME liability/history anchor; only its time binding renews.
        binding = atomic.liability.inspect(self.reader, now)
        fresh = atomic.evidence(binding, self.reader, self.clock)
        p.require(fresh == self.anchor, 'Liability/history/source inventory drift; reconcile separately')
        self.binding = binding
        # Collection itself consumes wall time. Check the ending clock, not the
        # clock captured before reading and hashing evidence.
        finished=self.time_guard(before_dispatch=before_dispatch)
        self.last_checked = finished
        self.checks.append({'at':now.isoformat(), 'verified_at':finished.isoformat(),
                            'before_dispatch':before_dispatch,'inspection_expires':binding['expires_at'],
                            'unit_deadline':self.deadline.isoformat()})

    def time_guard(self, *, before_dispatch=True):
        now=self.clock()
        p.require(now.tzinfo is not None and now>=self.last_checked, 'Clock reversed or unzoned')
        expiry=datetime.fromisoformat(self.binding['expires_at'])
        p.require(datetime.fromisoformat(self.binding['issued_at'])<=now<expiry, 'Inspection expired during verification')
        if before_dispatch:
            p.require(now+timedelta(seconds=240)<=min(expiry,self.deadline),
                      'Whole timeout no longer fits after verification or before transport')
        return now

    def execution_guard(self):
        p.require(self.active and self.uid is not None, 'No bypass of durable atomic execution claim')
        writer = atomic.AdmissionWriter(self.store, self.reader, self.clock)
        with writer.transaction() as db:
            _, rows = writer.audit(db)
            p.require(rows[self.uid]['state'] == 'claimed' and rows[self.uid]['reserve'] == self.outer,
                      'Missing or changed outer claim')
            total = ticks(self.anchor['inspection']['liabilities']['estimated_reserved_usd'])+sum(r['reserve'] for r in rows.values())
            p.require(total <= ticks('50') and total == self.outer_total, 'Aggregate exposure/claim drift')

    def storage_guard(self):
        self.store.guard()
        p.require(self.path.parent == self.store.directory and not self.path.is_symlink(), 'Exact temporary child path required')
        if self.inode is not None:
            st = self.path.stat()
            p.require((st.st_dev, st.st_ino) == self.inode and st.st_nlink == 1, 'Child ledger replaced/linked')


class Unit(journal.Unit):
    """Reuses SQL transactions/events/meta; strict prospective audit and budget."""
    def __init__(self, rt):
        self.rt, self.path, self.m, self.fixture = rt, rt.path, deepcopy(rt.plan), True
        rt.storage_guard()

    @classmethod
    def create(cls, rt):
        rt.execution_guard(); rt.fresh(); rt.storage_guard()
        fd = os.open(rt.path, os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW, 0o600)
        st = os.fstat(fd); os.close(fd); rt.inode = (st.st_dev, st.st_ino)
        meta = {'manifest_sha256':p.sha(rt.plan), 'fixture':True, 'closed':False,
                'stop_reason':None, 'started_at':rt.started.isoformat(), 'deadline':rt.deadline.isoformat()}
        with sqlite3.connect(rt.path) as db:
            db.execute('PRAGMA synchronous=FULL')
            db.executescript('CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT); CREATE TABLE requests(pos INTEGER PRIMARY KEY,id TEXT UNIQUE,data TEXT); CREATE TABLE events(seq INTEGER PRIMARY KEY,data TEXT,prev TEXT,hash TEXT);')
            db.execute('INSERT INTO meta VALUES (?,?)', ('unit',p.encoded(meta)))
        unit = cls(rt)
        with unit.transaction() as db: unit.event(db, 'admitted', meta)
        return unit

    @contextmanager
    def transaction(self):
        self.rt.storage_guard()
        with super().transaction() as db:
            yield db
            self.rt.storage_guard()

    def reserve(self, pos):
        self.rt.execution_guard(); self.rt.fresh(); self.snapshot()
        with self.transaction() as db:
            meta, rows = self.meta(db), self.records(db)
            p.require(not meta['closed'] and type(pos) is int and pos == len(rows) and 0 <= pos < 16
                      and all(r['state'] == 'accepted' for r in rows), 'Closed/consumed/uncertain/order boundary')
            job = self.m['requests'][pos]; amount = ticks(job['proposed_cost']['proposed_request_reserve_usd'])
            p.require(sum(r['exposure'] for r in rows)+amount <= self.rt.outer, 'Child allocation exceeds retained unit envelope')
            row = {'position':pos, 'id':job['prospective_request_id'], 'payload_sha256':job['payload_sha256'],
                   'state':'reserved', 'exposure':amount, 'billing':None, 'value':None, 'capture':None, 'failure':None}
            db.execute('INSERT INTO requests VALUES (?,?,?)', (pos,row['id'],p.encoded(row)))
            self.event(db,'reserved',row)
            self.rt.fresh()
        return row

    def transition(self, pos, state, *, capture=None, value=None, bill=None, failure=None):
        self.rt.execution_guard()
        if state == 'dispatched': self.rt.fresh()
        self.snapshot()
        with self.transaction() as db:
            meta = self.meta(db)
            row = next(r for r in self.records(db) if r['position'] == pos)
            allowed = {'reserved':{'dispatched','not_sent'}, 'dispatched':{'accepted','rejected','unknown'}}
            p.require(not meta['closed'] and state in allowed.get(row['state'],set()), 'No consumed transition/retry')
            row.update(state=state,capture=capture,value=value,billing=bill,failure=failure)
            if bill is not None:
                actual = ticks(bill['estimated_reserved_usd'])
                row['exposure'] = max(row['exposure'],actual) if bill['unexpected'] else actual
            db.execute('UPDATE requests SET data=? WHERE pos=?', (p.encoded(row),pos))
            self.event(db,state,row)
        return row

    def snapshot(self):
        self.rt.storage_guard()
        with sqlite3.connect(self.path.as_uri()+'?mode=ro',uri=True) as db:
            db.execute('BEGIN')
            meta, rows = self.meta(db), self.records(db)
            last, previous, seen_meta, sent = {}, 'genesis', None, []
            grammar = {'dispatched':{'reserved'}, 'not_sent':{'reserved'},
                       'accepted':{'dispatched'}, 'rejected':{'dispatched'}, 'unknown':{'dispatched'}}
            for data,prev,h in db.execute('SELECT data,prev,hash FROM events ORDER BY seq'):
                event = strict_json(data.encode(),2097152); action, value = event['action'],event['value']
                p.require(prev == previous and p.sha({'event':event,'previous':prev}) == h, 'Journal chain changed')
                previous = h
                p.require(seen_meta is None or not seen_meta['closed'], 'Event after terminal close')
                if action == 'admitted':
                    p.require(seen_meta is None, 'Duplicate admission'); seen_meta = value
                elif action == 'closed':
                    p.require(seen_meta is not None and not seen_meta['closed'], 'Duplicate closure')
                    p.require({k:v for k,v in value.items() if k not in ('closed','closed_at','stop_reason')} ==
                              {k:v for k,v in seen_meta.items() if k not in ('closed','closed_at','stop_reason')}, 'Closure changed identity')
                    seen_meta = value
                else:
                    pos = value['position']; prior = last.get(pos)
                    p.require(type(pos) is int and 0 <= pos < 16, 'Invalid slot')
                    job = self.m['requests'][pos]
                    p.require(value['id'] == job['prospective_request_id'] and value['payload_sha256'] == job['payload_sha256'],
                              'Journal/plan identity mismatch')
                    if action == 'reserved':
                        p.require(prior is None and pos == len(last) and all(r['state']=='accepted' for r in last.values()), 'Replay/reorder')
                    else:
                        p.require(prior is not None and prior['state'] in grammar.get(action,set()), 'Invalid state transition')
                    p.require(value['state'] == action, 'Event state mismatch')
                    last[pos] = value
                    if action == 'dispatched': sent.append(value['id'])
            p.require(meta == seen_meta and last == {r['position']:r for r in rows}
                      and len(sent) == len(set(sent)), 'Journal/table mismatch or duplicate dispatch')
            for row in rows:
                saved=row['capture']
                if saved is not None:
                    raw=base64.b64decode(saved['raw_base64'],validate=True)
                    p.require(hashlib.sha256(raw).hexdigest()==saved['raw_sha256']
                              and len(raw)==saved['captured_bytes'], 'Captured body integrity mismatch')
            child = sum(r['exposure'] for r in rows)
            total = self.rt.outer_total+max(0,child-self.rt.outer)
            return {'unit':meta,'requests':rows,'dispatches':len(sent),'planned':16,'journal_tail':previous,
                    'child_estimated_reserved_usd':dollars(child),'outer_retained_reserve_usd':dollars(self.rt.outer),
                    'child_excess_usd':dollars(max(0,child-self.rt.outer)), 'simulated_total_usd':dollars(total),
                    'all_outer_claims_included':True,
                    'simulated_remaining_usd':dollars(max(0,ticks('50')-total)), 'child_counted_twice':False}


def decode(plan, job, status, body):
    """Same v3 validator as offline diagnostics; usage remains a cost estimate."""
    raw = value = bill = None
    reason = 'format_identity_or_provider'
    try:
        raw = strict_json(body,2097152)
        p.require(raw['model'] == plan['provider']['model'], 'Exact model identity')
        usage = raw['usage']; keys = ('total_input_tokens','total_output_tokens','total_thought_tokens','total_tokens')
        p.require(all(type(usage.get(k)) is int and usage[k] >= 0 for k in keys), 'Unknown usage')
        inp, out = usage[keys[0]], usage[keys[1]]+usage[keys[2]]
        p.require(inp+out == usage[keys[3]] and raw.get('fees_uncertain') is not True, 'Unexplained charges')
        token = (Decimal(inp)*Decimal('.75')+Decimal(out)*Decimal('3.75'))/1000000
        estimate = ticks(token*Decimal('1.30')+Decimal('.01')); q = job['proposed_cost']
        bill = {'reported':{k:usage[k] for k in keys}, 'token_estimate_usd':p.money(token),
                'estimated_reserved_usd':dollars(estimate),'invoice_verified':False,
                'unexpected':inp > q['input_scenario_tokens'] or out > q['output_scenario_tokens']
                  or estimate > ticks(q['proposed_request_reserve_usd']) or status != 200}
    except (ValueError,KeyError,TypeError,AttributeError): pass
    try:
        p.require(status == 200 and raw['model'] == plan['provider']['model'] and raw['status']=='completed', 'Not exact completed response')
        text = ''.join(c['text'] for step in raw['steps'] if step.get('type')=='model_output'
                       for c in step.get('content',[]) if c.get('type')=='text')
        packet = next(x for x in plan['packets'] if x['packet_id']==job['packet_id'])
        value = proposal.v3.decode_text(text.encode(),packet['packet'],packet['supplements'])
        for supplied, row in zip(packet['supplements'],value['assessments']):
            p.require(row['state'] == ('unresolved_anchor' if supplied['anchorability']=='unresolved' else 'graded'),
                      'Unresolved proposed boundary/applicability or failed negative control')
        reason = None
    except (ValueError,KeyError,TypeError,AttributeError,StopIteration): pass
    if bill is None or bill['unexpected']: reason = 'unknown_or_unexpected_usage'
    return value,bill,reason


class MockTransport:
    """Only enrolled transport; no socket API or real credential implementation."""
    def __init__(self, mutate=None): self.events=[]; self.mutate=mutate
    def credential(self):
        self.events.append('inert_credential'); return 'fixture-only-not-a-credential'
    def exchange(self, endpoint, body, key, packet, *, timeout_seconds, max_response_bytes):
        p.require(key == 'fixture-only-not-a-credential', 'Inert credential required')
        p.require(endpoint == 'https://generativelanguage.googleapis.com/v1beta/interactions', 'Exact route')
        p.require(timeout_seconds==240 and max_response_bytes==2097152, 'Exact transport limits required')
        self.events.append({'mock_dispatch_sha256':hashlib.sha256(body).hexdigest()})
        value = proposal.v3.fixture(packet['packet'],packet['supplements'])
        response = {'model':'gemini-3.8-flash','status':'completed',
                    'usage':{'total_input_tokens':1000,'total_output_tokens':100,'total_thought_tokens':200,'total_tokens':1300},
                    'steps':[{'type':'model_output','content':[{'type':'text','text':p.encoded(value)}]}]}
        if self.mutate is not None: self.mutate(response, len([e for e in self.events if type(e) is dict])-1)
        return 200,p.encoded(response).encode(),True


def capture(status, body, complete):
    raw = body[:2097152] if type(body) is bytes else b''
    return {'status':status,'complete':complete is True and type(body) is bytes and len(body)<=2097152,
            'raw_base64':base64.b64encode(raw).decode(), 'raw_sha256':hashlib.sha256(raw).hexdigest(),
            'captured_bytes':len(raw), 'truncated_capture':type(body) is bytes and len(body)>2097152}


def execute(unit, transport, fault=None):
    p.require(type(transport) is MockTransport, 'Only the concrete inert mock transport is enabled')
    rt=unit.rt
    reason='all_sixteen_completed'
    for pos,job in enumerate(unit.m['requests']):
        status,body,complete,saved_capture=None,b'',False,None
        try:
            unit.reserve(pos)
            rt.fresh(); key=transport.credential()
            if fault: fault('after_credential',pos,unit)
            rt.fresh(); unit.transition(pos,'dispatched')  # durable BEFORE transport
            if fault: fault('after_dispatch_claim',pos,unit)
            rt.fresh()
            packet=next(x for x in unit.m['packets'] if x['packet_id']==job['packet_id'])
            dispatched_at=rt.time_guard()  # Last non-I/O gate, immediately before mocked transport.
            status,body,complete=transport.exchange(job['endpoint'],p.encoded(job['payload']).encode(),key,packet,
                                                  timeout_seconds=240,max_response_bytes=2097152)
            saved_capture=capture(status,body,complete)
            p.require(type(body) is bytes and len(body)<=2097152 and complete is True, 'Incomplete/oversized body')
            # Preserve a completed response even if the next-call gate has
            # expired. Never demand another future timeout to save this body.
            post_failure=None
            try: rt.fresh(before_dispatch=False)
            except (ValueError,KeyError,TypeError,OSError): post_failure='post_response_integrity_failure'
            if rt.clock()-dispatched_at > timedelta(seconds=240) or rt.clock()>rt.deadline:
                post_failure=post_failure or 'post_response_time_overrun'
            value,bill,failure=decode(unit.m,job,status,body)
            failure=post_failure or failure
            unit.transition(pos,'accepted' if failure is None else 'rejected',value=value,bill=bill,failure=failure,
                            capture=saved_capture)
            if failure is not None: reason=failure; break
            if fault: fault('after_result',pos,unit)
        except BaseException as exc:
            if type(getattr(exc,'partial',None)) is bytes:
                saved_capture=capture(status,exc.partial,False)
            saved=unit.snapshot()['requests']
            if len(saved)>pos and saved[pos]['state'] in ('reserved','dispatched'):
                unit.transition(pos,'unknown' if saved[pos]['state']=='dispatched' else 'not_sent',
                                capture=saved_capture or capture(status,body,False),
                                failure='interrupted_or_gate_failure_never_resend')
            reason='interrupted_or_gate_failure'; break
    unit.close(reason)
    return reason


def run_authorized(identity, uid, *, resolver=None, transport=None, fault=None, admission_fault=None):
    """Intended public facade; production resolution currently fails before I/O."""
    if resolver is None: rt=ProductionResolver().resolve(identity)
    else:
        p.require(type(resolver) is FixtureResolver, 'Concrete fictional resolver required')
        rt=resolver.resolve(identity)
    p.require(type(rt) is FixtureRuntime and rt.identity==identity, 'Exact resolved runtime required')
    p.require(transport is None or type(transport) is MockTransport, 'No real transport injection')
    rt.fresh()
    core=atomic.FixtureRuntime(rt.store,rt.reader,rt.clock); writer=core.resolve()
    envelope={'unit_id':uid,'request_id':p.sha({'unit':identity}), 'logical_id':p.sha({'finer_plan':PLAN_SHA}),
              'payload_sha256':p.sha({'requests':rt.plan['requests']}),
              'reserve_usd':rt.plan['budget']['proposed_new_unit_envelope_usd']}
    atomic.admit_unit(rt.binding,envelope,runtime=core,fault=admission_fault)
    with writer.locked():
        rt.fresh()
        with writer.transaction() as db:
            _,rows=writer._bind(db,rt.binding)
            p.require(rows[uid]['state']=='reserved' and not any(r['state'] in ('claimed','uncertain') for r in rows.values()), 'No repeat or concurrent execution')
            claimed=writer._transition(db,rows[uid],'claimed','execution_claimed')
            rt.outer,rt.uid=claimed['reserve'],uid
            rt.outer_total=ticks(rt.anchor['inspection']['liabilities']['estimated_reserved_usd'])+sum(r['reserve'] for r in rows.values())
            writer.audit(db)
        rt.active=True
        try:
            if admission_fault: admission_fault('after_execution_claim',None)
            unit=Unit.create(rt); reason=execute(unit,transport or MockTransport(),fault)
            snapshot=unit.snapshot()
            records={r['position']:{'state':{'not_sent':'not_dispatched','reserved':'not_dispatched','dispatched':'unknown'}.get(r['state'],r['state']),
                       'value':r['value'],'payload_sha256':r['payload_sha256']} for r in snapshot['requests']}
            try:
                result=proposal.inspect_results(unit.m,records,semantic_review_complete=False)
                result['diagnostic']['fixture_only']=True
            except (ValueError,KeyError,TypeError,OSError):
                result={'engineering_rule_met':False,'structure_complete':False,'decision':'inconclusive_source_integrity',
                        'semantic_review_complete':False,'scoring_adopted':False,'clinical_validation':False}
            state='fixture_completed' if reason=='all_sixteen_completed' else 'uncertain'
            with writer.transaction() as db:
                writer.audit(db);writer._transition(db,claimed,state,'callback_completed' if state=='fixture_completed' else 'callback_uncertain');writer.audit(db)
            return {'version':VERSION,'fixture_only':True,'production_enabled':False,'provider_calls':0,
                    'real_budget':deepcopy(rt.anchor['inspection']['liabilities']), 'new_real_cost_usd':'0.000000',
                    'new_real_reservation_usd':'0.000000','terminal_reason':reason,'budget':snapshot,
                    'acceptance':result,'semantic_review_status':'not_performed_fixture_only',
                    'inspection_checks':deepcopy(rt.checks),'live_ready':False,
                    'implementation_sha256':deepcopy(rt.implementation),
                    'blockers':['Production enrollment disabled','Exact provider schema acceptance unverified','Semantic review not performed'],
                    'automatic_successor':False}
        except BaseException:
            try:
                with writer.transaction() as db:
                    _,rows=writer.audit(db)
                    if rows[uid]['state']=='claimed': writer._transition(db,rows[uid],'uncertain','callback_uncertain')
            except BaseException: pass  # Durable claimed state already consumes this unit.
            raise
        finally: rt.active=False
