"""Future read-only copy monitor, with runner RSS, at >=60-second intervals."""
import json
import sqlite3
import subprocess
import time
from pathlib import Path
from .common import save, require


def snapshot(run, scratch, pids):
    run=Path(run).resolve();scratch=Path(scratch).resolve()
    require(not scratch.is_relative_to(run),'Scratch must be outside execution')
    scratch.mkdir(parents=True,exist_ok=True)
    ps=subprocess.run(['/bin/ps','-p',','.join(map(str,pids)),'-o','pid=,ppid=,stat=,rss=,comm='],capture_output=True,text=True)
    rows=[r.split(None,4) for r in ps.stdout.splitlines()]
    alive={str(pid):any(int(r[0])==pid and 'Z' not in r[2] for r in rows) for pid in pids}
    result={'at':time.time(),'alive':alive,'process_rows':rows,'rss_kib':{r[0]:int(r[3]) for r in rows},
            'runner_rss_bytes':next((int(r[3])*1024 for r in rows if int(r[0])==pids[0]),None),
            'pause_records':[str(p) for p in (run/'pauses').glob('*.json')],
            'verification_exists':(run/'VERIFICATION.json').exists(),'readout_exists':(run/'READOUT.json').exists(),
            'live_sqlite_connections':0,'execution_writes':0}
    result['halt']=not all(alive.values()) or bool(result['pause_records']) or result['verification_exists'] or result['readout_exists']
    if result['halt']:return result
    copy=scratch/'book.latest.sqlite';subprocess.run(['/bin/cp','-f',str(run/'book.sqlite'),str(copy)],check=True)
    try:
        with sqlite3.connect(copy.as_uri()+'?mode=ro&immutable=1',uri=True) as db:
            if db.execute('PRAGMA integrity_check').fetchall()!=[('ok',)]:return {**result,'copy_state':'SKIPPED_TORN_COPY'}
            meta={k:json.loads(v) for k,v in db.execute("SELECT k,v FROM meta WHERE k IN ('closed','held_micro','stop_reasons','pause')")}
            result.update(meta=meta,attempts=db.execute('SELECT COUNT(*) FROM attempts').fetchone()[0],copy_state='INTEGRITY_OK')
            result['halt']=bool(meta['closed'] or meta['stop_reasons'] or meta.get('pause'))
    except sqlite3.Error:result['copy_state']='SKIPPED_COPY_QUERY_FAILURE'
    return result


def main():
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--scratch',type=Path,required=True);p.add_argument('--pids',type=int,nargs='+',required=True);p.add_argument('--interval',type=float,default=60);a=p.parse_args()
    require(a.interval>=60,'At least 60 seconds between copies')
    while True:
        result=snapshot(a.run,a.scratch,a.pids);save(a.scratch/(str(time.time_ns())+'.json'),result);print(json.dumps(result),flush=True)
        if result['halt']:break
        time.sleep(a.interval)

if __name__=='__main__':main()
