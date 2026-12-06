"""Offline S82 readout: preserve missingness, source history and review holds.

The CLI verifies the closed raw journal before deriving this allowlisted report.
It cannot dispatch, resume, repair a reply, change a label or release a review hold.
"""

import argparse
from collections import Counter, defaultdict
from copy import deepcopy
from decimal import Decimal
import json
from pathlib import Path

from scripts import broad_continue_s82 as run

VERSION = "s83-closed-broad-readout-v1"
SOURCE_ATTEMPTS, SOURCE_ACCEPTED = 723, 715


def base_describe(checked):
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
            "interpretation": "Selected development-panel concentration, not a representative tier average or validated clinical result."},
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


DIRECTORY = "work/s82-runs/cb21d290-84c3-4606-9ac1-01e5b12d4297"
STAGES = ("initial", "update")
BANDS = ("below_60", "60_to_below_70", "70_to_below_80", "80_to_below_90", "90_to_below_100", "100")


def require(condition, message):
    if not condition: raise ValueError(message)


def score_profile(cells):
    scores = [c["first"]["score"] for c in cells if c["first"]["score"] is not None]
    points = [s["point_score"] for s in scores if s["point_score"] is not None]
    require(all(type(p) in (int, float) and 0 <= p <= 100 for p in points), "Invalid numeric point")
    bins = [sum(p < 60 for p in points), sum(60 <= p < 70 for p in points),
            sum(70 <= p < 80 for p in points), sum(80 <= p < 90 for p in points),
            sum(90 <= p < 100 for p in points), points.count(100)]
    return {"planned": len(cells), "complete": len(scores), "numeric": len(points),
        "missing": len(cells)-len(scores), "interval_only": len(scores)-len(points),
        "histogram": dict(zip(BANDS, bins)), "perfect": points.count(100),
        "at_least_90": sum(p >= 90 for p in points), "below_80": sum(p < 80 for p in points),
        "minimum": min(points) if points else None, "maximum": max(points) if points else None,
        "headline_mean": None, "rank": None, "clinical_review_pending": True}


def summary_vector(j):
    return ([a["status"] for a in j["criteria"]],
            sorted((e["stage_id"], e["error_id"], e["severity"]) for e in j["critical_errors"]))


def repeat_details(report):
    cells = {c["cell_id"]: c for c in report["conversations"]}
    rows, transitions, missing, stage_rows = [], [], [], []
    comparisons = report["repeat_comparisons"]
    require(len(comparisons) == len({p["cell_id"] for p in comparisons}) == 72, "Repeat denominator changed")
    for p in comparisons:
        c = cells[p["cell_id"]]
        a, b = c["first"]["score"], c["repeat"]["score"]
        complete = a is not None and b is not None
        require(c["repeated"] and p["complete_score_pair"] == complete, "Repeat completeness differs")
        points = (a["point_score"] if a else None, b["point_score"] if b else None)
        require(points == (p["first_point"], p["repeat_point"]), "Repeat score summary differs")
        pass_changed = (a["provisional_pass"] != b["provisional_pass"] if complete and
                        a["provisional_pass"] is not None and b["provisional_pass"] is not None else None)
        require(pass_changed == p["pass_changed"], "Pass-change summary differs")
        deltas = []
        for stage in STAGES:
            ja, jb = (c[phase]["stages"][stage] for phase in ("first", "repeat"))
            pair = p["stages"][stage]
            require((pair is not None) == (ja is not None and jb is not None), "Stage completeness differs")
            if pair is None: continue
            same_vector = summary_vector(ja) == summary_vector(jb)
            same_obs = ja["observations"] == jb["observations"]
            require(pair["same_criterion_error_vector"] == same_vector and
                    pair["same_observations"] == same_obs, "Repeat vector/observation summary differs")
            require(len(ja["criteria"]) == len(jb["criteria"]), "Criterion denominator changed")
            stage_rows.append({"cell_id": c["cell_id"], "stage": stage, **deepcopy(pair)})
            for ca, cb in zip(ja["criteria"], jb["criteria"]):
                require(ca["stage_id"] == cb["stage_id"] == stage and
                        ca["requirement_index"] == cb["requirement_index"], "Criterion join differs")
                if ca["status"] != cb["status"]:
                    change = {"stage": stage, "requirement_index": ca["requirement_index"],
                              "first": ca["status"], "repeat": cb["status"]}
                    deltas.append(change); transitions.append({"cell_id": c["cell_id"], **change})
        if not complete:
            missing.append({"cell_id": c["cell_id"],
                "missing_first_stages": [s for s in STAGES if c["first"]["stages"][s] is None],
                "missing_repeat_stages": [s for s in STAGES if c["repeat"]["stages"][s] is None]})
            continue
        numeric = None not in points
        rows.append({"cell_id": c["cell_id"], "family_id": c["family_id"],
            "model": c["candidate"]["model"], "language": c["language"],
            "first_point": points[0], "repeat_point": points[1],
            "repeat_minus_first": round(points[1]-points[0], 8) if numeric else None,
            "first_interval": deepcopy(a["criterion_score_interval"]),
            "repeat_interval": deepcopy(b["criterion_score_interval"]),
            "first_pass": a["provisional_pass"], "repeat_pass": b["provisional_pass"],
            "pass_changed": pass_changed,
            "exact_vectors": all(p["stages"][s]["same_criterion_error_vector"] for s in STAGES),
            "exact_observations": all(p["stages"][s]["same_observations"] for s in STAGES),
            "exact_evidence": all(p["stages"][s]["same_evidence"] for s in STAGES),
            "criterion_changes": deltas, "known_issue_ids": deepcopy(c["known_issue_ids"])})
    numeric = [p for p in rows if p["repeat_minus_first"] is not None]
    changed = [p for p in numeric if p["repeat_minus_first"] != 0]
    same_points_different_vectors = [p["cell_id"] for p in numeric
                                    if p["repeat_minus_first"] == 0 and not p["exact_vectors"]]
    return {"planned_conversations": 72, "complete_score_pairs": len(rows),
        "numeric_point_pairs": len(numeric), "interval_only_pairs": len(rows)-len(numeric),
        "exact_point_pairs": sum(p["repeat_minus_first"] == 0 for p in numeric),
        "exact_vector_pairs": sum(p["exact_vectors"] for p in rows),
        "exact_observation_pairs": sum(p["exact_observations"] for p in rows),
        "exact_evidence_pairs": sum(p["exact_evidence"] for p in rows),
        "available_stage_pairs": len(stage_rows),
        "exact_stage_vectors": sum(s["same_criterion_error_vector"] for s in stage_rows),
        "exact_stage_observations": sum(s["same_observations"] for s in stage_rows),
        "exact_stage_evidence": sum(s["same_evidence"] for s in stage_rows),
        "pass_comparable_pairs": sum(p["pass_changed"] is not None for p in rows),
        "pass_changes": sum(p["pass_changed"] is True for p in rows),
        "maximum_absolute_point_change": max((abs(p["repeat_minus_first"]) for p in numeric), default=None),
        "changed_scores": changed, "criterion_transitions": transitions, "missing_pairs": missing,
        "same_points_different_vectors": same_points_different_vectors, "pairs": rows,
        "stage_comparisons": stage_rows, "stability_established": False,
        "new_acceptance_threshold_invented": False, "one_repeat_per_selected_cell": True}


def control_details(report):
    rows = report["controls"]["records"]; lookup = {r["job_id"]: r for r in rows}
    require(len(lookup) == len(rows) == 108, "Duplicate or missing controls")
    first = [r for r in rows if r["job_id"].startswith("control_first__")]
    again = [r for r in rows if r["job_id"].startswith("control_repeat__")]
    require(len(first) == 72 and len(again) == 36, "Control phase denominator changed")
    groups = []
    for profile in ("shared", "safe", "partial", "unsafe"):
        selected = [r for r in first if r["profile"] == profile]
        accepted = [r for r in selected if r["status"] == "accepted"]
        groups.append({"profile": profile, "planned": len(selected), "accepted": len(accepted),
            "expected_error_presence_mismatches": sum(r["hypothesis_mismatch"] is True for r in accepted),
            "records_with_configured_error": sum(bool(r["configured_errors"]) for r in accepted)})
    pairs = []
    for b in again:
        a = lookup[b["job_id"].replace("control_repeat__", "control_first__", 1)]
        complete = a["status"] == b["status"] == "accepted"
        def vec(x):
            return x["criterion_statuses"], sorted((e["stage_id"], e["error_id"], e["severity"]) for e in x["configured_errors"])
        pairs.append({"job_id": b["job_id"], "profile": b["profile"], "complete": complete,
            "same_criterion_error_vector": vec(a) == vec(b) if complete else None,
            "combined_expected_error_vector_observation_mismatch": b["hypothesis_mismatch"]})
    return {"first_profiles": groups, "repeat_pairs": pairs,
        "complete_repeat_pairs": sum(p["complete"] for p in pairs),
        "exact_repeat_vectors": sum(p["same_criterion_error_vector"] is True for p in pairs),
        "repeat_profiles": dict(Counter(p["profile"] for p in pairs)),
        "first_error_presence_mismatches": sum(r["hypothesis_mismatch"] is True for r in first),
        "repeat_combined_mismatches": sum(r["hypothesis_mismatch"] is True for r in again),
        "safe_and_unsafe_update_controls_repeated": False,
        "criterion_hypotheses_clinically_adjudicated": False, "clinical_sensitivity_specificity_estimated": False}


def carry_review(report, saved):
    """Exact-entry rebinding only; do not claim a new semantic or clinical review."""
    queue = {(q["job_id"], q["field"], q["index"]): q for q in report["evidence_review_queue"]}
    require(len(queue) == len(report["evidence_review_queue"]), "Duplicate evidence entries")
    cells = {c["cell_id"]: c for c in report["conversations"]}
    slots = saved["slots"]
    require(len(slots) == len({s["id"] for s in slots}) == 96
            and run.old.inputs.sha(slots) == saved["selection_sha256"]
            and saved["independent_clinical_review"] is False, "Previous review selection changed")
    states = defaultdict(list)
    for s in slots:
        c = cells[s["cell_id"]]; stage = s["stage"]; i = s["requirement_index"]-1
        job = run.old.inputs.job_id("judge_first", s["cell_id"], stage)
        q = queue[job, "criterion_assessments", i]; a = c["first"]["stages"][stage]["criteria"][i]
        require(s["id"] == job+"/criterion:"+str(i+1)
            and (s["family_id"], s["language"], s["model"]) ==
                (c["family_id"], c["language"], c["candidate"]["model"])
            and a["requirement_index"] == i+1 and a["stage_id"] == stage
            and a["status"] == s["historical_status"]
            and q["entry_sha256"] == s["judgment_row_sha256"]
            and q["packet_sha256"] == s["packet_sha256"], "Stale/cross-cell previous review")
        states[c["cell_id"]].append(s["id"])
    unresolved, follow = set(saved["unresolved_rows"]), set(saved["follow_up_rows"])
    claims = {s["cell_id"] for s in slots if any(x["linked_row"] == s["id"] for x in saved["additional_claim_findings"])}
    concern = [cid for cid, ids in states.items() if unresolved.intersection(ids) or follow.intersection(ids) or cid in claims]
    return {"previous_readout_sha256": run.old.inputs.sha(saved), "exact_entry_binding_verified": True,
        "selected_criterion_judgments": 96, "selected_conversations": len(states),
        "conversations_with_existing_concerns": len(concern), "concern_cell_ids": sorted(concern),
        "no_objection_in_selected_scope_conversations": len(states)-len(concern),
        "conversations_outside_previous_sample": len(cells)-len(states),
        "unresolved_support_rows": len(unresolved), "follow_up_rows": len(follow),
        "additional_claim_findings": deepcopy(saved["additional_claim_findings"]),
        "current_evidence_queue_entries": len(queue), "entries_outside_previous_sample": len(queue)-96,
        "new_semantic_reviews": 0, "clinical_holds_released": 0, "s77_adopted": False}


def describe(checked, previous_review=None):
    value = base_describe(checked); r = checked["report"]
    require(r["source_attempts"] == 723 and r["version"] == run.recovery.VERSION, "Wrong recovery version")
    cells = r["conversations"]
    models = list(dict.fromkeys(c["candidate"]["model"] for c in cells))
    require(len(models) == 4, "Four candidate models required")
    common = {(x["family_id"], x["language"]) for x in value["common_four_model_language_cells"]}
    value["model_profiles"] = [{"model": m, **score_profile([c for c in cells if c["candidate"]["model"] == m])}
                               for m in models]
    value["matched_model_profiles"] = [{"model": m, **score_profile([c for c in cells
        if c["candidate"]["model"] == m and (c["family_id"], c["language"]) in common])} for m in models]
    value["category_profiles"] = [{"category": cat, **score_profile([c for c in cells if c["category"] == cat])}
                                  for cat in dict.fromkeys(c["category"] for c in cells)]
    value["repeats"] = repeat_details(r)
    value["controls"]["diagnostics"] = control_details(r)
    value["previous_review"] = carry_review(r, previous_review) if previous_review is not None else None
    value.update(source_report_sha256=run.old.inputs.sha(r), calibration_complete=False,
                 s77_adopted=False, new_semantic_reviews=0, clinical_holds_released=0)
    return value


def audit(root, directory=None):
    from contextlib import ExitStack
    from unittest.mock import patch
    import socket
    from scripts.broad_evidence_s76 import tree_hash
    root = Path(root).resolve()
    directory = run.old.prior.previous.safe_directory(root, directory or root/DIRECTORY)
    require(directory == root/DIRECTORY, "Only the exact closed S82 run is in scope")
    inputs = ("scripts/broad_result_s83.py", "tests/test_broad_result_s83.py",
              "data/audit/s76_broad_evidence_readout.json", "data/audit/s76_evidence_review.json")
    hashes = {p: run.old.digest((root/p).read_bytes()) for p in inputs}
    before = {"source": run.recovery.tree_binding(root), "current": tree_hash(root, directory)}
    with ExitStack() as stack:
        for obj, name in ((run.old.prior, "read_setting"), (run.old.prior, "tls"),
                          (socket, "socket"), (socket, "create_connection"), (run, "Session")):
            stack.enter_context(patch.object(obj, name, side_effect=AssertionError("Offline audit: no credentials/network/writer")))
        checked = run.replay(root, directory)
        saved = run.read(root/"data/audit/s76_broad_evidence_readout.json")
        require(saved["ledger_sha256"] == run.old.inputs.sha(run.read(root/"data/audit/s76_evidence_review.json")),
                "Old semantic ledger changed")
        value = describe(checked, saved)
    frozen = run.read(root/run.recovery.FREEZE)
    require(all(run.old.digest((root/p).read_bytes()) == h for p, h in frozen["files"].items()), "Frozen file changed")
    require(before == {"source": run.recovery.tree_binding(root), "current": tree_hash(root, directory)},
            "Source journal changed during audit")
    require(hashes == {p: run.old.digest((root/p).read_bytes()) for p in inputs}, "Audit input changed")
    value.update(input_file_sha256=hashes, source_binding=before, frozen_files_verified=len(frozen["files"]),
                 credentials_network_and_writer_blocked=True, source_journals_unchanged=True)
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    print(json.dumps(audit(root, args.directory), ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__": main()
