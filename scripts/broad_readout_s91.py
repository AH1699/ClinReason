"""Bounded, text-free S86+S91 readout. Saved captures only; stdout only.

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

from scripts import broad_window_s91 as w

prior = w.base.prior
require = w.require
RUN = "7d597a0d-33a1-431f-a150-bd4229b785aa"
DIRECTORY = "work/s91-runs/" + RUN
TREE = "dd1f255ab4e272e4776c7693efe7a91b36b15e28b8e324194f05678648e9841c"
PROTOCOL = "8acecb58c9436b4bdab1358ec141d38d848112687746269d2ad0418e3e0c6f35"
VERSION = "s91-consolidated-saved-readout-v1"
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
    for path, expected in ((w.old.FREEZE, 421), (w.base.FREEZE, 430), (w.FREEZE, 435)):
        f = w.read(root/path)
        require(len(f["files"]) == expected and all(w.old.digest((root/p).read_bytes()) == h
            for p, h in f["files"].items()), "Frozen file bindings differ")
        result[path] = {"file_count": expected, "protocol_sha256": w.sha(f), "all_match": True}
    return result


def closed_binding(root):
    d, launch = root/DIRECTORY, root/"work/s91-launches"/RUN
    tree = prior.tree_hash(root, d)
    source = prior.binding(root)
    require(tree == TREE and source["journal_tree_sha256"] == prior.TREE and
            source["journal_files"] == 4696, "Expected original/live journal changed")
    require(sum(p.is_file() for p in d.rglob("*")) == 1543, "S91 journal file count differs")
    exit_record = w.read(launch/"exit_observation.json")
    require(exit_record["exit_code"] == 0 and exit_record["report_present"] and
            exit_record["mode"] == "live" and not exit_record["automatic_restart"], "Closed normal launcher required")
    stop = w.read(d/"stop.json")
    require(stop["reason"] == "window_request_cap" and stop["elapsed_seconds"] < 3600, "Unexpected terminal boundary")
    return {"source": source, "s91_tree_sha256": tree, "s91_file_count": 1543,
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
            "origin": "S86" if row["id"] in core.source_outcomes else "S91" if row["id"] in core.outcomes else "unreached",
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
    require(r["new_reserved_attempts"] == r["new_settled_attempts"] == 120 and
        r["logical_outcomes"] == {"accepted": 574, "excluded": 1, "rejected": 15}, "Outcome conservation differs")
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
            rejects.append({"origin": "S91", "event": int(event.name), "job_id": row["id"],
                "judge": row["model"], "stage": row["stage"], **core.cells[row["cell_id"]],
                "http_status": capture["status"], "raw_sha256": capture["body_sha256"],
                "estimated_usd": str(Decimal(delta)/w.old.engine.TICKS),
                **prior.rejection_detail(raw, core.contexts[row["id"]])})
    saved = w.read(root/"data/audit/s89_interrupted_partial_readout.json")
    new_cost = Decimal(sum(cost.values()))/w.old.engine.TICKS
    require(new_cost + Decimal("15.040325") == Decimal(r["known_estimated_usd"]) and
        Decimal(r["known_estimated_usd"]) + Decimal(r["unknown_charge_reserves_usd"]) == Decimal(r["monitoring_usd"]), "Cost conservation differs")
    planned = Counter(x["kind"] for x in core.rows)
    job_coverage = {k: {"planned": n, **dict(Counter(core.outcomes.get(x["id"], {"status": "unreached"})["status"]
        for x in core.rows if x["kind"] == k))} for k, n in planned.items()}
    return {"version": VERSION, "read_only": True, "new_model_calls": 0, "run_directory": DIRECTORY,
        "replay": w.summary(checked), "counts": {"new_accepted": 117, "new_rejected": 3,
            "combined_accepted": 574, "combined_rejected": 15, "excluded_unknown": 1,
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
        "rejections": {"inherited": saved["rejections"], "new": rejects,
            "inherited_first_failures": saved["rejection_first_failure_counts"],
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
        "next_decision": "Decide whether to complete the existing predeclared broad-test evidence under separately scoped fresh approval, or retain this as an incomplete development-only diagnostic. Recommend completion of that existing evidence, not another small diagnostic or score fitting. This readout neither prepares nor authorizes a new window."}


def audit(root):
    root = Path(root).resolve()
    with prior.offline_only(), patch.object(w, "Session", side_effect=AssertionError("Readout cannot construct writer")):
        before = closed_binding(root)
        require(w.sha(w.checked_freeze(root)) == PROTOCOL, "Unexpected S91 protocol")
        original, cores = w.Core, []
        def make(*args, **kwargs):
            core = original(*args, **kwargs); cores.append(core); return core
        with patch.object(w, "Core", side_effect=make):
            checked = w.replay(root, root/DIRECTORY)
        require(len(cores) == 1, "Unexpected replay core count")
        value = analyze(root, checked, cores[0])
        require(before == closed_binding(root), "Bindings changed during readout")
        value["verification"] = {"before_after_binding": before, "unchanged": True,
            "network_credentials_transport_writer_blocked": True,
            "script_sha256": w.old.digest((root/"scripts/broad_readout_s91.py").read_bytes())}
        return value


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    print(json.dumps(audit(Path(__file__).resolve().parents[1]), ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
