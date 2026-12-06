"""Read-only combined S70/S71 readout, with physical attempts kept separate.

This audits a closed raw-replayed run only. It never dispatches, changes labels,
removes review holds, or treats missing scores as zero.
"""

import argparse
from collections import Counter
from copy import deepcopy
from decimal import Decimal
import json
from pathlib import Path

from scripts import broad_continue_s71 as run

VERSION = "s72-broad-continuation-readout-v1"


def describe(checked):
    r = checked["report"]
    if not checked["report_verified"] or checked["incomplete_tail"] is not None or not r["terminal"] or r["in_flight"]:
        raise ValueError("Closed, fully reconstructed report required; no active-run certification")
    cells, attempts = r["conversations"], r["physical_attempt_accounting"]
    if len(cells) != 216 or len({c["cell_id"] for c in cells}) != 216:
        raise ValueError("Keep all 216 unique conversation cells")
    if any(not c["clinical_review_pending"] or c["headline_comparison_allowed"] for c in cells):
        raise ValueError("Clinical review holds must remain")
    if (r["source_attempts"] != 55 or checked["events"]+55 != len(attempts)
            or r["cumulative_attempts"] != len(attempts) or len(attempts) > 1116
            or [a["sequence"] for a in attempts] != list(range(1, len(attempts)+1))
            or any(a["origin"] != ("source" if i < 55 else "continuation") for i, a in enumerate(attempts))
            or sum(r["logical_outcomes"].values())+r["retry_pending_jobs"]+r["unreached_jobs"] != 1116):
        raise ValueError("Physical attempt or logical job denominator differs")
    known_ticks = sum(run.old.engine.base.monitoring_delta(a["accounting"], a["provider"])["delta_ticks"] or 0 for a in attempts)
    reserve = sum(Decimal(a["unknown_charge_reserve_usd"]) for a in attempts)
    unknown = sum(a["accounting"]["status"] == "unknown" for a in attempts)
    if (Decimal(r["known_estimated_usd"]) != Decimal(known_ticks)/run.recovery.TICKS
            or reserve != Decimal(r["unknown_charge_reserve_usd"])
            or Decimal(r["monitoring_usd"]) != Decimal(r["known_estimated_usd"])+reserve
            or unknown != r["unknown_cost_attempts"]):
        raise ValueError("Known costs, reserves and unknown charges do not reconcile")
    source = attempts[:55]
    new = attempts[55:]
    if sum(a["accepted"] for a in source) != 54:
        raise ValueError("Preserved source successes differ")
    usage = {}
    for a in attempts:
        key = (a["origin"], a["provider"], a["model"], a["job_id"].split("__", 1)[0])
        g = usage.setdefault(key, {"origin": key[0], "provider": key[1], "model": key[2], "kind": key[3],
            "attempts": 0, "accepted": 0, "unknown_cost": 0, "known_ticks": 0, "reserve_usd": Decimal(0)})
        g["attempts"] += 1
        g["accepted"] += a["accepted"]
        g["unknown_cost"] += a["accounting"]["status"] == "unknown"
        g["known_ticks"] += run.old.engine.base.monitoring_delta(a["accounting"], a["provider"])["delta_ticks"] or 0
        g["reserve_usd"] += Decimal(a["unknown_charge_reserve_usd"])
    for g in usage.values():
        g["known_estimated_usd"] = str(Decimal(g.pop("known_ticks"))/run.recovery.TICKS)
        g["reserve_usd"] = str(g["reserve_usd"])
    criteria, observations, errors = Counter(), Counter(), []
    for c in cells:
        for stage, j in c["first"]["stages"].items():
            if j is None: continue
            criteria.update(a["status"] for a in j["criteria"])
            observations.update(tuple(o) for o in j["observations"])
            errors.extend({"cell_id": c["cell_id"], "stage": stage, **deepcopy(e)} for e in j["critical_errors"])
    repeats = r["repeat_comparisons"]
    stage_pairs = [s for c in repeats for s in c["stages"].values() if s is not None]
    point_pairs = [c for c in repeats if c["first_point"] is not None and c["repeat_point"] is not None]
    queue = r["evidence_review_queue"]
    distributions = deepcopy(r["distributions"])
    for d in distributions:
        if d["mean"] is not None or d["rank"] is not None: raise ValueError("No ranking or headline mean")
        d.pop("score_values")
    complete = sum(c["first"]["score"] is not None for c in cells)
    counts = Counter(a["job_id"] for a in attempts)
    return {"version": VERSION, "protocol_sha256": checked["protocol_sha256"], "read_only": True,
        "mode": r["mode"], "simulation_only": r["simulation_only"], "raw_report_verified": True,
        "live_calls_created_by_audit": 0, "terminal": r["terminal"], "new_attempts": len(new),
        "source_attempts": 55, "source_accepted_records": 54, "new_accepted_records": sum(a["accepted"] for a in new),
        "cumulative_attempts": len(attempts), "logical_outcomes": deepcopy(r["logical_outcomes"]),
        "unreached_jobs": r["unreached_jobs"], "retried_jobs": {k: n for k, n in counts.items() if n > 1},
        "known_estimated_usd": r["known_estimated_usd"], "unknown_charge_reserve_usd": str(reserve),
        "monitoring_usd": r["monitoring_usd"], "unknown_cost_attempts": unknown, "cost_is_complete": unknown == 0,
        "provider_invoice_verified": False, "reserve_is_not_a_charge_or_verified_bound": True,
        "stop_threshold_usd": "35.00", "hard_ceiling": False, "cost_basis": r["cost_basis"],
        "usage_by_origin_provider_model_kind": list(usage.values()),
        "rejected_attempts": [{k: deepcopy(a[k]) for k in ("sequence", "job_id", "origin", "provider", "model",
            "category", "http_status", "unknown_charge_reserve_usd")} for a in attempts if not a["accepted"]],
        "planned_conversations": 216, "complete_first_conversations": complete, "missing_first_conversations": 216-complete,
        "first_criterion_status_counts": dict(criteria), "first_configured_errors": errors,
        "first_observation_counts": [{"dimension": k[0], "decision": k[1], "count": n} for k, n in sorted(observations.items())],
        "distributions": distributions, "paired_languages": deepcopy(r["paired_languages"]),
        "answer_language_flags": deepcopy(r["answer_language_flags"]),
        "repeats": {"planned_conversations": 72, "complete_score_pairs": sum(c["complete_score_pair"] for c in repeats),
            "available_stage_pairs": len(stage_pairs), "same_criterion_error_vectors": sum(s["same_criterion_error_vector"] for s in stage_pairs),
            "same_observation_vectors": sum(s["same_observations"] for s in stage_pairs),
            "same_evidence_vectors": sum(s["same_evidence"] for s in stage_pairs),
            "numeric_point_pairs": len(point_pairs), "exact_point_pairs": sum(c["first_point"] == c["repeat_point"] for c in point_pairs),
            "pass_changes": sum(c["pass_changed"] is True for c in repeats), "records": deepcopy(repeats)},
        "controls": deepcopy(r["controls"]), "closed_lanes": r["closed_lanes"], "closed_providers": r["closed_providers"],
        "review": {"criterion_language_positions": len(r["inherited_review_mask"]), "evidence_entries": len(queue),
            "local_review_required": sum(e["local_review_required"] for e in queue),
            "pending_evidence_entries": sum(e["state"] == "pending" for e in queue),
            "ai_content_review_completed_by_this_audit": False, "all_conversations_clinically_held": True},
        "clinical_validation": False, "rankings": False, "headline_mean": None, "score_fitting": False,
        "historical_scores_changed": 0, "interpretation": "Selected public development panel, with inherited review holds; not clinical calibration or worldwide model ranking."}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory", type=Path, required=True)
    args = p.parse_args()
    root = Path(__file__).resolve().parents[1]
    print(json.dumps(describe(run.replay(root, args.directory)), ensure_ascii=False, indent=2))


if __name__ == "__main__": main()
