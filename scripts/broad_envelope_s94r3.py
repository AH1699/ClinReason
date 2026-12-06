"""Window8-only admission over the frozen seven-journal mixed-protocol chain.

Reuse the S94 request step, transport, scoring, claims, lifecycle and raw replay.
No historical file is changed. Offline preparation grants zero paid authority.
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import threading
import time

from scripts import broad_envelope_s94r2 as previous

s = previous.s

VERSION = "s94-window8-mixed-source-admission-v1"
FREEZE = "config/broad_envelope_s94r3_frozen_v1.json"
PRICES = previous.PRICES
PACKET = "data/audit/s94_window8_decision_packet.json"
READY = "data/audit/s94_window8_dispatch_readiness_v1.json"
DEADLINE = "2026-11-03T18:48:19Z"
FILES = ("scripts/broad_envelope_s94r3.py", "scripts/broad_launch_s94r3.py",
         "tests/test_broad_envelope_s94r3.py", PACKET, previous.FREEZE, previous.READY,
         "data/audit/s94_window7_readout_verification.json")
read, write, require, sha, now = s.read, s.write, s.require, s.sha, s.now


def snapshot(root):
    root = Path(root)
    parent = previous.checked_freeze(root)
    packet = read(root/PACKET)
    verified = read(root/"data/audit/s94_window7_readout_verification.json")
    require(verified["window7_protocol_sha256"] == sha(parent)
            and verified["terminal_report_verified"] and verified["incomplete_tail"] is None,
            "Verified W7 closeout required")
    for path, digest in verified["artifact_sha256"].items():
        require(s.old.digest((root/path).read_bytes()) == digest, "Audit-bound W7/W8 artifact changed")
    require(packet["window_number"] == 8 and packet["maximum_new_attempts"] == 60
            and packet["maximum_cumulative_attempts"] == 2306
            and packet["starting_monitoring_usd"] == "27.566561"
            and packet["starting_physical_requests"] == 2246
            and len(packet["previous"]) == 7 and packet["conditionally_eligible_in_this_window"] == 54,
             "Exact original W8 proposal required")
    require(parent["plan"]["price_evidence"]["verified_at"] == "2026-11-02T18:48:19Z"
            and packet["latest_expiry"] == DEADLINE, "No evidence extension")
    spec = parent["plan"]["windows"][7]
    require(spec["scope_sha256"] == packet["scope_sha256"] and spec["job_ids"] == packet["job_ids"],
            "Original W8 scope/order changed")
    paths = set(parent["files"]) | set(FILES) | set(verified["artifact_sha256"])
    return {"version": VERSION, "window7_protocol_sha256": sha(parent),
            "s94_protocol_sha256": parent["s94_protocol_sha256"], "plan": deepcopy(parent["plan"]),
            "admission": {"window_number": 8, "latest_expiry": DEADLINE,
                          "previous": packet["previous"],
                          "starting_state_sha256": packet["starting_state_sha256"],
                          "starting_monitoring_usd": packet["starting_monitoring_usd"],
                          "original_scope_sha256": packet["scope_sha256"],
                          "intervening_no_call_skips": packet["intervening_preexcluded_dependency_skips"],
                          "eligible_job_ids": packet["eligible_job_ids"],
                          "known_no_call_skip_ids": [x["id"] for x in packet["blocked_in_this_window"]] + [x["id"] for x in packet["intervening_preexcluded_dependency_skips"]],
                          "price_evidence_extended": False, "automatic_successor": False},
            "files": {p: s.old.digest((root/p).read_bytes()) for p in sorted(paths)}}


def checked_freeze(root):
    f = read(Path(root)/FREEZE)
    require(f["version"] == VERSION and sha(f) == sha(snapshot(root)),
            "Window8 admission binding changed")
    return f


def validate(f, approval, mode, at):
    s.validate(f, approval, mode, at)
    admission = f["admission"]
    require(approval["window_number"] == 8
            and approval["previous"] == admission["previous"]
            and approval["starting_state_sha256"] == admission["starting_state_sha256"]
            and approval["starting_monitoring_usd"] == admission["starting_monitoring_usd"]
            and approval["scope_sha256"] == admission["original_scope_sha256"]
            and s.old.stamp(approval["expires_at"]) <= s.old.stamp(DEADLINE),
            "Only original window8 with exact deadline and mixed-source starting state")


def seed(root, f):
    root = Path(root).resolve()
    parent = previous.checked_freeze(root)
    chain = f["admission"]["previous"]
    require(chain[:6] == parent["admission"]["previous"] and len(chain) == 7,
            "Exact mixed-protocol predecessor chain required")
    source = previous.seed(root, parent)
    entry = chain[6]
    directory = s.old.prior.previous.safe_directory(root, Path(entry["directory"]))
    require(directory == root/"work/s94-runs"/entry["run_id"] and entry["window_number"] == 7,
            "Exact W7 source required")
    value, source = s._replay_one(root, directory, source, chain[:6], parent)
    require(s.chain_entry(root, directory, value) == entry and value["report_verified"]
            and value["incomplete_tail"] is None and not value["journal_open_or_incomplete"]
            and value["report"]["terminal"] == "declared_window_complete"
            and value["report"]["declared_window_traversed"], "Closed W7 mixed-source replay required")
    require(s.state_hash(source) == f["admission"]["starting_state_sha256"]
            and s.usd(source.monitored) == "27.566561" and s.usd(source.known) == "22.566561"
            and s.usd(source.reserve) == "5.000000" and 1116+source.attempts == 2246
            and source.pending is None, "Exact W7 ending bank required")
    return source


def require_readiness(root, f, source=None):
    root = Path(root)
    # Keep the full existing dispatcher/transport/lifecycle evidence gate.
    s.require_readiness(root, s.checked_freeze(root))
    evidence = read(root/READY)
    require(evidence["version"] == VERSION and evidence["protocol_sha256"] == sha(f)
            and evidence["simulation_only"] is True and evidence["live_calls"] == 0
            and evidence["paid_authority"] is False
            and evidence["original_scope_preserved"] is True
            and evidence["eligible_order_preserved"] is True,
            "Window8 rehearsal evidence required")
    directory = s.old.prior.previous.safe_directory(root, Path(evidence["directory"]))
    require(directory.is_relative_to(root/"work/s94r3-rehearsals"),
            "Retained window8 rehearsal required")
    source = source if source is not None else seed(root, f)
    value, checked_core = s._replay_one(root, directory, source, f["admission"]["previous"], f)
    validate(f, read(directory/"manifest.json")["approval"], "offline_fixture",
             read(directory/"manifest.json")["started_at"])
    summary = s.summary(value)
    require(value["report_verified"] and value["incomplete_tail"] is None
            and summary["terminal"] == "declared_window_complete"
            and summary["new_reserved_attempts"] == summary["new_settled_attempts"] == 54
            and summary["cumulative_reserved_attempts"] == 2300
            and value["report"]["ordered_new_job_ids"] == f["admission"]["eligible_job_ids"]
            and summary["live_calls"] == 0 and sha(summary) == evidence["summary_sha256"]
            and evidence["known_no_call_skips_verified"] is True
            and evidence["all54_repeat_payloads_match_source"] is True,
            "Exact window8 rehearsal verification failed")
    expected = set(f["admission"]["known_no_call_skip_ids"])
    require({rid for rid, x in value["report"]["new_outcomes"].items() if x["status"] == "skipped"} == expected
            and len(expected) == 6, "Known logical skip differs")
    by_id = {row["id"]: row for row in checked_core.rows}
    require(set(evidence["source_repeat_payload_sha256"]) == set(f["admission"]["eligible_job_ids"]), "Payload census differs")
    for rid in f["admission"]["eligible_job_ids"]:
        body = checked_core.first_payloads[rid]
        require(body == source.first_payloads[by_id[rid]["repeat_of"]]
                and s.old.digest(body) == evidence["source_repeat_payload_sha256"][rid], "Rehearsal payload binding differs")
    require(evidence["source_state_sha256"] == s.state_hash(source), "Rehearsal source state differs")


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
        self.core = s.Core(source, self.freeze["plan"]["windows"][7])
        self.approval = deepcopy(approval)
        start = at or now()
        validate(self.freeze, approval, mode, start)
        # Same source-scope claim identity as S94, so switching adapters cannot
        # duplicate original window8 even with a fresh run/approval/protocol ID.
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
    value, _ = s._replay_one(root, directory, seed(root, f), f["admission"]["previous"], f)
    return value


def rehearse(root, directory):
    root = Path(root).resolve()
    directory = s.old.prior.previous.safe_directory(root, Path(directory))
    require(directory.is_relative_to(root/"work/s94r3-rehearsals"), "Private rehearsal path required")
    with s.base.fixture_only():
        f = checked_freeze(root)
        source = seed(root, f)
        approval = s.fixture_consent(f, 8, source, f["admission"]["previous"])
        session = Session(root, directory, mode="offline_fixture", approval=approval, source=source)
        while session.step(s.base.fixture_for(session.core)) is not None:
            pass
        value, _ = s._replay_one(root, directory, source, f["admission"]["previous"], f)
        summary = s.summary(value)
        require(summary["report_verified"] and summary["new_settled_attempts"] == 54
                and summary["terminal"] == "declared_window_complete", "Complete mock window required")
        expected = set(f["admission"]["known_no_call_skip_ids"])
        skipped = {rid for rid, outcome in value["report"]["new_outcomes"].items()
                   if outcome["status"] == "skipped"}
        require(skipped == expected and len(skipped) == 6
                and sum(x["status"] == "accepted" for x in value["report"]["new_outcomes"].values()) == 54,
                "Exact no-call skip and logical conservation required")
        by_id = {row["id"]: row for row in session.core.rows}
        payloads = {}
        for rid in f["admission"]["eligible_job_ids"]:
            row = by_id[rid]
            require("repeat_of" in row and session.core.first_payloads[rid] == source.first_payloads[row["repeat_of"]],
                    "W8 repeat payload differs from saved first payload")
            payloads[rid] = s.old.digest(session.core.first_payloads[rid])
        session.core.preserved()
        s.old.prior.read_setting.assert_not_called()
        s.old.prior.tls.assert_not_called()
        return {"version": VERSION, "protocol_sha256": sha(f), "directory": str(directory),
                "simulation_only": True, "live_calls": 0, "paid_authority": False,
                "original_scope_preserved": session.core.allowed == f["plan"]["windows"][7]["job_ids"],
                "eligible_order_preserved": value["report"]["ordered_new_job_ids"] == f["admission"]["eligible_job_ids"],
                "summary": summary, "summary_sha256": sha(summary),
                "credentials_and_live_transport_blocked": True,
                "known_no_call_skips_verified": True, "skipped_ids": sorted(skipped),
                "all54_repeat_payloads_match_source": True,
                "source_repeat_payload_sha256": payloads,
                "source_state_sha256": s.state_hash(source),
                "prior_results_and_missingness_preserved": True}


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

