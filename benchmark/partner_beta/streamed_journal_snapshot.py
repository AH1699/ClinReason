"""Prospective snapshot retention only; all original native reads still run.

The original reader parses, hashes and replays every event and outcome. This
projection changes only events.append(dict(item)): after those original checks,
retain an immutable identity instead of a second long-lived journal body. An
exact prefix check still runs against the SAME input before it is discarded.
No checkpoint accounting, repaired bytes, omitted replay or send authority.
"""
import ast
from contextlib import contextmanager, ExitStack
from copy import deepcopy
from dataclasses import dataclass
import hashlib
import inspect
import textwrap
from unittest.mock import patch

from . import owned_coordinator_v1 as c
from .exact_journal_bytes import JournalBytes, JournalReadConnection
from .journal_prefix_identity import PrefixMismatch

SELF = 'benchmark/partner_beta/streamed_journal_snapshot.py'
ORIGINAL = c.OwnedCoordinator._read
READ_SHA = '12e324892b3473ecad251fddfbd60a8351eb0091f3dfa2bd0cf93bd60d99e53f'
PATTERN = ast.dump(ast.parse('events.append(dict(item))').body[0])


@dataclass(frozen=True)
class _VerifiedEvent:
    seq: int
    hash: str
    raw_sha256: str
    size: int
    issuer: object

    def __getitem__(self, key):
        c.p.require(key in ('seq', 'hash'), 'Raw bodies are not retained in this snapshot')
        return getattr(self, key)

    def __deepcopy__(self, memo):
        return self


class Retention:
    def __init__(self, witness):
        self.witness = witness
        self.issuer = object()
        self.active = True

    def retain(self, item):
        c.p.require(self.active and type(item['body']) is JournalBytes, 'Unbound exact journal input')
        raw = item['body'].encode()
        identity = (item['seq'], item['hash'], hashlib.sha256(raw).hexdigest(), len(raw))
        seq = identity[0]
        c.p.require(type(seq) is int and seq > 0, 'Invalid retained sequence')
        if seq <= len(self.witness.rows):
            wanted = self.witness.rows[seq-1]
            if identity != wanted:
                raise PrefixMismatch({'seq': wanted[0], 'observed_seq': seq,
                    'expected_event_hash': wanted[1], 'observed_event_hash': identity[1],
                    'expected_raw_sha256': wanted[2], 'observed_raw_sha256': identity[2],
                    'expected_bytes': wanted[3], 'observed_bytes': identity[3]})
        return _VerifiedEvent(*identity, self.issuer)

    def check(self, events):
        c.p.require(self.active and type(events) is list and len(events) >= len(self.witness.rows),
                    'Expired or missing streamed journal prefix')
        c.p.require(all(type(e) is _VerifiedEvent and e.issuer is self.issuer and e.seq == i
                        for i, e in enumerate(events, 1)), 'Unissued or reordered snapshot identity')
        observed = tuple((e.seq, e.hash, e.raw_sha256, e.size) for e in events[:len(self.witness.rows)])
        c.p.require(observed == self.witness.rows, 'Streamed journal prefix differs')
        return len(self.witness.rows)


def projected_reader(retain):
    """One source-pinned AST substitution, reversibly checked statement for statement."""
    raw = textwrap.dedent(inspect.getsource(ORIGINAL))
    c.p.require(hashlib.sha256(raw.encode()).hexdigest() == READ_SHA, 'Original native reader source changed')
    tree = ast.parse(raw); original = deepcopy(tree); replaced = []
    class Replace(ast.NodeTransformer):
        def visit_Expr(self, node):
            if ast.dump(node) != PATTERN:
                return self.generic_visit(node)
            replaced.append(deepcopy(node))
            return ast.copy_location(ast.parse('events.append(_retain_verified_event(item))').body[0], node)
    tree = Replace().visit(tree)
    c.p.require(len(replaced) == 1, 'Exactly one retained-body append required')
    changed = ast.dump(ast.parse('events.append(_retain_verified_event(item))').body[0])
    class Restore(ast.NodeTransformer):
        def visit_Expr(self, node):
            return deepcopy(replaced[0]) if ast.dump(node) == changed else self.generic_visit(node)
    c.p.require(ast.dump(Restore().visit(deepcopy(tree))) == ast.dump(original), 'Another native statement changed')
    namespace = {**ORIGINAL.__globals__, '_retain_verified_event': retain}
    exec(compile(ast.fix_missing_locations(tree), inspect.getsourcefile(ORIGINAL), 'exec'), namespace)
    return namespace['_read']


@contextmanager
def installed(native, scope, witness):
    c.p.require(native._scope is scope and 'streamed_retention' not in scope,
                'Streamed reader requires exact exclusive installation')
    retention = Retention(witness)
    projected = projected_reader(retention.retain)
    scope['streamed_retention'] = retention
    record = scope['record']
    def wrap(prior):
        def read(reader, db):
            if reader.record is not record:
                views = scope.get('views')
                if views is None or not any(reader.record is item for item in views.allowed):
                    return prior(reader, db)
                views.resolve(reader.record)
            native.record_boundary(record)
            result = projected(reader, JournalReadConnection(db))
            retention.check(result['events'])
            return result
        return read
    try:
        with ExitStack() as stack:
            for owner in (c.OwnedCoordinator, native.archive._ArchivedCoordinator):
                stack.enter_context(patch.object(owner, '_read', wrap(owner._read)))
            yield retention
    finally:
        retention.active = False
        scope.pop('streamed_retention', None)
