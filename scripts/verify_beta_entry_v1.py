"""One finite stdlib-only usability acceptance; first failure seals the attempt."""
import ast
from datetime import datetime,timezone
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

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'reports/beta_entry_v1'
FILES=('BETA_START_HERE.md','scripts/beta_status_v1.py','tests/test_beta_status_v1.py',
       'scripts/verify_beta_entry_v1.py','data/audit/beta_entry_v1_plan.json')
PARENT='reports/score_gap_v2/verification.json'
PARENT_SHA='2bdb844322ae2e8aa2af0f1841f02b71f234f60835c43bf17214a734119d0164'


def digest(path):
    before=path.stat(); raw=path.read_bytes(); after=path.stat()
    key=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns)
    if key(before)!=key(after): raise ValueError('Selected file changed during read: '+str(path))
    return hashlib.sha256(raw).hexdigest()


def write_new(path,value):
    with path.open('x',encoding='utf-8') as f: json.dump(value,f,ensure_ascii=False,indent=2); f.write('\n')


def main():
    if OUT.exists(): raise SystemExit('Existing bounded attempt preserved; no rerun or overwrite')
    OUT.mkdir()
    plan=json.loads((ROOT/'data/audit/beta_entry_v1_plan.json').read_bytes())
    write_new(OUT/'started.json',{'native_turn':plan['native_turn'],'started_at':datetime.now(timezone.utc).isoformat(),
                              'plan_sha256':digest(ROOT/'data/audit/beta_entry_v1_plan.json')})
    active=True; reads={}; state={'violations':[],'sql_connections':0,'network_attempts':0,'test_invocations':0}
    def audit(event,args):
        if not active: return
        reason=None
        if event.startswith('socket.') or event.startswith('http.client.'):
            state['network_attempts']+=1; reason='No network'
        elif event=='sqlite3.connect': state['sql_connections']+=1; reason='No database connections'
        elif event in ('subprocess.Popen','os.system','os.fork','os.exec','os.posix_spawn'): reason='No subprocess'
        elif event in ('os.mkdir','os.remove','os.rename','os.rmdir','os.chmod','os.link','os.symlink','os.truncate'): reason='No filesystem mutation'
        elif event=='open':
            path,mode,flags=args
            if isinstance(flags,int) and flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND): reason='No writes'
            elif isinstance(mode,str) and any(x in mode for x in 'wax+'): reason='No writes'
            elif isinstance(path,(str,bytes,os.PathLike)):
                p=Path(os.fsdecode(path))
                if any(x.startswith('.env') for x in p.parts): reason='No credentials/settings'
                elif p.is_absolute() and ROOT in p.parents:
                    try:
                        size=p.stat().st_size; reads[str(p.relative_to(ROOT))]=size
                        if size>33554432 or len(reads)>220 or sum(reads.values())>134217728: reason='Finite read boundary'
                    except OSError: pass
        if reason:
            state['violations'].append({'event':event,'reason':reason,'path':str(args[0]) if args else None})
            raise RuntimeError(reason)
    sys.addaudithook(audit)
    def timeout(*_): raise TimeoutError('One focused pass time limit')
    signal.signal(signal.SIGALRM,timeout); signal.setitimer(signal.ITIMER_REAL,60)
    started=time.monotonic(); failure=None; result=None; log=io.StringIO(); pins={}; source_pins={}; tests=None; view=None
    try:
        for name in FILES:
            source_pins[name]=digest(ROOT/name)
            if name.endswith('.py'): ast.parse((ROOT/name).read_bytes(),filename=name)
        if digest(ROOT/PARENT)!=PARENT_SHA: raise ValueError('Accepted report receipt changed')
        parent=json.loads((ROOT/PARENT).read_bytes())
        pins={PARENT:PARENT_SHA,**parent['source_sha256'],**parent['stopped_artifact_sha256'],
              **{'reports/score_gap_v2/'+k:h for k,h in parent['artifact_sha256'].items()}}
        ledger_pins=parent['known_ledger_sha256']
        if len(ledger_pins)!=24: raise ValueError('Known ledger inventory differs')
        for p,h in ledger_pins.items():
            if pins.get(p)!=h: raise ValueError('Known ledger pin conflict')
        for p in ('CURRENT_STATUS.md','README.md','scripts/shared_operator_v1.py','BETA_OPERATOR_GUIDE_UNBOUND_EN.md',
                  'docs/SCORE_GAP_V2_EN.md','docs/SCORE_GAP_V2_ZH.md','CURRENT_STATUS_SCORE_GAP_V2.md',
                  'docs/S54_S57_FORMAT_MAPPING_V1_EN.md','PROVIDER_INSTALLATION_V6_EN.md'):
            now=digest(ROOT/p)
            if p in pins and pins[p]!=now: raise ValueError('Existing checkpoint changed: '+p)
            pins[p]=now
        for p,h in pins.items():
            if digest(ROOT/p)!=h: raise ValueError('Selected preserved source changed: '+p)
        from scripts import beta_status_v1 as m
        from tests import test_beta_status_v1 as test_module
        tests=test_module
        view=m.status()
        tests.M=m; tests.VIEW=view; tests.PINS=pins; tests.PAGE=(ROOT/'BETA_START_HERE.md').read_text()
        suite=unittest.defaultTestLoader.loadTestsFromTestCase(tests.BetaEntryTests)
        if suite.countTestCases()!=12: raise ValueError('Exactly twelve focused methods required')
        state['test_invocations']=1
        result=unittest.TextTestRunner(stream=log,verbosity=2,failfast=True).run(suite)
        if not result.wasSuccessful(): raise RuntimeError('First unexpected test failure; no repair or rerun')
        for p,h in {**pins,**source_pins}.items():
            if digest(ROOT/p)!=h: raise ValueError('Source changed during pass: '+p)
    except BaseException as exc:
        failure={'type':type(exc).__name__,'message':str(exc),'traceback':traceback.format_exc()}
    finally:
        signal.setitimer(signal.ITIMER_REAL,0); active=False
    with (OUT/'tests.txt').open('x',encoding='utf-8') as f: f.write(log.getvalue())
    if failure is None:
        with (OUT/'status.json').open('x',encoding='utf-8') as f: f.write(tests.CLI_CAPTURE)
    receipt={'native_turn':plan['native_turn'],'status':'verified' if failure is None else 'stopped_first_failure',
        'failure':failure,'static_preflight_passed':view is not None,'focused_passes':1,
        'tests_planned':12,'tests_run':0 if result is None else result.testsRun,
        'tests_failed':0 if result is None else len(result.errors)+len(result.failures),
        'tests_unrun':12 if result is None else 12-result.testsRun,**state,
        'public_positive_cli_invocations':int(tests is not None and tests.CLI_CAPTURE is not None),
        'negative_cases':[] if tests is None else tests.NEGATIVES,
        'elapsed_seconds':time.monotonic()-started,'selected_files_read':len(reads),'selected_file_size_bytes':sum(reads.values()),
        'preserved_sha256':pins,'source_sha256':source_pins,'known_ledger_hash_count':24 if failure is None else None,
        'preservation_verified':failure is None,'historical_inventory_rescanned':False,
        'recorded_budget':None if view is None else view['recorded_budget'],
        'new_calls':0,'new_cost_usd':'0.000000','new_reservations_usd':'0.000000','holds_released':False,
        'activation_changed':False,'scoring_or_coverage_changed':False,'stopped_work_resumed':False,'no_successor':True,
        'artifact_sha256':{p.name:digest(p) for p in OUT.iterdir() if p.is_file()}}
    write_new(OUT/'verification.json',receipt)
    print(json.dumps({k:receipt[k] for k in ('status','static_preflight_passed','tests_run','tests_failed','tests_unrun',
        'public_positive_cli_invocations','selected_files_read','sql_connections','network_attempts','failure')},ensure_ascii=False))
    return 0 if failure is None else 1


if __name__=='__main__': raise SystemExit(main())
