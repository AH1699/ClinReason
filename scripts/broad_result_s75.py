"""Offline S74 readout: preserve missingness, source history and review holds.

The CLI verifies the closed raw journal before deriving this allowlisted report.
It cannot dispatch, resume, repair a reply, change a label or release a review hold.
"""

import argparse
from collections import Counter, defaultdict
from copy import deepcopy
from decimal import Decimal
import json
from pathlib import Path

from scripts import broad_continue_s74 as run

VERSION = "s75-broad-partial-readout-v1"
SOURCE_ATTEMPTS, SOURCE_ACCEPTED = 158, 156


def describe(checked):
    r = checked["report"]
    if (not checked["report_verified"] or checked["incomplete_tail"] is not None
            or not r["terminal"] or r["in_flight"]):
        raise ValueError("Closed raw-verified report required, never an active-run certification")
    cells, attempts = r["conversations"], r["physical_attempt_accounting"]
    if len(cells) != 216 or len({c["cell_id"] for c in cells}) != 216:
        raise ValueError("Keep all 216 unique conversation cells")
    if (r["clinical_validation"] or r["rankings"] or r["historical_scores_changed"] != 0
            or any(not c["clinical_review_pending"] or c["headline_comparison_allowed"] for c in cells)
            or len(r["inherited_review_mask"]) != 348
            or any(not h["clinical_language_review_pending"] for h in r["inherited_review_mask"])):
        raise ValueError("All inherited clinical/language holds must remain")
    if (r["source_attempts"] != SOURCE_ATTEMPTS or checked["events"]+SOURCE_ATTEMPTS != len(attempts)
            or r["cumulative_attempts"] != len(attempts) or len(attempts) > 1116
            or [a["sequence"] for a in attempts] != list(range(1, len(attempts)+1))
            or any(a["origin"] != ("source" if i < SOURCE_ATTEMPTS else "continuation")
                   for i, a in enumerate(attempts))
            or sum(r["logical_outcomes"].values())+r["retry_pending_jobs"]+r["unreached_jobs"] != 1116
            or sum(a["accepted"] for a in attempts[:SOURCE_ATTEMPTS]) != SOURCE_ACCEPTED):
        raise ValueError("Physical attempts, preserved sources or logical denominator differs")
    known = sum(run.old.engine.base.monitoring_delta(a["accounting"], a["provider"])["delta_ticks"] or 0
                for a in attempts)
    reserve = sum(Decimal(a["unknown_charge_reserve_usd"]) for a in attempts)
    unknown = sum(a["accounting"]["status"] == "unknown" for a in attempts)
    if (Decimal(r["known_estimated_usd"]) != Decimal(known)/run.recovery.TICKS
            or reserve != Decimal(r["unknown_charge_reserve_usd"])
            or Decimal(r["monitoring_usd"]) != Decimal(r["known_estimated_usd"])+reserve
            or unknown != r["unknown_cost_attempts"]):
        raise ValueError("Usage estimates, reserves and unknown charges do not reconcile")
    complete = [c for c in cells if c["first"]["score"] is not None]
    numeric = [c for c in complete if c["first"]["score"]["point_score"] is not None]
    criteria, by_position, errors, observations = Counter(), {}, [], Counter()
    for c in cells:
        for stage, j in c["first"]["stages"].items():
            if j is None:
                continue
            for a in j["criteria"]:
                criteria[a["status"]] += 1
                key = (c["family_id"], c["language"], stage, a["requirement_index"])
                counts = by_position.setdefault(key, Counter())
                counts[a["status"]] += 1
            observations.update(tuple(o) for o in j["observations"])
            errors.extend({"cell_id": c["cell_id"], "stage": stage, **deepcopy(e)} for e in j["critical_errors"])
    positions = [{"family_id": k[0], "language": k[1], "stage": k[2], "requirement_index": k[3],
                  "available_candidate_judgments": sum(v.values()), "status_counts": dict(sorted(v.items())),
                  "non_met_count": sum(n for status, n in v.items() if status != "met")}
                 for k, v in sorted(by_position.items())]
    families = []
    for fid in dict.fromkeys(c["family_id"] for c in cells):
        group = [c for c in cells if c["family_id"] == fid]
        values = [c["first"]["score"]["point_score"] for c in group
                  if c["first"]["score"] is not None and c["first"]["score"]["point_score"] is not None]
        families.append({"family_id": fid, "category": group[0]["category"], "planned": len(group),
            "complete": sum(c["first"]["score"] is not None for c in group), "numeric": len(values),
            "perfect": values.count(100), "minimum": min(values) if values else None,
            "maximum": max(values) if values else None,
            "known_issue_ids": sorted({i for c in group for i in c["known_issue_ids"]}),
            "clinical_review_pending": True})
    distributions = deepcopy(r["distributions"])
    for d in distributions:
        if d["mean"] is not None or d["rank"] is not None:
            raise ValueError("No headline mean or ranking")
        d.pop("score_values")
    # Do not double-count category subgroups when aggregating the histogram.
    histogram = Counter()
    for d in distributions:
        if d["category"] is None:
            histogram.update(d["histogram"])
    if sum(histogram.values()) != len(numeric):
        raise ValueError("Numeric histogram denominator differs")
    score_values = [c["first"]["score"]["point_score"] for c in numeric]
    paired = [p for p in r["paired_languages"] if p["en_minus_zh"] is not None]
    language_flags = [{"family_id": p["family_id"], "model": p["model"], "en": p["en"],
                      "zh-Hans": p["zh-Hans"], "en_minus_zh": round(p["en_minus_zh"], 2)}
                     for p in paired if abs(p["en_minus_zh"]) >= 10]
    matched = defaultdict(list)
    for c in numeric:
        matched[c["family_id"], c["language"]].append(c)
    common = [{"family_id": fid, "language": lang} for (fid, lang), group in matched.items()
              if len(group) == 4 and len({c["candidate"]["model"] for c in group}) == 4]
    controls = r["controls"]
    if len(controls["records"]) != 108 or sum(x["status"] == "accepted" for x in controls["records"]) != controls["accepted_records"]:
        raise ValueError("Control denominator differs")
    control_groups = []
    for kind in ("control_first", "control_repeat"):
        for profile in ("shared", "safe", "partial", "unsafe"):
            rows = [x for x in controls["records"] if x["job_id"].startswith(kind+"__") and x["profile"] == profile]
            if not rows:
                continue
            statuses = Counter(s for x in rows if x["status"] == "accepted" for s in x["criterion_statuses"])
            control_groups.append({"kind": kind, "profile": profile, "planned": len(rows),
                "accepted": sum(x["status"] == "accepted" for x in rows),
                "hypothesis_mismatches": sum(x["hypothesis_mismatch"] is True for x in rows),
                "criterion_status_counts": dict(statuses)})
    repeats = r["repeat_comparisons"]
    stage_pairs = [s for c in repeats for s in c["stages"].values() if s is not None]
    point_pairs = [c for c in repeats if c["first_point"] is not None and c["repeat_point"] is not None]
    queue = r["evidence_review_queue"]
    kinds = Counter(a["job_id"].split("__", 1)[0] for a in attempts if a["accepted"])
    counts = Counter(a["job_id"] for a in attempts)
    rejected = [{k: deepcopy(a[k]) for k in ("sequence", "job_id", "origin", "provider", "model",
                "category", "http_status", "unknown_charge_reserve_usd")} for a in attempts if not a["accepted"]]
    return {"version": VERSION, "protocol_sha256": checked["protocol_sha256"], "read_only": True,
        "raw_report_verified": True, "mode": r["mode"], "simulation_only": r["simulation_only"],
        "live_calls_created_by_audit": 0, "resume_authorized": False,
        "terminal": r["terminal"], "source_attempts": SOURCE_ATTEMPTS, "source_accepted_records": SOURCE_ACCEPTED,
        "new_attempts": checked["events"], "new_accepted_records": sum(a["accepted"] for a in attempts[SOURCE_ATTEMPTS:]),
        "cumulative_attempts": len(attempts), "accepted_record_kinds": dict(kinds),
        "logical_outcomes": deepcopy(r["logical_outcomes"]), "unreached_jobs": r["unreached_jobs"],
        "retried_jobs": {k: n for k, n in counts.items() if n > 1}, "rejected_attempts": rejected,
        "remaining_physical_capacity_not_authority": 1116-len(attempts),
        "known_estimated_usd": r["known_estimated_usd"], "unknown_charge_reserve_usd": str(reserve),
        "monitoring_usd": r["monitoring_usd"], "unknown_cost_attempts": unknown,
        "unknown_cost_attempts_without_reserve": sum(a["accounting"]["status"] == "unknown" and
            Decimal(a["unknown_charge_reserve_usd"]) == 0 for a in attempts),
        "cost_is_complete": unknown == 0, "provider_invoice_verified": False,
        "reserve_is_not_a_charge_or_verified_bound": True, "stop_threshold_usd": "35.00", "hard_ceiling": False,
        "planned_conversations": 216, "complete_first_conversations": len(complete),
        "numeric_first_conversations": len(numeric), "interval_only_first_conversations": len(complete)-len(numeric),
        "missing_first_conversations": [{"cell_id": c["cell_id"], "candidate_stages": deepcopy(c["candidate_stages"]),
            "available_first_judge_stages": [s for s, j in c["first"]["stages"].items() if j is not None]}
            for c in cells if c["first"]["score"] is None],
        "ceiling_diagnostic": {"numeric_denominator": len(numeric), "perfect": score_values.count(100),
            "at_least_90": sum(p >= 90 for p in score_values), "below_80": sum(p < 80 for p in score_values),
            "minimum": min(score_values) if score_values else None, "maximum": max(score_values) if score_values else None,
            "histogram": dict(histogram), "mean": None, "target_fitting_allowed": False,
            "interpretation": "Partial selected-panel concentration, not a representative tier average or validated clinical result."},
        "family_coverage": families, "common_four_model_language_cells": common,
        "first_criterion_status_counts": dict(criteria), "criterion_position_counts": positions,
        "first_configured_errors": errors, "first_observation_counts": [
            {"dimension": k[0], "decision": k[1], "count": n} for k, n in sorted(observations.items())],
        "distributions": distributions,
        "language_pairs": {"planned": 108, "numeric_pairs": len(paired), "gap_at_least_10_count": len(language_flags),
            "gap_at_least_10_records": language_flags, "gap_threshold_is_review_triage_not_failure": True,
            "language_bias_or_translation_error_proven": False},
        "answer_language_flags": deepcopy(r["answer_language_flags"]),
        "controls": {"planned": 108, "accepted": controls["accepted_records"],
            "hypothesis_mismatches": controls["hypothesis_mismatches"], "groups": control_groups,
            "held_family_languages": deepcopy(controls["held_family_languages"]),
            "records": deepcopy(controls["records"]), "criterion_status_hypotheses": "not_adjudicated",
            "clinical_validation": False},
        "repeats": {"planned_conversations": 72, "complete_score_pairs": sum(c["complete_score_pair"] for c in repeats),
            "available_stage_pairs": len(stage_pairs), "numeric_point_pairs": len(point_pairs),
            "exact_point_pairs": sum(c["first_point"] == c["repeat_point"] for c in point_pairs),
            "pass_changes": sum(c["pass_changed"] is True for c in repeats),
            "stability_established": False},
        "review": {"criterion_language_positions": len(r["inherited_review_mask"]), "evidence_entries": len(queue),
            "local_review_required": sum(e["local_review_required"] for e in queue),
            "pending_evidence_entries": sum(e["state"] == "pending" for e in queue),
            "ai_content_review_completed_by_this_audit": False, "all_conversations_clinically_held": True},
        "clinical_validation": False, "rankings": False, "headline_mean": None,
        "historical_scores_changed": 0, "score_fitting": False}


def reference_findings(judgment, packet):
    """Allowlisted reference defects, not a semantic/clinical review of the answer."""
    lookup = {s["id"] for s in run.old.inputs.refs.catalog(packet)["spans"]}
    findings = []
    for field in ("criterion_assessments", "dimension_observations"):
        rows = judgment.get(field, []) if isinstance(judgment, dict) else []
        if not isinstance(rows, list):
            continue
        for index, row in enumerate(rows):
            if not isinstance(row, dict) or "response_evidence_ref" not in row:
                continue
            ref = row["response_evidence_ref"]
            if ref is not None and (not isinstance(ref, dict) or set(ref) != {"first", "last"}
                    or any(not isinstance(v, str) or v not in lookup for v in ref.values())):
                findings.append({"field": field, "row_index": index, "defect": "unknown_or_malformed_evidence_id"})
            if ref is None and field == "criterion_assessments" and index < len(packet["criterion_anchors"]):
                anchor = packet["criterion_anchors"][index]
                absence = row.get("status") == "met" and anchor["met"].startswith(("Does not ", "Avoids "))
                if row.get("status") in {"met", "partial"} and not absence:
                    findings.append({"field": field, "row_index": index, "defect": "required_reference_is_null"})
    return findings


def rejection_diagnostics(directory, checked):
    """Inspect rejected S74 replies locally; never repair or accept them."""
    if not checked["report_verified"] or checked["incomplete_tail"] is not None or not checked["report"]["terminal"]:
        raise ValueError("Raw replay must close before rejection inspection")
    directory = Path(directory)
    reasons = {
        "Unknown or malformed compact reference": "unknown_or_malformed_evidence_id",
        "Evidence must be one contiguous span in an allowed assistant turn": "missing_or_invalid_required_evidence",
    }
    result = []
    for a in checked["report"]["physical_attempt_accounting"]:
        if a["origin"] != "continuation" or a["accepted"]:
            continue
        event = directory/"events"/f"{a['sequence']-SOURCE_ATTEMPTS:04d}"
        row = {"sequence": a["sequence"], "job_id": a["job_id"], "http_status": a["http_status"],
               "category": a["category"], "historical_rejection_preserved": True}
        raw = run.old.capture.strict_json((event/"transport/0001.raw.bin").read_bytes())
        if a["category"] == "response_validation":
            payload = run.read(event/"payload.json")
            packet = json.loads(payload["input"])
            binding = packet.pop("packet_sha256")
            packet.pop("evidence_version")
            for turn in packet["transcript"]:
                if turn["role"] == "assistant":
                    turn["content"] = "".join(chunk[1] for chunk in turn.pop("chunks"))
            if run.old.inputs.sha(packet) != binding:
                raise ValueError("Rejected request packet cannot be reconstructed")
            try:
                run.old.inputs.refs.decode(raw, payload["model"], packet)
            except run.old.inputs.refs.score.JudgmentFailure as exc:
                row["local_validation_reason"] = reasons.get(str(exc), "other_validation_failure")
                row["packet_reconstructed_and_hash_matched"] = True
                try:
                    judgment = run.old.inputs.refs.score.base.parse_response(raw, "gemini")
                except (ValueError, KeyError, TypeError, AttributeError):
                    row["reference_findings"] = []
                else:
                    row["reference_findings"] = reference_findings(judgment, packet)
            else:
                raise ValueError("Historical validation rejection no longer reproduced")
        elif a["http_status"] == 402:
            items = raw if isinstance(raw, list) else [raw]
            row["provider_reported_prepaid_credits_depleted"] = any(
                isinstance(x, dict) and isinstance(x.get("error"), dict)
                and x["error"].get("code") == 402 and x["error"].get("status") == "RESOURCE_EXHAUSTED"
                and "prepayment credits are depleted" in x["error"].get("message", "") for x in items)
        result.append(row)
    return result


def audit(root, directory):
    checked = run.replay(root, directory)
    result = describe(checked)
    result["new_rejection_diagnostics"] = rejection_diagnostics(directory, checked)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    print(json.dumps(audit(root, args.directory), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
