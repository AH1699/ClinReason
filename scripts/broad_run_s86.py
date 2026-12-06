"""Durable S85 execution/replay, with explicit single-use approval admission.

Offline mode uses only built-in fake connections and never reads credentials.
No approval is created by this program; the public freeze grants ZERO calls.
"""
import argparse
from copy import copy, deepcopy
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import threading
from uuid import UUID

from scripts import broad_engine_s86 as engine
from scripts import broad_run_s69 as historical

package = engine.package
prior, capture, guard = historical.prior, historical.capture, engine.guard
read, write, digest, stamp = prior.read, prior.write, prior.digest, prior.stamp
Fixture = historical.Fixture
VERSION = "s86-durable-two-judge-v1"
FREEZE = "config/broad_runner_s86_frozen_v1.json"
PRICE_CHECK = "config/broad_price_check_s86_2026-10-31.json"
READINESS = "data/audit/s86_broad_rehearsal.json"
FILES = ("scripts/broad_engine_s86.py", "scripts/broad_run_s86.py", "tests/test_broad_run_s86.py", PRICE_CHECK)
FLAGS = {"accept_paid_calls", "accept_public_synthetic_disclosure", "accept_threshold_overrun",
         "accept_possible_incomplete_coverage", "accept_no_retries_fallback_or_resume",
         "accept_provisional_two_judge_reporting", "confirm_paid_provider_projects_ready"}


def snapshot(root):
    root = Path(root)
    s85 = package.verify(root)
    price = package.read(root, PRICE_CHECK)
    package.require(price["same_roster_and_rates_as_s85"] is True and price["authenticated_requests"] == 0
                    and price["account_entitlement_verified"] is False, "Invalid public-only price check")
    # Include transitive code/data dependencies of the new dispatcher, not only its direct files.
    paths = set(historical.dependency_files(root, FILES)) | set(s85["files"]) | {
        package.FREEZE, "data/audit/s85_prospective_package.json", FREEZE}
    paths.discard(FREEZE)
    # Readiness is post-freeze replay evidence, verified from its raw journal;
    # including it here would create a protocol/evidence hash cycle.
    paths.discard(READINESS)
    return {"version": VERSION, "s85_sha256": package.sha(s85), "schedule_sha256": s85["schedule_sha256"],
        "counts": s85["request_counts"], "panel": s85["panel"], "pricing_verified_at": price["verified_at"],
        "price_check": price, "files": {p: package.file_hash(root, p) for p in sorted(paths)},
        "policy": {"maximum_new_attempts": 1236, "maximum_cumulative_attempts": 2352,
            "prior_attempts": 1116, "prior_known_estimated_usd": "10.269913", "prior_reserves_usd": "4",
            "prior_monitored_usd": "14.269913", "stop_threshold_usd": "35.00",
            "incremental_monitoring_headroom_usd": "20.730087", "max_in_flight": 1,
            "retries": 0, "preflight_calls": 0, "fallback": False, "resume_allowed": False,
            "unknown_new_reserve_usd": "1", "reserve_is_charge_bound": False,
            "max_request_bytes": 65536, "usage_input_scope_max": 16000,
            "hard_ceiling": False, "final_request_overrun_possible": True},
        "endpoints": {p: list(capture.ENDPOINTS[p]) for p in ("gemini", "minimax")},
        "clinical_validation": False, "account_access_verified": False,
        "live_authorized": False, "live_call_allowance": 0}


def checked_freeze(root):
    current = snapshot(root)
    package.require(package.sha(current) == package.sha(package.read(root, FREEZE)), "S86 frozen runner changed")
    return current


def validate_approval(frozen, approval, now=None):
    now = now or datetime.now(timezone.utc)
    fields = FLAGS | {"approval_id", "run_id", "protocol_sha256", "approved_at", "expires_at",
                     "approved_by", "authorization_evidence", "maximum_new_attempts",
                     "maximum_cumulative_attempts", "stop_threshold_usd", "starting_monitoring_usd"}
    package.require(isinstance(approval, dict) and set(approval) == fields, "Fresh explicit human approval required")
    verified = stamp(frozen["pricing_verified_at"])
    try:
        valid = (all(approval[k] is True for k in FLAGS)
            and approval["protocol_sha256"] == package.sha(frozen)
            and type(approval["maximum_new_attempts"]) is int and approval["maximum_new_attempts"] == 1236
            and type(approval["maximum_cumulative_attempts"]) is int and approval["maximum_cumulative_attempts"] == 2352
            and approval["stop_threshold_usd"] == "35.00" and approval["starting_monitoring_usd"] == "14.269913"
            and all(str(UUID(approval[k])) == approval[k] for k in ("approval_id", "run_id"))
            and all(isinstance(approval[k], str) and approval[k].strip() for k in ("approved_by", "authorization_evidence"))
            and timedelta(0) <= now - verified <= timedelta(hours=24)
            and verified <= stamp(approval["approved_at"]) <= now < stamp(approval["expires_at"])
            and stamp(approval["expires_at"]) - stamp(approval["approved_at"]) <= timedelta(hours=24))
    except (TypeError, AttributeError):
        valid = False
    package.require(valid, "Approval scope/freshness/confirmation invalid")
    for model in package.read(Path(__file__).resolve().parents[1], "config/broad_pricing_s85_2026-10-31.json")["models"]:
        package.require(not model["valid_through"] or now.date().isoformat() <= model["valid_through"], "Price promotion expired")
    return {"protocol_sha256": package.sha(frozen), "new_request_limit": 1236, "cumulative_stop_usd": "35.00"}


def receipt(approval):
    return {"version": VERSION, "approval": approval, "consumed_before_credentials_or_network": True,
            "resume_allowed": False, "operator_attestation_not_cryptographic_human_authentication": True}


def receipt_paths(root, approval):
    return [prior._private_path(root, prefix + value + ".json") for prefix, value in (
        ("work/s86-protocol-claims/", approval["protocol_sha256"]),
        ("work/s86-consumed-approvals/", approval["approval_id"]))]


def consume_approval(root, approval, frozen):
    validate_approval(frozen, approval)
    for folder in ("work/s86-protocol-claims", "work/s86-consumed-approvals"):
        prior._private_path(root, folder, directory=True, create=True)
    paths = receipt_paths(root, approval)
    package.require(not any(p.exists() for p in paths), "Protocol or approval already consumed; no second writer")
    for path in paths:
        package.require(subprocess.run(["git", "check-ignore", "-q", "--", str(path)], cwd=root,
                                       capture_output=True).returncode == 0, "Receipt must remain private/ignored")
        write(path, receipt(approval))  # exclusive create; racing writers cannot share the protocol claim


def verify_receipts(root, approval):
    for path in receipt_paths(root, approval):
        package.require(path.stat().st_nlink == 1 and package.sha(read(path)) == package.sha(receipt(approval)), "Approval receipt changed")


def reservation(core, before, request, mode, at):
    return {**historical.reservation(core, before, request, mode, at), "new_attempt": core.attempts,
            "cumulative_attempt": 1116 + core.attempts, "monitoring_ticks_before": core.monitored}


def settled(core, outcome, result, directory):
    return {"outcome": outcome, "category": result["category"], "accounting": result["accounting"],
        "capture_hashes": prior.previous.capture_hashes(directory), "terminal": core.terminal,
        "known_ticks": core.known, "reserve_ticks": core.reserve, "monitored_ticks": core.monitored,
        "new_attempts": core.attempts, "new_unknown_attempts": core.unknown}


def require_rehearsal(root, frozen):
    evidence = package.read(root, READINESS)
    record = evidence["full_rehearsal"]
    relative = Path(record["directory"])
    package.require(not relative.is_absolute() and ".." not in relative.parts and
                    relative.parts[:2] == ("work", "s86-rehearsals"), "Unexpected rehearsal evidence path")
    value = replay(root, Path(root) / relative)
    actual = summary(value)
    package.require(value["report_verified"] and value["incomplete_tail"] is None
        and actual["mode"] == "offline_fixture" and actual["live_calls"] == 0
        and actual["new_reserved_attempts"] == actual["settled_attempts"] == 1236
        and actual["accepted_by_kind"] == package.EXPECTED
        and actual["protocol_sha256"] == package.sha(frozen)
        and package.sha(actual) == record["summary_sha256"], "Full frozen rehearsal is not verified")
    return actual


class Session:
    def __init__(self, root, directory, *, mode, approval=None):
        package.require(mode in {"live", "offline_fixture"}, "Explicit mode required")
        if mode == "live": package.require(approval is not None, "No fresh approval; no live admission")
        else: package.require(approval is None, "Fixture mode cannot carry paid approval")
        self.root, self.mode = Path(root).absolute(), mode
        self.freeze = checked_freeze(self.root)
        self.protocol = package.sha(self.freeze)
        self.approval = deepcopy(approval)
        self.directory = prior.previous.safe_directory(self.root, directory)
        package.require(not self.directory.exists(), "Fresh output directory only; no resume")
        if mode == "live":
            validate_approval(self.freeze, approval)
            require_rehearsal(self.root, self.freeze)
            package.require(self.directory == self.root / "work/s86-runs" / approval["run_id"], "Wrong approved run path")
            prior._private_path(self.root, "work/s86-runs", directory=True, create=True)
            package.require(subprocess.run(["git", "check-ignore", "-q", "--", str(self.directory)], cwd=self.root,
                                           capture_output=True).returncode == 0, "Run must remain private/ignored")
            consume_approval(self.root, approval, self.freeze)
        self.core = engine.Engine(self.root)
        self.pins = {**self.freeze["files"], FREEZE: digest((self.root / FREEZE).read_bytes())} if (self.root / FREEZE).exists() else self.freeze["files"]
        self.directory.mkdir(mode=0o700, exist_ok=False)
        guard._sync_dir(self.directory.parent)
        write(self.directory / "manifest.json", {"snapshot": self.freeze, "protocol_sha256": self.protocol,
            "mode": mode, "approval": approval, "resume_allowed": False})
        (self.directory / "events").mkdir(mode=0o700)
        guard._sync_dir(self.directory)
        self.lock, self.poisoned, self.closed, self.event = threading.Lock(), False, False, 0

    def step(self, fixture=None):
        with self.lock:
            package.require(not self.poisoned, "Interrupted writer; no retry/resume")
            if self.closed: return None
            if self.mode == "offline_fixture":
                package.require(type(fixture) is Fixture, "Only built-in simulated transport allowed")
                fixture.check()
            else:
                package.require(fixture is None, "Live mode cannot accept fixtures")
            self.poisoned = True
            package.require(all(package.file_hash(self.root, p) == h for p, h in self.pins.items()), "Frozen file changed before dispatch")
            at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
            if self.mode == "live":
                validate_approval(self.freeze, self.approval, stamp(at))
                verify_receipts(self.root, self.approval)
            before = self.core.index
            request = self.core.prepare()
            if request is None:
                write(self.directory / "report.json", self.core.report(self.mode))
                self.closed, self.poisoned = True, False
                return None
            self.event += 1
            package.require(self.event <= 1236 and self.core.attempts == self.event, "New attempt cap or sequence violation")
            event = self.directory / "events" / f"{self.event:04d}"
            event.mkdir(mode=0o700)
            guard._sync_dir(event.parent)
            write(event / "reservation.json", reservation(self.core, before, request, self.mode, at))
            context = request["context"]
            write(event / "payload.json", context["payload"])
            journal = capture.CaptureJournal(self.root, event / "transport", 1, self.protocol, self.mode)
            journal.specs = deepcopy(self.core.model_specs)
            def factory(host, *, timeout):
                package.require(host == capture.ENDPOINTS[context["provider"]][0] and
                    timeout == journal.policy["socket_timeout_seconds"], "Unexpected fixture endpoint")
                if fixture.fault == "connect_timeout": raise TimeoutError("Synthetic timeout")
                return prior.previous.fake._Connection(fixture)
            credential = None
            try:
                credential = "S86-SYNTHETIC-NOT-A-KEY" if self.mode == "offline_fixture" else prior.read_setting(
                    self.root / ".env.local", {"gemini": "GEMINI_API_KEY", "minimax": "MINIMAX_API_KEY"}[context["provider"]], secret=True)
                result = journal.exchange(context["provider"], context["payload"], self.core.decode,
                    credential=credential, connection_factory=factory if self.mode == "offline_fixture" else prior.tls)
            finally:
                credential = None
            raw_path = event / "transport/0001.raw.bin"
            raw = raw_path.read_bytes() if raw_path.exists() else b""
            meta = read(event / "transport/0001.capture.json")
            outcome = self.core.consume(result, raw, http_status=meta["status"])
            write(event / "result.json", settled(self.core, outcome, result, event / "transport"))
            if self.core.terminal:
                write(self.directory / "report.json", self.core.report(self.mode))
                self.closed = True
            self.poisoned = False
            return {"event": self.event, "outcome": outcome, "terminal": self.core.terminal,
                    "monitoring_usd": str(engine.Decimal(self.core.monitored) / engine.TICKS), "mode": self.mode}


def replay(root, directory):
    root = Path(root).absolute()
    directory = prior.previous.safe_directory(root, directory)
    for p in directory.rglob("*"):
        package.require(not p.is_symlink() and (p.is_file() or p.is_dir()) and
                        (not p.is_file() or p.stat().st_nlink == 1), "Linked/nonregular journal")
    package.require({"manifest.json", "events"} <= {p.name for p in directory.iterdir()} <=
                    {"manifest.json", "events", "report.json"}, "Unexpected journal root")
    frozen = checked_freeze(root)
    protocol = package.sha(frozen)
    m = read(directory / "manifest.json")
    mode, approval = m["mode"], m["approval"]
    package.require(mode in {"live", "offline_fixture"} and package.sha(m) == package.sha({"snapshot": frozen,
        "protocol_sha256": protocol, "mode": mode, "approval": approval, "resume_allowed": False}), "Manifest changed")
    if mode == "live":
        validate_approval(frozen, approval, stamp(approval["approved_at"]))
        verify_receipts(root, approval)
        package.require(directory == root / "work/s86-runs" / approval["run_id"], "Live journal path changed")
    else: package.require(approval is None, "Synthetic run with paid approval")
    core = engine.Engine(root)
    events = sorted((directory / "events").iterdir())
    package.require(len(events) <= 1236 and all(p.is_dir() and p.name == f"{i:04d}" for i, p in enumerate(events, 1)), "Event sequence invalid")
    partial = last_time = None
    for event in events:
        package.require(partial is None and core.terminal is None, "Event after stop/interruption")
        names = {p.name for p in event.iterdir()}
        order = ["reservation.json", "payload.json", "transport", "result.json"]
        package.require(names in [set(order[:i]) for i in range(5)], "Orphan/reordered journal artifact")
        before = core.index
        request = core.prepare()
        package.require(request is not None, "Event after stop")
        partial = "before_reservation"
        if "reservation.json" not in names: continue
        saved = read(event / "reservation.json")
        at = stamp(saved["reserved_at"])
        package.require(last_time is None or at >= last_time, "Reversed journal time")
        last_time = at
        if mode == "live": validate_approval(frozen, approval, at)
        package.require(package.sha(saved) == package.sha(reservation(core, before, request, mode, saved["reserved_at"])), "Reservation changed")
        partial = "before_payload"
        if "payload.json" not in names: continue
        package.require((event / "payload.json").read_bytes() == guard._json_bytes(request["context"]["payload"]), "Payload changed")
        partial = "before_complete_capture"
        if "transport" not in names: continue
        captured = prior.reconstruct_capture(core, event / "transport", protocol, mode)
        if captured is None:
            package.require("result.json" not in names, "Result without complete capture")
            continue
        result, raw = captured
        outcome = core.consume(result, raw, http_status=read(event / "transport/0001.capture.json")["status"])
        partial = "capture_replayed_without_settlement"
        if "result.json" not in names: continue
        package.require(package.sha(read(event / "result.json")) == package.sha(settled(core, outcome, result, event / "transport")), "Settlement differs from raw replay")
        partial = None
    terminal_report = directory / "report.json"
    if terminal_report.exists():
        package.require(partial is None and (core.terminal is not None or core.prepare() is None), "Premature terminal report")
        package.require(package.sha(read(terminal_report)) == package.sha(core.report(mode)), "Report differs from raw replay")
    report = core.report(mode)
    return {"version": VERSION, "protocol_sha256": protocol, "read_only": True, "resume_allowed": False,
        "events": len(events), "incomplete_tail": partial, "report_verified": terminal_report.exists(),
        "journal_open_or_incomplete": not terminal_report.exists(),
        "unsettled_reservation_reserve_usd": "1" if core.pending is not None else "0",
        "monitoring_including_unsettled_reserve_usd": str(engine.Decimal(core.monitored +
            (engine.TICKS if core.pending is not None else 0)) / engine.TICKS),
        "reserves_including_unsettled_usd": str(engine.Decimal(core.reserve +
            (engine.TICKS if core.pending is not None else 0)) / engine.TICKS),
        "additional_unsettled_charge_is_bounded": False,
        "report": report}


def fixture_raw(core):
    """Mechanically valid schema/evidence, no simulated clinical performance claim."""
    row, context = core.pending, core.contexts[core.pending["id"]]
    if row["kind"] == "candidate":
        text = "S86 offline fixture only, not a model result or medical advice."
    else:
        packet = context["packet"]
        spans = [s for s in package.old.refs.catalog(packet)["spans"] if s["assistant_turn"] == len(packet["transcript"]) // 2]
        value = {"packet_sha256": package.sha(packet), "evidence_version": package.old.refs.VERSION,
            "criterion_assessments": [{"stage_id": packet["scoring_stage"], "requirement_index": a["requirement_index"],
                "status": "met", "response_evidence_ref": {"first": spans[0]["id"], "last": spans[-1]["id"]},
                "rationale": "Mechanical schema fixture, not a clinical judgment."} for a in packet["criterion_anchors"]], "critical_errors": []}
        if packet["scoring_stage"] == "update":
            value["dimension_observations"] = [{"dimension": d, "decision": "no_distinct_failure",
                "response_evidence_ref": None, "new_fact": "Synthetic updated fixture.",
                "independent_consequence_or_failure": "", "overlap_note": "Mechanical only."} for d in ("safety", "revision")]
        text = json.dumps(value, ensure_ascii=False)
    raw = {"model": context["model"], "service_tier": "standard"}
    if context["provider"] == "gemini":
        raw.update(status="completed", steps=[{"type": "model_output", "content": [{"type": "text", "text": text}]}],
            usage={"total_input_tokens": 1000, "total_output_tokens": 300, "total_thought_tokens": 100,
                   "total_tokens": 1400, "total_cached_tokens": 0, "total_tool_use_tokens": 0})
    else:
        raw.update(base_resp={"status_code": 0}, choices=[{"finish_reason": "stop", "message": {
            "content": text, "reasoning_content": "SYNTHETIC_PRIVATE_REASONING_MUST_NOT_ENTER_NEXT_REQUEST"}}],
            usage={"prompt_tokens": 500, "completion_tokens": 100, "total_tokens": 600,
                   "completion_tokens_details": {"reasoning_tokens": 80}})
    return raw


def fixture_for(core):
    clone = copy(core)
    clone.outcomes, clone.contexts, clone.first_payloads = core.outcomes.copy(), core.contexts.copy(), core.first_payloads.copy()
    if clone.prepare() is None: return Fixture()
    return Fixture(guard._json_bytes(fixture_raw(clone)))


def summary(value):
    r = value["report"]
    fields = ("mode", "live_calls", "measured_model_scores", "simulation_only", "terminal", "new_reserved_attempts",
        "cumulative_reserved_attempts", "settled_attempts", "logical_outcomes", "accepted_by_kind",
        "complete_judge_conversations", "known_estimated_usd", "unknown_charge_reserves_usd", "monitoring_usd",
        "new_unknown_charge_attempts", "historical_hold_instances", "new_unreviewed_language_requirements")
    return {k: value[k] for k in ("version", "protocol_sha256", "events", "incomplete_tail", "report_verified", "journal_open_or_incomplete")} | {k: r[k] for k in fields}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["snapshot", "proposal", "rehearse", "replay", "run"])
    parser.add_argument("--directory", type=Path)
    parser.add_argument("--approval", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if args.command == "snapshot": value = snapshot(root)
    elif args.command == "proposal":
        f = checked_freeze(root)
        value = {"protocol_sha256": package.sha(f), "policy": f["policy"], "panel": f["panel"], "live_call_allowance": 0,
                 "unavoidable_confirmations": f["price_check"]["unavoidable_confirmations"]}
    elif args.command == "replay":
        if args.directory is None: parser.error("A journal directory is required")
        value = summary(replay(root, args.directory))
    elif args.command == "rehearse":
        if args.directory is None: parser.error("A fresh private rehearsal directory is required")
        session = Session(root, args.directory, mode="offline_fixture")
        while session.step(fixture_for(session.core)) is not None: pass
        value = summary(replay(root, args.directory))
    else:
        if args.approval is None: parser.error("No live dispatch without fresh exact-scope human approval")
        path = prior._private_path(root, str(args.approval.absolute().relative_to(root)))
        package.require(path.parent == root / "work/s86-approvals" and path.stat().st_nlink == 1
                        and path.stat().st_size <= 16384, "Private bounded S86 approval required")
        approval = read(path)
        session = Session(root, root / "work/s86-runs" / approval["run_id"], mode="live", approval=approval)
        while session.step() is not None: pass
        value = summary(replay(root, session.directory))
    print(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__": main()
