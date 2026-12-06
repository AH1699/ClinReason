"""Hash-addressed immutable values, slim SQLite rows, and durable publication.

Blobs are fsynced before their journal references can commit. A rollback may
leave an unreferenced blob; it grants no send authority and is never deleted.
Snapshots/deepcopies carry references. Only explicit field access hydrates a
single value; request identity comparisons use small committed projections.
"""
import copy
import hashlib
import json
import os
import tempfile
from pathlib import Path
from .common import canonical, digest, require

REF = '$cas_v1'
LARGE = {'request', 'answer', 'bindings', 'history', 'review_raw_base64',
         'accepted_review_receipt', 'accounting', 'http_capture_blob'}
IDENTITIES = ('id', 'logical', 'semantic', 'payload_sha256')


class BlobStore:
    def __init__(self, run):
        self.root = Path(run) / 'objects' / 'sha256'

    def path(self, key):
        require(type(key) is str and len(key) == 64 and all(c in '0123456789abcdef' for c in key), 'CAS hash syntax')
        return self.root / key[:2] / key[2:]

    def put(self, value):
        raw = canonical(value); key = hashlib.sha256(raw).hexdigest(); path = self.path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            fd, name = tempfile.mkstemp(prefix='.staged-', dir=path.parent)
            try:
                with os.fdopen(fd, 'wb') as stream:
                    stream.write(raw); stream.flush(); os.fsync(stream.fileno())
                try: os.link(name, path)
                except FileExistsError: pass
                directory = os.open(path.parent, os.O_RDONLY)
                try: os.fsync(directory)
                finally: os.close(directory)
            finally: os.unlink(name)
        ref = {REF: key, 'bytes': len(raw)}
        self.verify(ref)
        return ref

    def verify(self, ref):
        require(set(ref) == {REF, 'bytes'}, 'Exact immutable reference schema')
        path = self.path(ref[REF])
        require(path.stat().st_size == ref['bytes'], 'CAS length mismatch')
        with path.open('rb') as stream:
            require(hashlib.file_digest(stream, 'sha256').hexdigest() == ref[REF], 'CAS hash mismatch')

    def get(self, ref):
        self.verify(ref)
        return json.loads(self.path(ref[REF]).read_bytes())

    def publish(self, path, value):
        """Compatibility receipt is a hard link to the exact canonical CAS bytes."""
        ref = self.put(value); path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            require(path.read_bytes() == canonical(value), 'Write-once saved evidence differs')
        else:
            os.link(self.path(ref[REF]), path)
            directory = os.open(path.parent, os.O_RDONLY)
            try: os.fsync(directory)
            finally: os.close(directory)
        return ref


class SlimRow(dict):
    def __init__(self, value, store):
        super().__init__(value); self.store = store

    def __getitem__(self, key):
        value = super().__getitem__(key)
        return self.store.get(value) if isinstance(value, dict) and REF in value else value

    def get(self, key, default=None):
        return self[key] if key in self else default

    def __deepcopy__(self, memo):
        return SlimRow(copy.deepcopy(dict(self), memo), self.store)


class SlimStorage:
    def __init__(self, path):
        super().__init__(path)
        self.store = BlobStore(Path(path).parent)

    def _load(self, db):
        values = {name: {k: json.loads(v) for k, v in db.execute('SELECT * FROM ' + name)}
                  for name in ('meta', 'slots', 'attempts')}
        values['meta'] = SlimRow(values['meta'], self.store)
        for name in ('slots', 'attempts'):
            values[name] = {k: SlimRow(v, self.store) for k, v in values[name].items()}
        return values

    def _pack_row(self, row):
        result = dict(row)
        for key in LARGE.intersection(result):
            value = result[key]
            if value is None: continue
            if isinstance(value, dict) and REF in value: continue
            if key == 'request': result['request_identity'] = {k: value[k] for k in IDENTITIES}
            result[key] = self.store.put(value)
        return result

    def _pack(self, state):
        return {'meta': self._pack_row(state['meta']),
                'slots': {k: self._pack_row(v) for k, v in state['slots'].items()},
                'attempts': {k: self._pack_row(v) for k, v in state['attempts'].items()}}

    def _transaction(self, before_commit=lambda: None, after_commit=lambda: None):
        from contextlib import contextmanager
        @contextmanager
        def transaction():
            self._require_lease()
            with self._db() as db:
                db.execute('BEGIN IMMEDIATE')
                try:
                    before = self._load(db); state = copy.deepcopy(before)
                    yield db, state
                    packed = self._pack(state)
                    delta = {name: {k: v for k, v in rows.items() if k not in before[name] or dict.__getitem__(before[name], k) != v}
                             for name, rows in packed.items()}
                    require(all(set(before[n]) <= set(packed[n]) for n in packed), 'Journal cannot delete history')
                    for name, rows in delta.items():
                        db.executemany('INSERT OR REPLACE INTO ' + name + ' VALUES(?,?)', [(k, canonical(v).decode()) for k, v in rows.items()])
                    old = db.execute('SELECT seq,hash FROM events ORDER BY seq DESC LIMIT 1').fetchone()
                    seq, previous = (1, '0' * 64) if old is None else (old[0] + 1, old[1])
                    event = {'seq': seq, 'previous': previous, 'delta': delta}
                    db.execute('INSERT INTO events VALUES(?,?,?,?)', (seq, previous, canonical(event).decode(), digest(event)))
                    before_commit(); db.execute('COMMIT')
                except BaseException:
                    if db.in_transaction: db.execute('ROLLBACK')
                    raise
                after_commit()
        return transaction()

    def verify_storage(self):
        """Replay only slim records; stream each referenced blob once."""
        state = {'meta': {}, 'slots': {}, 'attempts': {}}; previous = '0' * 64; count = 0; refs = {}
        def collect(value):
            if isinstance(value, dict):
                if REF in value: refs[value[REF]] = value
                else:
                    for child in value.values(): collect(child)
            elif isinstance(value, list):
                for child in value: collect(child)
        with self._db(readonly=True) as db:
            for count, (seq, prev, body, hashed) in enumerate(db.execute('SELECT seq,previous,body,hash FROM events ORDER BY seq'), 1):
                event = json.loads(body)
                require(seq == count == event['seq'] and prev == previous == event['previous'] and digest(event) == hashed, 'Journal chain integrity')
                for name, values in event['delta'].items():
                    require(name in state, 'Known journal table'); state[name].update(values); collect(values)
                previous = hashed
            require(count > 0 and state == self._load(db), 'Replay equals slim tables')
        for ref in refs.values(): self.store.verify(ref)
        return {'events': count, 'event_head': previous, 'replay_equal': True, 'immutable_objects_verified': len(refs)}
