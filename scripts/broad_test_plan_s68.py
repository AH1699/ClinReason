"""Read-only case-binding and budget calculator. No execution or approval mode."""

import argparse
from collections import Counter
from decimal import Decimal
import hashlib
import json
from pathlib import Path

from benchmark.criterion_anchors import validate_anchor_set
from benchmark.multiturn import variant_hash
from scripts import batch_o_wording_s52

PLAN = "config/broad_test_s68_plan_v1.json"
MODELS = ["gemini-3.5-flash-lite", "gemini-3.8-flash", "MiniMax-M3.1-Flash", "MiniMax-M3"]


def public_file(root, name):
    path = Path(name)
    if path.is_absolute() or ".." in path.parts or path.parts[0] not in {"config", "data"}:
        raise ValueError("Public repository input required")
    target = root / path
    if any((root / Path(*path.parts[:i])).is_symlink() for i in range(1, len(path.parts) + 1)) or not target.is_file():
        raise ValueError("Missing or linked input")
    return target


def read(root, name):
    return json.loads(public_file(root, name).read_text(encoding="utf-8"))


def cost(count, inputs, outputs, rates):
    return Decimal(count) * (Decimal(inputs) * Decimal(rates["input_per_million"]) +
                             Decimal(outputs) * Decimal(rates["output_per_million"])) / 1000000


def build(root, plan=None):
    root = Path(root)
    p = read(root, PLAN) if plan is None else plan
    if (p["status"] != "planning_only_not_execution_ready_or_approved" or p["live_call_allowance"] != 0
            or p["budget"]["approved_stop_threshold_usd"] is not None
            or p["private_records"] or p["default_registry_changes"] or p["grok_calls"]
            or not p["new_candidate_answers"] or p["imported_historical_answers"]):
        raise ValueError("This calculator cannot authorize execution or private exports")
    if (p["languages"] != ["en", "zh-Hans"] or p["stages"] != ["initial", "update"]
            or [m["model"] for m in p["candidates"]] != MODELS
            or p["judge"]["model"] != "gemini-3.8-flash"
            or p["control_first_packets_per_language"] != 4 or p["control_repeat_packets_per_language"] != 2):
        raise ValueError("Version the matrix before changing its design")
    families, files, categories = {}, {PLAN}, Counter()
    for group in p["batches"]:
        files.update([group["cases"], group["anchors"]])
        cases, anchors = read(root, group["cases"]), read(root, group["anchors"])
        validate_anchor_set(anchors, cases)
        if group["revision"] == "s52_materialized_0.2.0":
            if group["batch"] != "o":
                raise ValueError("Only batch O uses the existing S52 derivation")
            cases, anchors, _, _ = batch_o_wording_s52.materialize(root)
            files.add(batch_o_wording_s52.DATA)
            files.add(batch_o_wording_s52.review.DATA)
        elif group["revision"] != "existing_exact_case":
            raise ValueError("Unknown case revision")
        validate_anchor_set(anchors, cases)
        by_id = {f["family_id"]: f for f in cases["families"]}
        anchor_ids = {a["family_id"] for a in anchors["families"]}
        if set(group["families"]) != anchor_ids or len(group["families"]) != len(anchor_ids):
            raise ValueError("Plan must retain every anchored family in the selected batch")
        probes = []
        if group["controls"]:
            files.add(group["controls"])
            probes = read(root, group["controls"])["probes"]
        for fid in group["families"]:
            if fid in families:
                raise ValueError("Duplicate family")
            f = by_id[fid]
            if any([t["stage_id"] for t in f["variants"][lang]["turns"]] != p["stages"] for lang in p["languages"]):
                raise ValueError("Expected two ordered turns in both languages")
            families[fid] = {"batch": group["batch"], "revision": group["revision"],
                             "case_hashes": {lang: variant_hash(f, lang) for lang in p["languages"]}}
            categories[f["category"]] += 1
            if fid in p["repeat_and_control_families"]:
                rows = [r for r in probes if r["family_id"] == fid]
                if len(rows) != 2 or {r["language"] for r in rows} != set(p["languages"]):
                    raise ValueError("Repeat/control family lacks both existing control sources")
    repeat = p["repeat_and_control_families"]
    if len(families) != 27 or len(repeat) != 9 or len(set(repeat)) != 9 or not set(repeat) <= set(families):
        raise ValueError("Expected 27 families and nine distinct fixed repeat/control families")
    for hold in p["known_holds"]:
        if hold["family"] not in families:
            raise ValueError("Known held family cannot silently disappear")
    n, languages, models, turns = len(families), len(p["languages"]), len(MODELS), len(p["stages"])
    counts = {"families": n, "language_variants": n * languages, "conversations": n * languages * models,
              "candidate_turns": n * languages * models * turns,
              "first_candidate_judgments": n * languages * models * turns,
              "repeated_candidate_judgments": len(repeat) * languages * models * turns,
              "first_controls": len(repeat) * languages * p["control_first_packets_per_language"],
              "repeated_controls": len(repeat) * languages * p["control_repeat_packets_per_language"]}
    judges = sum(counts[k] for k in ("first_candidate_judgments", "repeated_candidate_judgments", "first_controls", "repeated_controls"))
    counts.update({"all_judge_requests": judges, "maximum_requests": counts["candidate_turns"] + judges})
    budgets = {}
    for name, scenario in p["budget"]["scenarios"].items():
        rows = {m["model"]: cost(n * languages * turns, scenario["candidate_input"], out, m)
                for m, out in zip(p["candidates"], scenario["candidate_output"])}
        rows["all_judging"] = cost(judges, scenario["judge_input"], scenario["judge_output"], p["judge"])
        total = sum(rows.values())
        fallback = cost(n * languages * turns, scenario["candidate_input"], scenario["candidate_output"][3],
                        p["budget"]["m3_default_echo_monitoring_rates"])
        budgets[name] = {"line_items_usd": {k: str(v) for k, v in rows.items()}, "total_usd": str(total),
                         "total_with_m3_priority_monitoring_usd": str(total - rows["MiniMax-M3"] + fallback)}
    return {"version": p["version"], "status": p["status"], "live_calls": 0, "counts": counts,
            "categories": dict(sorted(categories.items())), "budget_scenarios": budgets,
            "proposed_stop_threshold_usd": p["budget"]["proposed_stop_threshold_usd"],
            "families": families, "source_file_hashes": {f: hashlib.sha256(public_file(root, f).read_bytes()).hexdigest() for f in sorted(files)},
            "validation_scope": "Case-anchor binding and control-source presence only; not full packet, executor, clinical or authorization readiness."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", action="store_true")
    args = parser.parse_args()
    report = build(Path(__file__).resolve().parents[1])
    if args.summary:
        report = {k: v for k, v in report.items() if k not in {"families", "source_file_hashes"}}
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
