"""Offline immutable-parent projection; NOT a native accounting consumer.

Bind only to an independently validated snapshot. Each read checks exact parent
bytes and rows, then the complete mutable chain and table equality. This object
cannot create an installation, permit, reservation, native snapshot or sender.
The frozen accounting readers still require historical event bodies; a compact
projection is deliberately not substituted for their input.
"""
from dataclasses import dataclass
import hashlib
import json

from . import owned_coordinator_v1 as native
from .exact_journal_bytes import JournalBytes

TABLES = ('units', 'requests', 'operations')


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _encode(value):
    return native.p.encoded(value).encode('utf-8')


def _checked_raw(value):
    native.p.require(type(value) in (str, JournalBytes), 'Exact original event representation required')
    return value.encode('utf-8')


@dataclass(frozen=True)
class Projection:
    metadata_raw: bytes
    # Immutable canonical row bytes, never shared mutable dictionaries.
    rows: tuple
    event_identities: tuple
    tail_count: int

    def tables(self):
        return {table: {key: native.strict_json(raw, 64 * 1024 * 1024)
                        for key, raw in values} for table, values in self.rows}

    def fingerprints(self):
        return {'metadata_sha256': _sha(self.metadata_raw),
                'tables': {table: {key: _sha(raw) for key, raw in values}
                           for table, values in self.rows},
                'event_count': len(self.event_identities),
                'tail_hash': self.event_identities[-1][1]}


@dataclass(frozen=True)
class ParentProjection:
    parent_sha256: str
    context_sha256: str
    metadata_raw: bytes
    rows: tuple
    event_identities: tuple
    allowed_new_unit: str

    @classmethod
    def bind_validated(cls, db, snapshot, *, parent_sha256, context_sha256, allowed_new_unit):
        """Data binding only. Caller must separately prove native validation.

        Neither caller-supplied digests nor this return value grant authority.
        The finite proof runner obtains snapshot through the original native
        reader and checks the actual fixed file and source bindings separately.
        """
        native.p.require(db.in_transaction, 'One explicit read transaction required')
        native.p.require(allowed_new_unit not in snapshot['tables']['units'], 'Consumed unit')
        meta = db.execute("SELECT value FROM meta WHERE key='project'").fetchone()[0]
        meta_raw = meta.encode('utf-8')
        native.p.require(json.loads(meta) == snapshot['metadata'], 'Native metadata differs')
        rows = []
        for table in TABLES:
            current = tuple((key, raw) for key, raw in db.execute(
                'SELECT id,CAST(data AS BLOB) FROM '+table+' ORDER BY id'))
            native.p.require(dict(current) == {key: _encode(value)
                for key, value in snapshot['tables'][table].items()}, 'Native table bytes differ')
            rows.append((table, current))
        events = []
        saved = snapshot['events']
        for seq, raw, declared in db.execute('SELECT seq,CAST(body AS BLOB),hash FROM events ORDER BY seq'):
            native.p.require(seq == len(events)+1 and seq <= len(saved), 'Native prefix extent differs')
            observed = saved[seq-1]
            identity = (seq, declared, _sha(raw), len(raw))
            native.p.require((observed['seq'], observed['hash'], _sha(_checked_raw(observed['body'])),
                              len(_checked_raw(observed['body']))) == identity,
                             'Native retained input differs; do not substitute a later good read')
            events.append(identity)
        native.p.require(len(events) == len(saved) and events, 'Native prefix is incomplete')
        return cls(parent_sha256, context_sha256, meta_raw, tuple(rows), tuple(events), allowed_new_unit)

    def read(self, db, *, parent_sha256, context_sha256):
        """Verify journal/table projection, without deriving spending authority.

        Production use also needs original guard/baseline/ownership, no-resend,
        outcome accounting, timing and source checks; none is inferred here.
        """
        native.p.require(db.in_transaction, 'One explicit read transaction required')
        native.p.require(parent_sha256 == self.parent_sha256 and context_sha256 == self.context_sha256,
                         'Checkpoint parent or source/installation context changed')
        schema = {(row[0], row[1]) for row in db.execute(
            "SELECT type,name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'")}
        native.p.require(schema == {('table', name) for name in ('meta', *TABLES, 'events')},
                         'Unexpected coordinator schema')
        metadata = list(db.execute('SELECT key,CAST(value AS BLOB) FROM meta'))
        native.p.require(metadata == [('project', self.metadata_raw)], 'Checkpoint metadata changed')
        parent = {table: dict(rows) for table, rows in self.rows}
        changes = {table: {} for table in TABLES}
        identities = []; previous = 'genesis'
        for seq, raw, declared in db.execute('SELECT seq,CAST(body AS BLOB),hash FROM events ORDER BY seq'):
            native.p.require(seq == len(identities)+1, 'Missing/reordered journal event')
            identity = (seq, declared, _sha(raw), len(raw))
            if seq <= len(self.event_identities):
                native.p.require(identity == self.event_identities[seq-1], 'Immutable prefix bytes differ')
            else:
                body = native.strict_json(raw, 64 * 1024 * 1024)
                native.p.require(type(body) is dict and body.get('seq') == seq and
                    body.get('previous') == previous and body.get('action') == 'set' and
                    native.p.sha(body) == declared, 'Mutable event chain differs')
                row = body['row']; table, key, value = row['table'], row['key'], row['value']
                native.p.require(table in TABLES and key not in parent[table],
                                 'Inherited row/hold/outcome must stay unchanged')
                if table == 'units':
                    native.p.require(key == self.allowed_new_unit, 'Foreign prospective unit')
                elif table == 'requests':
                    native.p.require(value.get('unit') == self.allowed_new_unit, 'Foreign request unit')
                # Original transition checks, including no request retry or release.
                old_raw = changes[table].get(key)
                old = native.strict_json(old_raw, 64 * 1024 * 1024) if old_raw else None
                native.OwnedCoordinator._transition(table, key, old, value)
                changes[table][key] = _encode(value)
            identities.append(identity); previous = declared
        native.p.require(len(identities) >= len(self.event_identities), 'Truncated inherited history')
        projected = []
        for table in TABLES:
            expected = {**parent[table], **changes[table]}
            actual = tuple((key, raw) for key, raw in db.execute(
                'SELECT id,CAST(data AS BLOB) FROM '+table+' ORDER BY id'))
            native.p.require(dict(actual) == expected, 'Complete journal/table projection differs')
            projected.append((table, actual))
        return Projection(self.metadata_raw, tuple(projected), tuple(identities),
                          len(identities)-len(self.event_identities))

