"""One bounded, offline partial readout of the interrupted S86 journal.

No credentials, transport, writer, reply repair, rescore, or continuation mode.
Output is text-free metadata derived from the exact saved raw journal. A plan
for remaining slots is an optimistic dependency census, NOT paid authority.
"""
import argparse
from collections import Counter
from contextlib import ExitStack, contextmanager
from copy import deepcopy
from decimal import Decimal
import json
from pathlib import Path
import socket
from unittest.mock import patch

from scripts import broad_run_s86 as run
from scripts import broad_result_s83 as history
from scripts.audit_standalone_s63 import tree_hash, language_flag

VERSION = "s89-interrupted-s86-partial-readout-v1"
DIRECTORY = "work/s86-runs/3f9f69d2-c2fb-4801-900d-daf7a670306e"
TREE = "58a2d8d8535a55f0068449678816170123f57eb42270c9ba713514a24fdf02a2"
PROTOCOL = "2a6a7cb05ddc64c381c05d5e67b00ad565c9592759c73f9a9d12e60539f88a84"
HISTORY = "b55ff9e1d4a997240dca95702e0f7f4eb4d19d6f6c8760b32e372ec43f0c10c9"
STAGES = ("initial", "update")
JUDGES = ("gemini-3.8-flash", "MiniMax-M3")
sha, require = run.package.sha, run.package.require


@contextmanager
def offline_only():
    with ExitStack() as stack:
        for obj, name in ((socket, "socket"), (socket, "create_connection"),
                          (run.prior, "read_setting"), (run.prior, "tls"),
                          (run, "Session"), (run.capture.CaptureJournal, "exchange")):
            stack.enter_context(patch.object(obj, name, side_effect=AssertionError("S89 offline only")))
        yield


def binding(root):
    directory = root / DIRECTORY
    approval = run.read(directory / "manifest.json")["approval"]
    paths = run.receipt_paths(root, approval) + [root / "work/s86-approvals" / (approval["approval_id"] + ".json")]
    require(all(p.is_file() and not p.is_symlink() and p.stat().st_nlink == 1 for p in paths), "Unsafe consent records")
    return {"journal_tree_sha256": tree_hash(root, directory),
            "journal_files": sum(p.is_file() for p in directory.rglob("*")),
            "consent_sha256": {str(p.relative_to(root)): run.digest(p.read_bytes()) for p in paths}}


def profile(records):
    scores = [r["score"] for r in records if r["score"] is not None]
    points = [s["point_score"] for s in scores if s["point_score"] is not None]
    require(all(type(p) in (int, float) and 0 <= p <= 100 for p in points), "Invalid point score")
    return {"planned": len(records), "complete": len(scores), "numeric": len(points),
            "missing": len(records) - len(scores), "interval_only": len(scores) - len(points),
            "perfect": points.count(100), "at_least_90": sum(p >= 90 for p in points),
            "below_80": sum(p < 80 for p in points),
            "histogram": dict(sorted(Counter(str(p) for p in points).items())),
            "minimum": min(points) if points else None, "maximum": max(points) if points else None,
            "headline_mean": None, "rank": None, "clinical_review_pending": True}


def vector(judgment):
    return {"criteria": [(a["stage_id"], a["requirement_index"], a["status"])
                         for a in judgment["criterion_assessments"]],
            "errors": sorted((e["stage_id"], e["error_id"], e["severity"]) for e in judgment["critical_errors"]),
            "observations": [(a["dimension"], a["decision"]) for a in judgment.get("dimension_observations", [])]}


def rejection_detail(raw, context):
    """Reproduce the first strict failure, then identify structural evidence only.

    Never resolve/score a repaired copy; do not emit reply text, reasoning, or IDs
    invented by the model. Further unreported failures may exist after the first.
    """
    packet = context["packet"]
    try:
        run.package.decode_judge(raw, context["provider"], context["model"], packet)
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        messages = {"Unknown or malformed compact reference": "unknown_or_malformed_reference",
                    "Evidence must be one contiguous span in an allowed assistant turn": "required_evidence_missing_or_invalid",
                    "Malformed criterion identity or status": "criterion_identity_or_status"}
        cause = messages.get(str(exc), "other_strict_validation_failure")
        exception_type = type(exc).__name__
    else:
        raise ValueError("Previously rejected reply now decodes; do not silently accept")
    text = run.package.workflow.decode_candidate(raw, context["provider"], context["model"])["text"]
    value = run.capture.strict_json(text.encode())
    catalog = {s["id"]: s for s in run.package.old.refs.catalog(packet)["spans"]}
    issues = []
    for field in ("criterion_assessments", "dimension_observations"):
        for i, row in enumerate(value.get(field, [])):
            ref = row.get("response_evidence_ref")
            location = {"field": field, "row_index": i + 1}
            if isinstance(ref, dict):
                unknown = sum(isinstance(v, str) and v not in catalog for v in ref.values())
                if unknown: issues.append({**location, "issue": "unknown_reference_endpoint", "count": unknown})
            if field == "criterion_assessments":
                if "requirement_index" not in row:
                    issues.append({**location, "issue": "missing_requirement_index"})
                if i < len(packet["criterion_anchors"]):
                    anchor = packet["criterion_anchors"][i]
                    absence = row.get("status") == "met" and anchor["met"].startswith(("Does not ", "Avoids "))
                    if ref is None and row.get("status") in {"met", "partial"} and not absence:
                        issues.append({**location, "issue": "required_reference_null"})
    return {"first_failure": cause, "exception_type": exception_type,
            "observed_structural_issues": issues, "exhaustive_failure_list": False,
            "repair_or_rejudge": False, "numeric_score": None, "semantic_disagreement_proven": False}


def remaining_plan(rows, outcomes, pending_id, bundle, monitoring):
    """Dependency-only accounting; no Engine.prepare/dispatch or simulated scores."""
    ids = [r["id"] for r in rows]
    require(len(ids) == len(set(ids)) and pending_id in ids and pending_id not in outcomes, "Invalid pending job")
    available, seen, selected, skipped = set(), set(), [], []
    for row in rows:
        rid = row["id"]
        require(set(row["dependencies"]) <= seen, "Forward or missing dependency")
        seen.add(rid)
        if rid in outcomes:
            if outcomes[rid]["status"] == "accepted": available.add(rid)
            continue
        if rid == pending_id: continue
        missing = [d for d in row["dependencies"] if d not in available]
        if missing:
            skipped.append({"job_id": rid, "missing_dependencies": missing})
        else:
            selected.append(deepcopy(row))
            available.add(rid)  # optimistic prospective assumption, not a result
    require(len(outcomes) + 1 + len(selected) + len(skipped) == len(rows), "Remaining plan denominator differs")
    estimates = run.package.budget(bundle, selected)
    for v in estimates.values():
        v["cumulative_monitored_scenario_usd"] = str(Decimal(monitoring) + Decimal(v["incremental_estimated_usd"]))
    pairs = {}
    for judge in bundle["plan"]["judges"]:
        for kind in ("judge_first", "judge_repeat"):
            cells = {r["cell_id"] for r in rows if r["kind"] == kind and r["model"] == judge}
            pairs[kind + ":" + judge] = sum(all(r["id"] in available for r in rows
                if r["kind"] == kind and r["model"] == judge and r.get("cell_id") == cid) for cid in cells)
    return {"live_authorized": False, "paid_writer_implemented": False, "optimistic_all_new_jobs_valid": True,
            "dynamic_byte_usage_guards_and_budget_can_reduce_coverage": True,
            "excluded_uncertain_job": pending_id, "successful_saved_jobs_reused": len([v for v in outcomes.values() if v["status"] == "accepted"]),
            "rejected_jobs_preserved_not_retried": len([v for v in outcomes.values() if v["status"] == "rejected"]),
            "maximum_new_requests": len(selected), "maximum_cumulative_requests": 1116 + len(outcomes) + 1 + len(selected),
            "by_kind": dict(Counter(r["kind"] for r in selected)), "dependency_skips": skipped,
            "remaining_job_ids_in_original_order": [r["id"] for r in selected],
            "remaining_scope_sha256": sha(selected), "optimistic_complete_pairs": pairs,
            "starting_monitoring_usd": monitoring, "proposed_unchanged_cumulative_stop_usd": "35",
            "monitored_headroom_usd": str(Decimal(35) - Decimal(monitoring)), "scenarios_at_old_rates": estimates,
            "old_rate_validity_not_rechecked": True, "fresh_scope_price_consent_required": True,
            "original_writer_resume_allowed": False, "unknown_reserve_is_not_charge_bound": True}


def describe(root, checked, core):
    report = checked["report"]
    require(not checked["report_verified"] and checked["journal_open_or_incomplete"] and
            checked["incomplete_tail"] == "before_complete_capture" and report["terminal"] is None,
            "Only this interrupted partial journal is in scope")
    require(checked["events"] == 470 and report["settled_attempts"] == 469 and
            report["logical_outcomes"] == {"accepted": 457, "rejected": 12} and core.pending is not None,
            "Saved prefix changed; inspect before analysis")
    rows = {r["id"]: r for r in core.rows}
    records, combined = [], {}
    for pair in report["pairs"]:
        row = {k: pair[k] for k in ("cell_id", "judge", "kind", "complete", "clinical_review_pending")}
        row.update(core.cells[pair["cell_id"]])
        row["split"] = "confirmation" if row["family_id"] in core.bundle["split"]["confirmation_family_ids"] else "development"
        row["score"] = deepcopy(pair["score"][1]) if pair["score"] is not None else None
        row["same_model"] = row["candidate_model"] == row["judge"]
        row["same_provider"] = core.bundle["models"][row["candidate_model"]]["provider"] == core.bundle["models"][row["judge"]]["provider"]
        selected = [r for r in core.rows if r["kind"] == row["kind"] and r.get("cell_id") == row["cell_id"] and r["model"] == row["judge"]]
        row["stage_outcomes"] = {r["stage"]: (core.outcomes[r["id"]]["status"] if r["id"] in core.outcomes else
            "uncertain_reserved" if r["id"] == core.pending["id"] else "unreached") for r in selected}
        records.append(row)
        if pair["score"] is not None: combined[row["cell_id"], row["judge"], row["kind"]] = pair["score"][0]
    candidates = [{"cell_id": cid, **cell, "stages": [s for s in STAGES if (cid, s) in core.answers]}
                  for cid, cell in core.cells.items()]
    coverage = []
    for fid in core.bundle["catalog"]:
        selected = [c for c in candidates if c["family_id"] == fid]
        coverage.append({"family_id": fid, "split": "confirmation" if fid in core.bundle["split"]["confirmation_family_ids"] else "development",
            "planned_candidate_conversations": len(selected), "complete_candidate_conversations": sum(len(c["stages"]) == 2 for c in selected),
            "initial_only_candidate_conversations": sum(c["stages"] == ["initial"] for c in selected),
            "judges": {j: profile([r for r in records if r["family_id"] == fid and r["judge"] == j and r["kind"] == "judge_first"]) for j in JUDGES}})
    first = [r for r in records if r["kind"] == "judge_first"]
    profiles = {j: {"all_planned": profile([r for r in first if r["judge"] == j]),
        "models": [{"model": m, **profile([r for r in first if r["judge"] == j and r["candidate_model"] == m])} for m in core.bundle["plan"]["candidates"]],
        "languages": [{"language": lang, **profile([r for r in first if r["judge"] == j and r["language"] == lang])} for lang in core.bundle["plan"]["languages"]],
        "splits": {s: profile([r for r in first if r["judge"] == j and r["split"] == s]) for s in ("development", "confirmation")},
        "complete_same_model": sum(r["complete"] and r["same_model"] for r in first if r["judge"] == j),
        "complete_same_provider": sum(r["complete"] and r["same_provider"] for r in first if r["judge"] == j)} for j in JUDGES}
    lookup = {(r["cell_id"], r["judge"]): r for r in first}
    matched = []
    for cid in core.cells:
        a, b = [lookup[cid, j] for j in JUDGES]
        if a["score"] is None or b["score"] is None: continue
        pa, pb = a["score"]["point_score"], b["score"]["point_score"]
        va, vb = [vector(combined[cid, j, "judge_first"]) for j in JUDGES]
        matched.append({"cell_id": cid, **core.cells[cid], "gemini_point": pa, "minimax_point": pb,
            "gemini_minus_minimax": round(pa - pb, 8) if pa is not None and pb is not None else None,
            "same_criterion_error_vector": va["criteria"] == vb["criteria"] and va["errors"] == vb["errors"],
            "same_observations": va["observations"] == vb["observations"],
            "pass_differs": (a["score"]["provisional_pass"] != b["score"]["provisional_pass"]
                if a["score"]["provisional_pass"] is not None and b["score"]["provisional_pass"] is not None else None)})
    languages = []
    for judge in JUDGES:
        for fid in core.bundle["catalog"]:
            for model in core.bundle["plan"]["candidates"]:
                by_lang = {r["language"]: r for r in first if r["family_id"] == fid and r["candidate_model"] == model and r["judge"] == judge}
                points = {lang: r["score"]["point_score"] if r["score"] else None for lang, r in by_lang.items()}
                delta = round(points["en"] - points["zh-Hans"], 8) if all(p is not None for p in points.values()) else None
                languages.append({"family_id": fid, "candidate_model": model, "judge": judge, "points": points, "en_minus_zh": delta})
    controls = []
    for row in core.rows:
        if row["kind"] not in {"control_first", "control_repeat"}: continue
        meta = core.bundle["records"][row["control_key"]]
        judgment = core.judgments.get(row["id"])
        controls.append({"job_id": row["id"], "judge": row["model"], "kind": row["kind"], **meta,
            "language": row["control_key"].split("__")[1], "status": core.outcomes.get(row["id"], {"status": "unreached"})["status"],
            "vector": vector(judgment) if judgment else None})
    control_scores = []
    for row in core.rows:
        if row["kind"] != "control_first" or row["stage"] != "update" or row["id"] not in core.judgments: continue
        meta = core.bundle["records"][row["control_key"]]
        fid, language = meta["family_id"], row["control_key"].split("__")[1]
        initial = next(r for r in core.rows if r["kind"] == "control_first" and r["model"] == row["model"] and
                       r["control_key"] == "__".join((fid, language, "initial", "shared")))
        if initial["id"] not in core.judgments: continue
        packet = core.contexts[row["id"]]["packet"]; entry = core.bundle["catalog"][fid]
        full = run.package.workflow.full_packet(entry["family"], entry["anchors"], language,
                packet["transcript"][1]["content"], packet["transcript"][3]["content"])
        _, score = run.engine.score.combine(core.judgments[initial["id"]], core.judgments[row["id"]], full,
                {"version": run.engine.score.VERSION, **run.engine.score.ARITHMETIC})
        control_scores.append({"family_id": fid, "language": language, "judge": row["model"], "profile": meta["profile"], "score": score})
    rejects, costs, usage = [], Counter(), Counter()
    for event in sorted((root / DIRECTORY / "events").iterdir()):
        if not (event / "result.json").exists(): continue
        row = run.read(event / "reservation.json")["row"]
        result = run.read(event / "result.json"); context = core.contexts[row["id"]]
        delta = run.engine.monitoring_delta(result["accounting"], context["provider"])["delta_ticks"]
        require(delta is not None, "Unexpected settled unknown cost")
        costs[(row["model"], row["kind"], result["outcome"]["status"])] += delta
        usage[result["accounting"]["status"]] += 1
        if result["outcome"]["status"] == "rejected":
            raw = run.capture.strict_json((event / "transport/0001.raw.bin").read_bytes())
            capture = run.read(event / "transport/0001.capture.json")
            rejects.append({"event": int(event.name), "job_id": row["id"], "judge": row["model"], "stage": row["stage"],
                **core.cells[row["cell_id"]], "http_status": capture["status"], "settled_estimated_usd": str(Decimal(delta) / run.engine.TICKS),
                "raw_sha256": capture["body_sha256"], **rejection_detail(raw, context)})
    known_new = Decimal(sum(costs.values())) / run.engine.TICKS
    require(known_new + Decimal("10.269913") == Decimal(report["known_estimated_usd"]), "Cost census differs")
    require(Decimal(checked["monitoring_including_unsettled_reserve_usd"]) == Decimal(report["known_estimated_usd"]) + Decimal(checked["reserves_including_unsettled_usd"]), "Pending reserve mismatch")
    status_counts = {j: dict(Counter(a["status"] for rid, v in core.judgments.items() if rows[rid]["kind"] == "judge_first" and rows[rid]["model"] == j for a in v["criterion_assessments"])) for j in JUDGES}
    remaining = remaining_plan(core.rows, core.outcomes, core.pending["id"], core.bundle, checked["monitoring_including_unsettled_reserve_usd"])
    return {"version": VERSION, "protocol_sha256": checked["protocol_sha256"], "run_directory": DIRECTORY,
        "read_only": True, "partial": True, "report_verified": False, "settled_raw_captures_verified": 469,
        "incomplete_tail": checked["incomplete_tail"], "terminal_report_synthesized": False, "resume_authorized": False,
        "counts": {"planned_jobs": len(core.rows), "reserved": 470, "settled": 469, "accepted": 457, "rejected": 12,
            "uncertain_reserved": 1, "not_yet_reserved": len(core.rows) - 470, "cumulative_reserved": 1586,
            "accepted_by_kind": report["accepted_by_kind"], "candidate_complete": sum(len(c["stages"]) == 2 for c in candidates),
            "candidate_initial_only": sum(c["stages"] == ["initial"] for c in candidates),
            "candidate_unreached": sum(not c["stages"] for c in candidates)},
        "spending": {"known_new_estimated_usd": str(known_new), "known_cumulative_estimated_usd": report["known_estimated_usd"],
            "historical_unknown_reserves_usd": "4", "unsettled_request_reserve_usd": "1", "total_reserves_usd": checked["reserves_including_unsettled_usd"],
            "settled_monitoring_usd": report["monitoring_usd"], "conservative_monitoring_usd": checked["monitoring_including_unsettled_reserve_usd"],
            "usage_status_counts": dict(usage), "provider_bill_verified": False, "reserves_are_charge_bounds": False,
            "by_model_kind_outcome": [{"model": k[0], "kind": k[1], "outcome": k[2], "estimated_usd": str(Decimal(v) / run.engine.TICKS)} for k, v in sorted(costs.items())]},
        "candidate_cells": candidates, "coverage": coverage, "judge_profiles": profiles, "first_criterion_status_counts": status_counts,
        "score_records": records, "matched_judges": matched, "matched_numeric_pairs": sum(r["gemini_minus_minimax"] is not None for r in matched),
        "matched_exact_point_pairs": sum(r["gemini_minus_minimax"] == 0 for r in matched),
        "matched_gap_at_least_10": sum(r["gemini_minus_minimax"] is not None and abs(r["gemini_minus_minimax"]) >= 10 for r in matched),
        "matched_pass_differences": sum(r["pass_differs"] is True for r in matched), "paired_languages": languages,
        "answer_language_screen": [{"cell_id": cid, "stage": stage, "flag": language_flag(a["text"], core.cells[cid]["language"])} for (cid, stage), a in core.answers.items()],
        "controls": controls, "control_combined_scores": control_scores, "control_hypotheses_clinically_adjudicated": False,
        "repeats": {"planned_conversations_per_judge": 40, "complete_per_judge": {j: sum(r["complete"] for r in records if r["kind"] == "judge_repeat" and r["judge"] == j) for j in JUDGES}, "stability_established": False},
        "sensitivity_B": {"planned": 20, "accepted": sum(rows[rid]["kind"] == "sensitivity_B" for rid in core.judgments), "resolved": False},
        "rejections": rejects, "rejection_first_failure_counts": dict(Counter(r["first_failure"] for r in rejects)),
        "pending_request": {"event": 470, **core.pending, "delivery": "unknown", "cost": "unknown", "resend_allowed": False},
        "holds": {"historical_instances": 348, "new_unreviewed_language_requirements": 56, "released": 0, "all_scores_clinically_unreviewed": True},
        "remaining_only_proposal": remaining, "calibration_complete": False, "clinical_validation": False,
        "headline_ranking": False, "score_fitting": False, "historical_score_changes": 0, "new_model_calls": 0,
        "disposition": "inconclusive_partial; remaining-only continuation potentially useful, but requires separate readiness and fresh approval"}


def audit(root):
    root = Path(root).resolve()
    with offline_only():
        before = binding(root)
        require(before["journal_tree_sha256"] == TREE, "Interrupted journal changed")
        frozen = run.checked_freeze(root)
        require(sha(frozen) == PROTOCOL, "Unexpected S86 protocol")
        past = history.audit(root)
        require(sha(past) == HISTORY == sha(run.read(root / "data/audit/s83_broad_complete_readout.json")), "Historical replay differs")
        original, cores = run.engine.Engine, []
        def make(*args, **kwargs):
            core = original(*args, **kwargs); cores.append(core); return core
        with patch.object(run.engine, "Engine", side_effect=make):
            checked = run.replay(root, root / DIRECTORY)
        require(len(cores) == 1, "Unexpected replay engine count")
        value = describe(root, checked, cores[0])
        require(before == binding(root), "Journal or consumed approval changed during audit")
        require(sha(run.checked_freeze(root)) == PROTOCOL, "Frozen input changed during audit")
    value["verification"] = {"before_after_binding": before, "journal_and_consent_unchanged": True,
        "historical_s83_replay_sha256": sha(past), "historical_source_binding": past["source_binding"],
        "frozen_files_verified": len(frozen["files"]), "credentials_network_writer_blocked": True,
        "script_sha256": run.digest((root / "scripts/broad_partial_s89.py").read_bytes()),
        "test_sha256": run.digest((root / "tests/test_broad_partial_s89.py").read_bytes())}
    return value


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    print(json.dumps(audit(Path(__file__).resolve().parents[1]), ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__": main()
