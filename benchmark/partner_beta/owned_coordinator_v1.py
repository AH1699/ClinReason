"""Non-activated shared-mode authority and owned-ledger reconciliation.

Trusted local host, not hostile-host attestation. There is deliberately no public
installation, store-creation, credential, transport or activation API. The empty
application catalogue denies before I/O. Private test records exercise this SAME
production-shaped validation and transactional core, not FixtureStore guards.
"""
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import stat
from types import MappingProxyType
from urllib.parse import urlsplit

from . import canonical_contract_v2 as baseline
from . import generic_coverage_v1 as coverage
from . import project_store_v5 as proven
from .adapter import strict_json
from . import experimental_slots_v1 as experiments
from . import semantic_unit_v1 as semantic

p, atomic = proven.p, proven.atomic
policy = coverage.operator.p
VERSION = 'owned-coordinator-v1-shared-mode-unactivated'
SELF = 'benchmark/partner_beta/owned_coordinator_v1.py'
OWNED = 'work/partner-beta-project-ledger-v3/aggregate.sqlite'
LOCK = 'work/partner-beta-project-ledger-v3/aggregate.lock'
DATA_SCOPE = ('synthetic_benchmark_cases', 'model_generated_answers', 'reference_labels_and_scoring_instructions')
_APPLICATION_INSTALLATIONS = MappingProxyType({})
_ISOLATED_INSTALLATIONS = {}  # Only populated by the private test harness.
FINITE_HISTORY = 'exact-triage-four-slot-history-v1'
FINITE_HISTORY_PROOF = 'data/audit/triage_probe_finite_history_scope_v1.json'
FINITE_HISTORY_SHA = '7ec646a044473212e9b6aa6f57dbc59520c8acfd17d9fb51e2435d2ccf2a408f'


@dataclass(frozen=True, eq=False)
class _Installation:
    project_id: str
    root: Path
    owner: int
    marks_json: str
    metadata_json: str
    plans_json: str
    source_json: str
    handles: object  # Opaque pre-existing supplier objects; never invoked here.
    clock: object
    domain: str


def _load(text):
    return strict_json(text.encode(), 64 * 1024 * 1024)


def _read_file(root, relative):
    p.require(type(relative) is str and not Path(relative).is_absolute() and '..' not in Path(relative).parts,
              'Exact relative evidence path required')
    path = root / relative
    p.require(not any(x.is_symlink() for x in (path, *path.parents)), 'Linked evidence refused')
    before = path.stat()
    p.require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1, 'Regular unlinked evidence required')
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), 'rb') as stream:
        opened = os.fstat(stream.fileno()); raw = stream.read(); after = os.fstat(stream.fileno())
    mark = atomic.liability.identity
    p.require(mark(before) == mark(opened) == mark(after) == mark(path.stat()), 'Evidence changed during read')
    return raw


def _inventory(root):
    found = []
    def fail(exc): raise ValueError('Cannot enumerate project inventory') from exc
    work = root / 'work'
    p.require(work.is_dir() and not work.is_symlink(), 'Missing project work inventory')
    for folder, directories, files in os.walk(work, followlinks=False, onerror=fail):
        p.require(not any((Path(folder) / name).is_symlink() for name in directories), 'Linked inventory directory')
        for name in files:
            if atomic.liability.LEDGER_NAME.search(name):
                found.append(str((Path(folder) / name).relative_to(root)))
    return tuple(sorted(found))


def _finite_history_blocks(proof, records):
    """Conservative retained blocks, not equivalence between hash namespaces."""
    opaque = set()
    def collect(value):
        if type(value) is str and len(value) == 64 and all(c in '0123456789abcdef' for c in value):
            opaque.add(value)
        elif type(value) is list:
            for child in value: collect(child)
        elif type(value) is dict:
            for child in value.values(): collect(child)
    for path in proof['exclusion_sources']: collect(records[path])
    parent = records['data/audit/real_history_protocol_lookup_v1_exclusions.json']
    logical = {policy.logical_id(value) for value in parent['blocked_original_ids_and_supported_aliases']}
    return {'blocked_logical': opaque | logical, 'blocked_payload': opaque, 'blocked_semantic': opaque}


def _finite_history(record, history, verified_bytes):
    """One explicit, source-bound scope; never upgrades global completeness.

    This is inside the existing history gate, not a new installer or runner.
    Real installation, grant/account/supplier validation and fresh budgeting
    remain mandatory downstream. No production installation ships here.
    """
    opt = history['finite_scope']; plans = _load(record.plans_json)
    p.require(set(opt) == {'version','proof_sha256','grant_sha256'} and
              opt['version'] == FINITE_HISTORY and opt['proof_sha256'] == FINITE_HISTORY_SHA and
              history['sources_sha256'].get(FINITE_HISTORY_PROOF) == FINITE_HISTORY_SHA,
              'Exact finite history opt-in required')
    proof = strict_json(verified_bytes[FINITE_HISTORY_PROOF], 8*1024*1024)
    p.require(proof['version'] == FINITE_HISTORY and proof['global_history_complete'] is False and
              all(history['sources_sha256'].get(path) == digest for path,digest in proof['evidence_sha256'].items()),
              'Finite scope evidence changed or omitted')
    records = {path:strict_json(verified_bytes[path],64*1024*1024) for path in proof['evidence_sha256']}
    required = _finite_history_blocks(proof, records)
    p.require(all(required[key] <= set(history[key]) for key in required), 'Historical exclusion removed from finite scope')
    old = [v for v in plans.values() if not semantic.enabled(v)]
    p.require(len(old) == 1 and all(v['history_sha256'] == p.sha(history) for v in plans.values()),
              'Finite historical grant must remain exact; only separately validated versioned additions')
    plan = old[0]; e = plan.get('experiment', {})
    meta = _load(record.metadata_json)
    p.require(experiments.source_data_reuse(plan) and e.get('grant_sha256') == opt['grant_sha256'] and
              meta.get('experimental_grants', {}).get(opt['grant_sha256']) == {k:v for k,v in e.items() if k!='grant_sha256'} and
              e['grant_sha256'] == p.sha({k:v for k,v in e.items() if k!='grant_sha256'}),
              'Finite history requires the exact installed accepted-source grant')
    source = e['source']; slots = e['slots']; account = plan['accounts']['judge_first']
    p.require(e['slot_schedule'] == proof['schedule'] and len(slots) == len(plan['manifest']['rows']) == 4 and
              (source['packet_sha256'],source['answer_sha256'],source['original_payload']) ==
              (proof['source_packet_sha256'],proof['source_answer_sha256'],proof['original_payload_sha256']) and
              account['provider'] == 'google' and account['model'] == 'gemini-3.8-flash' and
              account['api_shape'] == 'google_interactions', 'Finite history source/provider scope differs')
    for sid,slot in zip(proof['schedule'],slots):
        p.require(slot['slot_id'] == sid and slot['wire_sha256'] == proof['wire_sha256'][sid[0]] and
                  p.sha(slot['context']['payload']) == proof['wire_sha256'][sid[0]],
                  'Finite history wire or slot differs')


def _history(record):
    meta = _load(record.metadata_json); history = meta['history']
    base = {'version','domain','complete','sources_sha256','blocked_logical','blocked_payload','blocked_semantic'}
    scoped = set(history) == base | {'finite_scope'} and history['complete'] is False
    p.require((set(history) == base and history['complete'] is True or scoped) and
              history['version'] == VERSION and history['domain'] == record.domain and
              history['sources_sha256'],
              'Incomplete or foreign exclusion inventory; no admission')
    for key in ('blocked_logical', 'blocked_payload', 'blocked_semantic'):
        p.require(type(history[key]) is list and len(history[key]) == len(set(history[key])) and
                  all(type(x) is str and len(x) == 64 for x in history[key]), 'Malformed exclusion inventory')
    verified_bytes = {}
    for name, want in history['sources_sha256'].items():
        p.require(name.startswith('data/audit/'), 'Independent exclusion evidence path changed')
        raw = _read_file(record.root, name)
        p.require(hashlib.sha256(raw).hexdigest() == want,
                  'Independent exclusion evidence changed')
        if scoped: verified_bytes[name] = raw
    if scoped: _finite_history(record, history, verified_bytes)
    return history


class ApplicationResolver:
    def resolve(self, project_id):
        # No caller path, hashes, booleans, JSON or supplier creates authority.
        return _resolve(_APPLICATION_INSTALLATIONS, project_id)


def _resolve(catalogue, project_id):
    p.require(catalogue is _APPLICATION_INSTALLATIONS or catalogue is _ISOLATED_INSTALLATIONS,
              'Not a code-owned catalogue')
    record = catalogue.get(project_id)
    if record is None:
        raise PermissionError('No application installation; activation closed before storage or credential access')
    p.require(type(record) is _Installation and record.project_id == project_id, 'Wrong installation identity')
    if catalogue is _ISOLATED_INSTALLATIONS:
        import tempfile
        temp = Path(tempfile.gettempdir()).resolve()
        p.require(record.domain == 'isolated-synthetic-no-real-novelty' and project_id.startswith('isolated-owned-') and
                  record.root.is_relative_to(temp) and not record.root.is_relative_to(p.ROOT), 'Test authority escaped isolated domain')
    else:
        p.require(record.domain == 'real-project' and record.root == p.ROOT and record.clock is _utc,
                  'Exact application-owned real root and clock required')
    _history(record)  # Incomplete real history cannot reach store or callbacks.
    return OwnedCoordinator(record, catalogue)


def _utc(): return datetime.now(timezone.utc)


def semantic_id(plan, row):
    if semantic.enabled(plan): return semantic.identity(plan, row)
    if experiments.enabled(plan): return experiments.identity(plan, row)
    cell = plan['manifest']['cells'][row['cell_id']]
    models = {'candidate': plan['model_identities']['candidate']}
    if row['kind'] == 'judge_first': models['judge_first'] = plan['model_identities']['judge_first']
    return p.sha({'contract':'frozen-partner-panel-v2','family':cell['family_id'],'language':cell['language'],
                  'stage':row['stage'],'kind':row['kind'],'models':models})


def _outcome_ticks(plan, value):
    # Recording an already-incurred bill is not admitting new spending. Keep
    # legacy parsing intact; epoch outcomes above $50 must remain recordable so
    # replay can expose the excess and stop subsequent claims/sends.
    from . import allowance_enforcement_v1 as epoch
    if epoch.enabled(plan): return int(atomic.liability.usd(value) * 1000000)
    return atomic.ticks(value)


def validate_plan(record, uid, plan, at):
    """Genuine non-simulation contract checks; no authority comes from passing."""
    from . import allowance_enforcement_v1 as epoch
    if epoch.enabled(plan): epoch.bound(record, plan)
    if semantic.enabled(plan): return semantic.validate(record, uid, plan, at)
    if experiments.enabled(plan): return experiments.validate(record, uid, plan, at)
    p.require(plan == _load(record.plans_json).get(uid), 'Exact code-owned run plan required')
    m, accounts = plan['manifest'], plan['accounts']
    p.require(plan['version'] == VERSION and plan['run_id'] == uid and plan['project_id'] == record.project_id and
              tuple(plan['data_scope']) == DATA_SCOPE and plan['history_sha256'] == p.sha(_history(record)),
              'Run/project/source/data-scope binding changed')
    p.require(m['fixture_only'] is False and plan['binding']['fixture_only'] is False,
              'Shared validation is not a fixture contract')
    # Reuse the original production-facing validator, NOT its simulation branch.
    # Its historical BASE is only its frozen wire-contract field. The owned
    # reconciliation below, never BASE, supplies present financial headroom.
    policy.validate_contract(m, plan['binding'], at, simulation=False)
    p.require(plan['coverage'] == coverage.plan_binding(uid, m) and
              len(plan['coverage']['original_plan']) == 68 and len(m['rows']) == 272 and
              plan['coverage']['config']['minimum_each_language'] == {
                  'triage': {'en': 7, 'zh-Hans': 7}, 'medication_safety': {'en': 12, 'zh-Hans': 12},
                  'clinical_reasoning': {'en': 13, 'zh-Hans': 13}}, 'Frozen full panel/coverage contract changed')
    p.require(plan['sources_sha256'] == _load(record.source_json) and
              set(accounts) == {'candidate', 'judge_first'} and plan['retries'] == 0 and
              plan['fallback'] is False and plan['resume'] is False, 'Exact sources/no-resend contract required')
    aliases = _load(record.metadata_json)['model_aliases']
    p.require(set(plan['model_identities']) == set(accounts) and all(
        plan['model_identities'][kind] == aliases[account['provider']+'::'+account['model']]
        for kind, account in accounts.items()), 'Code-owned canonical model identities required')
    for kind, account in accounts.items():
        p.require(set(account) == {'account_ref', 'provider', 'endpoint', 'model', 'api_shape', 'supplier_handle'} and
                  account['supplier_handle'] in record.handles and record.handles[account['supplier_handle']] is not None,
                  'Existing opaque account supplier handle missing')
        target = urlsplit(account['endpoint'])
        p.require(target.scheme == 'https' and target.hostname and not target.username and not target.password and
                  not target.query and not target.fragment and target.port in (None, 443), 'Exact clean HTTPS recipient required')
        if record.domain == 'isolated-synthetic-no-real-novelty':
            p.require(account['account_ref'].startswith('synthetic-'), 'Test account must be explicitly fictional')
        else:
            p.require(not target.hostname.endswith('.invalid') and not account['account_ref'].startswith('synthetic-'),
                      'Synthetic recipients cannot authenticate real scope')
        endpoint = m['config']['adapter']['endpoint'] if kind == 'candidate' else m['judge_endpoint']
        model = m['config']['adapter']['model'] if kind == 'candidate' else m['judge_model']
        shape = 'chat_completions' if kind == 'candidate' else 'google_interactions'
        p.require((account['endpoint'], account['model'], account['api_shape']) == (endpoint, model, shape),
                  'Account/provider/endpoint/model does not match frozen request')
    p.require(plan['binding']['account_sha256'] == p.sha(m['account']) and
              m['account']['account_ref'] == p.sha(accounts), 'Exact candidate/judge account pair required')
    price = plan['published_price_evidence']
    p.require(plan['binding']['published_price_evidence_sha256'] == p.sha(price) and
              price['scope'] == record.domain and set(price['recipients']) == set(accounts) and
              price['profile_sha256'] == p.sha(m['prices']), 'Price/recipient source binding changed')
    for kind, item in price['recipients'].items():
        p.require(item['provider'] == accounts[kind]['provider'] and item['model'] == accounts[kind]['model'] and
                  item['source_url'].startswith('https://') and len(item['evidence_sha256']) == 64,
                  'Published price evidence is missing or for another account model')
    return plan


def request_context(plan, row, accepted):
    if semantic.enabled(plan): return semantic.context(plan, row, accepted)
    if experiments.enabled(plan): return experiments.context(plan, row)
    answers = {stage: accepted['candidate__'+row['cell_id']+'__'+stage]['value']['text']
               for stage in policy.shared.runner.STAGES if 'candidate__'+row['cell_id']+'__'+stage in accepted}
    return policy.shared.context(plan['manifest'], policy.shared.runner.panel(), row, answers)


def quote(m, row, ctx):
    if m.get('semantic_version') == semantic.VERSION: return semantic.quote(m,row,ctx)
    return experiments.quote(m,row,ctx) if 'experimental_settings' in m else policy.quote(m,row,ctx)


def evaluate(m, row, ctx, response):
    if m.get('semantic_version') == semantic.VERSION: return semantic.evaluate(m,row,ctx,response)
    return experiments.evaluate(m,row,ctx,response) if 'experimental_settings' in m else policy.evaluate(m,row,ctx,response)


class OwnedCoordinator:
    """Shared storage core. No store creation, installation or provider execution."""
    locked = atomic.AdmissionWriter.locked
    event = staticmethod(atomic.AdmissionWriter.event)
    _set = proven.ProjectStore._set
    _ack = proven.ProjectStore._ack
    _write = proven.ProjectStore._write
    _permit = proven.ProjectStore._permit

    def __init__(self, record, catalogue):
        p.require(catalogue is _APPLICATION_INSTALLATIONS or catalogue is _ISOLATED_INSTALLATIONS,
                  'Caller-created catalogue cannot authorize storage')
        p.require(catalogue.get(record.project_id) is record, 'Unregistered installation')
        self.record, self.catalogue = record, catalogue
        self.store = self
        self.directory = record.root / Path(OWNED).parent
        self.path, self.lock_path = record.root / OWNED, record.root / LOCK
        self.key = record.project_id
        self.permits = {}; self._transaction_open = False
        # Existing proven _write uses this one local uncertainty cell.
        self.authority = type('AcknowledgementState', (), {'unresolved': None})()
        self.guard(); self.snapshot()

    def guard(self):
        r = self.record
        p.require(self.catalogue.get(r.project_id) is r and r.root == r.root.resolve(), 'Installation expired or substituted')
        marks = _load(r.marks_json)
        for relative, wanted in marks.items():
            path = r.root if relative == '.' else r.root / relative
            p.require(not any(x.is_symlink() for x in (path, *path.parents)), 'Linked installation path')
            st = path.stat()
            p.require([st.st_dev, st.st_ino, st.st_uid] == wanted and st.st_uid == r.owner,
                      'Installation owner/file identity changed')
            if relative in (OWNED, LOCK):
                p.require(stat.S_ISREG(st.st_mode) and st.st_nlink == 1, 'Coordinator is not a single regular file')
        p.require(set(marks) == {'.', str(Path(OWNED).parent), OWNED, LOCK}, 'Incomplete installation identity binding')
        allowed = {self.path.name, self.lock_path.name}
        if self._transaction_open: allowed.add(self.path.name + '-journal')
        p.require({x.name for x in self.directory.iterdir()} <= allowed, 'Unrecognized coordinator file or unresolved sidecar')
        for name, want in _load(r.source_json).items():
            p.require(p.digest(p.ROOT / name) == want, 'Shared core/measurement sources changed')

    @contextmanager
    def transaction(self):
        # Exact proven lock+BEGIN IMMEDIATE/FULL-sync code, plus recognition of
        # ONLY our in-flight DELETE journal. A crash-left journal fails closed.
        with atomic.AdmissionWriter.transaction(self) as db:
            self._transaction_open = True
            try: yield db
            finally: self._transaction_open = False

    def _baseline(self):
        r = self.record; meta = _load(r.metadata_json); anchor = meta['baseline_snapshot']
        baseline.historical_snapshot(anchor)
        p.require(meta['version'] == VERSION and meta['project_id'] == r.project_id and
                  meta['cap_usd'] == '50.000000' and len(anchor['actual_ledger_file_sha256']) == 24 and
                  OWNED not in anchor['actual_ledger_file_sha256'], 'Missing preserved baseline; no empty-store reset')
        wanted = set(anchor['actual_ledger_file_sha256']) | {OWNED}
        journal = self.path.name + '-journal'
        if self._transaction_open and (self.directory / journal).exists():
            path = self.directory / journal; st = path.stat()
            p.require(not path.is_symlink() and stat.S_ISREG(st.st_mode) and st.st_uid == r.owner and st.st_nlink == 1,
                      'Unrecognized active rollback sidecar')
            wanted.add(OWNED + '-journal')
        inventory = _inventory(r.root)
        p.require(set(inventory) == wanted, 'Unknown/missing ledger or sidecar; reconcile explicitly')
        for rel, want in anchor['actual_ledger_file_sha256'].items():
            p.require(hashlib.sha256(_read_file(r.root, rel)).hexdigest() == want, 'Preserved legacy ledger changed')
        records = {}
        for rel, want in anchor['evidence_sha256'].items():
            raw = _read_file(r.root, rel)
            p.require(hashlib.sha256(raw).hexdigest() == want, 'Preserved terminal/closure changed')
            records[rel] = strict_json(raw, 64 * 1024 * 1024)
        terminal, closed = records[baseline.TERMINAL], records[baseline.CLOSEOUT]
        snap = terminal['snapshot']; reg = snap['unit']['registration']
        p.require(terminal['test_only'] is False and terminal['no_resume'] is True and snap['unit']['fixture'] is False and
                  snap['unit']['closed'] is True and len(snap['requests']) == snap['dispatches'] == 24 and
                  all(x['state'] in ('accepted', 'rejected') for x in snap['requests']), 'Baseline is not a known closed unit')
        material = {'base_usd': reg['plan']['base_usd'], 'cap_usd': reg['authorization']['cap_usd'],
            'outer_usd': reg['authorization']['reserve_usd'], 'child_micro': sum(x['exposure'] for x in snap['requests']),
            'dispatch_ids': [x['id'] for x in snap['requests']], 'closed': snap['unit']['closed'],
            'original_five_retained': closed['cost']['original_five_dollar_reservation_retained'],
            'all_outer_claims_included': snap['all_outer_claims_included'], 'child_counted_twice': snap['child_counted_twice']}
        cost = baseline.derive(material)
        p.require(material == anchor['material'] and cost == anchor['cost'] and
                  all(cost[k] == closed['cost'][k] == snap[k] for k in (
                    'estimated_reserved_total_usd', 'remaining_usd', 'child_estimated_reserved_usd',
                    'outer_retained_reserve_usd', 'child_excess_usd', 'child_counted_twice')),
                  'Baseline accounting or retained holds changed')
        p.require(_inventory(r.root) == inventory, 'Concurrent inventory mutation')
        return anchor

    def _read(self, db):
        self.guard(); anchor = self._baseline()
        p.require(db.execute('PRAGMA journal_mode').fetchone()[0] == 'delete', 'Only exact DELETE journal mode supported')
        schema = [(x['type'], x['name']) for x in db.execute("SELECT type,name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'")]
        p.require(set(schema) == {('table', x) for x in ('meta', 'units', 'requests', 'operations', 'events')}, 'Unrecognized coordinator schema')
        meta = dict(db.execute('SELECT key,value FROM meta'))
        p.require(meta == {'project': self.record.metadata_json}, 'Stored installation/baseline changed')
        tables = {name: {r['id']: _load(r['data']) for r in db.execute('SELECT id,data FROM ' + name)}
                  for name in ('units', 'requests', 'operations')}
        bank = {name: {} for name in tables}; previous = 'genesis'; events = []
        for seq, item in enumerate(db.execute('SELECT seq,body,hash FROM events ORDER BY seq'), 1):
            body = _load(item['body']); row = body['row']
            p.require(body['seq'] == item['seq'] == seq and body['previous'] == previous and
                      body['action'] == 'set' and p.sha(body) == item['hash'] and row['table'] in bank, 'Event chain corrupt')
            old = bank[row['table']].get(row['key']); value = row['value']
            self._transition(row['table'], row['key'], old, value)
            bank[row['table']][row['key']] = value; previous = item['hash']; events.append(dict(item))
        p.require(bank == tables, 'Unrecognized claim or event/table mismatch')
        allocations = {uid: 0 for uid in tables['units']}; logical = set(); payloads = set(); semantic = set(); payload_owners = {}
        financial_uncertainty = {}
        for uid, unit in tables['units'].items():
            p.require(unit['plan'] == _load(self.record.plans_json).get(uid) and unit['plan_sha256'] == p.sha(unit['plan']) and
                      unit['reserve'] == atomic.ticks(unit['plan']['manifest']['operator_config']['unit_cap_usd']), 'Unit plan/envelope altered')
        for rid, request in tables['requests'].items():
            plan = tables['units'][request['unit']]['plan']; m = plan['manifest']; row = m['rows'][request['slot']]
            payload_key = experiments.payload_key(plan,row,request['payload_sha256'])
            owner=payload_owners.get(request['payload_sha256'])
            p.require(owner is None or (owner==request['unit'] and experiments.enabled(plan)),
                      'Payload repeated outside its exact finite grant')
            payload_owners[request['payload_sha256']]=request['unit']
            p.require(request['unit'] in tables['units'] and request['logical'] not in logical and
                      payload_key not in payloads and request['semantic'] not in semantic, 'Foreign/duplicate request across units')
            p.require(request['job_id'] == row['id'] and request['logical'] == policy.logical_id(row['id']) and
                      rid == p.sha({'logical': request['logical'], 'attempt': 0}) and
                      request['account'] == plan['accounts'][row['kind']] and request['plan_sha256'] == p.sha(plan) and
                      request['semantic'] == semantic_id(plan,row) and
                      request['payload_sha256'] == p.sha(request['context']['payload']) and
                      request['quote'] == quote(m, row, request['context']), 'Claim identity/account/price altered')
            p.require(type(request['exposure']) is int and request['exposure'] >= 0, 'Invalid child amount')
            if request['state'] in ('reserved', 'dispatched', 'sent', 'unknown'):
                p.require(request['exposure'] == atomic.ticks(request['quote']['maximum_usd']) and
                          request['value'] is None, 'Unknown/unresolved liability or result changed')
            else:
                outcome = request['outcome']
                p.require(type(outcome) is dict and set(outcome)=={'raw_hex','http_status'}, 'Missing attributable raw outcome')
                value,bill,failure,_ = evaluate(m,row,request['context'],{'raw':bytes.fromhex(outcome['raw_hex']),'http_status':outcome['http_status']})
                maximum = atomic.ticks(request['quote']['maximum_usd'])
                amount = maximum if bill is None else _outcome_ticks(plan, bill['estimated_reserved_usd'])
                if bill is None or bill['unexpected']: amount = max(maximum,amount)
                p.require(request['value']==value and request['exposure']==amount and
                          request['state']==('accepted' if value is not None else 'rejected'), 'Outcome codec/accounting replay mismatch')
                # Semantic acceptance is not financial settlement. Derive this
                # hold from durable raw evidence on EVERY read, including old
                # accepted rows and reopened/stale-runtime admission paths.
                if bill is None or bill['unexpected']:
                    financial_uncertainty[rid] = {
                        'status':'unresolved',
                        'reason':'unattributable_usage_or_fees' if bill is None else 'fees_or_usage_outside_admitted_estimate',
                        'semantic_state':request['state'],'retained_exposure_usd':atomic.money(amount),
                        'outcome_sha256':p.sha(outcome),'settlement_proven':False}
            logical.add(request['logical']); payloads.add(payload_key); semantic.add(request['semantic']); allocations[request['unit']] += request['exposure']
        held = sum(u['reserve'] for u in tables['units'].values())
        excess = sum(max(0, allocations[uid] - u['reserve']) for uid, u in tables['units'].items())
        total = atomic.ticks(anchor['cost']['estimated_reserved_total_usd']) + held + excess
        accounting = {'baseline_usd': anchor['cost']['estimated_reserved_total_usd'], 'outer_usd': atomic.money(held),
            'child_usd': atomic.money(sum(allocations.values())), 'child_excess_usd': atomic.money(excess),
            'combined_usd': atomic.money(total), 'remaining_usd': atomic.money(max(0, 50000000-total)),
            'cap_exceeded': total > 50000000, 'child_counted_twice': False,
            'financial_uncertainty':financial_uncertainty,
            'pending_acknowledgements': sorted(k for k, v in tables['operations'].items() if v['state'] == 'pending_ack'),
            'journal_tail': previous, 'original_five_dollar_reservation_retained': True, 'invoice_verified': False}
        from . import allowance_enforcement_v1 as epoch
        return epoch.project(self.record, {'metadata': _load(self.record.metadata_json),
            'tables': tables, 'events': events, 'accounting': accounting})

    @staticmethod
    def _transition(table, key, old, new):
        p.require(new['id'] == key, 'Event identity changed')
        if table == 'operations':
            p.require((old is None and new['state'] == 'pending_ack') or
                      (old and old['state'] == 'pending_ack' and new == {**old, 'state': 'acknowledged'}), 'Invalid acknowledgement transition')
        elif table == 'units':
            p.require(type(new['reserve']) is int and new['reserve'] > 0, 'Invalid outer envelope')
            if old is None: p.require(new['state'] == 'admitted' and new['closure'] is None, 'Invalid initial unit')
            else:
                allowed = {'admitted': {'running', 'closed_uncertain'}, 'running': {'closed', 'closed_uncertain'}}
                p.require(new['state'] in allowed.get(old['state'], set()) and
                          all(new[k] == old[k] for k in ('id', 'plan', 'plan_sha256', 'reserve')), 'Unit reset/release/resume forbidden')
        else:
            if old is None: p.require(new['state'] == 'reserved' and new['value'] is None, 'Invalid initial claim')
            else:
                allowed = {'reserved': {'dispatched', 'unknown'}, 'dispatched': {'sent', 'unknown'},
                           'sent': {'accepted', 'rejected', 'unknown'}}
                mutable = {'state', 'exposure', 'value', 'outcome'}
                p.require(new['state'] in allowed.get(old['state'], set()) and
                          {k:v for k,v in new.items() if k not in mutable} == {k:v for k,v in old.items() if k not in mutable},
                          'Request retry/release/identity mutation forbidden')

    def snapshot(self):
        with self.locked():
            with sqlite3.connect(self.path.as_uri() + '?mode=ro&immutable=1', uri=True) as db:
                db.row_factory = sqlite3.Row
                p.require(db.execute('PRAGMA integrity_check').fetchone()[0] == 'ok', 'Coordinator corruption')
                return self._read(db)

    def _ready(self, snap, uid, *, starting=False):
        _history(self.record)
        plan = _load(self.record.plans_json).get(uid)
        p.require(plan is not None, 'Run is not installed')
        at = self.record.clock(); validate_plan(self.record, uid, plan, at)
        from . import allowance_enforcement_v1 as epoch
        epoch.guard(self.record, snap, plan, at)
        p.require(not snap['accounting']['financial_uncertainty'], 'Unresolved financial outcome blocks new work; no settlement or retry')
        if semantic.enabled(plan):
            semantic.carry_guard(snap, plan)
        else:
            p.require(not any(r['state'] in ('reserved', 'dispatched', 'sent', 'unknown') for r in snap['tables']['requests'].values()),
                      'Unresolved delivery blocks new work; never resume')
        if not starting:
            unit = snap['tables']['units'][uid]
            p.require(unit['state'] == 'running' and at < policy.timestamp(unit['deadline']), 'Unit closed or expired')
        return plan

    def admit(self, uid, plan, *, fault=None):
        def apply(db, snap):
            expected = self._ready(snap, uid, starting=True)
            p.require(plan == expected and uid not in snap['tables']['units'], 'Run plan altered or identity consumed')
            reserve = atomic.ticks(plan['manifest']['operator_config']['unit_cap_usd'])
            from . import allowance_enforcement_v1 as epoch
            epoch.guard(self.record, snap, plan, self.record.clock(), reserve=reserve)
            row = {'id': uid, 'state': 'admitted', 'plan': deepcopy(plan), 'plan_sha256': p.sha(plan), 'reserve': reserve, 'closure': None}
            self._set(db, 'units', uid, row)
        self._write('admit:' + uid, 'admit', apply, fault=fault)
        token = proven._Permit(uid, None, 'unit'); self.permits[id(token)] = token; return token

    def start(self, token):
        self._permit(token, 'unit')
        def apply(db, snap):
            plan = self._ready(snap, token.unit_id, starting=True); m = plan['manifest']; at = self.record.clock()
            row = deepcopy(snap['tables']['units'][token.unit_id]); p.require(row['state'] == 'admitted', 'No unit resume')
            row.update(state='running', deadline=min(at+timedelta(seconds=m['operator_config']['unit_seconds']),
                policy.timestamp(m['deadline']), policy.timestamp(m['prices']['expires_at']),
                policy.timestamp(plan['binding']['valid_until'])).isoformat())
            self._set(db, 'units', row['id'], row)
        self._write('start:' + token.unit_id, 'start', apply)

    def claim(self, token, slot, context, account, *, fault=None):
        self._permit(token, 'unit'); uid = token.unit_id
        def apply(db, snap):
            plan = self._ready(snap, uid); m = plan['manifest']; cfg = m['operator_config']
            p.require(type(slot) is int and 0 <= slot < len(m['rows']), 'Invalid original slot')
            row = m['rows'][slot]; own = [r for r in snap['tables']['requests'].values() if r['unit'] == uid]
            accepted = {r['job_id']:r for r in own if r['state'] == 'accepted'}
            p.require(len(own) < min(cfg['unit_max_calls'], cfg['intent_max_calls']) and
                      all(m['rows'][i]['id'] in accepted for i in range(slot)) and
                      all(dep in accepted for dep in row['dependencies']), 'Original order/dependencies/call cap')
            exact = request_context(plan,row,accepted)
            p.require(context == exact and account == plan['accounts'][row['kind']], 'Payload/settings/account mismatch')
            if semantic.enabled(plan): semantic.no_resend(self.record,snap,plan,row,context)
            p.require(self.record.clock()+timedelta(seconds=policy.request_limits(m,row)['timeout_seconds']) <
                      policy.timestamp(snap['tables']['units'][uid]['deadline']), 'Request deadline risk')
            logical = policy.logical_id(row['id']); rid = p.sha({'logical':logical,'attempt':0}); payload = p.sha(context['payload'])
            history = _history(self.record)
            semantic_key = semantic_id(plan,row)
            same_grant = lambda r: (experiments.enabled(plan) and r['unit']==uid and
                snap['tables']['units'][r['unit']]['plan']['experiment']['grant_sha256']==plan['experiment']['grant_sha256'] and
                r['slot']!=slot and r['state']=='accepted')
            if experiments.enabled(plan) and not experiments.source_data_reuse(plan):
                original=plan['experiment']['source']
                p.require(original['historical_semantic'] not in history['blocked_semantic'] and
                          original['original_logical'] not in history['blocked_logical'] and original['original_payload'] not in history['blocked_payload'],
                          'Historical completed/uncertain semantic source blocked')
            # Explicit accepted-source reuse is provenance, not request replay.
            # _ready validated the installed grant, independent authorization and
            # accepted packet. Its original history entries remain consumed;
            # EVERY new request still passes the unmodified exclusions below.
            p.require(logical not in history['blocked_logical'] and payload not in history['blocked_payload'] and
                      semantic_key not in history['blocked_semantic'] and not any(r['semantic']==semantic_key for r in snap['tables']['requests'].values()) and
                      rid not in snap['tables']['requests'] and not any(r['payload_sha256'] == payload and not same_grant(r) for r in snap['tables']['requests'].values()),
                      'Consumed/uncertain semantic identity or canonical payload; no duplicate')
            estimate = quote(m,row,context); exposure = atomic.ticks(estimate['maximum_usd'])
            p.require(sum(r['exposure'] for r in own)+exposure <= min(snap['tables']['units'][uid]['reserve'],atomic.ticks(cfg['intent_cap_usd'])),
                      'Retained envelope exhausted')
            value = {'id':rid,'logical':logical,'semantic':semantic_key,'unit':uid,'slot':slot,'job_id':row['id'],'state':'reserved','account':deepcopy(account),
                'plan_sha256':p.sha(plan),'payload_sha256':payload,'context':deepcopy(context),'quote':estimate,'exposure':exposure,'value':None,'outcome':None}
            self._set(db,'requests',rid,value); return rid
        rid = self._write('claim:'+uid+':'+str(slot),'claim',apply,fault=fault)
        result = proven._Permit(uid,rid,'request'); self.permits[id(result)] = result; return result

    def _advance(self, token, phase, state, account):
        self._permit(token, phase); self.permits.pop(id(token))
        def apply(db,snap):
            unit = snap['tables']['units'][token.unit_id]; plan = unit['plan']; m = plan['manifest']
            validate_plan(self.record,token.unit_id,plan,self.record.clock())
            from . import allowance_enforcement_v1 as epoch
            epoch.guard(self.record, snap, plan, self.record.clock())
            p.require(not snap['accounting']['financial_uncertainty'], 'Unresolved financial outcome blocks send permission')
            row = deepcopy(snap['tables']['requests'][token.request_id]); planned = m['rows'][row['slot']]
            if semantic.enabled(plan):
                semantic.carry_guard(snap,plan,sending=row['id'])
                accepted = {r['job_id']:r for r in snap['tables']['requests'].values()
                            if r['unit']==token.unit_id and r['state']=='accepted'}
                p.require(row['context']==request_context(plan,planned,accepted), 'Send dependency/context changed')
                semantic.no_resend(self.record,snap,plan,planned,row['context'],sending=row['id'])
            p.require(unit['state']=='running' and account==row['account'] and not snap['accounting']['cap_exceeded'] and
                      self.record.clock()+timedelta(seconds=policy.request_limits(m,planned)['timeout_seconds']) < policy.timestamp(unit['deadline']),
                      'Dispatch account/deadline/cap changed')
            row['state']=state; self._set(db,'requests',row['id'],row); return row
        return self._write(state+':'+token.request_id,state,apply)

    def dispatch(self, token, account):
        self._advance(token,'request','dispatched',account)
        send=proven._Permit(token.unit_id,token.request_id,'send');self.permits[id(send)]=send;return send

    def consume_send(self, token, account):
        # Pure durable capability consumption, not a provider/credential call.
        return self._advance(token,'send','sent',account)

    def retain_unknown(self, unit, rid):
        self._permit(unit,'unit')
        def apply(db,snap):
            row=deepcopy(snap['tables']['requests'][rid]);p.require(row['unit']==unit.unit_id,'Unknown result from another unit')
            row.update(state='unknown',value=None);self._set(db,'requests',rid,row)
        self._write('unknown:'+rid,'unknown',apply)

    def record_outcome(self, unit, rid, raw, http_status):
        """Existing pure codec/usage calculation; never accepts caller scores."""
        self._permit(unit,'unit')
        def apply(db,snap):
            row=deepcopy(snap['tables']['requests'][rid]);p.require(row['unit']==unit.unit_id and row['state']=='sent','No matching single-use send')
            plan=snap['tables']['units'][unit.unit_id]['plan'];m=plan['manifest'];planned=m['rows'][row['slot']]
            p.require(type(raw) is bytes and len(raw)<=policy.request_limits(m,planned)['max_response_bytes'] and type(http_status) is int,
                      'Bounded exact raw response required')
            value,bill,_,_=evaluate(m,planned,row['context'],{'raw':raw,'http_status':http_status})
            maximum=atomic.ticks(row['quote']['maximum_usd']);amount=maximum if bill is None else _outcome_ticks(plan,bill['estimated_reserved_usd'])
            if bill is None or bill['unexpected']:amount=max(maximum,amount)
            row.update(state='accepted' if value is not None else 'rejected',value=value,exposure=amount,
                       outcome={'raw_hex':raw.hex(),'http_status':http_status})
            self._set(db,'requests',rid,row)
        self._write('outcome:'+rid,'outcome',apply)

    def reconcile_acknowledgement(self, op_id):
        # Reuse read-back only; no permit recreation, resend or release.
        return proven.ProjectStore.reconcile(self,op_id)

    def close_uncertain(self, unit):
        self._permit(unit,'unit')
        def apply(db,snap):
            row=deepcopy(snap['tables']['units'][unit.unit_id]);row.update(state='closed_uncertain',closure=None)
            self._set(db,'units',unit.unit_id,row)
        self._write('close:'+unit.unit_id,'close_uncertain',apply)
        self.permits={k:v for k,v in self.permits.items() if v.unit_id!=unit.unit_id}

    def report_origin(self, uid):
        """Immutable registration for the EXISTING archive/coverage route.

        No new renderer/scorer; uncertain storage closure is explicitly not a
        verified scoring archive. It cannot make missing results numeric.
        """
        snap=self.snapshot(); unit=snap['tables']['units'][uid]
        p.require(unit['state'] in ('closed','closed_uncertain'),'Active journal is not a closed report')
        return {'version':VERSION,'run_id':uid,'project_id':self.record.project_id,'coordinator':OWNED,
            'plan_sha256':unit['plan_sha256'],'accounts':unit['plan']['accounts'],'coverage_binding':unit['plan']['coverage'],
            'journal_tail':snap['accounting']['journal_tail'],'closure':unit['closure'],
            'archive_reader':'benchmark.partner_beta.archived_operator_report_v1.report_archive',
            'archive_verified':False,'numeric_report_allowed':False,'production_activation':False}
