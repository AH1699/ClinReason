from pathlib import Path
import hashlib
import json
import os

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / 'work/bank-v2-pilot-round2-m2-r1'
PARENT_WORK = ROOT / 'work/bank-v2-pilot-round2-m2'
PREVIOUS_WORK = ROOT / 'work/bank-v2-pilot-m3-c1'
ORIGINAL_WORK = ROOT / 'work/bank-v2-pilot-m2-r1'
PRIOR_RUN = PREVIOUS_WORK / 'run'
PRICE_DIR = PARENT_WORK / 'prices/observation-002'
M1 = ROOT / 'work/bank-v2-pilot-round2-m1'
FIELDS = ('id', 'logical', 'semantic', 'payload_sha256')
PROVIDERS = ('google', 'minimax', 'openrouter')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode()


def sha(value):
    return hashlib.sha256(encoded(value)).hexdigest()


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_bytes())


def save(path, value):
    """Write once, including failure receipts; no silent replacement."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(encoded(value) + b'\n')
        stream.flush()
        os.fsync(stream.fileno())
    return digest(path)


class VerifiedSources:
    """One full verification per immutable manifest in this process (E3)."""
    def __init__(self):
        self.verified = set()
        self.full_checks = 0

    def verify(self, pins):
        version = sha(pins)
        if version not in self.verified:
            for name, expected in pins.items():
                require(digest(ROOT/name) == expected, 'Sealed source changed: ' + name)
            self.verified.add(version)
            self.full_checks += 1
        return version
