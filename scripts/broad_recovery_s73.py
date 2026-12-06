"""Prospective continuation past complete HTTP 400s; frozen history stays closed.

No 400 retry, replacement, schema simplification or score change. Fully received
400s become missing jobs; their unknown charges receive explicit planning reserves.
"""

from copy import deepcopy
from decimal import Decimal
import json
from pathlib import Path
import unicodedata

from scripts import broad_continue_s71 as previous

old, prior = previous.old, previous.recovery
TICKS = prior.TICKS
VERSION = "s73-broad-quarantine-continuation-v1"
FREEZE = "config/broad_recovery_s73_frozen_v1.json"
SOURCE = "work/s71-runs/24722937-6820-49ef-824e-c9a67c6d526b"
FAILED_JOB = "judge_first__HC-MT-TRIAGE-018__en__MiniMax-M3.1-Flash__update"
FILES = ("scripts/broad_recovery_s73.py", "scripts/broad_continue_s73.py", "tests/test_broad_recovery_s73.py")
POLICY = {**deepcopy(prior.POLICY), "maximum_new_attempts": 958,
    "complete_http_400": "quarantine_job_without_retry_and_skip_dependents",
    "unknown_400_reserve_usd_each": "1.00", "maximum_cumulative_unknown_400_and_503": 5,
    "historical_unknown_400_and_503": 2,
    "unknown_other_cost_or_delivery": "global_stop", "original_failed_400_is_not_retried": True}


def complete_400(result, meta, delta):
    return (result["accepted"] is False and result["category"] == "http_status"
        and meta["status"] == 400 and meta["body_eof"] is True
        and meta["delivery"] == "response_received" and delta is None)


class Core(prior.Core):
    def __init__(self, root):
        super().__init__(root)
        self.unknown_400 = 0
        self.seed_stop_disposition = None

    def settle(self, result, raw, meta, at, *, origin):
        if not self.in_flight or self.pending is None or self.terminal:
            raise ValueError("No unsettled physical request")
        row = deepcopy(self.pending)
        provider = self.provider(row)
        delta = old.engine.base.monitoring_delta(result["accounting"], provider["provider"])["delta_ticks"]
        if complete_400(result, meta, delta):
            self.tries[row["id"]] += 1
            self.reserve_ticks += TICKS
            self.monitored += TICKS
            self.unknown += 1
            self.unknown_400 += 1
            self.physical.append({"sequence": len(self.physical)+1, "job_id": row["id"], **provider,
                "origin": origin, "accepted": False, "category": result["category"], "http_status": 400,
                "accounting": deepcopy(result["accounting"]), "unknown_charge_reserve_usd": "1.00",
                "retryable_complete_503": False, "quarantined_complete_400": True})
            self.accounts.append(deepcopy(result["accounting"]))
            outcome = {"status": "rejected", "category": "http_400_quarantined"}
            self.outcomes[row["id"]] = outcome
            self.index += 1
            self.pending, self.retry_at, self.in_flight = None, None, False
            if self.monitored >= self.threshold:
                self.terminal = "spend_threshold_reached"
            elif len(self.physical) >= POLICY["cumulative_attempt_limit"]:
                self.terminal = "cumulative_attempt_limit"
        else:
            outcome = super().settle(result, raw, meta, at, origin=origin)
        if (not self.terminal and self.unknown_400+self.unknown_503 >=
                POLICY["maximum_cumulative_unknown_400_and_503"]):
            self.terminal = "unknown_http_limit"
            if self.retry_at is not None:
                # Combined cap may be reached before S71's 503-only cap.
                outcome = {"status": "rejected", "category": "http_503_stopped"}
                self.outcomes[row["id"]] = outcome
                self.accounts.append(deepcopy(result["accounting"]))
                self.index += 1
                self.pending, self.retry_at = None, None
        return deepcopy(outcome)

    def report(self, mode="offline_fixture"):
        value = super().report(mode)
        value.update(version=VERSION, policy=deepcopy(POLICY), unknown_400_attempts=self.unknown_400,
            complete_400_jobs_left_missing=[p["job_id"] for p in self.physical if p.get("quarantined_complete_400")],
            seed_stop_disposition=deepcopy(self.seed_stop_disposition))
        return value


def tree_binding(root):
    directory = old.prior.previous.safe_directory(root, Path(root)/SOURCE)
    hashes = {}
    for path in sorted(directory.rglob("*")):
        if path.is_symlink() or not (path.is_file() or path.is_dir()) or path.is_file() and path.stat().st_nlink != 1:
            raise ValueError("Linked/nonregular source artifact")
        if path.is_file(): hashes[str(path.relative_to(directory))] = old.digest(path.read_bytes())
    approval = old.read(directory/"manifest.json")["approval"]
    receipts = previous.consent_paths(root, approval)
    previous.verify_receipts(root, approval)
    return {"run_id": directory.name, "tree_sha256": old.inputs.sha(hashes), "file_count": len(hashes),
        "receipt_and_claim_sha256": [old.digest(p.read_bytes()) for p in receipts],
        "ancestor": prior.tree_binding(root)}


def verified_parent(root):
    """Independently replay the CLOSED source under its ORIGINAL policy first."""
    root = Path(root).absolute()
    checked = previous.replay(root, root/SOURCE)
    r = checked["report"]
    if (not checked["report_verified"] or checked["incomplete_tail"] is not None
            or checked["events"] != 103 or r["mode"] != "live" or r["cumulative_attempts"] != 158
            or r["logical_outcomes"] != {"accepted": 156, "rejected": 1}
            or r["terminal"] != "unknown_delivery_or_cost" or r["known_estimated_usd"] != "1.288808"
            or r["unknown_cost_attempts"] != 2 or r["unknown_charge_reserve_usd"] != "1"):
        raise ValueError("Only the exact closed S72 prefix may seed S73")
    core = prior.load_parent(root)
    for event in sorted((root/SOURCE/"events").iterdir()):
        saved = old.read(event/"reservation.json")
        core.prepare_at(saved["reserved_at"])
        if core.pending != saved["row"]: raise ValueError("Source schedule differs")
        result, raw = old.prior.reconstruct_capture(core, event/"transport", checked["protocol_sha256"], "live")
        core.settle(result, raw, old.read(event/"transport/0001.capture.json"),
            old.read(event/"result.json")["settled_at"], origin="continuation")
    if core.report("live") != r: raise ValueError("Source state reconstruction differs")
    meta = old.read(root/SOURCE/"events/0103/transport/0001.capture.json")
    if not (meta["body_eof"] is True and meta["delivery"] == "response_received" and meta["status"] == 400
            and meta["category"] == "http_status" and meta["bytes_saved"] == 86):
        raise ValueError("Only this completely received historical 400 may be quarantined")
    return core, checked


def inspect_request(root, core):
    """Bounded local checks, NOT a provider-side schema validator or clinical audit."""
    root = Path(root)
    event = root/SOURCE/"events/0103"
    row = old.read(event/"reservation.json")["row"]
    if row["id"] != FAILED_JOB: raise ValueError("Unexpected failed job")
    context = core.context(row)
    payload = context["payload"]
    body = old.guard._json_bytes(payload)
    if body != (event/"payload.json").read_bytes() or body != (event/"transport/0001.payload.json").read_bytes():
        raise ValueError("Failed request cannot be rebuilt from verified candidates")
    wire, packet = json.loads(payload["input"]), context["packet"]
    catalog = old.inputs.refs.catalog(packet)
    ids = []
    lengths = []
    for index, turn in enumerate(wire["transcript"]):
        if turn["role"] != "assistant": continue
        chunks = turn["chunks"]
        expected = [[s["id"], s["text"]] for s in catalog["spans"] if s["assistant_turn"] == (index+1)//2]
        if chunks != expected or "".join(c[1] for c in chunks) != packet["transcript"][index]["content"]:
            raise ValueError("Wire chunks do not reconstruct candidate answer")
        ids.extend(c[0] for c in chunks)
        lengths.append({"turn": (index+1)//2, "characters": sum(len(c[1]) for c in chunks), "chunks": len(chunks)})
    if len(ids) != len(set(ids)): raise ValueError("Duplicate evidence ID")
    if wire["packet_sha256"] != old.inputs.sha(packet): raise ValueError("Packet hash differs")
    def normalized(value):
        value = deepcopy(value)
        value["schema"]["properties"]["packet_sha256"]["enum"] = ["PACKET-SPECIFIC-HASH"]
        return value
    comparisons = []
    for number in range(99, 103):
        other = root/SOURCE/"events"/f"{number:04d}"
        other_row = old.read(other/"reservation.json")["row"]
        saved = old.read(other/"payload.json")
        result = old.read(other/"result.json")
        if result["outcome"]["status"] != "accepted": raise ValueError("Comparison was not accepted")
        same_fixed = all(payload[k] == saved[k] for k in payload if k not in {"input", "response_format"})
        same_schema = normalized(payload["response_format"]) == normalized(saved["response_format"])
        if set(payload) != set(saved) or not same_fixed or not same_schema:
            raise ValueError("Expected matched successful request differs")
        comparisons.append({"event": number, "job_id": other_row["id"], "request_bytes": len((other/"payload.json").read_bytes()),
            "same_fixed_fields": same_fixed, "same_schema_except_packet_binding": same_schema})
    unusual = sum(unicodedata.category(c).startswith("C") and c not in "\r\n\t" for c in payload["input"])
    if unusual: raise ValueError("Unexpected control character requires further diagnosis")
    return {"failed_job": FAILED_JOB, "request_sha256": old.digest(body), "request_bytes": len(body),
        "reconstructed_from_verified_candidate_answers": True, "wire_evidence_reconstruction_valid": True,
        "assistant_turns": lengths, "unusual_control_characters": unusual,
        "successful_same_case_stage_comparisons": comparisons,
        "schema_changed": False, "token_limit_changed": False, "max_output_tokens": 32768,
        "local_defect_detected_by_these_checks": False, "provider_root_cause_confirmed": False,
        "provider_schema_acceptance_proven": False, "full_json_schema_validation_claimed": False,
        "interpretation": "Matched schema/settings already succeeded; no evidence here that token limit or request size caused this generic 400. Provider-specific/content-dependent constraints remain unresolved.",
        "official_sources": ["https://ai.google.dev/api/interactions-api", "https://ai.google.dev/gemini-api/docs/structured-output"]}


def adopt(core):
    """Explicit prospective disposition, never mutate the closed historical core."""
    if (core.terminal != "unknown_delivery_or_cost" or core.pending is not None or core.in_flight
            or len(core.physical) != 158 or core.physical[-1]["job_id"] != FAILED_JOB
            or core.physical[-1]["http_status"] != 400 or core.unknown != 2 or core.unknown_503 != 1
            or core.reserve_ticks != TICKS):
        raise ValueError("Unexpected seed stop; no general-purpose resume")
    value = Core(core.root)
    value.__dict__.update(deepcopy(core.__dict__))
    for p in value.physical:
        p["historical_origin"] = p["origin"]
        p["origin"] = "source"
    value.physical[-1].update(unknown_charge_reserve_usd="1.00", quarantined_complete_400=True)
    value.unknown_400 = 1
    value.reserve_ticks += TICKS
    value.monitored += TICKS
    value.terminal = None
    value.seed_stop_disposition = {"historical_terminal": core.terminal, "failed_job": FAILED_JOB,
        "new_reserve_usd": "1.00", "historical_result_changed": False,
        "prospective_action": "leave_rejected_job_missing_and_continue_unrelated_schedule"}
    return value


def load_parent(root):
    core, checked = verified_parent(root)
    inspect_request(root, core)
    value = adopt(core)
    before = {c["cell_id"]: c["first"] for c in checked["report"]["conversations"]}
    after = {c["cell_id"]: c["first"] for c in value.report()["conversations"]}
    if before != after or core.answers != value.answers or core.judgments != value.judgments:
        raise ValueError("Preserved answers or scores changed")
    return value


def snapshot(root):
    root = Path(root).absolute()
    frozen = prior.checked_freeze(root)
    core, checked = verified_parent(root)
    audit = inspect_request(root, core)
    adopted = adopt(core)
    return {"version": VERSION, "policy": POLICY, "s71_protocol_sha256": old.inputs.sha(frozen),
        "pricing_verified_at": frozen["pricing_verified_at"], "source": tree_binding(root),
        "imported_answers_sha256": old.inputs.sha(core.answers), "imported_judgments_sha256": old.inputs.sha(core.judgments),
        "request_audit": audit, "initial_known_estimate_usd": "1.288808", "initial_unknown_reserve_usd": "2.00",
        "initial_monitored_usd": str(Decimal(adopted.monitored)/TICKS), "remaining_monitored_headroom_usd": "31.711192",
        "files": {**frozen["files"], prior.FREEZE: old.digest((root/prior.FREEZE).read_bytes()),
            **{p: old.digest(old.pilot.public_path(root, p).read_bytes()) for p in FILES}},
        "live_authorized": False, "clinical_validation": False}


def checked_freeze(root):
    current = snapshot(root)
    if current != old.read(Path(root)/FREEZE):
        raise ValueError("Continuation code, source or protocol changed")
    return current
