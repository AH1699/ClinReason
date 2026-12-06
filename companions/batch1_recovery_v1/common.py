from pathlib import Path
import hashlib, json, os
from benchmark.partner_beta.unified_epoch_store_v1 import FIELDS, require, sha

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / 'work/batch1-recovery-v1'
BOOK = WORK / 'authority.sqlite'
BASELINE = ROOT / 'work/large-batch1-v1/BATCH1_REPORT.json'
BASELINE_SHA = '7e9240804924b5eed1604214a9adb118fe5fcdbc0b918ff89803aea36159c738'
OLD_BOOK = ROOT / 'work/large-batch1-v1/authority.sqlite'
OLD_BOOK_SHA = 'e3dca5ab163f7ba3d29d22fbb3fef181f3dbc03ee57cfbb69421214ce3feaf05'
UNIT = 'batch1-judge-recovery-v1'


def read(path): return json.loads(Path(path).read_bytes())
def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, value):
    path = Path(path)
    raw = (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2,
                      allow_nan=False) + '\n').encode()
    with path.open('xb') as f:
        f.write(raw); f.flush(); os.fsync(f.fileno())
    return hashlib.sha256(raw).hexdigest()


def verify_files(pins):
    for path, expected in pins.items():
        p = ROOT / path
        require(digest(p) == expected, 'Source drift: ' + str(path))
        if p.suffix == '.sqlite':
            require(not any(Path(str(p) + s).exists() for s in ('-wal','-journal')), 'Unclosed inherited book')
