"""Price-evidence-only renewal for original S94 window 6.

Historical S94 code, journals, scoring, payload construction and transport are
unchanged. Reuse its writer step and raw replay; replace admission only. This
adapter cannot authorize windows 1-5 or 7-9, retries or a successor window.
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import threading
import time

from scripts import broad_envelope_s94 as s

VERSION = "s94-window6-price-renewal-v1"
FREEZE = "config/broad_envelope_s94r1_frozen_v1.json"
PRICES = "config/broad_price_check_s94r1_2026-11-02.json"
PACKET = "data/audit/s94_window6_decision_packet.json"
READY = "data/audit/s94_window6_renewal_readiness.json"
DEADLINE = "2026-11-03T18:48:19Z"
FILES = ("scripts/broad_envelope_s94r1.py", "scripts/broad_launch_s94r1.py",
         "tests/test_broad_envelope_s94r1.py", PRICES, PACKET,
         "data/audit/s94_window6_expired_admission_2026-11-02.json",
         "data/audit/s94_window5_readout_verification.json")
read, write, require, sha, now = s.read, s.write, s.require, s.sha, s.now


def snapshot(root):
    root = Path(root)
    original = s.checked_freeze(root)
    packet, prices = read(root/PACKET), read(root/PRICES)
    require(sha(original) == packet["protocol_sha256"], "Historical protocol differs")
    require(prices["verified_at"] == "2026-11-02T18:48:19Z"
            and prices["freshness_hours"] == 24, "Exact renewed evidence required")
    require(prices["models"] == original["plan"]["price_evidence"]["models"],
            "Renewal cannot change rates, roster or monitoring policy")
    require(packet["window_number"] == 6 and packet["maximum_new_attempts"] == 60
            and packet["maximum_cumulative_attempts"] == 2186
            and packet["starting_monitoring_usd"] == "26.074684"
            and packet["starting_physical_requests"] == 2126
            and len(packet["previous"]) == 5, "Unexpected original window6 packet")
    spec = original["plan"]["windows"][5]
    require(spec["scope_sha256"] == packet["scope_sha256"]
            and spec["job_ids"] == packet["job_ids"], "Renewal scope/order differs")
    plan = deepcopy(original["plan"])
    plan["price_evidence"] = prices
    return {"version": VERSION, "s94_protocol_sha256": sha(original), "plan": plan,
            "renewal": {"window_number": 6, "latest_expiry": DEADLINE,
                        "previous": packet["previous"],
                        "starting_state_sha256": packet["starting_state_sha256"],
                        "starting_monitoring_usd": packet["starting_monitoring_usd"],
                        "original_scope_sha256": packet["scope_sha256"],
                        "original_absolute_expiry": packet["latest_expiry"],
                        "price_evidence_only": True, "automatic_successor": False},
            "files": {p: s.old.digest((root/p).read_bytes())
                      for p in sorted(set(original["files"]) | {s.FREEZE, *FILES})}}


def checked_freeze(root):
    f = read(Path(root)/FREEZE)
    require(f["version"] == VERSION and sha(f) == sha(snapshot(root)),
            "Renewed admission binding changed")
    return f


def validate(f, approval, mode, at):
    s.validate(f, approval, mode, at)
    renewal = f["renewal"]
    require(approval["window_number"] == 6
            and approval["previous"] == renewal["previous"]
            and approval["starting_state_sha256"] == renewal["starting_state_sha256"]
            and approval["starting_monitoring_usd"] == renewal["starting_monitoring_usd"]
            and approval["scope_sha256"] == renewal["original_scope_sha256"]
            and s.old.stamp(approval["expires_at"]) <= s.old.stamp(DEADLINE),
            "Only original window6 with exact renewed deadline and starting state")


def seed(root, f):
    # Historical journals always replay against their original, expired-now
    # protocol at historical request times. They are never rewritten or rebased.
    source = s.seed_chain(root, f["renewal"]["previous"], "live", s.checked_freeze(root))
    require(s.state_hash(source) == f["renewal"]["starting_state_sha256"]
            and s.usd(source.monitored) == "26.074684"
            and 1116 + source.attempts == 2126, "Verified window5 bank differs")
    return source


def require_readiness(root, f, source=None):
    root = Path(root)
    # Keep the full existing dispatcher/transport/lifecycle evidence gate.
    s.require_readiness(root, s.checked_freeze(root))
    evidence = read(root/READY)
    require(evidence["version"] == VERSION and evidence["protocol_sha256"] == sha(f)
            and evidence["simulation_only"] is True and evidence["live_calls"] == 0
            and evidence["paid_authority"] is False
            and evidence["original_scope_preserved"] is True,
            "Renewal rehearsal evidence required")
    directory = s.old.prior.previous.safe_directory(root, Path(evidence["directory"]))
    require(directory.is_relative_to(root/"work/s94r1-rehearsals"),
            "Retained renewal rehearsal required")
    source = source if source is not None else seed(root, f)
    value, _ = s._replay_one(root, directory, source, f["renewal"]["previous"], f)
    validate(f, read(directory/"manifest.json")["approval"], "offline_fixture",
             read(directory/"manifest.json")["started_at"])
    summary = s.summary(value)
    require(value["report_verified"] and value["incomplete_tail"] is None
            and summary["terminal"] == "declared_window_complete"
            and summary["new_reserved_attempts"] == summary["new_settled_attempts"] == 60
            and summary["cumulative_reserved_attempts"] == 2186
            and value["report"]["ordered_new_job_ids"] == f["plan"]["windows"][5]["job_ids"]
            and summary["live_calls"] == 0 and sha(summary) == evidence["summary_sha256"],
            "Exact window6 rehearsal verification failed")


class Session(s.Session):
    """Only initialization changes; request step, transport and stop logic reuse S94."""
    def __init__(self, root, directory, *, mode, approval, source=None, at=None):
        require(mode in {"live", "offline_fixture"}, "Explicit mode required")
        require(mode != "live" or (source is None and at is None), "No injected live seed/time")
        self.root, self.mode = Path(root).resolve(), mode
        self.freeze = checked_freeze(self.root)
        self.protocol = sha(self.freeze)
        validate(self.freeze, approval, mode, at or now())
        self.directory = s.old.prior.previous.safe_directory(self.root, directory)
        require(not self.directory.exists(), "Fresh output only; no resume")
        if mode == "live":
            require(self.directory == self.root/"work/s94-runs"/approval["run_id"],
                    "Wrong live run path")
        if source is None:
            source = seed(self.root, self.freeze)
        s.bind_start(approval, source, approval["previous"])
        if mode == "live":
            require_readiness(self.root, self.freeze, source)
        self.core = s.Core(source, self.freeze["plan"]["windows"][5])
        self.approval = deepcopy(approval)
        start = at or now()
        validate(self.freeze, approval, mode, start)
        # Same source-scope claim identity as S94, so switching adapters cannot
        # duplicate original window6 even with a fresh run/approval/protocol ID.
        s.consume(self.root, self.directory, approval, mode)
        self.directory.mkdir(mode=0o700, parents=True, exist_ok=False)
        s.old.guard._sync_dir(self.directory.parent)
        (self.directory/"events").mkdir(mode=0o700)
        self.started_at, self.started_mono, self.last_at = start, time.monotonic(), start
        write(self.directory/"manifest.json", {
            "version": s.VERSION, "protocol_sha256": self.protocol, "mode": mode,
            "approval": approval, "started_at": start,
            "sources": self.freeze["plan"]["sources"], "resume_allowed": False})
        self.pins = {**self.freeze["files"], FREEZE: s.old.digest((self.root/FREEZE).read_bytes())}
        self.pulse = s.Pulse(self.directory/"lifecycle", self.core, mode)
        self.pulse.emit("admitted_before_credentials")
        self.lock = threading.Lock()
        self.closed = self.poisoned = False


def replay(root, directory):
    root = Path(root).resolve()
    directory = s.old.prior.previous.safe_directory(root, Path(directory))
    f = checked_freeze(root)
    manifest = read(directory/"manifest.json")
    validate(f, manifest["approval"], manifest["mode"], manifest["started_at"])
    value, _ = s._replay_one(root, directory, seed(root, f), f["renewal"]["previous"], f)
    return value


def rehearse(root, directory):
    root = Path(root).resolve()
    directory = s.old.prior.previous.safe_directory(root, Path(directory))
    require(directory.is_relative_to(root/"work/s94r1-rehearsals"), "Private rehearsal path required")
    with s.base.fixture_only():
        f = checked_freeze(root)
        source = seed(root, f)
        approval = s.fixture_consent(f, 6, source, f["renewal"]["previous"])
        session = Session(root, directory, mode="offline_fixture", approval=approval, source=source)
        while session.step(s.base.fixture_for(session.core)) is not None:
            pass
        value, _ = s._replay_one(root, directory, source, f["renewal"]["previous"], f)
        summary = s.summary(value)
        require(summary["report_verified"] and summary["new_settled_attempts"] == 60
                and summary["terminal"] == "declared_window_complete", "Complete mock window required")
        s.old.prior.read_setting.assert_not_called()
        s.old.prior.tls.assert_not_called()
        return {"version": VERSION, "protocol_sha256": sha(f), "directory": str(directory),
                "simulation_only": True, "live_calls": 0, "paid_authority": False,
                "original_scope_preserved": value["report"]["ordered_new_job_ids"] == f["plan"]["windows"][5]["job_ids"],
                "summary": summary, "summary_sha256": sha(summary),
                "credentials_and_live_transport_blocked": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["snapshot", "rehearse", "replay", "status"])
    parser.add_argument("--directory", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if args.command == "rehearse":
        require(args.directory is not None, "Explicit saved directory required")
        value = rehearse(root, args.directory)
        print(json.dumps(value, ensure_ascii=False, separators=(",", ":")))
        return
    with s.base.prior.offline_only():
        if args.command == "snapshot":
            value = snapshot(root)
        else:
            require(args.directory is not None, "Explicit saved directory required")
            if args.command == "status":
                value = s.status(root, args.directory)
            else:
                value = s.summary(replay(root, args.directory))
    print(json.dumps(value, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
