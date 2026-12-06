"""Exact closed S74 credit-stop recovery; no mutation of historical journals.

One prospective resubmission, not a general resume API. Paid authorization is
separate. Numerical scores, accepted banks and five rejected judges are preserved.
"""

from collections import Counter
from copy import deepcopy
from pathlib import Path

from scripts import broad_continue_s74 as previous
from scripts import broad_continuation_plan_s79 as plan

old = previous.old
Decimal, TICKS = previous.recovery.Decimal, previous.recovery.TICKS
VERSION = "s80-broad-credit-stop-continuation-v1"
FREEZE = "config/broad_recovery_s80_frozen_v1.json"
SOURCE = plan.previous.DIRECTORY
FAILED_JOB = plan.FAILED_JOB
EVIDENCE = "data/audit/s80_broad_continuation_rehearsal.json"
FILES = ("scripts/broad_recovery_s80.py", "scripts/broad_continue_s80.py", "tests/test_broad_recovery_s80.py")
POLICY = {**deepcopy(previous.recovery.POLICY), "maximum_new_attempts": 394,
    "historical_source_attempts": 722, "historical_unknown_cost_attempts": 3,
    "historical_credit_402_reserve_usd": "1.00", "historical_credit_402_resubmissions": 1,
    "new_402": "global_stop_no_automatic_retry", "five_rejected_judges_left_missing": True,
    "historical_failure_counters_preserved": True, "request_limit_increased": False}


class Core(previous.recovery.Core):
    def prepare_at(self, at):
        if sum(p["origin"] == "continuation" for p in self.physical) >= 394:
            if self.in_flight:
                raise ValueError("A physical request is already in flight")
            self.terminal = self.terminal or "cumulative_attempt_limit"
            return None
        return super().prepare_at(at)

    def report(self, mode="offline_fixture"):
        value = super().report(mode)
        value.update(version=VERSION, policy=deepcopy(POLICY),
            credit_recovery_disposition=deepcopy(self.credit_recovery_disposition),
            historical_accepted_bank_sha256=deepcopy(self.historical_accepted_bank_sha256),
            historical_source_report_sha256=self.historical_source_report_sha256)
        return value


def tree_binding(root):
    root = Path(root).absolute()
    directory = old.prior.previous.safe_directory(root, root/SOURCE)
    hashes = {}
    for path in sorted(directory.rglob("*")):
        if path.is_symlink() or not (path.is_file() or path.is_dir()) or path.is_file() and path.stat().st_nlink != 1:
            raise ValueError("Linked/nonregular source artifact")
        if path.is_file(): hashes[str(path.relative_to(directory))] = old.digest(path.read_bytes())
    approval = old.read(directory/"manifest.json")["approval"]
    previous.verify_receipts(root, approval)
    return {"run_id": directory.name, "tree_sha256": old.inputs.sha(hashes), "file_count": len(hashes),
        "receipt_and_claim_sha256": [old.digest(p.read_bytes()) for p in previous.consent_paths(root, approval)],
        "ancestor": previous.recovery.tree_binding(root)}


def verified_parent(root):
    root = Path(root).absolute()
    before = tree_binding(root)
    checked = previous.replay(root, root/SOURCE)
    report = checked["report"]
    if (not checked["report_verified"] or checked["incomplete_tail"] is not None
            or checked["events"] != 564 or report["mode"] != "live" or report["in_flight"]
            or report["terminal"] != "unknown_delivery_or_cost" or report["cumulative_attempts"] != 722
            or report["logical_outcomes"] != {"accepted": 715, "rejected": 6}
            or report["known_estimated_usd"] != "6.112859" or report["unknown_cost_attempts"] != 3
            or Decimal(report["unknown_charge_reserve_usd"]) != 2):
        raise ValueError("Only the exact closed S74 credit-stop prefix may seed S80")
    proposal = old.read(root/"data/audit/s79_broad_continuation_plan.json")
    if (old.inputs.sha(report) != proposal["source_report_sha256"]
            or checked["protocol_sha256"] != proposal["source_protocol_sha256"]):
        raise ValueError("S79 source binding changed")
    core = previous.recovery.load_parent(root)
    for event in sorted((root/SOURCE/"events").iterdir()):
        saved = old.read(event/"reservation.json")
        before_index = core.index
        request = core.prepare_at(saved["reserved_at"])
        if request is None or saved != previous.reservation(core, before_index, request, "live", saved["reserved_at"]):
            raise ValueError("Source reservation differs during core reconstruction")
        result, raw = old.prior.reconstruct_capture(core, event/"transport", checked["protocol_sha256"], "live")
        saved_result = old.read(event/"result.json")
        outcome = core.settle(result, raw, old.read(event/"transport/0001.capture.json"),
            saved_result["settled_at"], origin="continuation")
        if saved_result != previous.settled(core, outcome, result, event/"transport", saved_result["settled_at"]):
            raise ValueError("Source settlement differs during core reconstruction")
    if core.report("live") != report:
        raise ValueError("Source core does not reproduce the verified report")
    event = root/SOURCE/"events/0564"
    meta = old.read(event/"transport/0001.capture.json")
    raw = old.capture.strict_json((event/"transport/0001.raw.bin").read_bytes())
    if (any(meta[k] != v for k, v in {"status": 402, "body_eof": True,
            "delivery": "response_received", "category": "http_status", "bytes_saved": 289}.items())
            or not isinstance(raw, list) or len(raw) != 1 or raw[0]["error"]["code"] != 402
            or "prepayment credits are depleted" not in raw[0]["error"]["message"]):
        raise ValueError("Complete historical credit-depletion response required")
    rebuilt = core.context(core.rows[core.index-1])["payload"]
    if (core.rows[core.index-1]["id"] != FAILED_JOB
            or rebuilt != old.read(event/"payload.json") or old.inputs.sha(rebuilt) != proposal["credit_failed_payload_sha256"]):
        raise ValueError("Credit-failed payload differs")
    current_plan = plan.partition(report, core.cells, core.rows, resubmit_402=True)
    if (old.inputs.sha(current_plan["planned_requests"]) != proposal["options"]["single_402_resubmission"]["planned_requests_sha256"]
            or before != tree_binding(root)):
        raise ValueError("Remaining scope or source changed")
    return core, checked, before


def adopt(core):
    if (core.terminal != "unknown_delivery_or_cost" or core.pending is not None or core.in_flight
            or core.retry_at is not None or len(core.physical) != 722 or core.unknown != 3
            or core.unknown_400 != 1 or core.unknown_503 != 1 or core.reserve_ticks != 2*TICKS
            or core.closed_lanes or core.closed_providers or core.physical[-1]["job_id"] != FAILED_JOB
            or core.physical[-1]["http_status"] != 402 or core.tries[FAILED_JOB] != 1
            or core.rows[core.index-1]["id"] != FAILED_JOB
            or Counter(o["status"] for o in core.outcomes.values()) != {"accepted": 715, "rejected": 6}):
        raise ValueError("Unexpected closed seed; no general resume")
    source_report = core.report("live")
    bank = {"answers": old.inputs.sha(core.answers), "judgments": old.inputs.sha(core.judgments),
            "first_payloads": old.inputs.sha({k: old.digest(v) for k, v in core.first_payloads.items()})}
    value = Core(core.root)
    value.__dict__.update(deepcopy(core.__dict__))
    value.historical_accepted_bank_sha256 = bank
    value.historical_source_report_sha256 = old.inputs.sha(source_report)
    value.credit_recovery_disposition = {"historical_terminal": core.terminal, "failed_job": FAILED_JOB,
        "historical_outcome": deepcopy(core.outcomes[FAILED_JOB]), "historical_result_changed": False,
        "new_reserve_usd": "1.00", "action": "one_named_resubmission_after_fresh_funding_approval",
        "five_other_rejections_preserved": True, "historical_physical_sha256": old.inputs.sha(core.physical)}
    for attempt in value.physical:
        attempt["source_run_origin"] = attempt["origin"]
        attempt["origin"] = "source"
    value.physical[-1].update(unknown_charge_reserve_usd="1.00", historical_credit_402_reserved=True)
    value.reserve_ticks += TICKS
    value.monitored += TICKS
    del value.outcomes[FAILED_JOB]
    value.index -= 1
    value.terminal = None
    if (value.answers != core.answers or value.judgments != core.judgments
            or value.first_payloads != core.first_payloads or value.tries != core.tries
            or value.total_invalid != core.total_invalid or value.consecutive_invalid != core.consecutive_invalid
            or value.seed_stop_disposition != core.seed_stop_disposition):
        raise ValueError("Historical bank or counters changed")
    before = {c["cell_id"]: (c["first"], c["repeat"]) for c in source_report["conversations"]}
    after = {c["cell_id"]: (c["first"], c["repeat"]) for c in value.report("live")["conversations"]}
    if before != after:
        raise ValueError("Existing scores changed during adoption")
    return value


def load_parent(root):
    core, _, _ = verified_parent(root)
    return adopt(core)


def snapshot_with_parent(root):
    root = Path(root).absolute()
    source_core, checked, binding = verified_parent(root)
    core = adopt(source_core)
    spec = source_core.spec
    price = old.read(root/plan.PRICES)
    plan.price_check(price, spec)
    original = old.read(root/previous.recovery.FREEZE)
    # Exclude this freeze and its generated rehearsal evidence from self-binding.
    paths = set(old.dependency_files(root, {*FILES, plan.PRICES, "data/audit/s79_broad_continuation_plan.json"}))
    paths -= {FREEZE, EVIDENCE}
    value = {"version": VERSION, "policy": POLICY, "source_protocol_sha256": checked["protocol_sha256"],
        "source": binding, "source_report_sha256": core.historical_source_report_sha256,
        "pricing_verified_at": price["verified_at"], "price_evidence": price,
        "initial_known_estimate_usd": str(Decimal(core.known_ticks)/TICKS),
        "initial_unknown_reserve_usd": "3.00", "initial_monitored_usd": str(Decimal(core.monitored)/TICKS),
        "remaining_monitored_headroom_usd": str(Decimal(core.threshold-core.monitored)/TICKS),
        "imported_bank_sha256": core.historical_accepted_bank_sha256,
        "inherited_counters": {"unknown": core.unknown, "unknown_400": core.unknown_400,
            "unknown_503": core.unknown_503, "total_invalid": dict(core.total_invalid),
            "consecutive_invalid": dict(core.consecutive_invalid), "tries_sha256": old.inputs.sha(core.tries)},
        "credit_recovery_disposition": core.credit_recovery_disposition,
        "files": {**original["files"], previous.recovery.FREEZE: old.digest((root/previous.recovery.FREEZE).read_bytes()),
                  **{p: old.digest(old.pilot.public_path(root, p).read_bytes()) for p in sorted(paths)}},
        "live_authorized": False, "clinical_validation": False, "s77_adopted": False}
    if tree_binding(root) != binding:
        raise ValueError("Source changed during snapshot")
    return value, core


def snapshot(root):
    return snapshot_with_parent(root)[0]


def checked_seed(root):
    value, core = snapshot_with_parent(root)
    if value != old.read(Path(root)/FREEZE):
        raise ValueError("S80 execution freeze differs; do not dispatch")
    return value, core


def checked_freeze(root):
    return checked_seed(root)[0]
