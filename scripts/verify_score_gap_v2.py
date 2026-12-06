"""One guarded preflight, one report generation, one fail-fast 16-test suite.

Only additive outputs may be written. This is not a repair of a consumed
profiler/diagnosis, and it does not call any closed-unit replay or DB helper.
"""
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

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'reports/score_gap_v2'
SOURCES=('benchmark/partner_beta/score_gap_v2.py','tests/test_score_gap_v2.py','scripts/verify_score_gap_v2.py')
STOPPED=(
    'scripts/profile_shared_operator_v1.py','scripts/seal_shared_operator_v1_profile.py',
    'data/audit/shared_operator_v1_profile_plan.json','data/audit/shared_operator_v1_profile_before_started.json',
    'data/audit/shared_operator_v1_profile_before.json','data/audit/shared_operator_v1_profile_closeout.json',
    'scripts/diagnose_saved_report_readonly_v1.py','scripts/seal_saved_report_readonly_diagnosis_v1.py',
    'data/audit/saved_report_readonly_diagnosis_v1_plan.json','data/audit/saved_report_readonly_diagnosis_v1_started.json',
    'data/audit/saved_report_readonly_diagnosis_v1_result.json','data/audit/saved_report_readonly_diagnosis_v1_closeout_failed.json',
    'docs/SAVED_REPORT_READONLY_DIAGNOSIS_V1.md','docs/SAVED_REPORT_READONLY_DIAGNOSIS_V1_STOPPED.md')


def file_hash(p):
    before=p.stat(); data=p.read_bytes(); after=p.stat()
    stable=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns)
    if stable(before)!=stable(after): raise ValueError('Unstable selected file: '+str(p))
    return hashlib.sha256(data).hexdigest()


def new_json(path,value):
    with path.open('x',encoding='utf-8') as f:
        json.dump(value,f,ensure_ascii=False,indent=2); f.write('\n')


def main():
    if OUT.exists(): raise SystemExit('Existing attempt preserved; no repeat or overwrite.')
    OUT.mkdir()
    plan=json.loads((ROOT/'data/audit/score_gap_v2_plan.json').read_bytes())
    new_json(OUT/'started.json',{'native_turn':plan['native_turn'],'at':datetime.now(timezone.utc).isoformat(),
                             'plan_sha256':file_hash(ROOT/'data/audit/score_gap_v2_plan.json')})
    state={'phase':'static_preflight','import_reads':0,'import_bytes':0,'sql_connections':0,
           'network_attempts':0,'violations':[],'preflight_invocations':1,'test_invocations':0,
           'report_generation_invocations':0}
    active=True
    def hook(event,args):
        if not active: return
        reason=None
        if event.startswith('socket.') or event.startswith('http.client.'):
            state['network_attempts']+=1; reason='Network is forbidden'
        elif event=='sqlite3.connect':
            state['sql_connections']+=1; reason='SQL is forbidden'
        elif event in ('subprocess.Popen','os.system','os.fork','os.exec','os.posix_spawn'):
            reason='Subprocess forbidden'
        elif event in ('os.remove','os.rmdir','os.rename','os.mkdir','os.chmod','os.truncate','os.link','os.symlink'):
            reason='Filesystem mutation forbidden'
        elif event=='open':
            path,mode,flags=args
            name=os.fsdecode(path) if isinstance(path,(str,bytes,os.PathLike)) else str(path)
            if any(p.startswith('.env') for p in Path(name).parts) or any(x in name for x in ('credentials.json','keychain')):
                reason='Credentials forbidden'
            elif (isinstance(flags,int) and flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND)) or (
                    isinstance(mode,str) and any(x in mode for x in ('w','a','x','+'))): reason='Write forbidden'
            elif state['phase']=='guarded_imports':
                state['import_reads']+=1
                try: state['import_bytes']+=os.stat(path).st_size
                except (OSError,TypeError): pass
                if state['import_reads']>1200 or state['import_bytes']>67108864: reason='Import read budget exceeded'
        if reason:
            state['violations'].append({'event':event,'reason':reason,'path':str(args[0]) if args else None})
            raise RuntimeError(reason)
    sys.addaudithook(hook)
    started=time.monotonic(); error=None; result=None; prepared=None; log=io.StringIO(); pins={}; stopped={}
    preflight_passed=False; reports_written=False
    def deadline(*_): raise TimeoutError('Finite phase time limit')
    signal.signal(signal.SIGALRM,deadline); signal.setitimer(signal.ITIMER_REAL,60)
    try:
        for name in SOURCES:
            raw=(ROOT/name).read_text(); ast.parse(raw,filename=name); pins[name]=file_hash(ROOT/name)
        stopped={p:file_hash(ROOT/p) for p in STOPPED}
        state['phase']='guarded_imports'
        from benchmark.partner_beta import score_gap_v2 as m
        from tests import test_score_gap_v2 as tests
        state['phase']='source_preflight'
        s,budget=m.source_set()
        preservation={'ledgers':budget['actual_ledger_file_sha256'],'stopped':stopped}
        preflight_passed=True
        signal.setitimer(signal.ITIMER_REAL,180)
        state['phase']='report_and_tests'; state['report_generation_invocations']=1
        value=m.build(s)
        value['budget']={'cost':budget['cost'],'last_verified_at':budget['observed_at'],
                         'known_24_ledger_hashes_checked':True,'full_inventory_rescanned':False,
                         'fresh_accounting_derived':False,'invoice_verified':False}
        texts={lang:m.render(value,lang) for lang in ('en','zh')}
        tests.MODULE=m; tests.SOURCES=s; tests.VALUE=value; tests.TEXTS=texts; tests.PRESERVATION=preservation
        suite=unittest.defaultTestLoader.loadTestsFromTestCase(tests.SavedScoreGap)
        if suite.countTestCases()!=16: raise ValueError('Exactly sixteen tests required')
        state['test_invocations']=1
        result=unittest.TextTestRunner(stream=log,verbosity=2,failfast=True).run(suite)
        if not result.wasSuccessful(): raise RuntimeError('First finite test failure; no repair or rerun')
        for p,h in {**s.used,**pins,**stopped}.items():
            if file_hash(ROOT/p)!=h: raise ValueError('Preservation changed: '+p)
        prepared=(value,texts,s,budget)
    except BaseException as exc:
        error={'type':type(exc).__name__,'message':str(exc),'traceback':traceback.format_exc()}
    finally:
        signal.setitimer(signal.ITIMER_REAL,0); active=False
    # Only now may the new, isolated output directory be written.
    with (OUT/'tests.txt').open('x',encoding='utf-8') as f: f.write(log.getvalue())
    if prepared is not None and error is None:
        value,texts,s,budget=prepared
        for lang,text in texts.items():
            with (OUT/('MEASURED_'+lang.upper()+'.md')).open('x',encoding='utf-8') as f: f.write(text)
        new_json(OUT/'measured.json',value); reports_written=True
    receipt={'native_turn':plan['native_turn'],'status':'verified' if error is None else 'stopped_first_failure',
        'preflight_passed':preflight_passed,**state,'error':error,'elapsed_seconds':time.monotonic()-started,
        'tests_planned':16,'tests_run':0 if result is None else result.testsRun,
        'tests_failed':0 if result is None else len(result.failures)+len(result.errors),
        'tests_unrun':16 if result is None else 16-result.testsRun,'reports_written':reports_written,
        'new_calls':0,'new_cost_usd':'0.000000','new_reservations_usd':'0.000000','holds_released':False,
        'historical_scores_changed':False,'recorded_estimated_reserved_usd':'39.923258','recorded_remaining_usd':'10.076742',
        'source_code_sha256':pins,'stopped_artifact_sha256':stopped,
        'source_sha256':{} if prepared is None else prepared[2].used,
        'known_ledger_sha256':{} if prepared is None else prepared[3]['actual_ledger_file_sha256'],
        'artifact_sha256':{p.name:file_hash(p) for p in OUT.iterdir() if p.is_file()},
        'no_successor':True,'old_diagnostic_repaired_or_rerun':False}
    new_json(OUT/'verification.json',receipt)
    print(json.dumps({k:receipt[k] for k in ('status','preflight_passed','import_reads','import_bytes',
        'test_invocations','tests_run','tests_failed','tests_unrun','reports_written','new_calls','error')},ensure_ascii=False))
    return 0 if error is None else 1


if __name__=='__main__': raise SystemExit(main())
