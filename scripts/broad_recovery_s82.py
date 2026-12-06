"""Fresh owner-funded continuation of the exact single-402 S81 stop.

No historical edit, counter reset, successful-result regeneration or cap increase.
"""
from collections import Counter
from copy import deepcopy
from pathlib import Path

from scripts import broad_continue_s80 as previous

old = previous.old
prior = previous.recovery
Decimal, TICKS = prior.Decimal, prior.TICKS
VERSION = "s82-broad-funded-continuation-v1"
FREEZE = "config/broad_recovery_s82_frozen_v1.json"
SOURCE = "work/s80-runs/d1ee9cab-151e-4cd1-886d-6f0a80c6bc8e"
FAILED_JOB = prior.FAILED_JOB
EVIDENCE = "data/audit/s82_broad_continuation_rehearsal.json"
FILES = ("scripts/broad_recovery_s82.py", "scripts/broad_continue_s82.py", "tests/test_broad_recovery_s82.py")
POLICY = {**deepcopy(prior.POLICY), "maximum_new_attempts": 393,
    "historical_source_attempts": 723, "historical_unknown_cost_attempts": 4,
    "inherited_credit_402_resubmissions": 1, "new_named_credit_402_resubmissions": 1,
    "original_schedule_order_unchanged": True, "unreached_if_all_new_requests_accepted": 1}


class Core(prior.Core):
    def prepare_at(self, at):
        if sum(p["origin"] == "continuation" for p in self.physical) >= 393:
            if self.in_flight: raise ValueError("A physical request is already in flight")
            self.terminal = self.terminal or "cumulative_attempt_limit"
            return None
        return super().prepare_at(at)

    def report(self, mode="offline_fixture"):
        value = super().report(mode)
        value.update(version=VERSION, policy=deepcopy(POLICY))
        return value


def tree_binding(root):
    root = Path(root).absolute()
    directory = old.prior.previous.safe_directory(root, root/SOURCE)
    hashes = {}
    for p in sorted(directory.rglob("*")):
        if p.is_symlink() or not (p.is_file() or p.is_dir()) or p.is_file() and p.stat().st_nlink != 1:
            raise ValueError("Linked/nonregular source artifact")
        if p.is_file(): hashes[str(p.relative_to(directory))] = old.digest(p.read_bytes())
    approval = old.read(directory/"manifest.json")["approval"]
    previous.verify_receipts(root, approval)
    return {"run_id": directory.name, "tree_sha256": old.inputs.sha(hashes), "file_count": len(hashes),
        "receipt_and_claim_sha256": [old.digest(p.read_bytes()) for p in previous.consent_paths(root, approval)],
        "ancestor": prior.tree_binding(root)}


def verified_parent(root):
    """Replay the exact one-event closed child atop the verified S80 seed."""
    root = Path(root).absolute(); directory = root/SOURCE
    before = tree_binding(root)
    frozen, core = prior.checked_seed(root)
    protocol = old.inputs.sha(frozen)
    m = old.read(directory/"manifest.json"); approval = m["approval"]
    previous.validate_approval(frozen, approval, old.stamp(approval["approved_at"]))
    if (m != {"snapshot": frozen, "protocol_sha256": protocol, "mode": "live", "approval": approval,
            "source": frozen["source"], "resume_allowed": False}
            or directory != root/"work/s80-runs"/approval["run_id"]
            or {p.name for p in directory.iterdir()} != {"manifest.json", "events", "report.json"}
            or [p.name for p in sorted((directory/"events").iterdir())] != ["0001"]):
        raise ValueError("Exact closed S81 manifest and single event required")
    event = directory/"events/0001"
    if {p.name for p in event.iterdir()} != {"reservation.json", "payload.json", "transport", "result.json"}:
        raise ValueError("Incomplete or unexpected S81 event")
    saved = old.read(event/"reservation.json"); at = saved["reserved_at"]
    previous.validate_approval(frozen, approval, old.stamp(at))
    index = core.index; request = core.prepare_at(at)
    if (request is None or saved != previous.reservation(core, index, request, "live", at)
            or (event/"payload.json").read_bytes() != old.guard._json_bytes(request["context"]["payload"])):
        raise ValueError("S81 reservation or exact request bytes changed")
    result, raw = old.prior.reconstruct_capture(core, event/"transport", protocol, "live")
    meta = old.read(event/"transport/0001.capture.json")
    settled = old.read(event/"result.json"); finished = settled["settled_at"]
    if old.stamp(finished) < old.stamp(at): raise ValueError("Settlement before reservation")
    outcome = core.settle(result, raw, meta, finished, origin="continuation")
    report = core.report("live")
    if (settled != previous.settled(core, outcome, result, event/"transport", finished)
            or old.read(directory/"report.json") != report):
        raise ValueError("S81 settlement/report differs from raw replay")
    body = old.capture.strict_json(raw)
    if (meta["status"] != 402 or meta["body_eof"] is not True or meta["delivery"] != "response_received"
            or meta["bytes_saved"] != 289 or not isinstance(body, list) or len(body) != 1
            or body[0]["error"]["code"] != 402 or "prepayment credits are depleted" not in body[0]["error"]["message"]
            or (event/"payload.json").read_bytes() != (root/prior.SOURCE/"events/0564/payload.json").read_bytes()
            or raw != (root/prior.SOURCE/"events/0564/transport/0001.raw.bin").read_bytes()):
        raise ValueError("Only the exact complete historical credit failure is eligible")
    if before != tree_binding(root): raise ValueError("Source changed while checking")
    return core, {"protocol_sha256": protocol, "report": report, "report_verified": True,
                  "events": 1, "incomplete_tail": None}, before


def adopt(core):
    if (core.terminal != "unknown_delivery_or_cost" or core.pending is not None or core.in_flight
            or core.retry_at is not None or len(core.physical) != 723 or core.unknown != 4
            or core.unknown_400 != 1 or core.unknown_503 != 1 or core.reserve_ticks != 3*TICKS
            or core.closed_lanes or core.closed_providers or core.physical[-1]["job_id"] != FAILED_JOB
            or core.physical[-1]["http_status"] != 402 or core.tries[FAILED_JOB] != 2
            or core.rows[core.index-1]["id"] != FAILED_JOB
            or Counter(o["status"] for o in core.outcomes.values()) != {"accepted": 715, "rejected": 6}):
        raise ValueError("Unexpected source stop; no general resume")
    value = Core(core.root); value.__dict__.update(deepcopy(core.__dict__))
    original = core.report("live")
    value.historical_source_report_sha256 = old.inputs.sha(original)
    value.credit_recovery_disposition = {"historical_terminal": core.terminal, "failed_job": FAILED_JOB,
        "historical_outcome": deepcopy(core.outcomes[FAILED_JOB]), "historical_result_changed": False,
        "new_reserve_usd": "1.00", "action": "owner_confirmed_credit_reload_then_one_named_resubmission",
        "five_other_rejections_preserved": True, "historical_physical_sha256": old.inputs.sha(core.physical),
        "previous_disposition": deepcopy(core.credit_recovery_disposition)}
    for attempt in value.physical:
        attempt["s81_origin"] = attempt["origin"]; attempt["origin"] = "source"
    value.physical[-1].update(unknown_charge_reserve_usd="1.00", historical_credit_402_reserved=True)
    value.reserve_ticks += TICKS; value.monitored += TICKS
    del value.outcomes[FAILED_JOB]; value.index -= 1; value.terminal = None
    for name in ("answers", "judgments", "first_payloads", "tries", "total_invalid", "consecutive_invalid", "seed_stop_disposition"):
        if getattr(value, name) != getattr(core, name): raise ValueError("Historical bank/counter changed")
    if [(c["first"], c["repeat"]) for c in original["conversations"]] != [
            (c["first"], c["repeat"]) for c in value.report()["conversations"]]:
        raise ValueError("Existing scores changed")
    return value


def planned_remainder(root, core):
    plan = prior.plan.partition(old.read(Path(root)/prior.SOURCE/"report.json"), core.cells, core.rows, resubmit_402=True)
    complete = plan["planned_requests"]
    if len(complete) != 394 or complete[0]["id"] != FAILED_JOB: raise ValueError("Original remainder changed")
    return {"request_cap_omission": complete[-1]["id"], "planned_requests": complete[:393],
        "new_requests_by_kind": dict(sorted(Counter(r["kind"] for r in complete[:393]).items())),
        "new_requests_if_no_new_failure": 393, "cumulative_requests_if_no_new_failure": 1116,
        "unreached_if_no_new_failure": 1, "dependency_skips": plan["dependency_skips"]}


def load_parent(root): return adopt(verified_parent(root)[0])


def snapshot_with_parent(root):
    root = Path(root).absolute(); source, checked, binding = verified_parent(root)
    core = adopt(source); original = old.read(root/prior.FREEZE)
    paths = set(old.dependency_files(root, {*FILES, "data/audit/s81_broad_continuation_result.json"}))-{FREEZE, EVIDENCE}
    remainder = planned_remainder(root, core)
    value = {"version": VERSION, "policy": POLICY, "source_protocol_sha256": checked["protocol_sha256"],
        "source": binding, "source_report_sha256": old.inputs.sha(checked["report"]),
        "pricing_verified_at": original["pricing_verified_at"], "price_evidence": original["price_evidence"],
        "initial_known_estimate_usd": str(Decimal(core.known_ticks)/TICKS), "initial_unknown_reserve_usd": "4.00",
        "initial_monitored_usd": str(Decimal(core.monitored)/TICKS),
        "remaining_monitored_headroom_usd": str(Decimal(core.threshold-core.monitored)/TICKS),
        "imported_bank_sha256": core.historical_accepted_bank_sha256,
        "inherited_counters": {"unknown": core.unknown, "unknown_400": core.unknown_400, "unknown_503": core.unknown_503,
            "total_invalid": dict(core.total_invalid), "consecutive_invalid": dict(core.consecutive_invalid),
            "tries_sha256": old.inputs.sha(core.tries)},
        "credit_recovery_disposition": core.credit_recovery_disposition,
        "planned_request_ids_sha256": old.inputs.sha([r["id"] for r in remainder["planned_requests"]]),
        "request_cap_omission_if_no_new_failure": remainder["request_cap_omission"],
        "files": {**original["files"], prior.FREEZE: old.digest((root/prior.FREEZE).read_bytes()),
            **{p: old.digest(old.pilot.public_path(root, p).read_bytes()) for p in sorted(paths)}},
        "live_authorized": False, "clinical_validation": False, "s77_adopted": False}
    if tree_binding(root) != binding: raise ValueError("Source changed during snapshot")
    return value, core


def snapshot(root): return snapshot_with_parent(root)[0]


def checked_seed(root):
    value, core = snapshot_with_parent(root)
    if value != old.read(Path(root)/FREEZE): raise ValueError("S82 freeze differs; do not dispatch")
    return value, core


def checked_freeze(root): return checked_seed(root)[0]
