"""One guarded startup check and failed-source archival; no runtime execution."""
from contextlib import ExitStack
import ast
import hashlib
import importlib
import json
import os
from pathlib import Path
import shutil
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
TURN = '01a1c339-0304-7ae3-b0c4-2bd15a891cd7'
PREFIX = ROOT / 'data/audit/real_history_reconciliation_v1_correction'
HISTORY = ROOT / 'data/audit/real_history_reconciliation_v1_failed_sources'
CLOSEOUT = ROOT / 'data/audit/real_history_reconciliation_v1_closeout.json'
CLOSEOUT_SHA = '5407ccf4b485bf04780e56bd125937bd7481bda497c04b0d0ae8b879a04711d7'
SELF = Path(__file__).resolve()
READER = ROOT / 'scripts/real_history_reconciliation_v1.py'


def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, sort_keys=True, indent=2); stream.write('\n')


def archive():
    assert digest(CLOSEOUT) == CLOSEOUT_SHA and not HISTORY.exists()
    pins = {**json.loads(CLOSEOUT.read_bytes())['artifact_sha256'], str(CLOSEOUT.relative_to(ROOT)): CLOSEOUT_SHA}
    assert len(pins) == 12 and all(digest(ROOT / n) == h for n, h in pins.items())
    entries = []; HISTORY.mkdir()
    for name, h in sorted(pins.items()):
        target = HISTORY / name; target.parent.mkdir(parents=True, exist_ok=True)
        with (ROOT / name).open('rb') as inp, target.open('xb') as out: shutil.copyfileobj(inp, out)
        assert digest(target) == digest(ROOT / name) == h
        entries.append({'original': name, 'archived': str(target.relative_to(ROOT)), 'sha256': h})
    write(HISTORY / 'manifest.json', {'native_turn': TURN, 'failed_closeout': str(CLOSEOUT.relative_to(ROOT)),
        'failed_closeout_sha256': CLOSEOUT_SHA, 'entries': entries, 'failure_not_relabelled_success': True})
    print(json.dumps({'historical_copies': len(entries), 'mapping_sha256': digest(HISTORY / 'manifest.json')}))


def prepare():
    write(Path(str(PREFIX) + '_preflight_intent.json'), {'native_turn': TURN,
        'sources': {str(p.relative_to(ROOT)): digest(p) for p in (SELF, READER)},
        'checks': ['syntax', 'guarded_import', 'interfaces', 'historical_copies'], 'invocations': 1})


def preflight():
    intent = json.loads(Path(str(PREFIX) + '_preflight_intent.json').read_bytes())
    assert not Path(str(PREFIX) + '_preflight_started.json').exists()
    assert all(digest(ROOT / n) == h for n, h in intent['sources'].items())
    write(Path(str(PREFIX) + '_preflight_started.json'), {'native_turn': TURN, 'no_retry': True,
        'intent_sha256': digest(Path(str(PREFIX) + '_preflight_intent.json'))})
    checks = []; error = None; counts = {}; violations = []; active = [False]
    def audit(event, args):
        if not active[0]: return
        if event == 'open':
            path = str(args[0]); mode = args[1] or ''; flags = args[2]
            if any(x in path for x in ('/.env', '/.codex/', '/.aws/', '/xi_an', 'credentials')) or \
                any(x in mode for x in 'wax+') or isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC):
                violations.append({'event': event, 'path': path}); raise AssertionError('Preflight forbidden I/O')
        if event in ('subprocess.Popen', 'os.system', 'socket.connect', 'socket.bind', 'os.mkdir', 'os.remove', 'os.rename'):
            violations.append({'event': event}); raise AssertionError('Preflight side effect')
    sys.addaudithook(audit)
    try:
        active[0] = True
        for path in (SELF, READER): ast.parse(path.read_text(), filename=str(path))
        checks.append('syntax')
        with ExitStack() as stack:
            mocks = {n: stack.enter_context(patch(n, side_effect=AssertionError('Preflight ' + n)))
                for n in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection', 'sqlite3.connect')}
            module = importlib.import_module('scripts.real_history_reconciliation_v1')
            checks.append('guarded_import')
            assert all(callable(getattr(module, n, None)) for n in ('reservation_hash_contract', 'verify_reservation_payload', 'verify'))
            assert callable(module.Inspector.quarantine)
            checks.append('interfaces')
            mapping = json.loads((HISTORY / 'manifest.json').read_bytes())
            assert len(mapping['entries']) == 12 and digest(CLOSEOUT) == CLOSEOUT_SHA
            assert all(digest(ROOT / e['archived']) == e['sha256'] for e in mapping['entries'])
            checks.append('historical_copies')
            counts = {n: m.call_count for n, m in mocks.items()}; assert not any(counts.values()) and not violations
    except BaseException as exc:
        error = {'type': type(exc).__name__, 'message': str(exc)}
        if 'mocks' in locals(): counts = {n: m.call_count for n, m in mocks.items()}
    finally: active[0] = False
    value = {'passed': error is None, 'checks_passed': checks, 'checks_unrun': intent['checks'][len(checks):],
        'source_sha256': intent['sources'], 'error': error, 'forbidden_callbacks': counts, 'violations': violations,
        'native_turn': TURN, 'new_calls': 0, 'no_retry': True}
    out = Path(str(PREFIX) + ('_preflight.json' if error is None else '_preflight_failed.json'))
    write(out, value); print(json.dumps(value))
    if error: raise SystemExit(1)


if __name__ == '__main__':
    {'archive': archive, 'prepare': prepare, 'preflight': preflight}[sys.argv[1]]()
