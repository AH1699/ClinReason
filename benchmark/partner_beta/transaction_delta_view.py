"""Offline-only separation of verified immutable parent and prospective delta.

This is a read optimization building block, not an admission, sender, accounting
oracle or production hook. ParentProjection still checks every original byte and
row; native transition checks still cover the complete new tail. The caller must
hold the original lock/transaction and retain source, accounting and identity
gates. A native integration proof is deliberately not implied.
"""
from contextlib import contextmanager
from dataclasses import dataclass
from types import MappingProxyType

from . import parent_projection_checkpoint as cp


@dataclass(frozen=True)
class Delta:
    parent: cp.ParentProjection
    # Only new rows are decoded. Historical table/plan/outcome JSON is not parsed.
    rows: object
    event_count: int
    pending_acknowledgements: tuple
    is_native_authority: bool = False


def _freeze(value):
    if isinstance(value, dict):
        return MappingProxyType({k: _freeze(v) for k, v in value.items()})
    if isinstance(value, list):
        return tuple(_freeze(v) for v in value)
    return value


class _TupleReadConnection:
    """Read-only row representation adapter; SQL values and bytes unchanged."""
    def __init__(self, db):
        self._db = db

    @property
    def in_transaction(self):
        return self._db.in_transaction

    def execute(self, sql, *args):
        cp.native.p.require(sql.lstrip().upper().startswith('SELECT '),
                            'Projection adapter only permits reads')
        return (tuple(row) for row in self._db.execute(sql, *args))


@contextmanager
def transaction_delta(db, parent, *, parent_sha256, context_sha256, recheck):
    """Issue one read-only delta; recheck original context before and after use.

    Complete current-prefix/tail/table verification runs at both boundaries.
    Mutation, expired transactions or a failed context check prevent successful
    exit. This context must not enclose provider calls or transactional writes.
    """
    cp.native.p.require(type(parent) is cp.ParentProjection and callable(recheck),
                        'Verified parent and original context check required')
    cp.native.p.require(db.in_transaction, 'Original read transaction required')
    recheck()
    kwargs = dict(parent_sha256=parent_sha256, context_sha256=context_sha256)
    projection_db = _TupleReadConnection(db)
    checked = parent.read(projection_db, **kwargs)
    inherited = {name: dict(rows) for name, rows in parent.rows}
    changed = {name: {} for name in cp.TABLES}
    for name, rows in checked.rows:
        for key, raw in rows:
            if key not in inherited[name]:
                changed[name][key] = cp.native.strict_json(raw, 64 * 1024 * 1024)
    pending = tuple(sorted(k for k, v in changed['operations'].items()
                           if v['state'] == 'pending_ack'))
    result = Delta(parent, _freeze(changed), checked.tail_count, pending)
    try:
        yield result
        cp.native.p.require(db.in_transaction, 'Read transaction ended during use')
        current = parent.read(projection_db, **kwargs)
        cp.native.p.require(current == checked, 'Prospective view changed during use')
        recheck()
    finally:
        # Immutable values may be retained for reporting; they grant no permit.
        pass
