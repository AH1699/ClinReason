"""Prospective one-shot process observation; no retry or recovery authority.

Does not inspect or modify a project ledger. Never use this to restart a consumed
run. A receipt describes process behavior only, not provider delivery or billing.
SIGKILL, power loss or host loss can leave a start/heartbeat without an exit.
Command arguments and environment values are deliberately not recorded.
"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import signal
import subprocess
import time


def utc():
    return datetime.now(timezone.utc).isoformat()


def observe(command, receipt, *, heartbeat_seconds=5):
    if not command or heartbeat_seconds <= 0:
        raise ValueError('Explicit command and positive heartbeat required')
    # Exclusive creation prevents this observer from overwriting old evidence.
    fd = os.open(Path(receipt), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    child = None
    previous = {}
    started = time.monotonic()
    with os.fdopen(fd, 'w', encoding='utf-8') as stream:
        def record(event, **fields):
            stream.write(json.dumps({'version': 1, 'event': event, 'at': utc(),
                'elapsed_seconds': round(time.monotonic()-started, 6),
                'observability_only': True, **fields})+'\n')
            stream.flush()
            os.fsync(stream.fileno())

        def forward(signum, frame):
            record('observer_signal', signal=signum)
            if child is not None and child.poll() is None:
                child.send_signal(signum)

        record('observer_started', observer_pid=os.getpid(), automatic_restart=False)
        try:
            for sig in (signal.SIGTERM, signal.SIGINT):
                previous[sig] = signal.signal(sig, forward)
            child = subprocess.Popen(command)
            record('child_started', child_pid=child.pid)
            while True:
                try:
                    code = child.wait(timeout=heartbeat_seconds)
                    break
                except subprocess.TimeoutExpired:
                    record('child_observed_alive', child_pid=child.pid)
            signum = -code if code < 0 else None
            record('child_exited', child_pid=child.pid, returncode=code,
                   signal=signum, signal_name=signal.Signals(signum).name if signum else None)
            return code
        except BaseException as exc:
            # Exception class only: command/credential-bearing error strings omitted.
            record('observer_error', exception_type=type(exc).__name__,
                   child_state='unknown' if child is not None else 'not_started')
            raise
        finally:
            for sig, handler in previous.items():
                signal.signal(sig, handler)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--receipt', required=True, help='New local JSONL diagnostic receipt')
    parser.add_argument('command', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ['--'] else args.command
    if not command:
        parser.error('Explicit command required after --; no implicit run or restart')
    code = observe(command, args.receipt)
    raise SystemExit(code if code >= 0 else 128-code)


if __name__ == '__main__':
    main()
