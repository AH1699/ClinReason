"""Read-only current-20 liability and consumed-identity binding for saved judges.

The importer and its immutable receipts remain unchanged. Only explicitly
registered new own files may be partitioned out of the project inventory.
"""
from copy import deepcopy
from datetime import timedelta
import json
import sqlite3
import os
import stat
from pathlib import Path
from types import SimpleNamespace

from . import saved_answer_import_v1 as saved
from . import finer_boundary_v1 as boundary

p = boundary.p
atomic = boundary.atomic
liability = boundary.liability
PRIOR = 'data/audit/saved_answer_import_v1_verified.json'
PRIOR_SHA = '6ef599afab10c36b5516dd2e999a6d107689ddb31e76a592eb216c84c598b0f9'
OLD_CLAIMS = 'work/finer-stage-v3-coordinator/claims.sqlite'
OLD_CHILD = 'work/finer-stage-v3-coordinator/finer-execution.sqlite'
OLD_TERMINAL = 'work/finer-stage-v3-live-001/terminal.json'


class DiskHistory(liability.DiskEvidence):
    def read(self, rel):
        p.require(type(rel) is str and not Path(rel).is_absolute() and '..' not in Path(rel).parts and
                  rel.startswith(('data/', 'reports/', 'config/', 'benchmark/', 'scripts/', 'tests/',
                                  'docs/', 'work/', 'CURRENT_STATUS_')), 'Undeclared non-secret history path')
        path = p.ROOT/rel
        p.require(not any(x.is_symlink() for x in (path, *path.parents)), 'Linked evidence refused')
        before = path.stat(); mark = liability.identity(before)
        p.require(stat.S_ISREG(before.st_mode), 'Nonregular evidence')
        with os.fdopen(os.open(path, os.O_RDONLY|os.O_NOFOLLOW), 'rb') as stream:
            p.require(liability.identity(os.fstat(stream.fileno())) == mark, 'Changed before read')
            raw = stream.read()
            p.require(liability.identity(os.fstat(stream.fileno())) == mark, 'Changed while reading')
        p.require(liability.identity(path.stat()) == mark, 'Changed after read')
        return raw, mark

    def rows(self, rel, expected):
        """Hash-bound, read-only SQLite inspection, including all current claims.

        No file is opened writable or repaired. Immutable is safe only with the
        hash/inventory checks on both sides; unknown sidecars fail the caller.
        """
        raw, mark = self.read(rel)
        p.require(liability.digest(raw) == expected, 'Ledger bytes changed')
        path = p.ROOT / rel
        with sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1', uri=True) as db:
            db.row_factory = sqlite3.Row
            db.execute('PRAGMA query_only=ON'); db.execute('PRAGMA trusted_schema=OFF')
            tables = [x[0] for x in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
            values = {}
            for name in tables:
                p.require(name.replace('_', '').isalnum(), 'Unexpected table identifier')
                values[name] = [dict(x) for x in db.execute('SELECT * FROM "'+name+'" ORDER BY rowid')]
            if rel == OLD_CLAIMS:
                key = dict(db.execute('SELECT key,value FROM meta'))['fixture_key']
                auditor = SimpleNamespace(store=SimpleNamespace(key=key))
                anchor, claims = atomic.AdmissionWriter.audit(auditor, db)
                values['_audited'] = {'anchor': anchor, 'claims': claims}
        p.require(self.read(rel) == (raw, mark), 'Ledger changed during SQL read')
        return values


def pins(reader):
    raw, _ = reader.read(PRIOR)
    p.require(liability.digest(raw) == PRIOR_SHA, 'Importer receipt changed')
    receipt = json.loads(raw)
    protected = {**receipt['protected_sha256'], **receipt['artifact_sha256'], PRIOR: PRIOR_SHA}
    p.require(len(protected) == 800 and len(receipt['actual_ledger_inventory_sha256']) == 20,
              'Exact inherited preservation scope required')
    return receipt, protected


def string_tokens(value):
    """Conservative collision projection, including nested old request JSON.

    Does not turn fixture rows into liabilities. Including their identities can
    only reject a collision; it cannot authorize a call or increase coverage.
    """
    result = set()
    def walk(v):
        if isinstance(v, str):
            result.add(p.sha(v))
            if v.startswith(('{', '[')):
                try: walk(json.loads(v))
                except (ValueError, TypeError): pass
        elif isinstance(v, dict):
            for x in v.values(): walk(x)
        elif isinstance(v, (list, tuple)):
            for x in v: walk(x)
    walk(value)
    return result


def snapshot(reader, own=()):
    receipt, protected = pins(reader)
    expected = receipt['actual_ledger_inventory_sha256']
    policy_raw, _ = reader.read(liability.POLICY)
    p.require(liability.digest(policy_raw) == liability.POLICY_SHA, 'Reviewed liability policy changed')
    policy = json.loads(policy_raw)
    for rel, want in policy['evidence_sha256'].items():
        p.require(rel not in protected or protected[rel] == want, 'Conflicting historical pin')
    protected = {**protected, **policy['evidence_sha256']}
    inventory = reader.ledgers()
    p.require(set(inventory) == set(expected) | set(own) and not set(expected) & set(own),
              'New/missing/unbound ledger or sidecar; reconcile first')
    hashes, marks, data, tokens, ledgers = {}, {}, {}, set(), {}
    needed = {liability.POLICY, liability.BASE_RECEIPT, liability.BASE_TERMINAL,
              OLD_TERMINAL, *(x for pair in liability.OVERLAYS for x in pair)}
    for rel, want in {**protected, **expected}.items():
        raw, mark = reader.read(rel)
        p.require(liability.digest(raw) == want, 'Preserved source/history changed: '+rel)
        hashes[rel], marks[rel] = want, mark
        if rel in needed: data[rel] = json.loads(raw)
        if rel in expected:
            rows = reader.rows(rel, want); tokens.update(string_tokens(rows))
            if rel in (OLD_CLAIMS, OLD_CHILD): ledgers[rel] = rows
    p.require(needed <= set(data), 'Missing liability derivation inputs')
    policy = data[liability.POLICY]
    p.require(set(policy['ledger_inventory_sha256']) == set(expected)-{OLD_CLAIMS, OLD_CHILD},
              'Historical/current partition changed')
    historical = liability._derive(policy, data)
    old = ledgers[OLD_CLAIMS]['_audited']
    p.require(old['anchor']['inspection']['liabilities'] == historical and len(old['claims']) == 1,
              'Closed coordinator historical baseline changed')
    claim = next(iter(old['claims'].values()))
    p.require(claim['state'] == 'uncertain' and claim['reserve'] == atomic.ticks('7.100000'),
              'Retained closed envelope changed')
    child = ledgers[OLD_CHILD]
    meta = json.loads(next(x['value'] for x in child['meta'] if x['key'] == 'unit'))
    terminal = data[OLD_TERMINAL]['snapshot']
    p.require(meta['closed'] is True and meta == terminal['unit'] and
              [json.loads(x['data']) for x in child['requests']] == terminal['requests'],
              'Closed unit/table/terminal disagreement')
    total = atomic.ticks(historical['estimated_reserved_usd']) + claim['reserve']
    p.require(total == atomic.ticks(receipt['budget']['estimated_reserved_total_usd']) == atomic.ticks('35.923258'),
              'Current baseline changed; no reset or automatic reconciliation')
    ids = boundary._identities(reader, hashes)
    tokens.update(p.sha(x) for x in (*ids['blocked'], *ids['payloads']))
    p.require(reader.ledgers() == inventory, 'Concurrent inventory change')
    result = {'protected_sha256': hashes, 'file_marks': marks, 'ledger_inventory': tuple(sorted(expected)),
            'identity_tokens': sorted(tokens), 'identity_sources': ids['source_marks_sha256'],
            'budget': deepcopy(receipt['budget']), 'old_claim': claim}
    # The same representation must compare equal after durable JSON storage.
    return json.loads(p.encoded(result))


def inspect(reader, clock, own=()):
    at = liability._clock(clock())
    first = snapshot(reader, own); second = snapshot(reader, own)
    p.require(first == second, 'Concurrent source/liability/identity change')
    end = at + timedelta(seconds=300)
    p.require(at <= liability._clock(clock()) < end, 'Inspection expired or clock reversed')
    return first, {'issued_at': at.isoformat(), 'expires_at': end.isoformat(), 'sha256': p.sha(first)}


def check_jobs(anchor, jobs):
    tokens = set(anchor['identity_tokens']); ids = set(); payloads = set()
    for job in jobs:
        rid, payload = job['prospective_request_id'], job['payload_sha256']
        p.require(rid not in ids and payload not in payloads and
                  p.sha(rid) not in tokens and p.sha(payload) not in tokens,
                  'Completed/uncertain/colliding request cannot be sent')
        ids.add(rid); payloads.add(payload)
