"""Read-only binding of the fresh grant to preserved history; no paid executor.

Never opens a database for writing, acquires a writer lease, changes an old
state, or treats a historical index as proof that all past delivery is known.
An exact binding is a prerequisite, not authorization to activate a runner.
"""
from collections import Counter
from pathlib import Path
import hashlib
import json
import sqlite3

from . import budget_epoch_v1 as budget
from .unified_scoring_v1 import sha
from .unified_scoring_design_v1 import require

FIELDS = ('id', 'logical', 'semantic', 'payload_sha256')
CANONICAL = 'work/compact-prospective-authority-v1/authority.sqlite'
LEGACY = 'work/partner-beta-project-ledger-v3/aggregate.sqlite'
GRANT = 'work/budget-refresh-v1/allowance.sqlite'
REGISTRY = 'data/audit/real_history_protocol_lookup_v1_requests.json'
SCREEN = 'work/beta-readiness-v1/EXCLUSION_SCREEN.json'
RECHECK = 'work/beta-readiness-v1/HISTORY_RECHECK.json'
PINS = {
    CANONICAL: 'd8b07eddb061f259258d3b7f1c55571dc9bd3d5b9ee9256cb598e5074088b534',
    LEGACY: '044072447b4440ff69311f75ac906c5fdc02089eb7d71d9a8d234f3aa5967f66',
    GRANT: '4b60a4e1eccf7a11dcbf9814c46d5d63c626f1d766e717b6b78f93b482cc5b0f',
    REGISTRY: 'b4c6be10077cd4805540200d78e8e2a1f172af8638842aaa9a66958c45304ef7',
    SCREEN: 'db890c9902c81b756aed89a56203d2dee8393d65c2c59f96dd40ae7138970880',
    RECHECK: '16bd05092d6516cb399c149c45d6932b2194cae6ea2d45a0afad94fec75c96ef',
}
RETIRED_RUNNING = {'saved-assessment-discrimination-v1',
                   'saved-assessment-unsent-continuation-v1'}
TERMINAL_REQUEST_STATES = {'accepted', 'rejected', 'unknown', 'unsent',
                           'skipped', 'not_dispatched'}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def local(root, name):
    p = (Path(root) / name).resolve()
    require(p.is_relative_to(Path(root).resolve()), 'Source escapes project')
    return p


def verify_files(root, pins):
    for name, expected in pins.items():
        p = local(root, name)
        require(digest(p) == expected, 'Bound source changed: ' + name)
        if p.suffix == '.sqlite':
            require(not any(Path(str(p) + s).exists() for s in ('-wal', '-journal')),
                    'Unclosed database journal; do not bind an active source')


def _rows(db, table):
    require(table.replace('_', '').isalnum(), 'Invalid table name')
    return [dict(r) for r in db.execute('SELECT * FROM "' + table + '" ORDER BY 1')]


def collect(canonical, legacy, registry, screen, inventory):
    """Pure inspection of explicit connections; caller must pin their bytes.

    All installed identities stay excluded, including old unsent entries. This
    does not assert they were dispatched or prevent a separately proven distinct
    continuation; it prevents reuse of an old request identity.
    """
    canonical.row_factory = legacy.row_factory = sqlite3.Row
    arows = _rows(canonical, 'authority')
    require(len(arows) == 1, 'One inherited authority required')
    a = json.loads(arows[0]['data'])
    require(a['parent_sha256'] == PINS[LEGACY]
            and a['owner_retirement_message'] == 'Sentinel_4dc14c19f23881918eb9f2d10b5d09a6'
            and a['native_ack_turn'] == '01a1dd3e-c982-7912-9b5e-e0383cbb82e9',
            'Exact legacy retirement boundary required')
    require(a['older_liabilities_usd'] == '81.253258', 'Older exposure changed')
    unit_entries = [i for i in inventory if i['source_table'].startswith('cr_')]
    unit_tables = [i['source_table'] for i in unit_entries]
    require(len(unit_tables) == len(set(unit_tables)), 'Duplicate hold inventory')
    expected_tables = {'authority', 'run', 'requests', 'audit'}
    for t in unit_tables:
        require(t.endswith('_units'), 'Unexpected hold table')
        expected_tables.update({t, t[:-6] + '_requests', t[:-6] + '_audit'})
    actual_tables = {r[0] for r in canonical.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    require(actual_tables == expected_tables, 'Unreviewed or partial canonical extension')
    runs = _rows(canonical, 'run')
    require(len(runs) == 1 and runs[0]['state'] == 'closed', 'Canonical base run not closed')
    for item in inventory:
        if item['source_table'] == 'authority':
            require(a[item['source_field']] == item['held_micro'], 'Inherited base hold changed')
        else:
            units = _rows(canonical, item['source_table'])
            require(len(units) == 1 and units[0]['id'] == item['unit']
                    and units[0]['state'] == 'closed'
                    and units[0]['held_micro'] == item['held_micro'], 'Prior unit/hold changed')
    require(sum(i['held_micro'] for i in inventory) == 67420000, 'Protected hold total differs')
    timeout = canonical.execute('SELECT state FROM cr_finer_v3_requests WHERE slot=20').fetchone()
    hold = canonical.execute('SELECT held_micro FROM cr_finer_v3_units').fetchone()
    require(timeout and timeout[0] == 'unknown' and hold and hold[0] == 5000000,
            'Original timeout/full parent hold must remain protected')

    blocked = {k: set() for k in FIELDS}
    def add(field, value):
        require(type(value) is str and len(value) == 64
                and all(c in '0123456789abcdef' for c in value), 'Malformed inherited identity')
        blocked[field].add(value)
    def add_request(record):
        for k in FIELDS:
            add(k, record[k])
    for k in FIELDS:
        for value in a['exclusions'][k]:
            add(k, value)
    table_counts = {}
    request_tables = ['requests'] + [t[:-6] + '_requests' for t in unit_tables]
    for t in request_tables:
        rows = _rows(canonical, t)
        table_counts[t] = dict(sorted(Counter(r['state'] for r in rows).items()))
        for r in rows:
            require(r['state'] in TERMINAL_REQUEST_STATES, 'Unresolved in-flight canonical state')
            add('id', r['id'])
            if t == 'requests':
                add_request(r)
            if r.get('request') is not None:
                request = json.loads(r['request'])
                require(request['id'] == r['id'], 'Installed request identity differs')
                if t == 'requests':
                    require(all(r[k] == request[k] for k in FIELDS), 'Base identity mismatch')
                add_request(request)
            else:
                require(r['state'] in {'unsent', 'skipped', 'not_dispatched'},
                        'Consumed request lacks identity record')

    retired_states = []
    for row in _rows(legacy, 'units'):
        u = json.loads(row['data'])
        require(row['id'] == u['id'], 'Legacy unit identity differs')
        if u['state'] == 'running':
            require(u['id'] in RETIRED_RUNNING, 'Unrecognized open legacy unit')
            retired_states.append({'unit': u['id'], 'saved_state': 'running',
                                   'meaning': 'retired snapshot; not process-liveness evidence'})
        else:
            require(u['state'] in {'closed', 'closed_uncertain'}, 'Unrecognized legacy state')
    require({u['unit'] for u in retired_states} == RETIRED_RUNNING, 'Legacy retirement snapshot changed')
    for row in _rows(legacy, 'requests'):
        r = json.loads(row['data'])
        require(row['id'] == r['id'], 'Legacy request identity differs')
        add_request(r)

    require(registry['project_history_complete'] is False, 'Do not promote incomplete registry')
    aliases = set()
    for record in registry['records']:
        require(record['excluded_for_future_dispatch'] is True
                and record['real_send_eligible'] is False, 'Registered history exclusion changed')
        identity = record['identity']
        for field, key in [('payload_sha256', 'canonical_payload_sha256'), ('semantic', 'semantic_sha256')]:
            if identity.get(key):
                add(field, identity[key])
        for alias in identity['supported_logical_aliases']:
            require(type(alias) is str and bool(alias), 'Invalid historical logical alias')
            aliases.add(alias)
    for field, key in [('payload_sha256', 'historical_payload_hashes'), ('semantic', 'historical_semantic_hashes')]:
        for value in screen[key]:
            add(field, value)
    result = {'blocked': {k: sorted(v) for k, v in blocked.items()},
              'historical_logical_aliases': sorted(aliases),
              'canonical_request_states': table_counts,
              'retired_legacy_states': sorted(retired_states, key=lambda r: r['unit']),
              'history_index_complete': False,
              'history_record_count': len(registry['records']),
              'original_timeout_preserved': True, 'original_timeout_parent_hold_micro': 5000000,
              'prior_retained_micro': 67420000, 'older_separate_liabilities_usd': '81.253258',
              'closed_requests_reopened': False, 'holds_released': False}
    result['identity_inventory_sha256'] = sha({'blocked': result['blocked'], 'aliases': result['historical_logical_aliases']})
    return result


def build(root):
    """Read the exact closed installation. Outputs data only; never dispatches."""
    root = Path(root).resolve()
    verify_files(root, PINS)
    registration = budget.snapshot(local(root, GRANT), root)
    require(registration['ledger_sha256'] == PINS[GRANT], 'Fresh registration differs')
    registry = json.loads(local(root, REGISTRY).read_text())
    screen = json.loads(local(root, SCREEN).read_text())
    recheck = json.loads(local(root, RECHECK).read_text())
    require(screen['registry_sha256'] == recheck['registry_sha256'] == PINS[REGISTRY], 'History index drift')
    require(not recheck['missing_registered_payload_paths'], 'Registered payloads unavailable')
    # These are preserved source checks, not a claim that old no-match results
    # screen new targets. A prospective fixed plan must perform its own screen.
    payload_pins = recheck['source_payload_sha256']
    verify_files(root, payload_pins)
    with sqlite3.connect(local(root, CANONICAL).as_uri() + '?mode=ro', uri=True) as c, \
         sqlite3.connect(local(root, LEGACY).as_uri() + '?mode=ro', uri=True) as l:
        result = collect(c, l, registry, screen, registration['source_manifest']['preceding_hold_inventory'])
    protected = {**registration['source_manifest']['protected_source_hashes'], **PINS, **payload_pins}
    verify_files(root, protected)
    result.update({'format': 'unified-fresh-epoch-binding-v1', 'epoch_id': registration['epoch_id'],
                   'grant_manifest_sha256': registration['manifest_sha256'],
                   'registered_allowance_micro': 100000000,
                   'registration_only': True, 'live_spending_snapshot': False,
                   'actual_charges_unknown': True,
                   'protected_files': dict(sorted(protected.items())),
                   'protected_file_count': len(protected),
                   'shared_lock_paths': ['work/compact-prospective-authority-v1/writer.lock',
                                         'work/partner-beta-project-ledger-v3/aggregate.lock'],
                   'read_only': True, 'native_activation_ready': False,
                   'required_before_dispatch': ['fixed compatible plan and target-specific history screen',
                       'current published prices and consistent token accounting',
                       'full-plan disposable rehearsal with source-bound provider adapter',
                       'exclusive ownership and atomic admission into a separate new execution book']})
    result['binding_sha256'] = sha(result)
    return result


def screen_requests(binding, requests):
    """Exact inherited identities only; not a substitute for target screening."""
    expected = dict(binding)
    stored = expected.pop('binding_sha256')
    require(sha(expected) == stored, 'Exclusion binding changed')
    matches = []
    for field in FIELDS:
        seen = set()
        for position, request in enumerate(requests):
            value = request[field]
            require(type(value) is str and len(value) == 64
                    and all(c in '0123456789abcdef' for c in value), 'Invalid prospective identity')
            if value in binding['blocked'][field] or value in seen:
                matches.append({'position': position, 'field': field})
            seen.add(value)
    return {'matches': matches, 'known_identity_clear': not matches,
            'history_index_complete': False, 'dispatch_authorized': False}
