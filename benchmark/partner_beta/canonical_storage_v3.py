"""Account/transport bindings in the existing isolated claim transactions.

Only the existing exact registered FixtureStore/runtime can enter this adapter.
No production storage factory, financial grant or credential resolver is added.
The old core's fictional baseline is retained; the separate current-snapshot
projection counts held actual exposure plus the fictional outer envelope once.
"""
from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime, timezone
import json
from unittest.mock import patch

from . import canonical_runtime_v2 as old

p, g = old.p, old.g
atomic = g.operator.atomic
CoreWriter = atomic.AdmissionWriter
CoreRegistry = g.operator.Registry
SELF = 'benchmark/partner_beta/canonical_storage_v3.py'
RECEIPT = 'data/audit/canonical_runtime_v2_verified.json'
RECEIPT_SHA = '5e07c4b59f287c25fc724cba6596e9540a5f27fddbbfd2c3cfa5dcc251e2019e'
VERSION = 'canonical-storage-v3-isolated'
ACCOUNTS = {'candidate': {'account_id': 'inert-candidate-account-v3', 'transport': 'mock-openai-chat-completions'},
            'judge_first': {'account_id': 'inert-judge-account-v3', 'transport': 'mock-google-interactions'}}
ACTIVE = {}
current_snapshot = old.audit.current_snapshot
historical_snapshot = old.audit.historical_snapshot
verify_current = old.audit.verify_current
freshness = old.audit.freshness
deny_live = old.audit.deny_live


def history():
    before = old.audit.history()
    p.require(p.digest(p.ROOT / RECEIPT) == RECEIPT_SHA, 'Canonical v2 receipt changed')
    proof = p.read(p.ROOT / RECEIPT)
    files = {**before['files'], **proof['artifact_sha256'], RECEIPT: RECEIPT_SHA}
    p.require(all(p.digest(p.ROOT / path) == sha for path, sha in files.items()), 'Frozen canonical v2 changed')
    return {**before, 'files': files}


def reader_sources():
    p.require(p.digest(p.ROOT / RECEIPT) == RECEIPT_SHA, 'Historical canonical v2 receipt changed')
    return {**old.audit.reader_sources(), RECEIPT: RECEIPT_SHA, SELF: p.digest(p.ROOT / SELF)}


def contract(binding, record):
    p.require(binding['transport']['accounts'] == ACCOUNTS and binding['transport']['network'] is False,
              'Only fixed isolated account/transport bindings')
    historical_snapshot(binding['actual_budget_anchor'])
    return {'version': VERSION, 'run_id': binding['run_id'], 'store_key': record['store_key'],
        'producer_binding_sha256': p.sha(binding), 'manifest_sha256': record['manifest_sha256'],
        'policy_binding_sha256': p.sha(record['policy_binding']), 'protocol': deepcopy(record['policy_binding']['protocol']),
        'source_sha256': deepcopy(binding['producer_sources']), 'transport': deepcopy(binding['transport']),
        'original_budget_snapshot_sha256': binding['actual_budget_anchor']['snapshot_sha256'],
        'actual_base_usd_at_admission': binding['actual_budget_anchor']['cost']['estimated_reserved_total_usd'],
        'outer_reserve_usd': record['manifest']['operator_config']['unit_cap_usd'],
        'project_cap_usd': '50.000000', 'synthetic_only': True, 'real_reservation_usd': '0.000000'}


def project_projection(material, reserves, child=0):
    p.require(type(reserves) is list and all(type(x) is int and x > 0 for x in reserves) and
              type(child) is int and child >= 0, 'Invalid envelope/child allocation')
    base = atomic.ticks(material['actual_base_usd_at_admission']); held = sum(reserves)
    total = base + max(held, child)
    p.require(total <= atomic.ticks(material['project_cap_usd']), 'Synthetic project cap exceeded')
    return {'actual_base_usd_at_admission': atomic.money(base), 'fictional_outer_held_usd': atomic.money(held),
        'fictional_child_allocation_usd': atomic.money(child), 'fictional_total_usd': atomic.money(total),
        'fictional_remaining_usd': atomic.money(atomic.ticks(material['project_cap_usd']) - total),
        'child_counted_twice': False, 'real_cost_usd': '0.000000', 'real_reservation_usd': '0.000000'}


def resolve(store):
    ctx = ACTIVE.get(store.key)
    p.require(type(store) is atomic.FixtureStore and ctx is not None and ctx.runtime.store is store,
              'No registered isolated storage/account authority')
    ctx.check()
    return ctx


class Context:
    def __init__(self, entry, binding, regdir):
        self.entry, self.runtime = entry, entry['runtime']
        self.binding, self.regdir = deepcopy(binding), regdir
        self.record = g.load_registration(binding['run_id'])
        self.material = contract(binding, self.record)
        self.binding_hash = p.digest(regdir / 'binding.json')
        self.uncertain_phase = None

    def check(self):
        p.require(ACTIVE.get(self.runtime.store.key) is self and type(self.runtime) is g.operator.FixtureRuntime and
                  g._FIXTURES.get(self.binding['run_id']) is self.entry and
                  g.operator._ENROLLED[self.runtime.store.key]['runtime'] is self.runtime,
                  'Private account/storage capability expired or substituted')
        self.runtime.store.guard()
        p.require(p.digest(self.regdir / 'binding.json') == self.binding_hash and
                  g.load_registration(self.binding['run_id']) == self.record and
                  contract(self.binding, self.record) == self.material, 'Current account/plan/budget binding changed')

    def account(self, row, descriptor):
        self.check()
        p.require(descriptor == self.binding['transport'] and row in self.record['manifest']['rows'],
                  'Transport/account/plan mismatch before claim or dispatch')
        return deepcopy(ACCOUNTS[row['kind']])

    def acknowledge_uncertain(self, phase):
        p.require(self.uncertain_phase is None, 'Uncertain commit cannot be retried')
        self.uncertain_phase = phase
        old.proven.write_new(self.regdir / 'commit-uncertainty.json', {
            'version': VERSION, 'run_id': self.binding['run_id'], 'phase': phase,
            'contract_sha256': p.sha(self.material), 'synthetic_ack_loss_after_commit': True,
            'resume': False, 'resend': False, 'real_financial_event': False})


class BoundWriter(CoreWriter):
    """Same core lock/BEGIN IMMEDIATE/claim; extra binding is in that transaction."""
    def _bind(self, db, binding):
        ctx = resolve(self.store)
        anchor, rows = super()._bind(db, binding)
        uid = ctx.binding['run_id']
        p.require(set(rows) <= {uid}, 'Foreign outer claim in isolated authority')
        db.execute('CREATE TABLE IF NOT EXISTS transport_contracts(unit_id TEXT PRIMARY KEY, digest TEXT NOT NULL, data TEXT NOT NULL)')
        saved = db.execute('SELECT digest,data FROM transport_contracts WHERE unit_id=?', (uid,)).fetchone()
        if saved is None:
            p.require(not rows, 'Existing claim lacks original account binding')
            verify_current(ctx.binding['actual_budget_anchor'])
            db.execute('INSERT INTO transport_contracts VALUES (?,?,?)', (uid, p.sha(ctx.material), p.encoded(ctx.material)))
        else:
            p.require(saved['digest'] == p.sha(ctx.material) and json.loads(saved['data']) == ctx.material,
                      'Outer account/transport binding altered')
        reserves = [x['reserve'] for x in rows.values()]
        if uid not in rows: reserves.append(atomic.ticks(ctx.material['outer_reserve_usd']))
        project_projection(ctx.material, reserves)
        return anchor, rows

    @contextmanager
    def transaction(self):
        ctx = resolve(self.store)
        with super().transaction() as db:
            before = db.execute('SELECT COUNT(*) FROM claims').fetchone()[0]
            yield db
            after = db.execute('SELECT COUNT(*) FROM claims').fetchone()[0]
            if after > before:
                # Same transaction as the new claim; no stale fixture headroom.
                verify_current(ctx.binding['actual_budget_anchor'])
                _, rows = self.audit(db)
                p.require(set(rows) == {ctx.binding['run_id']} and
                          rows[ctx.binding['run_id']]['reserve'] == atomic.ticks(ctx.material['outer_reserve_usd']),
                          'Outer envelope differs from fixed transport contract')
                project_projection(ctx.material, [x['reserve'] for x in rows.values()])


def request_material(ctx, row):
    planned = ctx.record['manifest']['rows'][row['slot']]
    account = ctx.account(planned, ctx.binding['transport'])
    p.require(row['unit'] == ctx.binding['run_id'] and row['job_id'] == planned['id'] and row['attempt'] == 0,
              'Request claim must be original once-only row')
    return {'version': VERSION, 'outer_contract_sha256': p.sha(ctx.material), 'request_id': row['id'],
        'unit_id': row['unit'], 'job_id': row['job_id'], 'account': account, 'model': planned['model'],
        'context_sha256': p.sha(row['context']), 'payload_sha256': p.sha(row['context']['payload']),
        'stage_origin': ctx.record['stage_origins'][row['job_id']], 'synthetic_only': True}


class BoundRegistry(CoreRegistry):
    @contextmanager
    def connection(self, write=False):
        ctx = resolve(self.runtime.store)
        new = []
        with super().connection(write) as db:
            exists = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='request_contracts'").fetchone()
            if write:
                db.execute('CREATE TABLE IF NOT EXISTS request_contracts(request_id TEXT PRIMARY KEY,digest TEXT NOT NULL,data TEXT NOT NULL)')
                exists = True
            before = self.requests(db)
            p.require(exists or not before, 'Request exists without durable account claim')
            if exists:
                saved = {r['request_id']: (r['digest'], json.loads(r['data'])) for r in db.execute('SELECT * FROM request_contracts')}
                p.require(set(saved) == {r['id'] for r in before}, 'Account/request claim membership differs')
                for r in before:
                    expected = request_material(ctx, r)
                    p.require(saved[r['id']] == (p.sha(expected), expected), 'Saved request account/transport mismatch')
            yield db
            if write:
                after = self.requests(db); ids = {r['id'] for r in before}
                new = [r for r in after if r['id'] not in ids]
                p.require(not new or ctx.uncertain_phase is None, 'No new claim after commit uncertainty')
                for r in new:
                    value = request_material(ctx, r)
                    db.execute('INSERT INTO request_contracts VALUES (?,?,?)', (r['id'], p.sha(value), p.encoded(value)))
                p.require(sum(r['exposure'] for r in after) <= ctx.runtime.outer_reserve,
                          'Child claim outside retained envelope')
                project_projection(ctx.material, [ctx.runtime.outer_reserve], sum(r['exposure'] for r in after))
        # This fault is after the SAME core commit, before its acknowledgement.
        if new and ctx.binding['transport']['mode'] == 'request-commit-ack':
            ctx.acknowledge_uncertain('request_claim_commit')
            raise atomic.CommitUncertain('Declared request commit acknowledgement uncertainty; no send or retry')


@contextmanager
def installed(entry, binding, regdir):
    ctx = Context(entry, binding, regdir); key = entry['runtime'].store.key
    p.require(not ACTIVE and key not in ACTIVE and atomic.AdmissionWriter is CoreWriter and g.operator.Registry is CoreRegistry,
              'Concurrent or substituted storage integration')
    ACTIVE[key] = ctx; original = entry['runtime'].admit
    def admit(manifest=None):
        original(manifest); ctx.check()
    entry['runtime'].admit = admit
    try:
        ctx.check()
        with patch.object(atomic, 'AdmissionWriter', BoundWriter), patch.object(g.operator, 'Registry', BoundRegistry):
            yield ctx
    finally:
        entry['runtime'].admit = original
        ACTIVE.pop(key, None)


def before_send(entry, descriptor, row, wire):
    ctx = resolve(entry['runtime'].store)
    account = ctx.account(row, descriptor)
    p.require(ctx.uncertain_phase is None, 'No transport after commit acknowledgement uncertainty')
    with g.archive._readonly(entry['runtime'].path) as db:
        stored = [json.loads(r[0]) for r in db.execute('SELECT data FROM requests WHERE logical=?', (g.operator.p.logical_id(row['id']),))]
        p.require(len(stored) == 1 and stored[0]['state'] == 'dispatched', 'Durable exact dispatch intent required')
        r = stored[0]; claim = db.execute('SELECT data FROM request_contracts WHERE request_id=?', (r['id'],)).fetchone()
        p.require(claim is not None and json.loads(claim[0]) == request_material(ctx, r), 'No matching durable account claim')
    p.require(wire['model'] == row['model'] and wire['protocol'] == ctx.material['protocol'], 'Wire contract differs')
    return {'account': account, 'outer_contract_sha256': p.sha(ctx.material), 'request_id': r['id']}


def request_contract(*args, **kwargs):
    return old.audit.request_contract(*args, **kwargs)


def outcomes(folder, record, events):
    if events:
        return old.audit.outcomes(folder, record, events)
    with g.archive._readonly(folder / 'archive/execution.sqlite') as db:
        rows = [json.loads(x[0]) for x in db.execute('SELECT data FROM requests ORDER BY rowid')]
    p.require(len(rows) == 1 and rows[0]['state'] == 'reserved' and rows[0]['capture'] is None and
              rows[0]['value'] is None, 'Only a durable unacknowledged unsent request may omit wire observation')
    r = rows[0]
    return [{'job_id': r['job_id'], 'request_id': r['id'], 'wire': None, 'raw_capture': None,
        'state': r['state'], 'failure': r['failure'], 'usage': None, 'raw_provider_usage': None,
        'ordinary_codec_value_sha256': None, 'retry_permitted': False, 'real_cost_usd': '0.000000'}]


def saved_storage(binding, record, folder, events):
    """Read original contract rows without storage enrollment or current refresh."""
    expected = contract(binding, record)
    with g.archive._readonly(folder / 'archive/admission.sqlite') as db:
        outer = [json.loads(x[0]) for x in db.execute('SELECT data FROM claims')]
        contracts = [(x['unit_id'], x['digest'], json.loads(x['data'])) for x in db.execute('SELECT * FROM transport_contracts')]
    p.require(len(outer) == 1 and outer[0]['unit_id'] == binding['run_id'] and
              contracts == [(binding['run_id'], p.sha(expected), expected)], 'Original outer/storage/account contract differs')
    with g.archive._readonly(folder / 'archive/execution.sqlite') as db:
        rows = [json.loads(x[0]) for x in db.execute('SELECT data FROM requests ORDER BY rowid')]
        requests = {x['request_id']: (x['digest'], json.loads(x['data'])) for x in db.execute('SELECT * FROM request_contracts')}
    p.require(set(requests) == {x['id'] for x in rows}, 'Saved request/account membership differs')
    for row in rows:
        planned = record['manifest']['rows'][row['slot']]
        value = {'version': VERSION, 'outer_contract_sha256': p.sha(expected), 'request_id': row['id'],
            'unit_id': row['unit'], 'job_id': row['job_id'], 'account': ACCOUNTS[planned['kind']], 'model': planned['model'],
            'context_sha256': p.sha(row['context']), 'payload_sha256': p.sha(row['context']['payload']),
            'stage_origin': record['stage_origins'][row['job_id']], 'synthetic_only': True}
        p.require(requests[row['id']] == (p.sha(value), value), 'Saved request claim points to another account or plan')
    by_job = {x['job_id']: x for x in rows}
    for event in events:
        row = by_job[event['job_id']]; account = requests[row['id']][1]['account']
        p.require(event['storage'] == {'account': account, 'outer_contract_sha256': p.sha(expected), 'request_id': row['id']},
                  'Send used another account/transport authority')
    projection = project_projection(expected, [x['reserve'] for x in outer], sum(x['exposure'] for x in rows))
    return {'contract': expected, 'outer_claim_state': outer[0]['state'], 'request_claims': [v[1] for v in requests.values()],
            'synthetic_projection': projection, 'new_real_reservation_usd': '0.000000', 'production_enabled': False}
