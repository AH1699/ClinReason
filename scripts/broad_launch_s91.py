"""Finite child supervisor. No daemon, restart, background service or key preload.

`simulate` is offline only. `run` requires an existing exact owner approval and
the retained rehearsal; it is never exercised with real consent during tests.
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

from scripts import broad_window_s91 as w

PHASES=("reserved_before_connection","after_send_no_response","partial_capture","after_capture","after_settlement")


def worker(root,directory,mode,approval_path=None,phase=None):
    w.require(mode=="offline_fixture" or (approval_path is not None and phase is None),"Live child needs owner approval, no kill hook")
    session=None
    context=w.base.fixture_only() if mode=="offline_fixture" else nullcontext()
    with context:
        try:
            frozen=w.checked_freeze(root)
            approval=w.synthetic_consent(frozen) if mode=="offline_fixture" else w.approval_file(root,approval_path)
            session=w.Session(root,directory,mode=mode,approval=approval)
            session.pulse.start(interval=0.05 if phase else 30)
            def barrier(name):
                if name==phase:
                    w.write(directory.parent/"ready.json",{"phase":name,"simulation_only":True})
                    threading.Event().wait(120)
                    raise RuntimeError("Synthetic supervisor checkpoint timeout")
            while session.step(w.base.fixture_for(session.core) if mode=="offline_fixture" else None,
                checkpoint=barrier if phase else None) is not None:pass
        except BaseException as error:
            # Never serialize exception text, request headers, environment or keys.
            if session is not None and not (directory/"abnormal.json").exists():
                w.write(directory/"abnormal.json",{"exception_type":type(error).__name__,"at":w.base.now(),
                    "pending":session.core.pending["id"] if session.core.pending else None,
                    "new_reserved":session.core.new_attempts,"new_settled":len(session.core.accounts)-469,
                    "resume_allowed":False,"mode":mode})
            return 1
        finally:
            if session is not None:session.pulse.close()
    return 0


def supervise(root,directory,*,mode,approval_path=None,phase=None):
    root=Path(root).resolve(); directory=w.old.prior.previous.safe_directory(root,directory)
    w.require(mode in {"live","offline_fixture"} and not directory.exists(),"Fresh launch directory required")
    w.require(phase is None or (mode=="offline_fixture" and phase in PHASES),"Synthetic kill hook only")
    if mode=="live":
        w.require(approval_path is not None,"No live launch without fresh owner approval")
        approval=w.approval_file(root,approval_path);frozen=w.checked_freeze(root)
        w.validate(frozen,approval,mode,w.base.now());w.require_rehearsal(root,frozen)
        w.require(directory==root/"work/s91-launches"/approval["run_id"],"Wrong approved launch path")
        journal=root/"work/s91-runs"/approval["run_id"]
        w.require(not journal.exists() and not any(p.exists() for p in w.claim_paths(root,journal,approval,mode)),"Run already admitted")
        w.validate(frozen,approval,mode,w.base.now())
    else:
        w.require(approval_path is None,"Fixture supervisor cannot carry paid consent")
        journal=directory/"journal"
    directory.mkdir(mode=0o700,parents=True,exist_ok=False)
    command=[sys.executable,"-u","-m","scripts.broad_launch_s91","worker","--directory",str(journal),"--mode",mode]
    if approval_path is not None:command.extend(["--approval",str(Path(approval_path).absolute())])
    if phase:command.extend(["--phase",phase])
    w.write(directory/"launch.json",{"version":w.VERSION,"at":w.base.now(),"mode":mode,"journal":str(journal),
        "environment_allowlist":["PATH","PYTHONDONTWRITEBYTECODE"],"automatic_restart":False,
        "maximum_new_attempts":120,"between_request_seconds":3600,"checkpoint":phase,
        "executor_survival_proven":False,"parent_does_not_kill_live_inflight_on_time_boundary":True})
    process=None;reached=False
    try:
        process=subprocess.Popen(command,cwd=root,env={"PATH":os.defpath,"PYTHONDONTWRITEBYTECODE":"1"},
            stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        w.write(directory/"child_started.json",{"pid":process.pid,"at":w.base.now(),"mode":mode,"process_owned_by_this_supervisor":True})
        start=time.monotonic()
        while process.poll() is None:
            if phase and (directory/"ready.json").exists():
                reached=True;process.kill();break # Only this just-created synthetic child.
            if phase and time.monotonic()-start>=110:
                process.kill();break
            time.sleep(0.05 if phase else 0.25)
        code=process.wait()
        w.write(directory/"exit_observation.json",{"version":w.VERSION,"at":w.base.now(),"exit_code":code,
            "mode":mode,"checkpoint":phase,"checkpoint_reached":reached,
            "killed_by_test_supervisor":bool(phase and code==-9),"automatic_restart":False,
            "report_present":(journal/"report.json").exists(),"final_verification":False})
    except BaseException as error:
        # An interrupted supervisor is not allowed to restart or kill a live request.
        w.write(directory/"supervisor_abnormal.json",{"at":w.base.now(),"exception_type":type(error).__name__,
            "child_exit":process.poll() if process else None,"mode":mode,"automatic_restart":False})
        raise RuntimeError("Supervisor interrupted; inspect saved status, do not restart") from None
    if phase:w.require(reached and code==-9,"Synthetic checkpoint not reached; retain failed evidence")
    if not phase:w.require(code==0,"Child stopped abnormally; inspect saved status, no retry")
    with w.base.prior.offline_only():value=w.summary(w.replay(root,journal))
    return {"launch_directory":str(directory),"exit_observation":w.read(directory/"exit_observation.json"),"replay":value}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("command",choices=["simulate","run","worker"])
    p.add_argument("--directory",type=Path);p.add_argument("--approval",type=Path)
    p.add_argument("--phase",choices=PHASES);p.add_argument("--mode",choices=["live","offline_fixture"])
    a=p.parse_args();root=Path(__file__).resolve().parents[1]
    if a.command=="worker":
        if a.directory is None or a.mode is None:p.error("Child mode and directory required")
        sys.exit(worker(root,a.directory,a.mode,a.approval,a.phase))
    elif a.command=="simulate":
        if a.directory is None or a.approval is not None or a.mode is not None:p.error("Fresh simulation directory only")
        value=supervise(root,a.directory,mode="offline_fixture",phase=a.phase)
    else:
        if a.approval is None or a.directory is not None or a.phase is not None or a.mode is not None:p.error("Only a fresh owner approval path is allowed")
        approval=w.approval_file(root,a.approval)
        value=supervise(root,root/"work/s91-launches"/approval["run_id"],mode="live",approval_path=a.approval)
    print(json.dumps(value,ensure_ascii=False,separators=(",",":")))


if __name__=="__main__":main()
