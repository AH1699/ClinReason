"""Prospective bounded recovery; S69/S70 history and scoring stay immutable.

Physical attempts and logical jobs are separate. Only fully captured HTTP 503
errors may be retried, with an explicit unknown-charge planning reserve.
"""

from collections import Counter
from copy import deepcopy
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

from scripts import broad_run_s69 as old

VERSION = "s71-broad-recovery-v1"
FREEZE = "config/broad_recovery_s71_frozen_v1.json"
SOURCE = "work/s69-runs/a1c8892f-070e-401b-8ebd-60c50ab38fce"
FILES = ("scripts/broad_recovery_s71.py", "scripts/broad_continue_s71.py", "tests/test_broad_recovery_s71.py")
POLICY = {"cumulative_attempt_limit": 1116, "maximum_new_attempts": 1061,
    "stop_threshold_usd": "35.00", "threshold_includes_source_and_unknown_reserves": True,
    "retry_http_statuses": [503], "maximum_attempts_per_job": 3,
    "retry_delays_seconds": [15, 45], "unknown_503_reserve_usd_each": "1.00",
    "maximum_cumulative_unknown_503": 5, "max_in_flight": 1,
    "unknown_other_cost_or_delivery": "global_stop", "retry_exhausted_job": "reject_and_skip_dependents",
    "resume_interrupted_writer": False, "hard_ceiling": False, "last_request_overrun_possible": True}
TICKS = old.engine.TICKS


class Core(old.engine.Engine):
    def __init__(self, root):
        super().__init__(root)
        self.physical = []
        self.tries = Counter()
        self.known_ticks = self.reserve_ticks = self.unknown_503 = 0
        self.retry_at = None
        self.in_flight = False

    def prepare_at(self, at):
        if self.in_flight:
            raise ValueError("A physical request is already in flight")
        if self.terminal:
            return None
        if len(self.physical) >= POLICY["cumulative_attempt_limit"]:
            self.terminal = "cumulative_attempt_limit"
            return None
        if self.monitored >= self.threshold:
            self.terminal = "spend_threshold_reached"
            return None
        if self.retry_at is not None:
            if old.stamp(at) < old.stamp(self.retry_at):
                raise ValueError("Retry delay not elapsed")
            if self.pending is None:
                raise ValueError("Retry without pending logical job")
            request = {"row": deepcopy(self.pending), "context": deepcopy(self.contexts[self.pending["id"]])}
        else:
            request = super().prepare()
        self.in_flight = request is not None
        return request

    def settle(self, result, raw, meta, at, *, origin):
        if not self.in_flight or self.pending is None or self.terminal:
            raise ValueError("No unsettled physical request")
        row = deepcopy(self.pending)
        provider = self.provider(row)
        delta = old.engine.base.monitoring_delta(result["accounting"], provider["provider"])["delta_ticks"]
        recoverable = (result["accepted"] is False and result["category"] == "http_status"
            and meta["status"] == 503 and meta["body_eof"] is True
            and meta["delivery"] == "response_received" and delta is None)
        self.tries[row["id"]] += 1
        self.known_ticks += delta or 0
        self.physical.append({"sequence": len(self.physical)+1, "job_id": row["id"], **provider,
            "origin": origin, "accepted": result["accepted"], "category": result["category"],
            "http_status": meta["status"], "accounting": deepcopy(result["accounting"]),
            "unknown_charge_reserve_usd": "1.00" if recoverable else "0.00",
            "retryable_complete_503": recoverable})
        self.retry_at = None
        if recoverable:
            self.reserve_ticks += TICKS
            self.monitored += TICKS
            self.unknown += 1
            self.unknown_503 += 1
            if self.monitored >= self.threshold:
                self.terminal = "spend_threshold_reached"
            elif self.unknown_503 >= POLICY["maximum_cumulative_unknown_503"]:
                self.terminal = "unknown_503_limit"
            elif len(self.physical) >= POLICY["cumulative_attempt_limit"]:
                self.terminal = "cumulative_attempt_limit"
            exhausted = self.tries[row["id"]] >= POLICY["maximum_attempts_per_job"]
            if self.terminal or exhausted:
                # One final logical outcome; every physical failure remains above.
                self.accounts.append(deepcopy(result["accounting"]))
                outcome = {"status": "rejected", "category": "http_503_exhausted" if exhausted else "http_503_stopped"}
                self.outcomes[row["id"]] = outcome
                self.pending = None
                self.index += 1
            else:
                seconds = POLICY["retry_delays_seconds"][self.tries[row["id"]]-1]
                self.retry_at = (old.stamp(at)+timedelta(seconds=seconds)).isoformat().replace("+00:00", "Z")
                outcome = {"status": "retry_wait", "category": "complete_http_503_unknown_charge_reserved"}
        else:
            outcome = super().consume(result, raw, http_status=meta["status"])
            if not self.terminal and len(self.physical) >= POLICY["cumulative_attempt_limit"]:
                self.terminal = "cumulative_attempt_limit"
        self.in_flight = False
        return outcome

    def report(self, mode="offline_fixture"):
        logical = super().report(mode)
        # Do not expose S69's one-attempt-per-job accounting as physical spending.
        fields = ("conversations", "controls", "repeat_comparisons", "distributions", "paired_languages",
                  "answer_language_flags", "inherited_review_mask", "evidence_review_queue")
        return {"version": VERSION, "mode": mode, "simulation_only": mode == "offline_fixture",
            "new_live_calls": sum(p["origin"] == "continuation" for p in self.physical) + int(self.in_flight) if mode == "live" else 0,
            "source_attempts": sum(p["origin"] == "source" for p in self.physical),
            "cumulative_attempts": len(self.physical)+int(self.in_flight),
            "settled_physical_attempts": len(self.physical), "in_flight": self.in_flight,
            "unknown_cost_attempts": self.unknown, "unknown_503_attempts": self.unknown_503,
            "known_estimated_usd": str(Decimal(self.known_ticks)/TICKS),
            "unknown_charge_reserve_usd": str(Decimal(self.reserve_ticks)/TICKS),
            "monitoring_usd": str(Decimal(self.monitored)/TICKS), "cost_is_complete": self.unknown == 0,
            "reserve_is_not_a_charge_or_verified_bound": True, "provider_invoice_verified": False,
            "cost_basis": "source_estimates_plus_simulation" if mode == "offline_fixture" else "token_estimates_plus_reserves_not_invoice",
            "terminal": self.terminal, "retry_not_before": self.retry_at,
            "expected_logical_jobs": 1116, "logical_outcomes": logical["outcomes"],
            "retry_pending_jobs": int(self.pending is not None and not self.in_flight),
            "unreached_jobs": logical["unattempted_jobs"], "physical_attempt_accounting": deepcopy(self.physical),
            "closed_lanes": sorted(self.closed_lanes), "closed_providers": sorted(self.closed_providers),
            "expected_conversations": 216, "clinical_validation": False, "rankings": False,
            "historical_scores_changed": 0, "new_fixture_scores_are_not_measured": mode == "offline_fixture",
            "policy": deepcopy(POLICY), **{k: logical[k] for k in fields}}


def tree_binding(root):
    directory = old.prior.previous.safe_directory(root, Path(root)/SOURCE)
    hashes = {}
    for path in sorted(directory.rglob("*")):
        if path.is_symlink() or not (path.is_file() or path.is_dir()) or path.is_file() and path.stat().st_nlink != 1:
            raise ValueError("Linked/nonregular source artifact")
        if path.is_file(): hashes[str(path.relative_to(directory))] = old.digest(path.read_bytes())
    manifest = old.read(directory/"manifest.json")
    receipt = old.prior._private_path(root, "work/s69-consumed-approvals/"+manifest["approval"]["approval_id"]+".json")
    if receipt.stat().st_nlink != 1:
        raise ValueError("Linked source receipt")
    return {"run_id": directory.name, "tree_sha256": old.inputs.sha(hashes), "file_count": len(hashes),
            "receipt_sha256": old.digest(receipt.read_bytes())}


def load_parent(root):
    root = Path(root).absolute()
    checked = old.replay(root, root/SOURCE)
    report = checked["report"]
    if (not checked["report_verified"] or checked["incomplete_tail"] is not None
            or checked["events"] != 55 or report["mode"] != "live"
            or report["outcomes"] != {"accepted": 54, "rejected": 1}
            or report["terminal"] != "unknown_delivery_or_cost" or report["monitoring_usd"] != "0.421722"):
        raise ValueError("Only the exact closed S70 prefix may seed this continuation")
    core = Core(root)
    for event in sorted((root/SOURCE/"events").iterdir()):
        saved = old.read(event/"reservation.json")
        core.prepare_at(saved["reserved_at"])
        if core.pending != saved["row"]:
            raise ValueError("Source schedule differs")
        result, raw = old.prior.reconstruct_capture(core, event/"transport", checked["protocol_sha256"], "live")
        meta = old.read(event/"transport/0001.capture.json")
        core.settle(result, raw, meta, saved["reserved_at"], origin="source")
    if (len(core.answers) != 30 or len(core.judgments) != 24 or core.terminal is not None
            or core.unknown_503 != 1 or core.retry_at is None or core.monitored != 14217220000):
        raise ValueError("Source import/reserve differs")
    original_scores = {c["cell_id"]: c["first"]["score"] for c in report["conversations"] if c["first"]["score"] is not None}
    restored = core.report("offline_fixture")
    if original_scores != {c["cell_id"]: c["first"]["score"] for c in restored["conversations"] if c["first"]["score"] is not None}:
        raise ValueError("Imported scores changed")
    return core


def snapshot(root):
    root = Path(root).absolute()
    frozen = old.checked_freeze(root)
    core = load_parent(root)
    return {"version": VERSION, "policy": POLICY, "s69_protocol_sha256": old.inputs.sha(frozen),
        "pricing_verified_at": frozen["pricing_verified_at"], "source": tree_binding(root),
        "imported_answers_sha256": old.inputs.sha(core.answers), "imported_judgments_sha256": old.inputs.sha(core.judgments),
        "initial_known_estimate_usd": "0.421722", "initial_unknown_reserve_usd": "1.00",
        "initial_monitored_usd": "1.421722", "remaining_monitored_headroom_usd": "33.578278",
        "files": {**frozen["files"], old.FREEZE: old.digest((root/old.FREEZE).read_bytes()),
                  **{p: old.digest(old.pilot.public_path(root, p).read_bytes()) for p in FILES}},
        "live_authorized": False, "clinical_validation": False}


def checked_freeze(root):
    current = snapshot(root)
    if current != old.read(Path(root)/FREEZE):
        raise ValueError("Continuation code, source or protocol changed")
    return current
