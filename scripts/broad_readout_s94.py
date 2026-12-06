"""Saved-data-only S94 window-1 readout and window-2 decision, stdout only.

No writer, credentials, network, approval creation, response repair or new scores.
Existing raw replay and frozen arithmetic are reused; no execution framework changes.
"""
import argparse
from collections import Counter
from copy import deepcopy
from datetime import timedelta
from decimal import Decimal
import json
from pathlib import Path
from unittest.mock import patch

from scripts import broad_envelope_s94 as s
from scripts import broad_readout_s92 as earlier

RUN = "44315779-f7e2-46f4-afd2-f9facf9ca21d"
DIRECTORY = "work/s94-runs/" + RUN
TREE = "431f2e1d524939350ad614632874fc8afd38b1b5d7a0f3516b282a51f9ff9b80"
VERSION = "s94-window1-offline-readout-window2-decision-v1"
JUDGES = earlier.JUDGES


def closed(value):
    s.require(value["mode"] == "live" and value["report_verified"] and
        not value["journal_open_or_incomplete"] and value["incomplete_tail"] is None and
        value["report"]["terminal"] == "declared_window_complete" and
        value["report"]["declared_window_traversed"], "Verified complete window required")


def records_for(core, report):
    records = []
    for pair in report["pairs"]:
        if pair["kind"] != "judge_first":
            continue
        cell = core.cells[pair["cell_id"]]
        rows = [r for r in core.rows if r["kind"] == "judge_first" and
            r.get("cell_id") == pair["cell_id"] and r["model"] == pair["judge"]]
        records.append({"cell_id": pair["cell_id"], "judge": pair["judge"], **cell,
            "split": "confirmation" if cell["family_id"] in core.bundle["split"]["confirmation_family_ids"] else "development",
            "score": deepcopy(pair["score"][1]) if pair["score"] is not None else None,
            "vector": earlier.prior.vector(pair["score"][0]) if pair["score"] is not None else None,
            "stage_status": {r["stage"]: core.outcomes.get(r["id"], {"status": "unreached"})["status"] for r in rows}})
    return records


def costs(core, rows):
    value = s.old.package.budget(core.bundle, rows)
    for item in value.values():
        item["cumulative_monitored_scenario_usd"] = format(
            Decimal(s.usd(core.monitored)) + Decimal(item["incremental_estimated_usd"]), ".6f")
    return value


def decision(root, f, value, core, at):
    closed(value)
    selected, skipped, available = s.eligible(core.rows, core.outcomes)
    spec = f["plan"]["windows"][1]
    chosen = selected[:60]
    s.require(len(selected) == 462 and len(skipped) == 4 and len(core.outcomes) == 770,
        "Remaining original job conservation differs")
    s.require([r["id"] for r in chosen] == spec["job_ids"] and s.sha(chosen) == spec["scope_sha256"],
        "Original window 2 order or scope differs")
    s.require([r["id"] for r in selected] == [rid for w in f["plan"]["windows"][1:] for rid in w["job_ids"]],
        "Remaining finite windows differ from original plan")
    previous = [s.chain_entry(root, root/DIRECTORY, value)]
    binding = {"previous": previous, "starting_state_sha256": s.state_hash(core),
        "starting_monitoring_usd": s.usd(core.monitored)}
    s.bind_start(binding, core, previous)
    next_core = s.Core(core, spec)  # In-memory scope admission only; no prepare/Session/transport.
    s.require(next_core.allowed == spec["job_ids"] and next_core.new_attempts == 0 and
        next_core.pending is None and s.state_hash(core) == binding["starting_state_sha256"],
        "Read-only successor binding failed")
    accepted = {rid for rid, outcome in core.outcomes.items() if outcome["status"] == "accepted"}
    immediate = sum(all(d in accepted for d in row["dependencies"]) for row in chosen)
    expires = s.old.stamp(f["plan"]["price_evidence"]["verified_at"]) + timedelta(hours=24)
    s.require(s.old.stamp(at) < expires, "Public evidence expired; fresh evidence/decision required")
    result_costs = costs(core, chosen)
    s.require(all(Decimal(v["incremental_estimated_usd"]) == Decimal(spec["incremental_cost_scenarios_usd"][k])
        for k, v in result_costs.items()), "Frozen next-window cost scenarios differ")
    family = lambda row: core.cells[row["cell_id"]]["family_id"] if "cell_id" in row else core.bundle["records"][row["control_key"]]["family_id"]
    optimistic = {}
    for judge in JUDGES:
        for kind in ("judge_first", "judge_repeat"):
            cells = {r["cell_id"] for r in core.rows if r["kind"] == kind and r["model"] == judge}
            optimistic[kind+":"+judge] = sum(all(r["id"] in available for r in core.rows
                if r["kind"] == kind and r["model"] == judge and r["cell_id"] == cid) for cid in cells)
    s.require(optimistic == f["plan"]["optimistic_full_scores"], "Historical missingness changed")
    return {"proposal_only": True, "paid_authority": False, "live_allowance": 0,
        "approval_created": False, "writer_started": False, "prepared_at": at,
        "window_number": 2, "protocol_sha256": s.sha(f), "scope_sha256": spec["scope_sha256"],
        "source_binding_sha256": s.sha(f["plan"]["sources"]), **binding,
        "starting_physical_requests": 1116+core.attempts, "maximum_new_attempts": 60,
        "maximum_cumulative_attempts": spec["maximum_cumulative_attempts"], "maximum_elapsed_seconds": 3600,
        "stop_threshold_usd": "35", "known_estimated_usd": s.usd(core.known),
        "unknown_charge_reserves_usd": s.usd(core.reserve),
        "monitoring_headroom_usd": s.usd(core.threshold-core.monitored), "hard_billing_cap": False,
        "job_ids": spec["job_ids"], "by_kind": dict(Counter(r["kind"] for r in chosen)),
        "by_model": dict(Counter(r["model"] for r in chosen)),
        "by_family": dict(Counter(family(r) for r in chosen)),
        "immediately_dependency_eligible": immediate, "dependent_on_new_accepted_answers": 60-immediate,
        "cost_scenarios": result_costs, "prices": f["plan"]["price_evidence"]["models"],
        "price_verified_at": f["plan"]["price_evidence"]["verified_at"],
        "latest_expiry": expires.isoformat().replace("+00:00", "Z"),
        "consent_expiry_rule": "No later than the earlier of fresh approval + 24 hours and public-price expiry.",
        "current_funding_independently_checked": False, "fresh_owner_funding_confirmation_required": True,
        "confirmation_boundary": "Last two jobs are MEDSAFE-024 reserved-confirmation initial answers; no tuning after exposure.",
        "remaining_original_rows": len(core.rows)-len(core.outcomes),
        "remaining_conditionally_eligible": len(selected), "blocked_dependencies": skipped,
        "remaining_by_kind": dict(Counter(r["kind"] for r in selected)),
        "remaining_cost_scenarios": costs(core, selected), "optimistic_full_scores": optimistic,
        "later_windows": [w["number"] for w in f["plan"]["windows"][2:]],
        "all_later_windows_unapproved": True, "automatic_next_window": False,
        "required_owner_flags": sorted(s.FLAGS), "dispositions": f["plan"]["dispositions"],
        "early_stop_policy": f["plan"]["early_stop_policy"],
        "stress_caveat": f["plan"]["stress_caveat"],
        "approval_wording": "I authorize S94 window 2 only: up to 60 new paid Google/MiniMax requests and 1,946 cumulative requests, in the unchanged frozen order, starting at $23.271661 monitored including $5 non-bounding unresolved-charge reserves. Stop between requests after one hour from admission, at the unchanged $35 cumulative stopping threshold, or at approval/public-price expiry (no later than November 2, 2026, 11:07:23 a.m. New York EST). Google and MiniMax are funded and ready. I permit sending public benchmark materials and accept possible final-request cost/time overrun, unresolved charges, incomplete coverage, dependency skips without refill, executor interruption and provisional two-judge reporting. Preserve cases, labels, scoring, holds and confirmation rules; do not tune after confirmation exposure. No retries, fallback, resume, replacement jobs or next window. This does not authorize windows 3–9."}


def audit(root, at=None):
    root = Path(root).resolve(); directory = root/DIRECTORY; at = at or s.now()
    with s.base.prior.offline_only(), patch.object(s, "Session", side_effect=AssertionError("Offline readout cannot construct writer")):
        s.require((directory/"report.json").exists(), "Closed report required")
        exit_record = s.read(root/"work/s94-launches"/RUN/"exit_observation.json")
        s.require(exit_record["mode"] == "live" and exit_record["exit_code"] == 0 and
            exit_record["report_present"] and not exit_record["automatic_restart"] and
            not exit_record["automatic_next_window"], "Normal closed supervisor required")
        f = s.checked_freeze(root); source = s.initial_seed(root)
        value, core = s._replay_one(root, directory, source, [], f); closed(value)
        s.require(value["tree_sha256"] == TREE, "Window-1 journal changed")
        report = value["report"]; records = records_for(core, report); pairs = earlier.matched(records)
        new = report["new_outcomes"]
        s.require(report["new_reserved_attempts"] == report["new_settled_attempts"] == 60 and
            Counter(v["status"] for v in new.values()) == {"accepted": 60}, "Actual closed window changed")
        new_records = []; estimated = 0
        for event in sorted((directory/"events").iterdir()):
            row = s.read(event/"reservation.json")["row"]; result = s.read(event/"result.json")
            capture = s.read(event/"transport/0001.capture.json")
            delta = s.old.engine.monitoring_delta(result["accounting"], core.contexts[row["id"]]["provider"])["delta_ticks"]
            s.require(delta is not None, "Unexpected new unknown cost")
            estimated += delta
            new_records.append({"job_id": row["id"], "kind": row["kind"], "model": row["model"],
                "stage": row["stage"], "status": result["outcome"]["status"],
                "http_status": capture["status"], "raw_sha256": capture["body_sha256"],
                "estimated_usd": s.usd(delta), "usage_status": result["accounting"]["status"]})
        s.require(source.known+estimated == core.known, "Spending conservation differs")
        saved92 = s.read(root/"data/audit/s92_window1_readout.json")
        controls = earlier.control_readout(core)
        origins = {r["job_id"]: r["origin"] for r in saved92["controls"]["records"] if r["status"] != "unreached"}
        for row in controls["records"]:
            row["origin"] = "S94 window 1" if row["job_id"] in new else origins.get(row["job_id"], "unreached")
        for row in controls["disagreements"]:
            row["origin"] = next(r["origin"] for r in controls["records"] if
                all(r[k] == row[k] for k in ("family_id", "language", "stage", "profile")) and r["kind"] == "control_first")
        controls["new_records"] = [r for r in controls["records"] if r["job_id"] in new]
        controls["new_disagreements"] = [r for r in controls["disagreements"] if r["origin"] == "S94 window 1"]
        candidates = Counter()
        for cid in core.cells:
            stages = {stage for stage in earlier.prior.STAGES if (cid, stage) in core.answers}
            candidates["complete" if len(stages) == 2 else "initial_only" if stages == {"initial"} else "unreached" if not stages else "other_partial"] += 1
        historical_rejections = saved92["rejections"]["inherited"] + saved92["rejections"]["new"]
        s.require(len(historical_rejections) == 17 and all(core.outcomes[r["job_id"]]["status"] == "rejected" for r in historical_rejections),
            "Earlier rejected results changed")
        readiness = s.read(root/"data/audit/s94_offline_verification.json")
        s.require(readiness["protocol_sha256"] == s.sha(f) and readiness["final_admission_readiness_gate_passed"] and
            all(s.old.digest((root/p).read_bytes()) == h for p, h in readiness["artifact_hashes"].items()),
            "Existing readiness evidence changed")
        packet = decision(root, f, value, core, at)
        s.require(TREE == s.base.prior.tree_hash(root, directory), "Journal changed during readout")
        return {"version": VERSION, "verified_at": s.now(), "freshness_checked_at": at, "saved_data_only": True, "new_paid_requests": 0,
            "replay": s.summary(value), "new_outcomes": dict(Counter(v["status"] for v in new.values())),
            "combined_outcomes": report["logical_outcomes"], "candidate_conversations": dict(candidates),
            "new_by_kind": dict(Counter(r["kind"] for r in new_records)),
            "job_coverage": {kind: {"planned": sum(r["kind"] == kind for r in core.rows), **dict(Counter(
                core.outcomes.get(r["id"], {"status": "unreached"})["status"] for r in core.rows if r["kind"] == kind))}
                for kind in sorted({r["kind"] for r in core.rows})},
            "judge_profiles": {j: earlier.profile([r for r in records if r["judge"] == j]) for j in JUDGES},
            **{name: earlier.grouped_coverage(records, pairs, field, values) for name, field, values in (
                ("by_model", "candidate_model", core.bundle["plan"]["candidates"]),
                ("by_language", "language", core.bundle["plan"]["languages"]),
                ("by_family", "family_id", core.bundle["catalog"]), ("by_split", "split", ("development", "confirmation")))},
            "matched": pairs, "matched_summary": earlier.match_summary(pairs),
            "missing_stage_patterns": {j: dict(Counter(";".join(k+":"+v for k, v in sorted(r["stage_status"].items()))
                for r in records if r["judge"] == j and r["score"] is None)) for j in JUDGES},
            "controls": controls, "historical_rejections": historical_rejections,
            "historical_failure_counts": dict(Counter(r["first_failure"] for r in historical_rejections)),
            "excluded_unknown": [{"job_id": k, **v} for k, v in core.outcomes.items() if v["status"] == "excluded"],
            "holds": saved92["holds"], "new_records": new_records,
            "spending": {"incremental_known_estimate_usd": s.usd(estimated), "known_cumulative_estimate_usd": s.usd(core.known),
                "unknown_reserves_usd": s.usd(core.reserve), "monitored_usd": s.usd(core.monitored),
                "new_unknown_attempts": 0, "provider_invoice_verified": False, "reserve_is_charge_bound": False},
            "verification": {"journal_tree_sha256": TREE, "stop": s.read(directory/"stop.json"),
                "supervisor_exit": exit_record, "all_frozen_bindings_match": True, "frozen_file_count": len(f["files"]),
                "source_binding_sha256": s.sha(f["plan"]["sources"]), "historical_sources_unchanged": True,
                "prior_readiness_evidence_unchanged": True, "prior_readiness_verified_at": readiness["verified_at"],
                "network_credentials_transport_writer_blocked": True, "new_rehearsal_or_framework": False,
                "script_sha256": s.old.digest((root/"scripts/broad_readout_s94.py").read_bytes())},
            "window2_decision": packet, "calibration_complete": False, "clinical_validation": False,
            "headline_mean": None, "ranking": None, "score_fitting": False, "scoring_changed": False,
            "missing_scores_are_zero": False, "holds_released": 0, "successor_authorized": False}


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    print(json.dumps(audit(Path(__file__).resolve().parents[1]), ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
