"""Lossless metadata transport only; no enrollment, file writes or key reading.

OS integers become canonical decimal STRINGS across JSON/JavaScript boundaries.
Decode and compare in Python, then write any future authorized leaf directly in
Python. Do not pass the decoded native integers through JavaScript Number again.
The existing canonical/private-file checks and exact equality remain unchanged.
"""
import json
from pathlib import Path
import re

from .adapter import strict_json
from . import saved_judge_v2 as existing

VERSION = 'exact-file-metadata-v1'
FIELDS = ('device','inode','owner_uid','mtime_ns','size')
MAX_INTEGER = (1 << 64)-1
BYTE_LIMIT = 8192


def _path_text(value):
    existing.p.require(type(value) is str and '\x00' not in value and
        Path(value).is_absolute() and str(Path(value)) == value and '..' not in Path(value).parts,
        'Canonical absolute metadata path text required')
    return value


def _native(value):
    existing.p.require(type(value) is dict and set(value) == {'path',*FIELDS}, 'Exact native metadata fields required')
    _path_text(value['path'])
    for field in FIELDS:
        existing.p.require(type(value[field]) is int and 0 <= value[field] <= MAX_INTEGER,
                           'Metadata requires exact nonnegative 64-bit integers, not floats or booleans')
    return {'path':value['path'],**{field:value[field] for field in FIELDS}}


def pack(native):
    native = _native(native)
    return {'version':VERSION,'path':native['path'],
            'stat_decimal':{field:str(native[field]) for field in FIELDS}}


def unpack(envelope):
    existing.p.require(type(envelope) is dict and set(envelope) == {'version','path','stat_decimal'} and
                       envelope['version'] == VERSION, 'Exact metadata envelope required')
    _path_text(envelope['path']);values=envelope['stat_decimal']
    existing.p.require(type(values) is dict and set(values) == set(FIELDS), 'Exact decimal metadata fields required')
    for value in values.values():
        existing.p.require(type(value) is str and re.fullmatch(r'(0|[1-9][0-9]{0,19})',value) is not None,
                           'Canonical decimal strings required; numeric JSON values are refused')
    return _native({'path':envelope['path'],**{field:int(values[field]) for field in FIELDS}})


def dumps(native):
    raw=(json.dumps(pack(native),ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode('utf-8')
    existing.p.require(len(raw) <= BYTE_LIMIT, 'Metadata envelope too large')
    return raw


def loads(raw):
    return unpack(strict_json(raw,BYTE_LIMIT))


def capture(path):
    """Stat only; transport-safe bytes. Does not read file contents or keys."""
    path=existing.canonical_path(str(path))
    native=existing.credential_identity(path)
    existing.p.require(native == existing.credential_identity(path), 'Metadata changed while capturing')
    return dumps(native)


def verify(path, raw):
    """Restore Python ints and retain the same exact identity comparison."""
    expected=loads(raw);path=existing.canonical_path(str(path))
    existing.p.require(expected['path'] == str(path), 'Metadata belongs to another path')
    current=existing.credential_identity(path)
    existing.p.require(current == expected, 'Exact metadata mismatch; never round or tolerate drift')
    return current
