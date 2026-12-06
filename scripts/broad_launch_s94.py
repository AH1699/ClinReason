"""One finite S94 child, never a daemon or automatic window chain.

Live mode is implemented but requires separate private owner approval. The
simulate path uses synthetic consent and blocked network/credentials only.
"""
from contextlib import nullcontext
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time

from scripts import broad_envelope_s94 as s

PHASES = ("reserved_before_connection", "after_send_no_response", "partial_capture", "after_capture", "after_settlement")


def references(root,directories):
    entries=[]
    for directory in directories:
        d=s.old.prior.previous.safe_directory(root,directory);m=s.read(d/"manifest.json")
        entries.append({"directory":str(d.resolve()),"tree_sha256":s.base.prior.tree_hash(root,d),
            "run_id":m["approval"]["run_id"],"window_number":m["approval"]["window_number"]})
    return entries


def worker(root,directory,mode,approval_path=None,number=None,previous=(),phase=None):
    s.require(mode in {"live","offline_fixture"},"Explicit mode required")
    s.require(mode!="live" or (approval_path is not None and number is None and not previous and phase is None),"Only real consent selects live scope")
    session=None
    with s.base.fixture_only() if mode=="offline_fixture" else nullcontext():
        try:
            f=s.checked_freeze(root)
            if mode=="offline_fixture":
                s.require(approval_path is None and type(number) is int and 1<=number<=9,"Explicit fixture window only")
                chain=references(root,previous);source=s.seed_chain(root,chain,mode,f)
                a=s.fixture_consent(f,number,source,chain)
                session=s.Session(root,directory,mode=mode,approval=a,source=source)
            else:
                a=s.approval_file(root,approval_path);session=s.Session(root,directory,mode=mode,approval=a)
            session.pulse.start(interval=0.05 if phase else 30)
            def checkpoint(name):
                if name==phase:
                    s.write(directory.parent/"ready.json",{"phase":name,"simulation_only":True})
                    threading.Event().wait(55)
                    raise RuntimeError("Synthetic checkpoint supervisor timeout")
            while session.step(s.base.fixture_for(session.core) if mode=="offline_fixture" else None,
                checkpoint=checkpoint if phase else None) is not None:pass
        except BaseException as error:
            if session is not None and not (directory/"abnormal.json").exists():
                s.write(directory/"abnormal.json",{"at":s.now(),"exception_type":type(error).__name__,"mode":mode,
                    "pending":session.core.pending["id"] if session.core.pending else None,
                    "new_reserved":session.core.new_attempts,"new_settled":len(session.core.accounts)-session.core.origin_accounts,
                    "resume_allowed":False})
            return 1
        finally:
            if session is not None:session.pulse.close()
    return 0


def supervise(root,directory,*,mode,approval_path=None,number=None,previous=(),phase=None):
    root=Path(root).resolve();directory=s.old.prior.previous.safe_directory(root,directory)
    s.require(mode in {"live","offline_fixture"} and not directory.exists(),"Fresh finite launch required")
    s.require(phase is None or (mode=="offline_fixture" and phase in PHASES),"Synthetic owned-child kill only")
    if mode=="live":
        s.require(approval_path is not None and number is None and not previous and phase is None,"Live scope only from owner approval")
        a=s.approval_file(root,approval_path);f=s.checked_freeze(root);s.validate(f,a,mode,s.now());s.require_readiness(root,f)
        s.require(directory==root/"work/s94-launches"/a["run_id"],"Wrong approved launch path")
        journal=root/"work/s94-runs"/a["run_id"]
        s.require(not journal.exists() and not any(p.exists() for p in s.claim_paths(root,journal,a,mode)),"Scope already consumed")
        source=s.seed_chain(root,a["previous"],mode,f);s.bind_start(a,source,a["previous"]);s.validate(f,a,mode,s.now())
    else:
        s.require(approval_path is None and type(number) is int and 1<=number<=9 and len(previous)==number-1,"Fixture window/chain required")
        journal=directory/"journal"
    directory.mkdir(mode=0o700,parents=True,exist_ok=False)
    command=[sys.executable,"-u","-m","scripts.broad_launch_s94","worker","--directory",str(journal),"--mode",mode]
    if approval_path is not None:command.extend(["--approval",str(Path(approval_path).absolute())])
    if number is not None:command.extend(["--window",str(number)])
    for p in previous:command.extend(["--previous",str(Path(p).absolute())])
    if phase:command.extend(["--phase",phase])
    s.write(directory/"launch.json",{"version":s.VERSION,"at":s.now(),"mode":mode,"journal":str(journal),
        "environment_allowlist":["PATH","PYTHONDONTWRITEBYTECODE"],"automatic_restart":False,
        "automatic_next_window":False,"executor_survival_proven":False,"phase":phase,
        "parent_does_not_kill_live_inflight_at_hour":True})
    process=None;reached=False
    try:
        process=subprocess.Popen(command,cwd=root,env={"PATH":os.defpath,"PYTHONDONTWRITEBYTECODE":"1"},
            stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        s.write(directory/"child_started.json",{"pid":process.pid,"at":s.now(),"mode":mode,"owned_by_supervisor":True})
        start=time.monotonic()
        while process.poll() is None:
            if phase and (directory/"ready.json").exists():reached=True;process.kill();break
            if phase and time.monotonic()-start>=90:process.kill();break
            time.sleep(0.05 if phase else 0.25)
        code=process.wait()
        exit_record={"version":s.VERSION,"at":s.now(),"mode":mode,"exit_code":code,"phase":phase,
            "checkpoint_reached":reached,"killed_by_test_supervisor":bool(phase and code==-9),
            "automatic_restart":False,"automatic_next_window":False,"report_present":(journal/"report.json").exists(),"final_verification":False}
        s.write(directory/"exit_observation.json",exit_record)
    except BaseException as error:
        s.write(directory/"supervisor_abnormal.json",{"at":s.now(),"exception_type":type(error).__name__,
            "child_exit":process.poll() if process else None,"mode":mode,"automatic_restart":False})
        raise RuntimeError("Supervisor interrupted; inspect without restart") from None
    if phase:s.require(reached and code==-9,"Synthetic checkpoint not reached")
    else:s.require(code==0,"Child exited abnormally; inspect, never retry")
    with s.base.prior.offline_only():v=s.summary(s.replay(root,journal))
    return {"launch_directory":str(directory),"exit_observation":exit_record,"replay":v}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("command",choices=["simulate","run","worker"])
    p.add_argument("--directory",type=Path);p.add_argument("--approval",type=Path);p.add_argument("--mode",choices=["live","offline_fixture"])
    p.add_argument("--window",type=int,choices=range(1,10));p.add_argument("--previous",action="append",default=[],type=Path);p.add_argument("--phase",choices=PHASES)
    a=p.parse_args();root=Path(__file__).resolve().parents[1]
    if a.command=="worker":
        if a.directory is None or a.mode is None:p.error("Explicit worker mode and directory required")
        sys.exit(worker(root,a.directory,a.mode,a.approval,a.window,a.previous,a.phase))
    if a.command=="run":
        if a.approval is None or a.directory is not None or a.mode is not None or a.window is not None or a.previous or a.phase:p.error("Only private approval path accepted for live invocation")
        approval=s.approval_file(root,a.approval)
        result=supervise(root,root/"work/s94-launches"/approval["run_id"],mode="live",approval_path=a.approval)
    else:
        if a.directory is None or a.window is None or a.approval is not None or a.mode is not None:p.error("Explicit offline window and fresh directory required")
        result=supervise(root,a.directory,mode="offline_fixture",number=a.window,previous=a.previous,phase=a.phase)
    print(json.dumps(result,separators=(",",":")))


if __name__=="__main__":main()
