"""One finite offline appendix acceptance. Never rerun an existing attempt."""
import ast
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import signal
import sys
import time
import traceback
import unittest

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'reports/score_gap_v2_appendix_v1'
FILES = ('benchmark/partner_beta/score_gap_v2_appendix_v1.py',
         'tests/test_score_gap_v2_appendix_v1.py', 'scripts/verify_score_gap_v2_appendix_v1.py',
         'data/audit/score_gap_v2_appendix_v1_plan.json')


def digest(path):
    before = path.stat(); raw = path.read_bytes(); after = path.stat()
    identity = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns)
    if identity(before) != identity(after):
        raise ValueError('Selected file changed during read: ' + str(path))
    return hashlib.sha256(raw).hexdigest()


def write_new(path, value):
    with path.open('x', encoding='utf-8') as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2); handle.write('\n')


def main():
    if OUT.exists():
        raise SystemExit('Existing bounded attempt preserved; no repeat or overwrite')
    plan = json.loads((ROOT / FILES[-1]).read_bytes())
    OUT.mkdir()
    write_new(OUT / 'started.json', {'native_turn': plan['native_turn'],
        'at': datetime.now(timezone.utc).isoformat(), 'plan_sha256': digest(ROOT / FILES[-1])})
    active = True; reads = {}; state = {'network_attempts': 0, 'sql_connections': 0, 'violations': [],
                                      'test_invocations': 0, 'report_generations': 0}
    def audit(event, args):
        if not active:
            return
        reason = None
        if event.startswith('socket.') or event.startswith('http.client.'):
            state['network_attempts'] += 1; reason = 'No network'
        elif event == 'sqlite3.connect':
            state['sql_connections'] += 1; reason = 'No database connections'
        elif event in ('subprocess.Popen','os.system','os.fork','os.exec','os.posix_spawn'):
            reason = 'No subprocess'
        elif event in ('os.mkdir','os.remove','os.rename','os.rmdir','os.chmod','os.link','os.symlink','os.truncate'):
            reason = 'No filesystem mutation'
        elif event == 'open':
            path, mode, flags = args
            if isinstance(flags, int) and flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND):
                reason = 'No writes during acceptance'
            elif isinstance(mode, str) and any(x in mode for x in 'wax+'):
                reason = 'No writes during acceptance'
            elif isinstance(path, (str,bytes,os.PathLike)):
                p = Path(os.fsdecode(path))
                if any(x.startswith('.env') or x in ('.codex','.aws','.agents') for x in p.parts):
                    reason = 'No credentials/settings/restricted sessions'
                elif p.is_absolute() and ROOT in p.parents:
                    try:
                        size = p.stat().st_size; reads[str(p.relative_to(ROOT))] = size
                        if size > 33554432 or len(reads) > 240 or sum(reads.values()) > 134217728:
                            reason = 'Finite selected-source boundary'
                    except OSError:
                        pass
        if reason:
            state['violations'].append({'event': event, 'reason': reason, 'target': str(args[0]) if args else None})
            raise RuntimeError(reason)
    sys.addaudithook(audit)
    def timeout(*_):
        raise TimeoutError('One finite appendix pass time limit')
    signal.signal(signal.SIGALRM, timeout); signal.setitimer(signal.ITIMER_REAL, 120)
    started = time.monotonic(); failure = None; result = None; log = io.StringIO()
    s = None; tests = None; value = None; texts = None; pins = {}; code = {}; ledgers = {}; preflight = False
    try:
        for name in FILES:
            code[name] = digest(ROOT / name)
            if name.endswith('.py'):
                tree = ast.parse((ROOT / name).read_bytes(), filename=name)
                if name.startswith('benchmark/'):
                    for node in ast.walk(tree):
                        if isinstance(node, ast.ImportFrom) and (node.level or node.module.split('.')[0] in ('benchmark','scripts')):
                            raise ValueError('Appendix must not import project runtime')
        from benchmark.partner_beta import score_gap_v2_appendix_v1 as m
        from tests import test_score_gap_v2_appendix_v1 as test_module
        tests = test_module
        s = m.sources()
        pins = dict(s.pins)
        entry = s.read('reports/beta_entry_v1/verification.json')
        for p, h in entry['source_sha256'].items():
            if pins[p] != h:
                raise ValueError('Existing entry binding changed: ' + p)
        ledgers = s.read('reports/score_gap_v2/verification.json')['known_ledger_sha256']
        if len(ledgers) != 24 or any(pins.get(p) != h for p,h in ledgers.items()):
            raise ValueError('Known ledger binding differs')
        for p,h in pins.items():
            if digest(ROOT/p) != h:
                raise ValueError('Selected original source changed: ' + p)
        preflight = True
        state['report_generations'] = 1
        value = m.build(s)
        texts = {'en': m.render(value,'en'), 'zh': m.render(value,'zh'), 'answers': m.render_answers(value)}
        tests.M=m; tests.S=s; tests.VALUE=value; tests.SAVED=s.read(m.MEASURED); tests.TEXTS=texts; tests.PINS=pins
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(tests.AppendixTests)
        if suite.countTestCases() != 16:
            raise ValueError('Exactly sixteen finite methods required')
        state['test_invocations'] = 1
        result = unittest.TextTestRunner(stream=log, verbosity=2, failfast=True).run(suite)
        if not result.wasSuccessful():
            raise RuntimeError('First unexpected focused failure; no repair or rerun')
        for p,h in {**pins, **s.used, **code}.items():
            if digest(ROOT/p) != h:
                raise ValueError('Preservation changed during acceptance: ' + p)
    except BaseException as exc:
        failure = {'type': type(exc).__name__, 'message': str(exc), 'traceback': traceback.format_exc()}
    finally:
        signal.setitimer(signal.ITIMER_REAL,0); active=False
    with (OUT/'tests.txt').open('x',encoding='utf-8') as handle:
        handle.write(log.getvalue())
    if failure is None:
        write_new(OUT/'appendix.json',value)
        for key,name in (('en','APPENDIX_EN.md'),('zh','APPENDIX_ZH.md'),('answers','COMPLETE_ANSWERS.md')):
            with (OUT/name).open('x',encoding='utf-8') as handle:
                handle.write(texts[key])
    receipt = {'native_turn': plan['native_turn'], 'status': 'verified' if failure is None else 'stopped_first_failure',
        'failure': failure, 'static_guarded_preflight_passed': preflight, **state,
        'tests_planned':16, 'tests_run': 0 if result is None else result.testsRun,
        'tests_failed': 0 if result is None else len(result.failures)+len(result.errors),
        'tests_unrun': 16 if result is None else 16-result.testsRun,
        'negative_cases': [] if tests is None else tests.NEGATIVES,
        'elapsed_seconds': time.monotonic()-started, 'selected_files_read': len(reads),
        'selected_file_size_bytes':sum(reads.values()), 'source_sha256':code,
        'preserved_sha256':pins, 'selected_detail_source_sha256': {} if s is None else s.used,
        'known_ledger_sha256':ledgers, 'preservation_verified':failure is None,
        'differing_positions_verified':17 if failure is None else None,
        'complete_answer_transcripts_verified':28 if failure is None else None,
        'counts':None if failure is not None else value['counts'],
        'source_gaps':None if failure is not None else value['source_gaps'],
        'new_calls':0,'new_cost_usd':'0.000000','new_reservations_usd':'0.000000','holds_released':False,
        'recorded_budget':None if value is None else value['recorded_budget'],
        'fresh_accounting_or_spending_authority':False, 'new_grades':False, 'activation_changed':False,
        'stopped_work_resumed':False,'historical_inventory_rescanned':False,'no_successor':True,
        'artifact_sha256':{p.name:digest(p) for p in OUT.iterdir() if p.is_file()}}
    write_new(OUT/'verification.json',receipt)
    print(json.dumps({k:receipt[k] for k in ('status','static_guarded_preflight_passed','tests_run','tests_failed','tests_unrun',
        'differing_positions_verified','complete_answer_transcripts_verified','selected_files_read','network_attempts','sql_connections','failure')},ensure_ascii=False))
    return 0 if failure is None else 1


if __name__ == '__main__':
    raise SystemExit(main())
