"""Prospective journal read representation; stored bytes and checks unchanged.

Avoid retaining the large SQLite TEXT/Unicode journal bodies between parsing
and later prefix checks. Read their exact BLOB representation from the outset.
No fallback, normalization, repair, write, parser replacement or authority.
"""
from .budget import require

EVENT_QUERY = 'SELECT seq,body,hash FROM events ORDER BY seq'
BLOB_QUERY = 'SELECT seq,CAST(body AS BLOB) AS body,hash FROM events ORDER BY seq'


class JournalBytes(bytes):
    __slots__ = ()

    def __new__(cls, raw):
        require(type(raw) is bytes, 'Exact SQLite journal bytes required')
        return super().__new__(cls, raw)

    def encode(self, encoding='utf-8', errors='strict'):
        # Existing frozen prefix readers call body.encode(); preserve their
        # exact byte input and strict base-bytes parser contract.
        require(encoding == 'utf-8' and errors == 'strict', 'No journal transcoding')
        return bytes(self)

    def __deepcopy__(self, memo):
        return self

    def __repr__(self):
        return '<exact journal bytes: %d>' % len(self)


class JournalReadConnection:
    """Only the frozen event query changes representation; all SQL else passes."""
    __slots__ = ('_connection',)

    def __init__(self, connection):
        self._connection = connection

    def __getattr__(self, name):
        return getattr(self._connection, name)

    def execute(self, sql, *args):
        if sql != EVENT_QUERY:
            return self._connection.execute(sql, *args)
        require(not args, 'Frozen journal query has no parameters')
        cursor = self._connection.execute(BLOB_QUERY)
        return ({'seq': row['seq'], 'body': JournalBytes(row['body']), 'hash': row['hash']}
                for row in cursor)
