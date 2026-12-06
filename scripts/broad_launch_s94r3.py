"""One original S94 window8 child; no paid authority from offline readiness. No retry, resume, fallback or successor."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

from scripts import broad_envelope_s94r3 as r

s = r.s


def worker(root, directory, approval_path):
    session = None
    try:
        approval = s.approval_file(root, approval_path)
        session = r.Session(root, directory, mode="live", approval=approval)
        session.pulse.start(interval=30)
        while session.step() is not None:
            pass
    except BaseException as error:
        if session is not None and not (directory/"abnormal.json").exists():
            s.write(directory/"abnormal.json", {
                "at": s.now(), "exception_type": type(error).__name__, "mode": "live",
                "pending": session.core.pending["id"] if session.core.pending else None,
                "new_reserved": session.core.new_attempts,
                "new_settled": len(session.core.accounts)-session.core.origin_accounts,
                "resume_allowed": False})
        return 1
    finally:
        if session is not None:
            session.pulse.close()
    return 0


def supervise(root, approval_path):
    root = Path(root).resolve()
    approval = s.approval_file(root, approval_path)
    f = r.checked_freeze(root)
    r.validate(f, approval, "live", s.now())
    directory = root/"work/s94-launches"/approval["run_id"]
    journal = root/"work/s94-runs"/approval["run_id"]
    s.old.prior.previous.safe_directory(root, directory)
    s.require(not directory.exists() and not journal.exists()
              and not any(p.exists() for p in s.claim_paths(root, journal, approval, "live")),
              "Window8 already launched or consumed; no retry")
    with s.base.prior.offline_only():
        source = r.seed(root, f)
        s.bind_start(approval, source, approval["previous"])
        r.require_readiness(root, f, source)
    r.validate(f, approval, "live", s.now())
    directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    command = [sys.executable, "-u", "-m", "scripts.broad_launch_s94r3", "worker",
               "--approval", str(Path(approval_path).absolute()), "--directory", str(journal)]
    s.write(directory/"launch.json", {
        "version": r.VERSION, "at": s.now(), "mode": "live", "journal": str(journal),
        "environment_allowlist": ["PATH", "PYTHONDONTWRITEBYTECODE"],
        "automatic_restart": False, "automatic_next_window": False,
        "executor_survival_proven": False, "phase": None,
        "parent_does_not_kill_live_inflight_at_hour": True})
    process = None
    try:
        process = subprocess.Popen(command, cwd=root,
            env={"PATH": os.defpath, "PYTHONDONTWRITEBYTECODE": "1"},
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        s.write(directory/"child_started.json", {
            "pid": process.pid, "at": s.now(), "mode": "live", "owned_by_supervisor": True})
        code = process.wait()
        record = {"version": r.VERSION, "at": s.now(), "mode": "live", "exit_code": code,
                  "phase": None, "checkpoint_reached": False, "killed_by_test_supervisor": False,
                  "automatic_restart": False, "automatic_next_window": False,
                  "report_present": (journal/"report.json").exists(), "final_verification": False}
        s.write(directory/"exit_observation.json", record)
    except BaseException as error:
        s.write(directory/"supervisor_abnormal.json", {
            "at": s.now(), "exception_type": type(error).__name__,
            "child_exit": process.poll() if process else None, "mode": "live", "automatic_restart": False})
        raise RuntimeError("Supervisor interrupted; inspect without restart") from None
    s.require(code == 0, "Child exited abnormally; inspect, never retry")
    with s.base.prior.offline_only():
        summary = s.summary(r.replay(root, journal))
    return {"launch_directory": str(directory), "exit_observation": record, "replay": summary}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["run", "worker"])
    parser.add_argument("--approval", type=Path, required=True)
    parser.add_argument("--directory", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if args.command == "worker":
        if args.directory is None:
            parser.error("Explicit journal required")
        sys.exit(worker(root, args.directory, args.approval))
    if args.directory is not None:
        parser.error("Only owner approval selects the live journal")
    print(json.dumps(supervise(root, args.approval), separators=(",", ":")))


if __name__ == "__main__":
    main()

