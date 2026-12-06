"""Read-only, allowlisted broad-run readout. Never dispatches or changes scores."""

import argparse
from collections import Counter
from copy import deepcopy
from decimal import Decimal
import json
from pathlib import Path

from scripts import broad_run_s69 as run

VERSION = "s70-broad-readout-v1"


def describe(replayed):
    report = replayed["report"]
    cells = report["conversations"]
    if len(cells) != 216 or len({c["cell_id"] for c in cells}) != 216:
        raise ValueError("All 216 unique planned conversations must remain visible")
    if any(not c["clinical_review_pending"] or c["headline_comparison_allowed"] for c in cells):
        raise ValueError("Clinical holds cannot be removed by this readout")
    if (sum(report["outcomes"].values()) + report["unresolved_reservations"] + report["unattempted_jobs"] != 1116
            or sum(report["outcomes"].get(s, 0) for s in ("accepted", "rejected")) != report["settled_attempts"]
            or len(report["attempt_accounting"]) != report["settled_attempts"]):
        raise ValueError("Attempt and job denominators differ")
    complete = [c for c in cells if c["first"]["score"] is not None]
    numeric = [c for c in complete if c["first"]["score"]["point_score"] is not None]
    repeats = report["repeat_comparisons"]
    stage_pairs = [s for r in repeats for s in r["stages"].values() if s is not None]
    point_pairs = [r for r in repeats if r["first_point"] is not None and r["repeat_point"] is not None]
    usage = {}
    for attempt in report["attempt_accounting"]:
        kind = attempt["job_id"].split("__", 1)[0]
        key = (attempt["provider"], attempt["model"], kind)
        group = usage.setdefault(key, {"provider": key[0], "model": key[1], "kind": key[2],
            "attempts": 0, "accepted": 0, "unknown_cost": 0, "input_tokens_with_known_usage": 0,
            "billable_output_tokens_with_known_usage": 0, "known_estimate_microusd": 0})
        group["attempts"] += 1
        group["accepted"] += attempt["outcome"]["status"] == "accepted"
        account = attempt["accounting"]
        group["unknown_cost"] += account["status"] == "unknown"
        group["known_estimate_microusd"] += account["undiscounted_token_estimate_microusd"] or 0
        if account["usage"] is not None:
            group["input_tokens_with_known_usage"] += account["usage"]["input_tokens"]
            group["billable_output_tokens_with_known_usage"] += account["usage"]["output_tokens_for_estimate"]
    for group in usage.values():
        group["known_estimate_usd"] = str(Decimal(group["known_estimate_microusd"])/1_000_000)
    missing = [{"cell_id": c["cell_id"], "candidate_stages": deepcopy(c["candidate_stages"]),
                "available_first_judge_stages": [s for s, j in c["first"]["stages"].items() if j is not None]}
               for c in cells if c["first"]["score"] is None]
    errors = Counter()
    criteria = Counter()
    for c in cells:
        for stage, judgment in c["first"]["stages"].items():
            if judgment is None:
                continue
            for row in judgment["criteria"]:
                criteria[row["status"]] += 1
            for row in judgment["critical_errors"]:
                errors[(c["family_id"], c["language"], stage, row["error_id"], row["severity"])] += 1
    return {"version": VERSION, "protocol_sha256": replayed["protocol_sha256"],
        "mode": report["mode"], "simulation_only": report["simulation_only"],
        "read_only": True, "live_calls_created_by_audit": 0, "raw_report_verified": replayed["report_verified"],
        "incomplete_tail": replayed["incomplete_tail"], "terminal": report["terminal"],
        "events": replayed["events"], "settled_attempts": report["settled_attempts"],
        "unresolved_reservations": report["unresolved_reservations"], "outcomes": deepcopy(report["outcomes"]),
        "unreached_jobs": report["unattempted_jobs"], "monitoring_usd": report["monitoring_usd"],
        "cost_basis": report["cost_basis"], "unknown_cost_attempts": report["unknown_cost_attempts"],
        "cost_is_complete": not report["unknown_cost_attempts"] and not report["unresolved_reservations"],
        "provider_invoice_verified": False, "stop_threshold_usd": report["effective_stop_threshold_usd"],
        "hard_ceiling": False, "closed_lanes": deepcopy(report["closed_lanes"]),
        "closed_providers": deepcopy(report["closed_providers"]), "usage_by_provider_model_job_kind": list(usage.values()),
        "planned_conversations": 216, "complete_first_conversations": len(complete),
        "numeric_first_conversations": len(numeric), "interval_only_first_conversations": len(complete)-len(numeric),
        "missing_first_conversations": missing, "first_criterion_status_counts": dict(criteria),
        "first_configured_error_counts": [{"family_id": k[0], "language": k[1], "stage": k[2],
            "error_id": k[3], "severity": k[4], "candidate_count": n} for k, n in sorted(errors.items())],
        "distributions": deepcopy(report["distributions"]), "paired_languages": deepcopy(report["paired_languages"]),
        "language_adherence_flags": deepcopy(report["answer_language_flags"]),
        "repeats": {"planned_conversations": 72, "complete_score_pairs": sum(r["complete_score_pair"] for r in repeats),
            "numeric_point_pairs": len(point_pairs), "exact_point_pairs": sum(r["first_point"] == r["repeat_point"] for r in point_pairs),
            "pass_comparisons": sum(r["pass_changed"] is not None for r in repeats),
            "pass_changes": sum(r["pass_changed"] is True for r in repeats), "available_stage_pairs": len(stage_pairs),
            "same_criterion_error_vectors": sum(r["same_criterion_error_vector"] for r in stage_pairs),
            "same_observation_vectors": sum(r["same_observations"] for r in stage_pairs),
            "same_evidence_vectors": sum(r["same_evidence"] for r in stage_pairs), "records": deepcopy(repeats)},
        "controls": deepcopy(report["controls"]),
        "review": {"criterion_language_positions": len(report["inherited_review_mask"]),
            "evidence_entries": len(report["evidence_review_queue"]),
            "local_review_required": sum(x["local_review_required"] for x in report["evidence_review_queue"]),
            "pending_evidence_entries": sum(x["state"] == "pending" for x in report["evidence_review_queue"]),
            "all_conversations_clinically_held": True, "ai_content_review_completed_by_this_audit": False},
        "clinical_validation": False, "rankings": False, "headline_mean": None,
        "score_fitting": False, "historical_scores_changed": 0,
        "interpretation": "Selected public development panel; no clinical validation, tier ranking or worldwide model-average inference."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    print(json.dumps(describe(run.replay(root, args.directory)), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
