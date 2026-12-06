"""Finite synthetic child kill tests. No daemon, paid writer, secrets, or network.

The supervisor kills only the child it just created, after a named synthetic
checkpoint. It writes an exit observation separately from the child's journal.
It cannot restart that child. These tests do not prove multi-hour app survival.
"""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import threading
import time

from scripts import broad_recovery_s90 as s

PHASES = ("reserved_before_connection", "after_send_no_response", "partial_capture", "after_capture", "after_settlement")


def child(root, directory, phase):
    s.require(phase in PHASES, "Named synthetic checkpoint required")
    with s.fixture_only():
        source, saved = s.seed(root)
        session = s.Session(root, directory / "journal", mode="offline_fixture", limit=120, source=source, saved=saved)
        session.pulse.start(interval=0.05)
        def barrier(name):
            if name == phase:
                s.write(directory / "ready.json", {"phase": name, "simulation_only": True, "live_calls": 0})
                threading.Event().wait(60)
                raise RuntimeError("Synthetic kill supervisor did not arrive")
        try: session.step(s.fixture_for(session.core), checkpoint=barrier)
        finally: session.pulse.close()
    raise RuntimeError("Expected synthetic kill checkpoint not reached")


def supervise(root, directory, phase):
    root, directory = Path(root).resolve(), Path(directory).absolute()
    s.require(phase in PHASES and not directory.exists(), "Fresh synthetic child directory required")
    directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    # Do not inherit or inspect the caller's environment/keys. No credentials are
    # required; Python and all project dependencies here are local/stdlib.
    command = [sys.executable, "-u", "-m", "scripts.broad_lifecycle_s90", "child", "--directory", str(directory), "--phase", phase]
    s.write(directory / "launch.json", {"phase": phase, "at": s.now(), "simulation_only": True,
        "environment_allowlist": ["PATH", "PYTHONDONTWRITEBYTECODE"], "automatic_restart": False})
    process = subprocess.Popen(command, cwd=root, env={"PATH": os.defpath, "PYTHONDONTWRITEBYTECODE": "1"},
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    reached = False; started = time.monotonic()
    try:
        while time.monotonic() - started < 50:
            if (directory / "ready.json").exists():
                reached = True; break
            if process.poll() is not None: break
            time.sleep(0.05)
        if process.poll() is None: process.kill()  # Exact owned synthetic PID only.
        output, error = process.communicate(timeout=5)
    finally:
        if process.poll() is None:
            process.kill(); process.wait(timeout=5)
    observation = {"phase": phase, "checkpoint_reached": reached, "exit_code": process.returncode,
        "killed_by_test_supervisor": reached and process.returncode == -9, "simulation_only": True, "live_calls": 0,
        "stdout_sha256": s.old.digest(output), "stderr_sha256": s.old.digest(error),
        "captured_stdout_bytes": len(output), "captured_stderr_bytes": len(error),
        "at": s.now(), "automatic_restart": False, "parent_survival_after_executor_death_proven": False}
    s.write(directory / "exit_observation.json", observation)
    s.require(reached and process.returncode == -9, "Synthetic child failed before intended kill; inspect local exit evidence")
    with s.prior.offline_only():
        result = s.summary(s.replay(root, directory / "journal"))
    s.require(not result["report_verified"] and result["live_calls"] == 0, "Killed mock cannot certify completion")
    return {"exit_observation": observation, "replay": result, "ready": s.read(directory / "ready.json")}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=["child", "supervise"])
    p.add_argument("--directory", type=Path, required=True); p.add_argument("--phase", choices=PHASES, required=True)
    args = p.parse_args(); root = Path(__file__).resolve().parents[1]
    if args.command == "child": child(root, args.directory, args.phase)
    else:
        import json
        print(json.dumps(supervise(root, args.directory, args.phase), separators=(",", ":")))


if __name__ == "__main__": main()
