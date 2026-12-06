"""Bounded, text-free S86+S91+S92 window-1 readout. Saved captures only; stdout only.

No credentials, transport, writer, response repair, new judgment or follow-on.
Existing replay applies the unchanged frozen scoring arithmetic.
"""
import argparse
from collections import Counter
from copy import deepcopy
from decimal import Decimal
import json
from pathlib import Path
from unittest.mock import patch

from scripts import broad_envelope_s92 as w
from scripts import broad_readout_s91 as a91

prior = w.base.prior
require = w.require
RUN = "d7bbafe5-ebd8-44b8-8d7f-2d174029a05a"
DIRECTORY = "work/s92-runs/" + RUN
TREE = "286b5a0d8a610a4566a692b93355de39ad8a789f29cf2e9d4b35854a35f1ecfa"
PROTOCOL = "b40b7c5e9cb32b2a84f3b2efbec07699ab41add741b331d2b7098107f15c6046"
VERSION = "s92-window1-saved-readout-v1"
JUDGES = prior.JUDGES


def profile(records):
    value = prior.profile(records)
    scores = [r["score"] for r in records if r["score"] is not None]
    value.update(hard_fail=sum(s["hard_fail"] for s in scores),
                 provisional_pass=sum(s["provisional_pass"] is True for s in scores))
    return value


def matched(records):
    grouped = {}
    for r in records:
        grouped.setdefault(r["cell_id"], {})[r["judge"]] = r
    result = []
    for cid, rows in grouped.items():
        if any(j not in rows or rows[j]["score"] is None for j in JUDGES):
            continue
        a, b = [rows[j] for j in JUDGES]
        pa, pb = [r["score"]["point_score"] for r in (a, b)]
        va, vb = [r["vector"] for r in (a, b)]
        result.append({"cell_id": cid, "family_id": a["family_id"], "language": a["language"], "split": a["split"],
            "candidate_model": a["candidate_model"], "gemini_point": pa, "minimax_point": pb,
            "gemini_minus_minimax": round(pa-pb, 8) if pa is not None and pb is not None else None,
            "same_criterion_error_vector": va["criteria"] == vb["criteria"] and va["errors"] == vb["errors"],
            "pass_differs": (a["score"]["provisional_pass"] != b["score"]["provisional_pass"]
                if all(r["score"]["provisional_pass"] is not None for r in (a, b)) else None)})
    return result


def grouped_coverage(records, pairs, field, values):
    result = []
    for value in values:
        selected = [r for r in records if r[field] == value]
        planned = len({r["cell_id"] for r in selected})
        usable = sum(p[field] == value for p in pairs)
        result.append({field: value, "planned_conversations": planned,
            "matched_complete": usable, "not_matched": planned-usable,
            "judges": {j: profile([r for r in selected if r["judge"] == j]) for j in JUDGES}})
    return result


def frozen_bindings(root):
    result = {}
    for path, expected in ((w.old.FREEZE, 421), (w.base.FREEZE, 430), (w.prev.FREEZE, 435), (w.FREEZE, 445)):
        f = w.read(root/path)
        require(len(f["files"]) == expected and all(w.old.digest((root/p).read_bytes()) == h
            for p, h in f["files"].items()), "Frozen file bindings differ")
        result[path] = {"file_count": expected, "protocol_sha256": w.sha(f), "all_match": True}
    return result


def closed_binding(root):
    previous = a91.closed_binding(root)
    d, launch = root/DIRECTORY, root/"work/s92-launches"/RUN
    tree = prior.tree_hash(root, d)
    require(tree == TREE, "Expected S92 journal changed")
    exit_record = w.read(launch/"exit_observation.json")
    require(exit_record["exit_code"] == 0 and exit_record["report_present"] and
        exit_record["mode"] == "live" and not exit_record["automatic_restart"] and
        not exit_record["automatic_next_window"], "Closed normal launcher required")
    stop = w.read(d/"stop.json")
    require(stop["reason"] == "one_hour_between_request_boundary" and stop["elapsed_seconds"] >= 3600,
        "Unexpected terminal boundary")
    return {"previous": previous, "s92_tree_sha256": tree,
        "s92_file_count": sum(p.is_file() for p in d.rglob("*")),
        "exit_observation": exit_record, "stop": stop, "frozen_bindings": frozen_bindings(root)}


def control_readout(core):
    rows, combined = [], []
    for row in core.rows:
        if row["kind"] not in {"control_first", "control_repeat"}:
            continue
        meta = core.bundle["records"][row["control_key"]]
        judgment = core.judgments.get(row["id"])
        rows.append({"job_id": row["id"], "judge": row["model"], "kind": row["kind"],
            "family_id": meta["family_id"], "language": row["control_key"].split("__")[1],
            "stage": row["stage"], "profile": meta["profile"],
            "origin": "S86" if row["id"] in core.bundle.get("_s86_outcomes", {}) else "S91" if row["id"] in core.source_outcomes else "S92" if row["id"] in core.outcomes else "unreached",
            "status": core.outcomes.get(row["id"], {"status": "unreached"})["status"],
            "vector": prior.vector(judgment) if judgment is not None else None})
        if row["kind"] != "control_first" or row["stage"] != "update" or judgment is None:
            continue
        fid, lang = meta["family_id"], row["control_key"].split("__")[1]
        initial = next(r for r in core.rows if r["kind"] == "control_first" and r["model"] == row["model"]
            and r["control_key"] == "__".join((fid, lang, "initial", "shared")))
        if initial["id"] not in core.judgments:
            continue
        packet = core.contexts[row["id"]]["packet"]
        entry = core.bundle["catalog"][fid]
        full = w.old.package.workflow.full_packet(entry["family"], entry["anchors"], lang,
            packet["transcript"][1]["content"], packet["transcript"][3]["content"])
        _, score = w.old.engine.score.combine(core.judgments[initial["id"]], judgment, full,
            {"version": w.old.engine.score.VERSION, **w.old.engine.score.ARITHMETIC})
        combined.append({"family_id": fid, "language": lang, "judge": row["model"],
            "profile": meta["profile"], "score": score})
    disagreements = []
    for a in rows:
        if a["judge"] != JUDGES[0] or a["vector"] is None:
            continue
        b = next(r for r in rows if r["judge"] == JUDGES[1] and all(r[k] == a[k]
            for k in ("family_id", "language", "kind", "stage", "profile")))
        if b["vector"] is None:
            continue
        av, bv = a["vector"], b["vector"]
        amap = {tuple(x[:2]): x[2] for x in av["criteria"]}
        bmap = {tuple(x[:2]): x[2] for x in bv["criteria"]}
        differences = [{"stage": k[0], "requirement_index": k[1], "gemini": amap.get(k), "minimax": bmap.get(k)}
            for k in sorted(set(amap)|set(bmap)) if amap.get(k) != bmap.get(k)]
        if differences or av["errors"] != bv["errors"]:
            disagreements.append({k: a[k] for k in ("family_id", "language", "stage", "profile", "origin")}
                | {"criteria": differences, "same_error_vector": av["errors"] == bv["errors"]})
    return {"records": rows, "combined_scores": combined, "disagreements": disagreements,
        "coverage": {j: {kind: dict(Counter(r["status"] for r in rows if r["judge"] == j and r["kind"] == kind))
            for kind in ("control_first", "control_repeat")} for j in JUDGES},
        "clinical_adjudication": False}


def analyze(root, checked, core):
    r = checked["report"]
    require(checked["report_verified"] and not checked["journal_open_or_incomplete"] and
        checked["incomplete_tail"] is None and checked["mode"] == "live", "Verified closed live run required")
    require(r["new_reserved_attempts"] == r["new_settled_attempts"] == 98 and
        r["logical_outcomes"] == {"accepted": 670, "excluded": 1, "rejected": 17}, "Outcome conservation differs")
    records = []
    for pair in r["pairs"]:
        if pair["kind"] != "judge_first":
            continue
        cell = core.cells[pair["cell_id"]]
        rows = [x for x in core.rows if x["kind"] == "judge_first" and
            x.get("cell_id") == pair["cell_id"] and x["model"] == pair["judge"]]
        value = {"cell_id": pair["cell_id"], "judge": pair["judge"], **cell,
            "split": "confirmation" if cell["family_id"] in core.bundle["split"]["confirmation_family_ids"] else "development",
            "score": deepcopy(pair["score"][1]) if pair["score"] is not None else None,
            "vector": prior.vector(pair["score"][0]) if pair["score"] is not None else None,
            "stage_status": {x["stage"]: core.outcomes.get(x["id"], {"status": "unreached"})["status"] for x in rows}}
        records.append(value)
    matches = matched(records)
    candidate_status = Counter()
    candidate_by_family = {}
    for cid, cell in core.cells.items():
        stages = {s for s in prior.STAGES if (cid, s) in core.answers}
        status = "complete" if len(stages) == 2 else "initial_only" if stages == {"initial"} else "unreached" if not stages else "other_partial"
        candidate_status[status] += 1
        candidate_by_family.setdefault(cell["family_id"], Counter())[status] += 1
    rejects, cost, usage, http, new_by_kind = [], Counter(), Counter(), Counter(), Counter()
    for event in sorted((root/DIRECTORY/"events").iterdir()):
        row = w.read(event/"reservation.json")["row"]
        result = w.read(event/"result.json")
        capture = w.read(event/"transport/0001.capture.json")
        require(all(w.old.digest((event/"transport"/p).read_bytes()) == h
            for p, h in result["capture_hashes"].items()), "Settlement capture hash differs")
        delta = w.old.engine.monitoring_delta(result["accounting"], core.contexts[row["id"]]["provider"])["delta_ticks"]
        require(delta is not None, "Unexpected new unknown accounting")
        cost[result["outcome"]["status"]] += delta
        new_by_kind[row["kind"], result["outcome"]["status"]] += 1
        usage[result["accounting"]["status"]] += 1; http[str(capture["status"])] += 1
        if result["outcome"]["status"] == "rejected":
            raw = w.old.capture.strict_json((event/"transport/0001.raw.bin").read_bytes())
            rejects.append({"origin": "S92", "event": int(event.name), "job_id": row["id"],
                "judge": row["model"], "stage": row["stage"], **core.cells[row["cell_id"]],
                "http_status": capture["status"], "raw_sha256": capture["body_sha256"],
                "estimated_usd": str(Decimal(delta)/w.old.engine.TICKS),
                **prior.rejection_detail(raw, core.contexts[row["id"]])})
    saved = w.read(root/"data/audit/s91_consolidated_readout.json")
    new_cost = Decimal(sum(cost.values()))/w.old.engine.TICKS
    require(new_cost + Decimal("16.225590") == Decimal(r["known_estimated_usd"]) and
        Decimal(r["known_estimated_usd"]) + Decimal(r["unknown_charge_reserves_usd"]) == Decimal(r["monitoring_usd"]), "Cost conservation differs")
    planned = Counter(x["kind"] for x in core.rows)
    job_coverage = {k: {"planned": n, **dict(Counter(core.outcomes.get(x["id"], {"status": "unreached"})["status"]
        for x in core.rows if x["kind"] == k))} for k, n in planned.items()}
    return {"version": VERSION, "read_only": True, "new_model_calls": 0, "run_directory": DIRECTORY,
        "replay": w.summary(checked), "counts": {"new_accepted": 96, "new_rejected": 2,
            "combined_accepted": 670, "combined_rejected": 17, "excluded_unknown": 1,
            "candidate_conversations": dict(candidate_status), "new_by_kind": [
                {"kind": k[0], "status": k[1], "count": v} for k, v in sorted(new_by_kind.items())]},
        "job_coverage": job_coverage, "candidate_by_family": candidate_by_family,
        "judge_profiles": {j: profile([x for x in records if x["judge"] == j]) for j in JUDGES},
        "by_model": grouped_coverage(records, matches, "candidate_model", core.bundle["plan"]["candidates"]),
        "by_language": grouped_coverage(records, matches, "language", core.bundle["plan"]["languages"]),
        "by_family": grouped_coverage(records, matches, "family_id", core.bundle["catalog"]),
        "by_split": grouped_coverage(records, matches, "split", ("development", "confirmation")),
        "missing_stage_patterns": {j: dict(Counter(";".join(k+":"+v for k,v in sorted(x["stage_status"].items()))
            for x in records if x["judge"] == j and x["score"] is None)) for j in JUDGES},
        "matched": matches, "matched_summary": {"complete": len(matches),
            "exact_points": sum(x["gemini_minus_minimax"] == 0 for x in matches),
            "same_criterion_error_vector": sum(x["same_criterion_error_vector"] for x in matches),
            "gap_at_least_10": sum(x["gemini_minus_minimax"] is not None and abs(x["gemini_minus_minimax"]) >= 10 for x in matches),
            "pass_differences": sum(x["pass_differs"] is True for x in matches)},
        "controls": control_readout(core),
        "throughput": throughput(root), "remaining": remaining(root, core),
        "matched_by_group": {field: {value: match_summary([p for p in matches if p[field] == value])
            for value in sorted({p[field] for p in matches})} for field in ("candidate_model", "language", "family_id")},
        "rejections": {"inherited": saved["rejections"]["inherited"] + saved["rejections"]["new"], "new": rejects,
            "inherited_first_failures": dict(Counter(x["first_failure"] for x in saved["rejections"]["inherited"] + saved["rejections"]["new"])),
            "new_first_failures": dict(Counter(x["first_failure"] for x in rejects))},
        "spending": {"new_estimated_usd": str(new_cost), "new_rejected_estimated_usd": str(Decimal(cost["rejected"])/w.old.engine.TICKS),
            "known_cumulative_estimated_usd": r["known_estimated_usd"], "unknown_reserves_usd": r["unknown_charge_reserves_usd"],
            "cumulative_monitoring_usd": r["monitoring_usd"], "new_unknown": r["new_unknown_charge_attempts"],
            "provider_invoice_verified": False, "reserves_bound_charge": False, "usage_status": dict(usage), "http_status": dict(http)},
        "bias": {j: {"same_model_complete": sum(x["score"] is not None and x["candidate_model"] == j for x in records if x["judge"] == j),
            "same_provider_complete": sum(x["score"] is not None and core.bundle["models"][x["candidate_model"]]["provider"] == core.bundle["models"][j]["provider"] for x in records if x["judge"] == j)} for j in JUDGES},
        "holds": saved["holds"], "calibration_complete": False, "clinical_validation": False,
        "headline_mean": None, "ranking": None, "score_fitting": False, "score_rules_changed": False,
        "historical_records_changed": False, "new_window_authorized": False,
        "provenance_caveat": "Inherited S90 Pulse hardcodes simulation_only:true in informational heartbeat records. Live manifest, reservations and raw HTTP captures establish the paid S91 execution. The label does not select transport. Original/frozen records remain untouched.",
        "next_decision": "Decide whether to complete the existing predeclared broad-test evidence under separately scoped fresh approval, or retain this as an incomplete development-only diagnostic. Recommend completion of that existing evidence, not another small diagnostic or score fitting. The separately frozen S93 exact 22-job tail proposal requires fresh approval; this report authorizes nothing."}


def match_summary(rows):
    deltas = [x["gemini_minus_minimax"] for x in rows if x["gemini_minus_minimax"] is not None]
    return {"matched": len(rows), "exact_points": sum(d == 0 for d in deltas),
        "gap_at_least_10": sum(abs(d) >= 10 for d in deltas),
        "pass_differences": sum(x["pass_differs"] is True for x in rows),
        "minimum_signed_gap": min(deltas) if deltas else None,
        "maximum_signed_gap": max(deltas) if deltas else None}


def remaining(root, core):
    f = w.read(root/w.FREEZE)
    spec = f["plan"]["windows"][0]
    tail = [x for x in spec["job_ids"] if x not in core.outcomes]
    selected, skipped, _ = w.eligible(core.rows, core.outcomes)
    accepted = {k for k,v in core.outcomes.items() if v["status"] == "accepted"}
    selected_map = {x["id"]: x for x in selected}
    require(len(tail) == 22 and all(x in selected_map for x in tail), "Exact tail changed")
    immediate = [x for x in tail if all(d in accepted for d in selected_map[x]["dependencies"])]
    return {"tail_job_ids": tail, "tail_ids_sha256": w.sha(tail),
        "tail_by_kind": dict(Counter(selected_map[x]["kind"] for x in tail)),
        "tail_by_family": dict(Counter(core.cells[selected_map[x]["cell_id"]]["family_id"] for x in tail)),
        "immediately_eligible": len(immediate), "dependent_on_new_answers": len(tail)-len(immediate),
        "unreached_original_rows": len(core.rows)-len(core.outcomes),
        "conditionally_eligible_original_rows": len(selected), "blocked_dependencies": skipped,
        "original_window2_admissible": False, "old_approval_reusable": False}


def throughput(root):
    directory = root/DIRECTORY
    events = sorted((directory/"events").iterdir())
    samples = []
    for event in events:
        row = w.read(event/"reservation.json")["row"]
        meta = w.read(event/"transport/0001.capture.json")
        samples.append({"model": row["model"], "kind": row["kind"], "seconds": meta["elapsed_ms"]/1000})
    stop = w.read(directory/"stop.json")
    manifest = w.read(directory/"manifest.json")
    last = w.read(events[-1]/"reservation.json")
    elapsed = stop["elapsed_seconds"]
    def distribution(values):
        values = sorted(values)
        return {"count": len(values), "sum_seconds": round(sum(values), 3),
            "median_seconds": round((values[(len(values)-1)//2]+values[len(values)//2])/2, 3),
            "maximum_seconds": max(values)}
    return {"elapsed_seconds": elapsed, "settled_requests": len(events),
        "observed_requests_per_hour": round(len(events)*3600/elapsed, 3),
        "observed_seconds_per_request_including_overhead": round(elapsed/len(events), 3),
        "120_requests_at_observed_rate_seconds": round(elapsed*120/len(events), 3),
        "22_requests_at_observed_rate_seconds": round(elapsed*22/len(events), 3),
        "capture_time": distribution([x["seconds"] for x in samples]),
        "by_model": {m: distribution([x["seconds"] for x in samples if x["model"] == m]) for m in sorted({x["model"] for x in samples})},
        "by_kind": {k: distribution([x["seconds"] for x in samples if x["kind"] == k]) for k in sorted({x["kind"] for x in samples})},
        "last_reserved_at": last["reserved_at"], "admitted_at": manifest["started_at"], "stopped_at": stop["at"],
        "provider_cause_established": False, "completion_time_guaranteed": False}


def audit(root):
    root = Path(root).resolve()
    with prior.offline_only(), patch.object(w, "Session", side_effect=AssertionError("Readout cannot construct writer")):
        before = closed_binding(root)
        f = w.checked_freeze(root)
        require(w.sha(f) == PROTOCOL, "Unexpected S92 protocol")
        source = w.initial_seed(root)
        checked, core = w._replay_one(root, root/DIRECTORY, source, [], f)
        # Controls accepted in S86 precede the S91 first controls in original order.
        s91_new = set(w.read(root/a91.DIRECTORY/"report.json")["new_outcomes"])
        core.bundle["_s86_outcomes"] = {k: v for k,v in core.source_outcomes.items() if k not in s91_new}
        value = analyze(root, checked, core)
        require(before == closed_binding(root), "Bindings changed during readout")
        value["verification"] = {"before_after_binding": before, "unchanged": True,
            "network_credentials_transport_writer_blocked": True,
            "script_sha256": w.old.digest((root/"scripts/broad_readout_s92.py").read_bytes())}
        return value


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    print(json.dumps(audit(Path(__file__).resolve().parents[1]), ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
