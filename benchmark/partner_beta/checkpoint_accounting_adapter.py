"""Offline input adapter for unchanged historical-body accounting consumers.

References read REAL bytes in the same SQLite transaction and verify their exact
checkpoint identity. No reconstructed body, prefix omission, arithmetic change,
global patch, native hook, admission, sender or new authority is provided.
The supplied accounting must still come from authoritative native evaluation.
"""
from contextlib import contextmanager
from copy import deepcopy
import hashlib
import json

from . import parent_projection_checkpoint as projection

require = projection.native.p.require


class _Lease:
    def __init__(self, db):
        self.db = db
        self.active = True
        self.body_reads = 0


class _OriginalBody:
    __slots__ = ('_lease', '_identity')

    def __init__(self, lease, identity):
        self._lease, self._identity = lease, identity

    def __repr__(self):
        return '<verified original SQLite event body %d>' % self._identity[0]

    def encode(self, encoding='utf-8', errors='strict'):
        lease = self._lease
        require(encoding == 'utf-8' and errors == 'strict', 'No historical transcoding')
        require(lease.active and lease.db.in_transaction, 'Expired accounting read transaction')
        seq, event_hash, raw_hash, size = self._identity
        row = lease.db.execute('SELECT seq,CAST(body AS BLOB),hash FROM events WHERE seq=?', (seq,)).fetchone()
        require(row is not None and (row[0], row[2], hashlib.sha256(row[1]).hexdigest(), len(row[1])) ==
                self._identity, 'Referenced original event bytes changed')
        lease.body_reads += 1
        return row[1]


@contextmanager
def accounting_snapshot(db, verified_projection, native_snapshot, *, recheck):
    """Provide original-body input only during a guarded unchanged transaction.

    recheck must preserve the caller's source/ownership context. This adapter
    cannot itself prove native origin of accounting or manufacture an owner.
    Its caller must retain all original no-resend, usage, timing and atomic gates.
    """
    require(type(verified_projection) is projection.Projection and db.in_transaction,
            'Verified projection and live transaction required')
    require(callable(recheck), 'Fresh source/ownership recheck required')
    recheck()
    require(json.loads(verified_projection.metadata_raw) == native_snapshot['metadata'],
            'Native metadata and checkpoint differ')
    expected = {table: dict(rows) for table, rows in verified_projection.rows}
    require(set(native_snapshot['tables']) == set(expected), 'Native tables differ')
    require(all({key: projection._encode(value) for key, value in native_snapshot['tables'][table].items()}
                == expected[table] for table in expected), 'Native rows/holds and checkpoint differ')
    require(type(native_snapshot['accounting']) is dict, 'Fresh authoritative accounting required')
    # Freeze the already-verified CURRENT transaction view, not just its parent.
    # A change during the pure calculation is rejected before its result escapes.
    pinned = projection.ParentProjection('current-transaction', 'verified-input',
        verified_projection.metadata_raw, verified_projection.rows,
        verified_projection.event_identities, 'no-additional-unit-during-accounting')

    def unchanged():
        current = pinned.read(db, parent_sha256='current-transaction', context_sha256='verified-input')
        require(current.tail_count == 0 and current.event_identities == verified_projection.event_identities,
                'Accounting transaction changed during calculation')

    unchanged()
    lease = _Lease(db)
    value = {key: deepcopy(native_snapshot[key]) for key in ('metadata', 'tables', 'accounting')}
    value['events'] = [{'seq': item[0], 'hash': item[1], 'body': _OriginalBody(lease, item)}
                       for item in verified_projection.event_identities]
    accounting_raw = projection._encode(value['accounting'])
    issued_bodies = tuple(item['body'] for item in value['events'])
    try:
        yield value, lease
        require(json.loads(verified_projection.metadata_raw) == value['metadata'] and
                set(value['tables']) == set(expected) and
                all({key: projection._encode(row) for key, row in value['tables'][table].items()}
                    == expected[table] for table in expected) and
                projection._encode(value['accounting']) == accounting_raw,
                'Pure accounting input changed during calculation')
        require(len(value['events']) == len(issued_bodies) and all(
            event == {'seq': identity[0], 'hash': identity[1], 'body': body}
            for event, identity, body in zip(value['events'], verified_projection.event_identities, issued_bodies)),
            'Historical references changed during calculation')
        unchanged()
        recheck()
    finally:
        lease.active = False
