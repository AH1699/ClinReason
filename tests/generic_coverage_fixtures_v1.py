"""One fresh full-panel run; all transport inert and SQL private temporary only."""
from contextlib import ExitStack
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlparse
import http.client
import json
import socket
import sqlite3
import tempfile
from unittest.mock import patch

from benchmark.partner_beta import generic_coverage_v1 as b
from scripts.atomic_admission_v1 import CachedFixtureEvidence
from tests.saved_coverage_bridge_fixtures_v1 import preservation as previous

PARENT = 'data/audit/saved_coverage_bridge_v1_verified.json'
PARENT_SHA = '18553bd0f7036a7c05cc97175703cbfbf75c6ace63614054991166149ce7b2c1'
REAL_CONNECT = sqlite3.connect
OBSERVATIONS = {'real_network_or_credentials': 0, 'private_sql_calls': 0, 'dispatch_origins': []}


def preservation():
    value = previous(); p = b.p
    p.require(p.digest(p.ROOT/PARENT) == PARENT_SHA, 'Previous coverage bridge seal changed')
    parent = p.read(p.ROOT/PARENT)
    p.require(value['files'] == parent['inherited_protected_sha256'] and
              value['ledgers'] == parent['actual_ledger_inventory_sha256'] and value['cost'] == parent['cost'],
              'Current actual history differs')
    pins = {**value['files'], **parent['artifact_sha256'], PARENT: PARENT_SHA}
    p.require(all(p.digest(p.ROOT/name) == sha for name, sha in pins.items()), 'Protected artifact changed')
    return {**value, 'files': pins}


class Harness:
    def __init__(self): self.stack = ExitStack(); self.entries = {}

    def __enter__(self):
        self.reader = CachedFixtureEvidence()
        # Explicit frozen historical inventory, NOT current project liabilities.
        old_policy = json.loads(self.reader.read(b.operator.atomic.liability.POLICY)[0])
        self.reader.inventory = tuple(sorted(old_policy['ledger_inventory_sha256']))
        self.now = datetime(2026, 11, 7, 3, 30, tzinfo=timezone.utc)
        def forbidden(*args, **kwargs):
            OBSERVATIONS['real_network_or_credentials'] += 1
            raise AssertionError('Real credentials/network forbidden')
        for target in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection',
                       'benchmark.local_settings.read_setting'):
            self.stack.enter_context(patch(target, side_effect=forbidden))
        def connect(database, *args, **kwargs):
            raw = str(database); path = Path(unquote(urlparse(raw).path) if raw.startswith('file:') else raw).resolve()
            assert path.is_relative_to(Path(tempfile.gettempdir()).resolve()) and not path.is_relative_to(b.p.ROOT)
            OBSERVATIONS['private_sql_calls'] += 1
            return REAL_CONNECT(database, *args, **kwargs)
        self.stack.enter_context(patch.object(sqlite3, 'connect', side_effect=connect))
        from benchmark.partner_beta.gated_http_v1 import MockConnection
        original = MockConnection.request
        def request(conn, *args, **kwargs):
            job = conn.f.row['id']
            found = [(rid, e) for rid, e in self.entries.items()
                     if job in b.read_pin(e['registration'], Path(e['root']))['stage_origins']]
            assert len(found) == 1
            rid, entry = found[0]; record = b.read_pin(entry['registration'], Path(entry['root']))
            with REAL_CONNECT(entry['runtime'].store.path) as db:
                assert db.execute('SELECT state FROM claims').fetchone()[0] == 'claimed'
            OBSERVATIONS['dispatch_origins'].append({'run_id': rid, 'job_id': job,
                'kind': conn.f.row['kind'], 'policy_binding_sha256': b.p.sha(record['policy_binding'])})
            count = sum(x['run_id'] == rid for x in OBSERVATIONS['dispatch_origins'])
            if count % 32 == 0: print(f'Inert {rid}: {count}/272 dispatched', flush=True)
            return original(conn, *args, **kwargs)
        self.stack.enter_context(patch.object(MockConnection, 'request', request))
        return self

    def enroll(self, name, calls=272):
        cfg = b.p.read(b.p.ROOT/b.operator.shared.EXAMPLE)
        cfg.update(unit_cap_usd='8.000000', unit_max_calls=calls, intent_max_calls=272)
        cfg['candidate']['model'] = 'fixture-generic-'+name
        self.entries[name] = self.stack.enter_context(b.fixture_enrollment(self.reader, lambda: self.now, cfg, name))
        return self.entries[name]

    def __exit__(self, *args): return self.stack.__exit__(*args)


def altered_pin(entry, field, transform, suffix):
    """Separate negative artifact; never edit even the valid private fixture."""
    old = entry[field]; value = b.read_pin(old, Path(entry['root'])); transform(value)
    path = Path(entry['root'])/('negative-'+suffix+'.json'); b.write_new(path, value)
    entry[field] = b.pin(path)
    return old
