"""Fresh-approval-only S80 continuation, offline rehearsal and read-only replay."""

import argparse
from copy import copy, deepcopy
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import threading
import time
from uuid import UUID

from scripts import broad_recovery_s80 as recovery

old = recovery.old
read, write = old.read, old.write


def now_string():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def validate_approval(frozen, approval, now=None):
    now = now or datetime.now(timezone.utc)
    flags = {"accept_paid_calls", "accept_public_synthetic_disclosure", "accept_threshold_overrun",
             "accept_bounded_503_retries_and_reserves", "accept_cumulative_attempt_limit_and_missing_jobs",
             "accept_complete_400_quarantine_and_combined_unknown_cap",
             "accept_exploratory_holds_and_failure_policy", "confirm_google_funding_restored",
             "accept_one_historical_402_resubmission_and_reserve",
             "accept_five_judge_rejections_and_two_dependency_skips"}
    fields = flags | {"approval_id", "run_id", "protocol_sha256", "source_tree_sha256", "approved_at",
        "expires_at", "approved_by", "authorization_evidence", "maximum_new_attempts", "stop_threshold_usd",
        "maximum_cumulative_attempts", "historical_402_reserve_usd"}
    if not isinstance(approval, dict) or set(approval) != fields:
        raise ValueError("Fresh explicit continuation approval required")
    checked = old.stamp(frozen["pricing_verified_at"])
    if (any(approval[k] is not True for k in flags)
            or approval["protocol_sha256"] != old.inputs.sha(frozen)
            or approval["source_tree_sha256"] != frozen["source"]["tree_sha256"]
            or type(approval["maximum_new_attempts"]) is not int or approval["maximum_new_attempts"] != 394
            or approval["stop_threshold_usd"] != "35.00"
            or type(approval["maximum_cumulative_attempts"]) is not int or approval["maximum_cumulative_attempts"] != 1116
            or approval["historical_402_reserve_usd"] != "1.00"
            or any(str(UUID(approval[k])) != approval[k] for k in ("approval_id", "run_id"))
            or any(not isinstance(approval[k], str) or not approval[k].strip() for k in ("approved_by", "authorization_evidence"))
            or not timedelta(0) <= now-checked <= timedelta(hours=24)
            or not checked <= old.stamp(approval["approved_at"]) <= now < old.stamp(approval["expires_at"])
            or old.stamp(approval["expires_at"])-old.stamp(approval["approved_at"]) > timedelta(hours=24)):
        raise ValueError("Continuation approval, pricing freshness or scope invalid")


def consent_record(approval):
    return {"version": recovery.VERSION, "approval": approval,
            "consumed_before_credentials_or_network": True, "resume_allowed": False}


def consent_paths(root, approval):
    return [old.prior._private_path(root, prefix+value+".json") for prefix, value in (
        ("work/s80-consumed-approvals/", approval["approval_id"]),
        ("work/s80-source-claims/", approval["source_tree_sha256"]))]


def consume_approval(root, approval):
    # One live descendant of this source, even with a different approval UUID.
    for folder in ("work/s80-consumed-approvals", "work/s80-source-claims"):
        old.prior._private_path(root, folder, directory=True, create=True)
    paths = consent_paths(root, approval)
    if any(p.exists() or subprocess.run(["git", "check-ignore", "-q", "--", str(p)], cwd=root,
                                      capture_output=True).returncode for p in paths):
        raise ValueError("Source already claimed or approval used; no duplicate continuation")
    for path in paths: write(path, consent_record(approval))


def verify_receipts(root, approval):
    if any(p.stat().st_nlink != 1 or read(p) != consent_record(approval) for p in consent_paths(root, approval)):
        raise ValueError("Continuation receipt/source claim changed")


def reservation(core, before, request, mode, at):
    return {**old.reservation(core, before, request, mode, at),
        "cumulative_sequence": len(core.physical)+1, "job_attempt": core.tries[request["row"]["id"]]+1,
        "monitoring_ticks_before": core.monitored, "retry_not_before": core.retry_at}


def settled(core, outcome, result, directory, at):
    return {**old.settled(core, outcome, result, directory), "settled_at": at,
            "known_ticks": core.known_ticks, "reserve_ticks": core.reserve_ticks,
            "cumulative_attempts": len(core.physical), "retry_not_before": core.retry_at}


class Session:
    def __init__(self, root, directory, *, mode, approval=None):
        self.root, self.mode = Path(root).absolute(), mode
        if mode not in {"live", "offline_fixture"}:
            raise ValueError("Explicit continuation mode required")
        if mode == "live" and approval is None:
            raise ValueError("Fresh explicit continuation approval required")
        self.freeze, self.core = recovery.checked_seed(self.root)
        self.protocol = old.inputs.sha(self.freeze)
        self.approval = deepcopy(approval)
        self.directory = old.prior.previous.safe_directory(self.root, directory)
        if self.directory.exists():
            raise ValueError("Fresh output directory required; no resume")
        if mode == "live":
            validate_approval(self.freeze, approval)
            if self.directory != self.root/"work/s80-runs"/approval["run_id"]:
                raise ValueError("Run path must match approval")
            old.prior._private_path(self.root, "work/s80-runs", directory=True, create=True)
            if subprocess.run(["git", "check-ignore", "-q", "--", str(self.directory)], cwd=self.root,
                              capture_output=True).returncode:
                raise ValueError("Live output directory must be ignored")
            consume_approval(self.root, approval)
        elif approval is not None:
            raise ValueError("Offline rehearsal cannot carry paid consent")
        self.pins = {**self.freeze["files"], recovery.FREEZE: old.digest((self.root/recovery.FREEZE).read_bytes())}
        self.directory.mkdir(mode=0o700, exist_ok=False)
        old.guard._sync_dir(self.directory.parent)
        write(self.directory/"manifest.json", {"snapshot": self.freeze, "protocol_sha256": self.protocol,
            "mode": mode, "approval": approval, "source": self.freeze["source"], "resume_allowed": False})
        (self.directory/"events").mkdir(mode=0o700)
        old.guard._sync_dir(self.directory)
        self.lock, self.poisoned, self.closed, self.event = threading.Lock(), False, False, 0
        self.fixture_clock = now_string()

    def step(self, fixture=None):
        with self.lock:
            if self.poisoned:
                raise ValueError("Interrupted writer; fresh assessment required, no resume")
            if self.closed: return None
            if self.mode == "offline_fixture":
                if type(fixture) is not old.Fixture:
                    raise ValueError("Only the built-in simulated transport is allowed")
                fixture.check()
            elif fixture is not None:
                raise ValueError("No injected response in live mode")
            if self.mode == "live" and self.core.retry_at:
                delay = (old.stamp(self.core.retry_at)-datetime.now(timezone.utc)).total_seconds()
                if delay > 0: time.sleep(min(delay, 45))
            self.poisoned = True
            if (any(old.digest(old.pilot.public_path(self.root, p).read_bytes()) != h for p, h in self.pins.items())
                    or recovery.tree_binding(self.root) != self.freeze["source"]):
                raise ValueError("Frozen inputs or source changed before dispatch")
            at = now_string()
            # The fixture advances its logical clock; never waits or uses a network.
            if self.mode == "offline_fixture" and self.core.retry_at:
                at = max(at, self.core.retry_at)
            if self.mode == "offline_fixture": at = max(at, self.fixture_clock)
            before = self.core.index
            request = self.core.prepare_at(at)
            if request is None:
                write(self.directory/"report.json", self.core.report(self.mode))
                self.closed, self.poisoned = True, False
                return None
            if self.mode == "live":
                validate_approval(self.freeze, self.approval, old.stamp(at))
                verify_receipts(self.root, self.approval)
            self.event += 1
            event = self.directory/"events"/f"{self.event:04d}"
            event.mkdir(mode=0o700)
            old.guard._sync_dir(event.parent)
            write(event/"reservation.json", reservation(self.core, before, request, self.mode, at))
            context = request["context"]
            write(event/"payload.json", context["payload"])
            journal = old.capture.CaptureJournal(self.root, event/"transport", 1, self.protocol, self.mode)
            journal.specs = deepcopy(self.core.model_specs)
            def factory(host, *, timeout):
                if host != old.capture.ENDPOINTS[context["provider"]][0] or timeout != journal.policy["socket_timeout_seconds"]:
                    raise ValueError("Unexpected fixture endpoint")
                if fixture.fault == "connect_timeout": raise TimeoutError("Simulated connection failure")
                return old.prior.previous.fake._Connection(fixture)
            credential = None
            try:
                credential = "S80-OFFLINE-FIXTURE" if self.mode == "offline_fixture" else old.prior.read_setting(
                    self.root/".env.local", {"gemini": "GEMINI_API_KEY", "minimax": "MINIMAX_API_KEY"}[context["provider"]], secret=True)
                result = journal.exchange(context["provider"], context["payload"], self.core.decode,
                    credential=credential, connection_factory=factory if self.mode == "offline_fixture" else old.prior.tls)
            finally:
                credential = None
            raw_path = event/"transport/0001.raw.bin"
            raw = raw_path.read_bytes() if raw_path.exists() else b""
            meta = read(event/"transport/0001.capture.json")
            finished = max(at, now_string())
            self.fixture_clock = finished
            outcome = self.core.settle(result, raw, meta, finished, origin="continuation")
            write(event/"result.json", settled(self.core, outcome, result, event/"transport", finished))
            if self.core.terminal:
                write(self.directory/"report.json", self.core.report(self.mode))
                self.closed = True
            self.poisoned = False
            return {"new_attempt": self.event, "cumulative_attempts": len(self.core.physical),
                "outcome": outcome, "terminal": self.core.terminal, "retry_not_before": self.core.retry_at,
                "monitoring_usd": str(recovery.Decimal(self.core.monitored)/recovery.TICKS), "mode": self.mode}


def replay(root, directory):
    root = Path(root).absolute()
    directory = old.prior.previous.safe_directory(root, directory)
    for p in directory.rglob("*"):
        if p.is_symlink() or not (p.is_dir() or p.is_file()) or p.is_file() and p.stat().st_nlink != 1:
            raise ValueError("Linked or nonregular continuation journal")
    if not {"manifest.json", "events"} <= {p.name for p in directory.iterdir()} <= {"manifest.json", "events", "report.json"}:
        raise ValueError("Unexpected journal root")
    m = read(directory/"manifest.json")
    frozen, core = recovery.checked_seed(root)
    protocol = old.inputs.sha(frozen)
    mode, approval = m["mode"], m["approval"]
    if mode not in {"live", "offline_fixture"} or m != {"snapshot": frozen, "protocol_sha256": protocol,
            "mode": mode, "approval": approval, "source": frozen["source"], "resume_allowed": False}:
        raise ValueError("Continuation manifest differs")
    if mode == "live":
        validate_approval(frozen, approval, old.stamp(approval["approved_at"]))
        verify_receipts(root, approval)
        if directory != root/"work/s80-runs"/approval["run_id"]:
            raise ValueError("Live run binding differs")
    elif approval is not None:
        raise ValueError("Fixture with paid consent")
    events = sorted((directory/"events").iterdir())
    if len(events) > 394 or any(not p.is_dir() or p.name != f"{i:04d}" for i, p in enumerate(events, 1)):
        raise ValueError("Invalid continuation event sequence")
    partial, last_time = None, None
    for event in events:
        if partial is not None or core.terminal: raise ValueError("Event after stop or interruption")
        names = {p.name for p in event.iterdir()}
        order = ["reservation.json", "payload.json", "transport", "result.json"]
        if names not in [set(order[:i]) for i in range(5)]: raise ValueError("Orphan event artifact")
        partial = "interrupted_before_reservation"
        if "reservation.json" not in names: continue
        saved = read(event/"reservation.json")
        at = saved["reserved_at"]
        if last_time is not None and old.stamp(at) < last_time: raise ValueError("Time moved backwards")
        if mode == "live": validate_approval(frozen, approval, old.stamp(at))
        before = core.index
        request = core.prepare_at(at)
        if request is None or saved != reservation(core, before, request, mode, at):
            raise ValueError("Continuation reservation differs")
        partial = "interrupted_before_payload"
        if "payload.json" not in names: continue
        if (event/"payload.json").read_bytes() != old.guard._json_bytes(request["context"]["payload"]):
            raise ValueError("Payload differs")
        partial = "interrupted_before_settlement_no_resume"
        if "transport" not in names: continue
        captured = old.prior.reconstruct_capture(core, event/"transport", protocol, mode)
        if captured is None:
            if "result.json" in names: raise ValueError("Result without complete capture")
            continue
        if "result.json" not in names: continue
        saved_result = read(event/"result.json")
        finished = saved_result["settled_at"]
        if old.stamp(finished) < old.stamp(at): raise ValueError("Settlement before reservation")
        result, raw = captured
        outcome = core.settle(result, raw, read(event/"transport/0001.capture.json"), finished, origin="continuation")
        if saved_result != settled(core, outcome, result, event/"transport", finished):
            raise ValueError("Settlement differs from raw reconstruction")
        last_time, partial = old.stamp(finished), None
    report = directory/"report.json"
    if report.exists():
        if partial is not None or not core.terminal and core.prepare_at(now_string()) is not None:
            raise ValueError("Premature terminal report")
        if read(report) != core.report(mode): raise ValueError("Report differs from reconstructed results")
    return {"protocol_sha256": protocol, "events": len(events), "read_only": True, "resume_allowed": False,
            "incomplete_tail": partial, "report_verified": report.exists(), "report": core.report(mode)}


def fixture_for(core):
    clone = copy(core)
    clone.outcomes, clone.contexts, clone.first_payloads = core.outcomes.copy(), core.contexts.copy(), core.first_payloads.copy()
    if clone.prepare_at(max(now_string(), clone.retry_at or "")) is None: return old.Fixture()
    return old.Fixture(old.guard._json_bytes(old.fixture_raw(clone)))


def summary(checked):
    r = checked["report"]
    return {k: checked[k] for k in ("protocol_sha256", "events", "incomplete_tail", "report_verified")} | {
        k: r[k] for k in ("mode", "new_live_calls", "cumulative_attempts", "source_attempts", "terminal",
            "known_estimated_usd", "unknown_charge_reserve_usd", "monitoring_usd", "unknown_cost_attempts",
            "logical_outcomes", "unreached_jobs", "clinical_validation")} | {
        "complete_first_conversations": sum(c["first"]["score"] is not None for c in r["conversations"]),
        "complete_repeat_conversations": sum(c["repeat"]["score"] is not None for c in r["conversations"]),
        "accepted_controls": r["controls"]["accepted_records"], "review_mask_entries": len(r["inherited_review_mask"])}


def rehearse(root, directory):
    """Full durable simulation; forbid credentials and every real socket."""
    from unittest.mock import patch
    import socket
    with patch.object(old.prior, "read_setting", side_effect=AssertionError("No credentials during rehearsal")), \
            patch.object(old.prior, "tls", side_effect=AssertionError("No provider transport during rehearsal")), \
            patch.object(socket, "socket", side_effect=AssertionError("No network during rehearsal")), \
            patch.object(socket, "create_connection", side_effect=AssertionError("No connection during rehearsal")):
        session = Session(root, directory, mode="offline_fixture")
        core = session.core
        banks = {name: deepcopy(getattr(core, name)) for name in ("answers", "judgments", "first_payloads")}
        before = core.report()
        original = read(Path(root)/recovery.SOURCE/"report.json")
        planned = recovery.plan.partition(original, core.cells, core.rows, resubmit_402=True)
        while True:
            progress = session.step(fixture_for(core))
            if progress is None: break
            if session.event % 25 == 0: print(json.dumps(progress), flush=True)
        checked = replay(root, directory)
        preserved = all(all(getattr(core, name)[k] == v for k, v in bank.items()) for name, bank in banks.items())
        after = {c["cell_id"]: c for c in checked["report"]["conversations"]}
        scores_preserved = all(c[stage] == after[c["cell_id"]][stage] for c in before["conversations"]
                              for stage in ("first", "repeat") if c[stage]["score"] is not None)
        jobs = [p["job_id"] for p in core.physical if p["origin"] == "continuation"]
        if (not checked["report_verified"] or not preserved or not scores_preserved
                or jobs != [r["id"] for r in planned["planned_requests"]]
                or checked["events"] != 394 or checked["report"]["unreached_jobs"] != 0):
            raise ValueError("Full rehearsal did not preserve the bank or complete the planned schedule")
        return {"version": recovery.VERSION, "verification": summary(checked),
            "rehearsal_directory": str(Path(directory).absolute().relative_to(Path(root).absolute())),
            "credentials_and_network_blocked": True, "new_paid_calls": 0, "paid_approval_created": False,
            "live_ready_requires_funding_confirmation_and_fresh_approval": True,
            "historical_accepted_jobs_preserved": 715, "historical_scores_preserved": scores_preserved,
            "historical_banks_preserved": preserved, "source_binding_unchanged": True,
            "planned_request_order_matched": True, "new_simulated_requests_by_kind": planned["new_requests_by_kind"],
            "simulated_new_results_are_not_measured_model_results": True,
            "actual_measured_coverage_unchanged": {"complete_first_scores": 163,
                "accepted_controls": 48, "complete_repeat_pairs": 0},
            "actual_known_estimate_usd": session.freeze["initial_known_estimate_usd"],
            "historical_unknown_reserve_usd": "2.00", "continuation_start_reserve_usd": "3.00",
            "proposed_start_monitoring_usd": session.freeze["initial_monitored_usd"],
            "clinical_validation": False, "calibration_finished": False, "s77_adopted": False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=("snapshot", "proposal", "rehearse", "replay", "preflight", "run"))
    p.add_argument("--directory", type=Path)
    p.add_argument("--approval", type=Path)
    args = p.parse_args()
    root = Path(__file__).resolve().parents[1]
    if args.command == "snapshot": value = recovery.snapshot(root)
    elif args.command == "proposal":
        frozen = recovery.checked_freeze(root)
        value = {"protocol_sha256": old.inputs.sha(frozen), "policy": recovery.POLICY,
            "source": frozen["source"], "initial_monitored_usd": frozen["initial_monitored_usd"], "live_authorized": False}
    elif args.command == "replay":
        if args.directory is None: p.error("replay requires --directory")
        value = summary(replay(root, args.directory))
    elif args.command == "rehearse":
        if args.directory is None: p.error("rehearse requires a fresh private directory")
        value = rehearse(root, args.directory)
    else:
        if args.approval is None: p.error("Fresh private human approval is required")
        path = old.prior._private_path(root, str(args.approval.absolute().relative_to(root)))
        if path.parent != root/"work/s80-approvals" or path.stat().st_nlink != 1 or path.stat().st_size > 16384:
            raise ValueError("Regular bounded S80 approval required")
        frozen, approval = recovery.checked_freeze(root), read(path)
        validate_approval(frozen, approval)
        value = {"preflight_passed": True, "protocol_sha256": old.inputs.sha(frozen), "paid_calls_started": False}
        if args.command == "run":
            session = Session(root, root/"work/s80-runs"/approval["run_id"], mode="live", approval=approval)
            try:
                while True:
                    progress = session.step()
                    if progress is None: break
                    print(json.dumps(progress), flush=True)
            except BaseException:
                raise old.guard.AdmissionBlocked("Stopped; inspect saved journal. No retry/resume of interrupted writer.") from None
            value = summary(replay(root, session.directory))
    print(json.dumps(value, ensure_ascii=False, indent=2))


if __name__ == "__main__": main()

