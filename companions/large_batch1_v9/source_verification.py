"""Exact full-byte hashes on every transaction, deduplicated with bounded memory."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib


def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        while block:=f.read(1024*1024): h.update(block)
    return h.hexdigest()


def verify_sources(root, protected, pins, *, hash_file=digest):
    root=Path(root).resolve(); expected={}
    def add(path, value, local):
        path=Path(path).resolve()
        if local and not path.is_relative_to(root): raise ValueError('Source escapes project')
        if path in expected and expected[path]!=value: raise ValueError('Conflicting source hashes')
        expected[path]=value
    for path,value in protected.items():add(path,value,False)
    for path,value in pins.items():add(root/path,value,True)
    def check(item):
        path,value=item
        if path.suffix=='.sqlite' and any(Path(str(path)+s).exists() for s in ('-wal','-journal')):
            raise ValueError('Unclosed source journal')
        if hash_file(path)!=value:raise ValueError('Bound source changed: '+str(path))
        if path.suffix=='.sqlite' and any(Path(str(path)+s).exists() for s in ('-wal','-journal')):
            raise ValueError('Unclosed source journal')
    # Only local reads are concurrent; transaction/transport remain serial.
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(check,expected.items()))
    return len(expected)
