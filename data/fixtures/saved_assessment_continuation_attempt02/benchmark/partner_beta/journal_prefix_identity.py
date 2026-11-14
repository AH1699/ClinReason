"""Exact immutable journal-prefix identity; no normalization, repair or writes."""
from dataclasses import dataclass
import hashlib
import json
import sqlite3

from . import owned_coordinator_v1 as c
from .exact_journal_bytes import JournalBytes


class PrefixMismatch(ValueError):
    def __init__(self, details):
        self.details = details
        # The operator persists exception messages. Preserve safe identity data
        # there as well as on the exception; never include the journal body.
        super().__init__('Immutable journal prefix differs at event ' + str(details['seq']) +
                         ': ' + json.dumps(details, sort_keys=True))


@dataclass(frozen=True)
class JournalPrefix:
    archive_sha256: str
    # seq, canonical event hash, raw UTF-8 hash, raw byte count
    rows: tuple

    @classmethod
    def read(cls, path, digest, count, tail):
        path = path.resolve()
        c.p.require(c.p.digest(path) == digest, 'Journal witness archive changed')
        rows = []; previous = 'genesis'
        with sqlite3.connect(path.as_uri() + '?mode=ro&immutable=1', uri=True) as db:
            db.execute('PRAGMA query_only=ON'); db.execute('PRAGMA trusted_schema=OFF')
            for seq, raw, event_hash in db.execute('SELECT seq,CAST(body AS BLOB),hash FROM events ORDER BY seq'):
                body = c.strict_json(raw, 32 * 1024 * 1024)
                c.p.require(type(body) is dict and {'seq', 'previous'} <= set(body) and
                            seq == len(rows) + 1 == body['seq'] and
                            body['previous'] == previous and c.p.sha(body) == event_hash,
                            'Witness event chain differs')
                rows.append((seq, event_hash, hashlib.sha256(raw).hexdigest(), len(raw)))
                previous = event_hash
        c.p.require(len(rows) == count and previous == tail and c.p.digest(path) == digest,
                    'Witness count, tail or archive changed during read')
        return cls(digest, tuple(rows))

    def check(self, events):
        c.p.require(type(events) is list and len(events) >= len(self.rows), 'Journal prefix missing')
        for expected, observed in zip(self.rows, events):
            seq, event_hash, raw_hash, size = expected
            text = observed.get('body')
            raw = text.encode('utf-8') if type(text) in (str, JournalBytes) else None
            digest = hashlib.sha256(raw).hexdigest() if raw is not None else None
            if (observed.get('seq'), observed.get('hash'), digest,
                len(raw) if raw is not None else None) != expected:
                raise PrefixMismatch({'seq': seq, 'observed_seq': observed.get('seq'),
                    'expected_event_hash': event_hash, 'observed_event_hash': observed.get('hash'),
                    'expected_raw_sha256': raw_hash, 'observed_raw_sha256': digest,
                    'expected_bytes': size, 'observed_bytes': len(raw) if raw is not None else None})
        return len(self.rows)
