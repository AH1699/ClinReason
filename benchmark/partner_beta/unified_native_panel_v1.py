"""One finite native five-level panel; separate fresh-epoch book, no resume.

Preparation/replay are offline. Only the dedicated CLI supplies real transport.
Prior sources, primitive and ledgers are preserved. Disposable tests use the same
transaction and execution path with fake HTTP and are never measured evidence.
"""
from collections import Counter
from copy import deepcopy
from pathlib import Path
from urllib.parse import urlsplit
import base64
import hashlib
import http.client
import json
import math
import os
import sqlite3
import sys
import time

from . import unified_epoch_binding_v1 as binding
from . import unified_five_level_panel_v1 as panel
from . import unified_provider_bridge_v1 as bridge
from .unified_epoch_store_v1 import EpochStore, FIELDS
from .unified_scoring_v1 import sha
from .unified_scoring_design_v1 import require
from .generalization_transport import absolute_timeout

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / 'work/unified-five-level-native-v1'
MATERIAL = ROOT / 'work/unified-five-level-panel-v1'
BOOK = ROOT / 'work/unified-fresh-epoch-v1/authority.sqlite'
RUN = WORK / 'run'
UNIT = 'unified-five-level-native-v1'
HOLD = 2500000
WINDOW = 14400
TIMEOUTS = {'google': 240, 'minimax': 600}


def read(path): return json.loads(Path(path).read_bytes())


def write_new(path, value):
    """Exclusive durable artifact; never replace a receipt or partially written file."""
    path = Path(path)
    raw = bridge.encoded(value) + b'\n'
    with path.open('xb') as f:
        os.chmod(path, 0o600); f.write(raw); f.flush(); os.fsync(f.fileno())
    fd = os.open(path.parent, os.O_RDONLY)
    try: os.fsync(fd)
    finally: os.close(fd)
    return bridge.digest(raw)


def source_pins():
    pins = fixed_pins()
    # Bind the local imported implementation closure, not only the CLI leaf.
    for module in list(sys.modules.values()):
        name = getattr(module, '__name__', '')
        path = getattr(module, '__file__', None)
        if path and (name.startswith('benchmark.') or name == 'scripts.run_unified_five_level_v1'):
            p = Path(path).resolve()
            require(p.is_relative_to(ROOT), 'Foreign runtime module')
            if p.suffix == '.py': pins[str(p.relative_to(ROOT))] = binding.digest(p)
    for name in ('benchmark/local_settings.py', 'scripts/run_unified_five_level_v1.py'):
        pins[name] = binding.digest(ROOT / name)
    return dict(sorted(pins.items()))


def fixed_pins():
    # The preceding milestone also pinned report generators and tests for its
    # delivery. They are not runtime dependencies and must not turn later report
    # maintenance into a change to sealed request or scoring evidence.
    unrelated = {'benchmark/partner_beta/workflow_views.py',
                 'benchmark/partner_beta/model_report.py',
                 'benchmark/partner_beta/offline_bundle.py'}
    return {p: h for p, h in read(MATERIAL / 'SOURCE_PINS.json')['pins'].items()
            if not p.startswith('tests/') and p not in unrelated}


def fixed():
    pins = fixed_pins()
    binding.verify_files(ROOT, pins)
    bundles = read(MATERIAL / 'PROVIDER_BUNDLES.json')
    # The artifact is an ordered array, preserving the predeclared traversal.
    require(type(bundles) is list and len(bundles) == 3, 'Three exact control bundles')
    for b in bundles: bridge.verify(b)
    p = panel.build()
    require(p == read(MATERIAL / 'FIXED_PANEL.json'), 'Fixed panel changed')
    for item, b in zip(p['plans'], bundles):
        require(item['plan'] == b['plan'] and item['sources'] == b['sources'], 'Panel binding changed')
    requests = [r for b in bundles for r in b['requests']]
    require(len(requests) == 24 and Counter(r['provider'] for r in requests) == {'google': 12, 'minimax': 12}, 'Fixed 24-call scope')
    screen = read(MATERIAL / 'TARGET_SCREEN.json')
    require(screen['screen_clear_within_registered_scope'] is True and screen['target_manifest_sha256'] == sha(p['targets']), 'Target screen missing')
    require([{k: r[k] for k in FIELDS} for r in requests] ==
            [{k: r[k] for k in FIELDS} for r in screen['request_body_manifest']], 'Screened identity/order changed')
    require(sum(r['quote_micro'] for r in requests) == 2406144 <= HOLD, 'Reservation scenario changed')
    return bundles, requests, screen


def prepare(now):
    require(type(now) in (int, float) and math.isfinite(now), 'Finite admission time')
    bundles, requests, screen = fixed()
    inherited = binding.build(ROOT)
    require(inherited['binding_sha256'] == screen['inherited_binding_sha256'], 'Inherited history changed')
    binding.screen_requests(inherited, requests)
    prices = read(MATERIAL / 'PRICE_EVIDENCE.json')
    require(now + WINDOW <= prices['expires_at'], 'Full finite window must fit price evidence')
    for b in bundles:
        for s in b['settings_by_judge'].values(): bridge.quote(s, prices, now)
    identities = [{**{k: r[k] for k in FIELDS}, 'quote_micro': r['quote_micro']} for r in requests]
    spec = {'unit': UNIT, 'hold_micro': HOLD, 'maximum_calls': 24, 'deadline': now + WINDOW,
            'started_at': now, 'evidence_expires_at': prices['expires_at'], 'window_seconds': WINDOW,
            'plan_sha256': sha([b['bundle_sha256'] for b in bundles]), 'requests_sha256': sha(identities)}
    result = {'version': UNIT, 'spec': spec, 'requests': identities, 'bundles': bundles,
              'inherited': inherited, 'source_pins': source_pins(), 'test_only': False,
              'material_sha256': panel.SOURCE_SHA, 'no_retries_resume_refill_successor': True,
              'mixed_resolution_adopted': False, 'actual_charges_unknown': True}
    result['manifest_sha256'] = sha(result)
    return result


def check_manifest(m):
    copy = dict(m); digest = copy.pop('manifest_sha256')
    require(sha(copy) == digest and m['version'] == UNIT, 'Manifest drift')
    require(m['spec']['unit'] == UNIT and m['spec']['hold_micro'] == HOLD
            and m['spec']['maximum_calls'] == len(m['requests']) == 24, 'Finite admission scope')
    require(m['material_sha256'] == panel.SOURCE_SHA and m['mixed_resolution_adopted'] is False,
            'Material/policy changed')
    require(m['spec']['requests_sha256'] == sha(m['requests']), 'Request manifest drift')
    flattened = [r for b in m['bundles'] for r in b['requests']]
    require(m['requests'] == [{**{k: r[k] for k in FIELDS}, 'quote_micro': r['quote_micro']} for r in flattened], 'Request substitution')
    for b in m['bundles']: bridge.verify(b)


class Store(EpochStore):
    """Native binding of the unchanged transaction primitive, or disposable proof."""
    def __init__(self, path, manifest, *, root=ROOT, clock=time.time):
        self.root = Path(root).resolve(); self.m = deepcopy(manifest)
        check_manifest(self.m)
        inherited = self.m['inherited']
        protected = {**inherited['protected_files'], **self.m['source_pins']}
        authority = {'simulation_only': self.m['test_only'], 'fresh_cap_micro': 100000000,
                     'prior_retained_micro': 67420000, 'older_separate_liabilities_usd': '81.253258',
                     'protected_files': {str(self.root / p): h for p, h in protected.items()},
                     'shared_lock_paths': [str(self.root / p) for p in inherited['shared_lock_paths']],
                     'blocked': inherited['blocked'], 'grant_manifest_sha256': inherited['grant_manifest_sha256'],
                     'binding_sha256': inherited['binding_sha256'], 'manifest_sha256': self.m['manifest_sha256']}
        super().__init__(path, authority, clock=clock)

    def verify(self):
        require(self.a['manifest_sha256'] == self.m['manifest_sha256'], 'Authority changed')
        require(self.a['fresh_cap_micro'] == 100000000 and self.a['prior_retained_micro'] == 67420000
                and self.a['older_separate_liabilities_usd'] == '81.253258', 'Exact protected allowances')
        if not self.m['test_only']:
            require(sys.version_info[:3] == (3, 11, 13), 'Maintained native Python 3.11.13 required')
            require(self.root == ROOT and self.path.resolve() == BOOK.resolve(), 'Single canonical fresh-epoch book')
            require(self.m['inherited']['protected_file_count'] == 5886
                    and self.m['inherited']['original_timeout_parent_hold_micro'] == 5000000, 'Inherited protection missing')
            bound = dict(self.m['inherited']); identity = bound.pop('binding_sha256')
            require(sha(bound) == identity == read(MATERIAL / 'TARGET_SCREEN.json')['inherited_binding_sha256'], 'Exact inherited binding')
        else:
            require(self.root != ROOT and not self.path.resolve().is_relative_to(ROOT), 'Disposable proof must be outside project')
        require(len(self.a['shared_lock_paths']) == len(set(self.a['shared_lock_paths'])) == 2, 'Two shared ownership locks')
        require(set(self.a['blocked']) == set(FIELDS), 'Complete exclusions')
        for name, digest in self.a['protected_files'].items():
            p = Path(name).resolve()
            require(p.is_relative_to(self.root) and binding.digest(p) == digest, 'Protected source drift')
            if p.suffix == '.sqlite':
                require(not any(Path(str(p) + s).exists() for s in ('-wal', '-journal')), 'Inherited writer journal exists')

    def state(self, db):
        result = super().state(db)
        # Hash the immutable authority rather than copying 5,886 pins and tens
        # of thousands of exclusions into every audit event. Its full bytes
        # remain in epoch; transaction() also checks exact authority equality.
        for row in result['epoch']: row['authority'] = sha(json.loads(row['authority']))
        return result

    def admit(self, spec, requests, *, before_commit=lambda: None):
        require(spec == self.m['spec'] and requests == self.m['requests'], 'Only the exact fixed unit may be admitted')
        return super().admit(spec, requests, before_commit=before_commit)

    def stop(self, reason):
        require(UNIT in self.active_units, 'Only admitting owner may close')
        with self.transaction() as db:
            unit = db.execute('SELECT state FROM units WHERE id=?', (UNIT,)).fetchone()
            if unit and unit[0] == 'running':
                self._close(db, UNIT, reason); self.event(db, 'closed_by_guard')

    def not_sent(self, request_id):
        """Only before calling transport; consume identity, preserve full hold."""
        require(UNIT in self.active_units, 'Only admitting owner')
        with self.transaction() as db:
            r = db.execute('SELECT * FROM requests WHERE id=?', (request_id,)).fetchone()
            require(r and r['state'] == 'intent' and r['unit'] == UNIT, 'Exact unsent intent')
            db.execute("UPDATE requests SET state='not_dispatched' WHERE id=?", (request_id,))
            self._close(db, UNIT, 'time_limit_before_transport'); self.event(db, 'verified_no_transport')


class Transport:
    """One POST per consumed intent. No SDK, redirect, fallback or retry."""
    def __init__(self, manifest, connection_factory, key_reader):
        self.m = manifest; self.factory = connection_factory; self.keys = key_reader
        self.used = set()

    def __call__(self, request):
        original = next((r for b in self.m['bundles'] for r in b['requests'] if r['id'] == request['id']), None)
        require(original == request and request['id'] not in self.used, 'Changed or consumed transport identity')
        self.used.add(request['id'])
        provider = request['provider']; url = urlsplit(bridge.ENDPOINTS[provider])
        require(request['endpoint'] == bridge.ENDPOINTS[provider], 'Exact provider endpoint')
        raw = base64.b64decode(request['request_bytes_base64'], validate=True)
        require(bridge.digest(raw) == request['payload_sha256'] and raw == bridge.encoded(request['body']), 'Exact serialized body')
        key = self.keys(provider)
        require(type(key) is str and key and key.isascii() and not any(c.isspace() for c in key), 'Credential unavailable')
        headers = {'Content-Type': 'application/json', 'x-goog-api-key' if provider == 'google' else 'Authorization': key if provider == 'google' else 'Bearer ' + key}
        if provider == 'google': headers['Api-Revision'] = '2026-05-20'
        conn = None
        try:
            with absolute_timeout(TIMEOUTS[provider]):
                conn = self.factory(url.hostname, timeout=TIMEOUTS[provider])
                conn.request('POST', url.path, body=raw, headers=headers)
                response = conn.getresponse(); data = response.read(bridge.LIMIT + 1)
                length = response.getheader('Content-Length')
                complete = len(data) <= bridge.LIMIT and (length is None or length.isdecimal() and int(length) == len(data))
                return response.status, data, complete
        finally:
            key = None
            if conn is not None: conn.close()


def execute(store, transport, directory, *, hook=lambda value: None, monotonic=time.monotonic):
    m = store.m; check_manifest(m)
    require(type(store) is Store and store.owned, 'Exact admitted store with whole-run lease')
    if not m['test_only']:
        require(type(transport) is Transport and transport.m == m
                and transport.factory is http.client.HTTPSConnection,
                'Dedicated exact native transport required')
    directory = Path(directory)
    directory.mkdir()  # Exclusive run directory: no resume, even after a partial admission.
    write_new(directory / 'MANIFEST.json', m)
    mono_start = monotonic()
    store.admit(m['spec'], m['requests'])
    write_new(directory / 'ADMITTED.json', {'manifest_sha256': m['manifest_sha256'], 'hold_micro': HOLD, 'at': store.clock()})
    hook({'phase': 'admitted', 'planned': 24, 'hold_micro': HOLD})
    all_requests = [(b, r) for b in m['bundles'] for r in b['requests']]
    previous_wall = store.clock(); previous_mono = mono_start
    while True:
        wall = store.clock(); mono = monotonic()
        if not all(type(v) in (int, float) and math.isfinite(v) for v in (wall, mono)) or wall < previous_wall or mono < previous_mono or abs((wall-previous_wall)-(mono-previous_mono)) > 5:
            store.stop('clock_inconsistent'); break
        if mono - mono_start >= WINDOW:
            store.stop('monotonic_time_limit'); break
        previous_wall, previous_mono = wall, mono
        claimed = store.claim(UNIT)
        if claimed is None: break
        bundle, request = next((b, r) for b, r in all_requests if r['id'] == claimed['id'])
        slot = claimed['position']; status = 599; raw = b''; complete = False
        started = {'wall': store.clock(), 'monotonic': monotonic()}
        if started['wall'] >= m['spec']['deadline'] or started['monotonic'] - mono_start >= WINDOW:
            store.not_sent(request['id']); break
        try:
            status, raw, complete = transport(request)
        except BaseException as exc:
            # Preserve a bounded partial capture if supplied by HTTP. No exception
            # text: auth values and provider bodies must never leak into logs.
            if isinstance(exc, http.client.IncompleteRead): raw = exc.partial[:bridge.LIMIT + 1]
        timing = {'start': started, 'end': {'wall': store.clock(), 'monotonic': monotonic()}}
        capture = bridge.capture(bundle, request['id'], status, raw, complete)
        capture_hash = write_new(directory / f'capture-{slot:02d}.json', {'capture': capture, 'timing': timing})
        e = capture['evaluation']; account = e['accounting']
        known = account is not None and not e['accounting_is_provisional']
        store.settle(request['id'], e['outcome'], account['estimate_micro'] if known else None,
                     capture_hash, usage_consistent=known)
        hook({'phase': 'settled', 'position': slot, 'provider': request['provider'],
              'review_outcome': e['outcome'], 'accounting_known': known})
        if not e['can_continue']:
            store.stop('provider_or_review_guard'); break
    snapshot = store.snapshot()
    require(snapshot['state']['units'][0]['state'] == 'closed', 'No final closeout for active records')
    write_new(directory / 'CLOSED.json', snapshot)
    return snapshot


def replay(directory, book):
    """Read-only saved-byte replay; refuses active/incomplete ledger or journal."""
    directory = Path(directory); book = Path(book)
    require(not any(Path(str(book)+s).exists() for s in ('-wal', '-journal')), 'Unclosed writer journal')
    m = read(directory / 'MANIFEST.json'); check_manifest(m)
    store = Store(book, m, root=Path(m.get('disposable_root', ROOT)))
    store.verify()
    before = binding.digest(book)
    with sqlite3.connect(book.as_uri() + '?mode=ro', uri=True) as db:
        db.row_factory = sqlite3.Row; db.execute('PRAGMA query_only=ON'); db.execute('BEGIN')
        require(json.loads(db.execute('SELECT authority FROM epoch').fetchone()[0]) == store.a, 'Authority drift')
        store.audit(db); state = store.state(db); db.rollback()
    require(binding.digest(book) == before, 'Book changed during read-only replay')
    require(len(state['units']) == 1 and state['units'][0]['state'] == 'closed'
            and all(r['state'] in ('accepted', 'rejected', 'unknown', 'not_dispatched') for r in state['requests']), 'Active/incomplete records cannot be finally replayed')
    closed = read(directory / 'CLOSED.json'); require(closed['state'] == state, 'Saved closeout differs from book')
    records = sorted(state['requests'], key=lambda r: r['position']); captures = []
    expected_files = {'MANIFEST.json','ADMITTED.json','CLOSED.json'}
    for r in records:
        if r['state'] == 'not_dispatched':
            require(r['result_hash'] is None, 'Unsent cannot carry a receipt'); continue
        name = f"capture-{r['position']:02d}.json"
        expected_files.add(name)
        require(binding.digest(directory / name) == r['result_hash'], 'Saved receipt differs')
        saved = read(directory / name)
        c = saved['capture']; require(c['request_id'] == r['id'], 'Receipt identity mismatch')
        captures.append(c)
    require({p.name for p in directory.iterdir()} == expected_files, 'Unexpected or missing run artifacts')
    groups = [bridge.replay(b, [c for c in captures if c['bundle_sha256'] == b['bundle_sha256']]) for b in m['bundles']]
    require(sum(g['captured_requests'] for g in groups) == len(captures), 'Unbound capture')
    known = sum(g['known_conservative_usage_estimate_micro'] for g in groups)
    require(known == state['units'][0]['known'], 'Saved accounting differs')
    held = sum(u['held'] for u in state['units'])
    result = {'version': UNIT + '-replay', 'test_only': m['test_only'], 'planned_requests': 24,
              'dispatched_intents': len(captures), 'outcomes': dict(Counter(r['state'] for r in records)),
              'review_outcomes': dict(Counter(c['evaluation']['outcome'] for c in captures)),
              'stop_reason': state['units'][0]['reason'], 'groups': groups,
              'new_retained_micro': held, 'fresh_available_micro': 100000000-held,
              'known_conservative_estimate_micro': known, 'actual_charges_unknown': True,
              'prior_retained_micro': 67420000, 'older_separate_liabilities_usd': '81.253258',
              'historical_scores_changed': False, 'source_and_ledger_equality_verified': True,
              'book_sha256': before, 'manifest_sha256': m['manifest_sha256'], 'provider_calls_by_replay': 0}
    result['result_sha256'] = sha(result)
    return result
