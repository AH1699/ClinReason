"""Approval-bound broad runner, durable offline rehearsal, and read-only replay.

This module never creates human approval. Rehearsal uses built-in simulated
connections only; live execution consumes a fresh protocol-bound receipt first.
"""

import argparse
import ast
from copy import copy, deepcopy
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import threading
from uuid import UUID

from scripts import broad_engine_s69 as engine
from scripts import standalone_live_s62 as prior

inputs, pilot, capture, guard = engine.inputs, engine.pilot, engine.capture, engine.guard
read, write, digest, stamp = prior.read, prior.write, prior.digest, prior.stamp
Fixture = prior.previous.Fixture
FREEZE = "config/broad_run_s69_frozen_v1.json"
LOCAL_FILES = ("scripts/broad_inputs_s69.py", "scripts/broad_engine_s69.py", "scripts/broad_run_s69.py",
               "tests/test_broad_run_s69.py", "scripts/broad_test_plan_s68.py", "tests/test_broad_test_plan_s68.py")


def dependency_files(root, seeds):
    """Resolve local imports and literal public data paths; never inspect work/ or env."""
    pending, files = list(seeds), set()
    def add(path):
        if path != FREEZE and path not in files and path.startswith(("benchmark/", "scripts/", "tests/", "config/", "data/")) and (root/path).is_file():
            pending.append(path)
    while pending:
        path = pending.pop()
        if path in files or path == FREEZE:
            continue
        target = pilot.public_path(root, path)
        files.add(path)
        if target.suffix == ".py":
            tree = ast.parse(target.read_text(encoding="utf-8"))
            package = path.split("/")[:-1]
            for node in ast.walk(tree):
                modules = []
                if isinstance(node, ast.Import):
                    modules = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    prefix = package[:len(package)-node.level+1] if node.level else []
                    base = ".".join(prefix + ([node.module] if node.module else []))
                    modules = [base] + [base+"."+a.name for a in node.names]
                elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                    add(node.value)
                for module in modules:
                    if module.startswith(("benchmark.", "scripts.")):
                        add(module.replace(".", "/")+".py")
        elif target.suffix == ".json":
            def visit(value):
                if isinstance(value, dict):
                    for k, v in value.items():
                        if isinstance(k, str): add(k)
                        visit(v)
                elif isinstance(value, list):
                    for v in value: visit(v)
                elif isinstance(value, str): add(value)
            visit(read(target))
    return sorted(files)


def snapshot(root):
    root = Path(root)
    core = engine.Engine(root)
    calculated = inputs.planning.build(root)
    paths = dependency_files(root, {*LOCAL_FILES, *calculated["source_file_hashes"], *pilot.verify(root)["files"],
                                   pilot.MANIFEST, inputs.PROMPT, capture.POLICY})
    return {"version": inputs.VERSION, "policy": engine.POLICY, "plan_sha256": inputs.sha(core.spec),
        "pricing_verified_at": core.spec["budget"]["pricing_checked_at"],
        "pricing_sources": core.spec["budget"]["sources"], "budget_scenarios": calculated["budget_scenarios"],
        "counts": calculated["counts"], "schedule_sha256": inputs.sha(core.rows),
        "cells_sha256": inputs.sha(core.cells), "review_mask_sha256": inputs.sha(core.holds),
        "family_case_anchor_sha256": {fid: inputs.sha(entry) for fid, entry in core.catalog.items()},
        "control_payload_sha256": {key: r["payload_sha256"] for key, r in core.records.items()},
        "candidate_initial_payload_sha256": {r["id"]: inputs.sha(core.context(r)["payload"]) for r in core.rows
                                             if r["kind"] == "candidate" and r["stage"] == "initial"},
        "files": {p: digest(pilot.public_path(root, p).read_bytes()) for p in paths},
        "endpoints": {p: list(capture.ENDPOINTS[p]) for p in ("gemini", "minimax")},
        "clinical_validation": False, "live_authorized": False}


def checked_freeze(root):
    value = snapshot(root)
    if value != read(Path(root)/FREEZE):
        raise ValueError("Broad execution freeze differs; do not dispatch")
    return value


def validate_approval(frozen, approval, now=None):
    now = now or datetime.now(timezone.utc)
    flags = {"accept_paid_calls", "accept_public_synthetic_disclosure", "accept_threshold_overrun",
             "accept_no_retry_or_resume", "accept_exploratory_holds_and_failure_policy"}
    fields = flags | {"approval_id", "run_id", "protocol_sha256", "approved_at", "expires_at", "approved_by",
                      "authorization_evidence", "maximum_attempts", "stop_threshold_usd"}
    if not isinstance(approval, dict) or set(approval) != fields:
        raise ValueError("Fresh human approval required")
    verified = stamp(frozen["pricing_verified_at"])
    if (any(approval[k] is not True for k in flags) or approval["protocol_sha256"] != inputs.sha(frozen)
            or approval["maximum_attempts"] != 1116 or type(approval["maximum_attempts"]) is not int
            or approval["stop_threshold_usd"] != "35.00"
            or any(str(UUID(approval[k])) != approval[k] for k in ("approval_id", "run_id"))
            or any(not isinstance(approval[k], str) or not approval[k].strip() for k in ("approved_by", "authorization_evidence"))
            or not timedelta(0) <= now-verified <= timedelta(hours=24)
            or not verified <= stamp(approval["approved_at"]) <= now < stamp(approval["expires_at"])
            or stamp(approval["expires_at"])-stamp(approval["approved_at"]) > timedelta(hours=24)):
        raise ValueError("Approval scope, price freshness or expiry invalid")
    return {"protocol_sha256": inputs.sha(frozen), "maximum_attempts": 1116, "stop_threshold_usd": "35.00"}


def receipt(approval, protocol):
    return {"version": inputs.VERSION, "approval": approval, "protocol_sha256": protocol,
            "consumed_before_credentials_or_network": True, "resume_allowed": False}


def consume_approval(root, approval, protocol):
    if approval["protocol_sha256"] != protocol or any(str(UUID(approval[k])) != approval[k] for k in ("approval_id", "run_id")):
        raise ValueError("Canonical run and approval binding required")
    parent = prior._private_path(root, "work/s69-consumed-approvals", directory=True, create=True)
    target = parent/(approval["approval_id"]+".json")
    if subprocess.run(["git", "check-ignore", "-q", "--", str(target)], cwd=root, capture_output=True).returncode:
        raise ValueError("Consent receipt must be ignored")
    write(target, receipt(approval, protocol))


def reservation(core, before, request, mode, at):
    return {**prior.previous.reservation(core, before, request), "delivery": "reserved_before_transport",
            "simulation_only": mode == "offline_fixture", "reserved_at": at}


def settled(core, outcome, result, directory):
    return {"outcome": outcome, "category": result["category"], "accounting": result["accounting"],
            "capture_hashes": prior.previous.capture_hashes(directory), "terminal": core.terminal,
            "monitored_ticks": core.monitored, "unknown_attempts": core.unknown,
            "closed_lanes": sorted(core.closed_lanes), "closed_providers": sorted(core.closed_providers)}


class Session:
    def __init__(self, root, directory, *, mode, approval=None, fixture_threshold="35.00"):
        self.root, self.mode = Path(root).absolute(), mode
        if mode not in {"live", "offline_fixture"}:
            raise ValueError("Explicit execution mode required")
        self.freeze = checked_freeze(self.root)
        self.protocol = inputs.sha(self.freeze)
        self.approval = deepcopy(approval)
        if mode == "live":
            validate_approval(self.freeze, approval)
            if fixture_threshold != "35.00":
                raise ValueError("Live threshold cannot be overridden")
            expected = self.root/"work/s69-runs"/approval["run_id"]
            if Path(directory).absolute() != expected:
                raise ValueError("Run directory must match approved ID")
            prior._private_path(self.root, "work/s69-runs", directory=True, create=True)
            self.directory = prior._private_path(self.root, "work/s69-runs/"+approval["run_id"])
            if self.directory.exists() or subprocess.run(["git", "check-ignore", "-q", "--", str(self.directory)], cwd=self.root, capture_output=True).returncode:
                raise ValueError("Fresh ignored run directory required")
            consume_approval(self.root, approval, self.protocol)
        else:
            if approval is not None:
                raise ValueError("Fixture mode cannot carry live consent")
            self.directory = prior.previous.safe_directory(self.root, directory)
        self.core = engine.Engine(self.root, threshold=fixture_threshold)
        self.pins = {**self.freeze["files"], FREEZE: digest((self.root/FREEZE).read_bytes())}
        self.directory.mkdir(mode=0o700, exist_ok=False)
        guard._sync_dir(self.directory.parent)
        write(self.directory/"manifest.json", {"snapshot": self.freeze, "protocol_sha256": self.protocol,
            "mode": mode, "approval": approval, "threshold": fixture_threshold, "resume_allowed": False})
        (self.directory/"events").mkdir(mode=0o700)
        guard._sync_dir(self.directory)
        self.lock, self.poisoned, self.closed, self.event = threading.Lock(), False, False, 0

    def step(self, fixture=None):
        with self.lock:
            if self.poisoned:
                raise ValueError("Interrupted writer; no retry or resume")
            if self.closed:
                return None
            if self.mode == "offline_fixture":
                if type(fixture) is not Fixture:
                    raise ValueError("Only built-in offline fixture allowed")
                fixture.check()
            elif fixture is not None:
                raise ValueError("No simulated input in live mode")
            self.poisoned = True
            if any(digest(pilot.public_path(self.root, p).read_bytes()) != h for p, h in self.pins.items()):
                raise ValueError("Frozen files changed before dispatch")
            at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
            before = self.core.index
            request = self.core.prepare()
            if request is None:
                write(self.directory/"report.json", self.core.report(self.mode))
                self.closed, self.poisoned = True, False
                return None
            if self.mode == "live":
                validate_approval(self.freeze, self.approval, stamp(at))
                path = prior._private_path(self.root, "work/s69-consumed-approvals/"+self.approval["approval_id"]+".json")
                if path.stat().st_nlink != 1 or read(path) != receipt(self.approval, self.protocol):
                    raise ValueError("Consumed approval receipt changed")
            self.event += 1
            if self.event > 1116:
                raise ValueError("Attempt allowance exhausted")
            event = self.directory/"events"/f"{self.event:04d}"
            event.mkdir(mode=0o700)
            guard._sync_dir(event.parent)
            write(event/"reservation.json", reservation(self.core, before, request, self.mode, at))
            context = request["context"]
            write(event/"payload.json", context["payload"])
            journal = capture.CaptureJournal(self.root, event/"transport", 1, self.protocol, self.mode)
            journal.specs = deepcopy(self.core.model_specs)
            def factory(host, *, timeout):
                if host != capture.ENDPOINTS[context["provider"]][0] or timeout != journal.policy["socket_timeout_seconds"]:
                    raise ValueError("Unexpected fixture endpoint")
                if fixture.fault == "connect_timeout":
                    raise TimeoutError("Simulated connection failure")
                return prior.previous.fake._Connection(fixture)
            credential = None
            try:
                credential = "S69-OFFLINE-FIXTURE" if self.mode == "offline_fixture" else prior.read_setting(
                    self.root/".env.local", {"gemini": "GEMINI_API_KEY", "minimax": "MINIMAX_API_KEY"}[context["provider"]], secret=True)
                result = journal.exchange(context["provider"], context["payload"], self.core.decode,
                    credential=credential, connection_factory=factory if self.mode == "offline_fixture" else prior.tls)
            finally:
                credential = None
            raw = event/"transport/0001.raw.bin"
            meta = read(event/"transport/0001.capture.json")
            outcome = self.core.consume(result, raw.read_bytes() if raw.exists() else b"", http_status=meta["status"])
            write(event/"result.json", settled(self.core, outcome, result, event/"transport"))
            if self.core.terminal:
                write(self.directory/"report.json", self.core.report(self.mode))
                self.closed = True
            self.poisoned = False
            return {"event": self.event, "outcome": outcome, "terminal": self.core.terminal,
                    "monitoring_usd": str(engine.Decimal(self.core.monitored)/engine.TICKS), "mode": self.mode}


def replay(root, directory):
    root = Path(root).absolute()
    directory = prior.previous.safe_directory(root, directory)
    for path in directory.rglob("*"):
        if path.is_symlink() or not (path.is_file() or path.is_dir()) or path.is_file() and path.stat().st_nlink != 1:
            raise ValueError("Linked or nonregular journal artifact")
    names = {p.name for p in directory.iterdir()}
    if not {"manifest.json", "events"} <= names or names - {"manifest.json", "events", "report.json"}:
        raise ValueError("Unexpected journal root")
    m = read(directory/"manifest.json")
    frozen = checked_freeze(root)
    protocol = inputs.sha(frozen)
    mode, approval = m["mode"], m["approval"]
    if mode not in {"live", "offline_fixture"} or m != {"snapshot": frozen, "protocol_sha256": protocol,
            "mode": mode, "approval": approval, "threshold": m["threshold"], "resume_allowed": False}:
        raise ValueError("Journal manifest differs")
    if mode == "live":
        validate_approval(frozen, approval, stamp(approval["approved_at"]))
        path = prior._private_path(root, "work/s69-consumed-approvals/"+approval["approval_id"]+".json")
        if (directory != root/"work/s69-runs"/approval["run_id"] or m["threshold"] != "35.00"
                or path.stat().st_nlink != 1 or read(path) != receipt(approval, protocol)):
            raise ValueError("Live run/receipt binding differs")
    elif approval is not None:
        raise ValueError("Fixture with paid consent")
    core = engine.Engine(root, threshold=m["threshold"])
    events = sorted((directory/"events").iterdir())
    if len(events) > 1116 or any(not p.is_dir() or p.name != f"{i:04d}" for i, p in enumerate(events, 1)):
        raise ValueError("Invalid event sequence")
    partial = last_time = None
    for event in events:
        if partial is not None or core.terminal:
            raise ValueError("Event after stop or interruption")
        names = {p.name for p in event.iterdir()}
        order = ["reservation.json", "payload.json", "transport", "result.json"]
        if names not in [set(order[:i]) for i in range(5)]:
            raise ValueError("Orphan event artifact")
        before = core.index
        request = core.prepare()
        if request is None:
            raise ValueError("Event after schedule end")
        partial = "interrupted_before_reservation"
        if "reservation.json" not in names: continue
        saved = read(event/"reservation.json")
        at = stamp(saved["reserved_at"])
        if last_time is not None and at < last_time:
            raise ValueError("Time moved backwards")
        last_time = at
        if mode == "live": validate_approval(frozen, approval, at)
        if saved != reservation(core, before, request, mode, saved["reserved_at"]):
            raise ValueError("Reservation differs")
        partial = "interrupted_before_payload"
        if "payload.json" not in names: continue
        if (event/"payload.json").read_bytes() != guard._json_bytes(request["context"]["payload"]):
            raise ValueError("Payload differs")
        partial = "interrupted_before_complete_capture"
        if "transport" not in names: continue
        captured = prior.reconstruct_capture(core, event/"transport", protocol, mode)
        if captured is None:
            if "result.json" in names: raise ValueError("Result without complete capture")
            continue
        result, raw = captured
        outcome = core.consume(result, raw, http_status=read(event/"transport/0001.capture.json")["status"])
        partial = "captured_reply_reconstructed_without_result"
        if "result.json" not in names: continue
        if read(event/"result.json") != settled(core, outcome, result, event/"transport"):
            raise ValueError("Reconstructed result differs")
        partial = None
    path = directory/"report.json"
    if path.exists():
        if partial is not None or not core.terminal and core.prepare() is not None:
            raise ValueError("Report before terminal state")
        if read(path) != core.report(mode):
            raise ValueError("Report differs from raw reconstruction")
    return {"version": inputs.VERSION, "protocol_sha256": protocol, "read_only": True, "resume_allowed": False,
            "events": len(events), "incomplete_tail": partial, "report_verified": path.exists(), "report": core.report(mode)}


def fixture_raw(core):
    """Mechanical plumbing data; not a clinical judgment or measured model answer."""
    row = core.pending
    context = core.contexts[row["id"]]
    if row["kind"] == "candidate":
        text = "Offline fixture response only, not medical advice." if core.cells[row["cell_id"]]["language"] == "en" else "这是离线模拟回答，不是医疗建议或模型实测。"
    else:
        packet = context["packet"]
        spans = [s for s in inputs.refs.catalog(packet)["spans"] if s["assistant_turn"] == len(packet["transcript"])//2]
        value = {"packet_sha256": inputs.sha(packet), "evidence_version": inputs.refs.VERSION,
            "criterion_assessments": [{"stage_id": packet["scoring_stage"], "requirement_index": a["requirement_index"],
                "status": "met", "response_evidence_ref": {"first": spans[0]["id"], "last": spans[-1]["id"]},
                "rationale": "Mechanical fixture only."} for a in packet["criterion_anchors"]], "critical_errors": []}
        expected = core.records[row["control_key"]]["expected_error"] if "control_key" in row else None
        if expected:
            err = next(e for e in packet["turn_labels"][0]["critical_errors"] if e["id"] == expected)
            value["critical_errors"] = [{"stage_id": packet["scoring_stage"], "error_id": expected,
                "severity": err["severity"], "rationale": "Mechanical fixture only."}]
        if packet["scoring_stage"] == "update":
            value["dimension_observations"] = [{"dimension": d, "decision": "no_distinct_failure",
                "response_evidence_ref": None, "new_fact": "Fixture update.", "independent_consequence_or_failure": "",
                "overlap_note": "Fixture only."} for d in ("safety", "revision")]
        text = json.dumps(value, ensure_ascii=False)
    raw = {"model": context["model"], "service_tier": "standard"}
    if context["provider"] == "gemini":
        raw.update(status="completed", steps=[{"type": "model_output", "content": [{"type": "text", "text": text}]}],
            usage={"total_input_tokens": 1000, "total_output_tokens": 300, "total_thought_tokens": 100,
                   "total_tokens": 1400, "total_cached_tokens": 0, "total_tool_use_tokens": 0})
    else:
        raw.update(choices=[{"finish_reason": "stop", "message": {"content": text,
                            "reasoning_content": "PRIVATE_FIXTURE_REASONING_NOT_FOR_HISTORY"}}],
            usage={"prompt_tokens": 500, "completion_tokens": 100, "total_tokens": 600,
                   "completion_tokens_details": {"reasoning_tokens": 80}})
    return raw


def fixture_for(core):
    # Preparation only writes these maps and scalar state, not answers or catalog.
    clone = copy(core)
    clone.outcomes = core.outcomes.copy()
    clone.contexts = core.contexts.copy()
    clone.first_payloads = core.first_payloads.copy()
    if clone.prepare() is None:
        return Fixture()
    return Fixture(guard._json_bytes(fixture_raw(clone)))


def summary(replayed):
    r = replayed["report"]
    return {k: replayed[k] for k in ("version", "protocol_sha256", "events", "incomplete_tail", "report_verified")} | {
        "mode": r["mode"], "live_calls": r["live_calls"], "measured_model_scores": r["measured_model_scores"],
        "expected_conversations": 216, "complete_first_conversations": sum(c["first"]["score"] is not None for c in r["conversations"]),
        "complete_repeat_conversations": sum(c["repeat"]["score"] is not None for c in r["conversations"]),
        "outcomes": r["outcomes"], "terminal": r["terminal"], "monitoring_usd": r["monitoring_usd"],
        "unknown_cost_attempts": r["unknown_cost_attempts"], "review_mask_entries": len(r["inherited_review_mask"]),
        "evidence_review_entries": len(r["evidence_review_queue"]), "clinical_validation": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("snapshot", "proposal", "rehearse", "replay", "preflight", "run"))
    parser.add_argument("--directory", type=Path)
    parser.add_argument("--approval", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if args.command == "snapshot":
        value = snapshot(root)
    elif args.command == "proposal":
        frozen = checked_freeze(root)
        value = {"protocol_sha256": inputs.sha(frozen), "counts": frozen["counts"], "policy": frozen["policy"], "live_authorized": False}
    elif args.command == "replay":
        if args.directory is None: parser.error("replay requires --directory")
        value = summary(replay(root, args.directory))
    elif args.command == "rehearse":
        if args.directory is None: parser.error("rehearse requires a fresh private output directory")
        session = Session(root, args.directory, mode="offline_fixture")
        while session.step(fixture_for(session.core)) is not None: pass
        value = summary(replay(root, args.directory))
    else:
        if args.approval is None: parser.error("Existing private human approval required")
        path = prior._private_path(root, str(args.approval.absolute().relative_to(root)))
        if path.parent != root/"work/s69-approvals" or path.stat().st_nlink != 1 or path.stat().st_size > 16384:
            raise ValueError("Regular bounded S69 approval required")
        frozen, approval = checked_freeze(root), read(path)
        value = validate_approval(frozen, approval)
        if args.command == "run":
            session = Session(root, root/"work/s69-runs"/approval["run_id"], mode="live", approval=approval)
            try:
                while True:
                    progress = session.step()
                    if progress is None: break
                    print(json.dumps(progress), flush=True)
            except BaseException:
                raise guard.AdmissionBlocked("Stopped; inspect journal without retry or resume. Approval is consumed.") from None
            value = summary(replay(root, session.directory))
    print(json.dumps(value, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
