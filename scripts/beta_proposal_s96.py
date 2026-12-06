"""Offline metadata-only beta proposal inventory. No scores or runner are built.

Only the explicit --save option creates the new manifest, refusing overwrite.
The source catalog and existing anchor validator are reused under network,
credential, transport and scorer tripwires. No saved answer is graded.
"""
import argparse
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path

from benchmark.criterion_anchors import validate_anchor_set
from benchmark.multiturn import variant_hash
from scripts.authoring_batch_s88 import catalog
from scripts.case_category_report_s95 import digest, read, reporting_only, require, FREEZE
from scripts.audit_standalone_s63 import tree_hash

ROOT = Path(__file__).resolve().parents[1]
SPEC = "data/audit/s96_beta_proposal_spec.json"
OUTPUT = "data/audit/s96_beta_subset_manifest.json"
BASELINE = "data/audit/s95_case_category_verification.json"


def preserve(root):
    receipt = read(root / BASELINE)
    for path, expected in receipt["artifact_sha256"].items():
        require(digest(root / path) == expected, "S95 artifact changed: " + path)
    frozen = read(root / FREEZE)
    for path, expected in frozen["files"].items():
        require(digest(root / path) == expected, "Frozen file changed: " + path)
    expected = receipt["snapshot_unchanged"]
    require(len(frozen["files"]) == expected["frozen_files"], "Freeze count changed")
    for rid, value in expected["journal_trees"].items():
        require(tree_hash(root, root / "work/s94-runs" / rid) == value, "Journal changed")
    for directory, count in expected["live_path_counts"].items():
        require(len(list((root / "work" / directory).iterdir())) == count, "Live state changed")
    require(digest(root / "data/audit/s94_window9_closed_readout.json") == receipt["historical_closeout_sha256"], "Closeout changed")
    require(digest(root / "data/audit/s94_window9_readout_verification.json") == receipt["historical_verification_receipt_sha256"], "Closeout receipt changed")
    return expected


def validate_spec(spec):
    require(spec["status"] == "proposal_not_adopted", "Not proposal-only")
    require(all(v is False or type(v) is int and v == 0 for v in spec["authority"].values()), "Authority expanded")
    agg = spec["aggregation_proposal"]
    for name in ("stage_weights", "category_weights", "language_weights_within_family"):
        weights = [Fraction(x) for x in agg[name].values()]
        require(all(x > 0 for x in weights) and sum(weights) == 1, "Weights invalid")
    require(agg["stage_weights"] == {"initial": "3/10", "update": "7/10"}, "S36 changed")
    require(agg["target_mean"] is None and not agg["S87_tolerances_adopted"], "Historical gate reinstated")
    require(agg["model_pass_threshold"] is None and agg["rubric_dimension_mapping"] is None, "New grading rule")


def generate(root=ROOT):
    root = Path(root)
    with reporting_only():
        baseline = preserve(root)
        spec = read(root / SPEC)
        validate_spec(spec)
        inventory = catalog(root)
        parent = read(root / "config/broad_test_s68_plan_v1.json")
        study = read(root / "config/broad_test_s85_plan_v1.json")
        paths = {SPEC, BASELINE, FREEZE, "config/benchmark.json", "config/authoring_catalog_v1.json",
                 spec["scorecard_contract"]["schema"],
                 "config/broad_test_s68_plan_v1.json", "config/broad_test_s85_plan_v1.json",
                 "config/broad_split_s85_v1.json", "benchmark/scoring_s36.py",
                 "scripts/authoring_catalog.py", "scripts/prospective_package_s85.py",
                 "scripts/authoring_batch_s88.py", "data/authoring/batch_t_selection.json",
                 "docs/OWNER_DIRECTION_2026-11-01_EN.md", "docs/OWNER_DIRECTION_2026-11-01_ZH.md",
                 "docs/CATEGORY_REPORTING_NEXT_STAGE_PLAN_2026-11-01_EN.md",
                 "data/audit/s94_window9_closed_readout.json", "data/audit/s95_case_category_report.json"}
        paths.update(receipt_path for receipt_path in read(root / BASELINE)["artifact_sha256"])
        packages = {b["batch"]: dict(b) for b in parent["batches"]}
        for b in ("s", "t"):
            packages[b] = {"cases": f"data/authoring/batch_{b}_cases.json",
                           "anchors": f"config/multiturn_criterion_anchors_batch_{b}_v1.json"}
        packages["q"]["anchors"] = study["anchor_A"]
        candidates = {}
        for b in spec["selection"]["batches"]:
            p = packages[b]
            source = read(root / p["cases"])
            anchors = read(root / p["anchors"])
            provpath = str(Path(p["cases"]).with_name(f"batch_{b}_provenance.json"))
            provenance = read(root / provpath)
            paths.update((p["cases"], p["anchors"], provpath))
            validate_anchor_set(anchors, source)
            records = {r["family_id"]: (ix, r) for ix, r in enumerate(provenance["records"])}
            require(len(records) == len(provenance["records"]), "Duplicate provenance")
            policy = {k: provenance[k] for k in ("reuse_policy", "source_policy", "privacy_scope", "rights_privacy") if k in provenance}
            require(policy, "Missing source reuse statement")
            for ix, f in enumerate(source["families"]):
                fid = f["family_id"]
                require(fid not in candidates and fid in records, "Duplicate/missing family provenance")
                require(sorted(f["variants"]) == spec["selection"]["languages"], "Language mismatch")
                for v in f["variants"].values():
                    require([t["stage_id"] for t in v["turns"]] == ["initial", "update"], "Stage mismatch")
                require(f["source_refs"] and f["transition_failure_mode"], "Missing selection evidence")
                ai, anchor = next((i, a) for i, a in enumerate(anchors["families"]) if a["family_id"] == fid)
                pi, pr = records[fid]
                hashes = {l: variant_hash(f, l) for l in f["variants"]}
                if "case_hashes" in pr:
                    require(pr["case_hashes"] == hashes, "Stale source-to-case binding")
                candidates[fid] = {
                    "batch": b, "category": f["category"], "case_pointer": f"/families/{ix}",
                    "case_hashes": hashes, "anchors_path": p["anchors"], "anchor_pointer": f"/families/{ai}",
                    "provenance_path": provpath, "provenance_pointer": f"/records/{pi}",
                    "source_refs": f["source_refs"], "source_reuse_statement": policy,
                    "author_reasoning_failure_mode": f["transition_failure_mode"],
                    "initial_acuity": f["initial_acuity"], "final_acuity": f["final_acuity"],
                    "related_families": pr.get("related_families", []),
                    "related_mechanism_groups": pr.get("related_mechanism_groups", []),
                    "source_support_granularity": "requirement_positions" if pr.get("requirement_support") else "family_level_only",
                    "open_anchor_review_question": anchor["review_question"],
                    "jurisdiction_note": pr.get("jurisdiction_limit", "Source jurisdictions differ; global-core applicability not clinically validated"),
                    "source_limit_pointer": f"{provpath}#/records/{pi}",
                    "redistribution_cleared": False,
                    "stage_requirements": {l: {t["stage_id"]: len(t["critical_requirements"]) for t in v["turns"]} for l, v in f["variants"].items()}}
        prior16 = set(study["legacy_selection"]) | {f["family_id"] for f in read(root / study["new_cases"])["families"]}
        confirmation = {"HC-MT-MEDSAFE-024": "S94_window2", "HC-MT-REASON-030": "S94_window5"}
        # Audit the excluded patient frame too: do not hide eligible cases behind
        # the declared batch list. These are public metadata files, not journals.
        anchor_options, provenance_options = {}, {}
        for path in sorted((root / "config").glob("multiturn_criterion_anchors*.json")):
            relative = str(path.relative_to(root)); paths.add(relative)
            for a in read(path)["families"]:
                anchor_options.setdefault(a["family_id"], []).append((relative, a["case_hashes"]))
        for folder in ("data/multiturn", "data/authoring"):
            for path in sorted((root / folder).glob("batch_*_provenance.json")):
                relative = str(path.relative_to(root)); paths.add(relative)
                for r in read(path).get("records", []):
                    provenance_options.setdefault(r["family_id"], []).append(relative)
        entries = []
        for e in sorted(inventory["families"], key=lambda x: x["family_id"]):
            fid = e["family_id"]
            paths.add(e["case_path"])
            row = {k: e[k] for k in ("family_id", "track", "registration", "case_path", "languages", "canonical_family_group")}
            row["historical_s85_catalog_split"] = e.get("s85_split")
            row["selected_proposal_only"] = fid in candidates
            row["clinical_validation"] = False
            if fid in candidates:
                row.update(candidates[fid])
                row["exclusion_reason"] = None
                row["evaluated_in_s94_design"] = fid in prior16
                row["exposure"] = ("confirmation_now_exposed_" + confirmation[fid] if fid in confirmation else
                    "S94_development_exposed" if fid in prior16 else
                    "authoring_only_no_S94_run_not_proven_unexposed" if row["batch"] == "t" else
                    "outside_S94_other_history_not_exhaustively_audited_treat_as_development")
                row["new_evaluation_admission"] = False
            else:
                row["category"] = e.get("category")
                row["exclusion_reason"] = ("different_single_turn_scoring_contract" if e["track"] == "alpha_single_turn" else
                    "professional_track_separate_scoring_disabled" if e["track"] == "professional" else
                    "missing_exact_anchor_or_family_specific_provenance_package_in_declared_frame")
                if e["track"] == "patient_multiturn":
                    family = next(f for f in read(root / e["case_path"])["families"] if f["family_id"] == fid)
                    exact = {l: variant_hash(family, l) for l in family["variants"]}
                    matches = [path for path, hashes in anchor_options.get(fid, []) if hashes == exact]
                    sources = provenance_options.get(fid, [])
                    require(not (matches and sources), "Metadata-eligible patient omitted: " + fid)
                    row["matching_existing_anchor_files"] = matches
                    row["family_provenance_files"] = sources
                    row["missing_metadata"] = ([] if matches else ["exact_anchor"]) + ([] if sources else ["family_provenance_record"])
            entries.append(row)
        chosen = [e for e in entries if e["selected_proposal_only"]]
        require({e["family_id"] for e in chosen} == set(candidates), "Selected case absent from catalog")
        counts = dict(Counter(e["category"] for e in chosen))
        require(len(chosen) == spec["selection"]["expected_families"] and counts == spec["selection"]["expected_categories"], "Subset differs from proposal")
        require(len(entries) == 142 and len({e["family_id"] for e in entries}) == 142, "Catalog conservation failed")
        require(len({e["canonical_family_group"] for e in chosen}) == len(chosen), "Known duplicate group selected")
        excluded = [e for e in entries if not e["selected_proposal_only"]]
        result = {
            "version": "s96-beta-subset-manifest-proposal-v1", "status": "proposal_not_adopted",
            "inventory_counts": inventory["counts"],
            "counts": {"catalog_ids": len(entries), "proposed_families": len(chosen), "proposed_language_variants": 2*len(chosen),
                       "excluded_catalog_ids": len(excluded), "categories": counts,
                       "proposed_by_registration": dict(Counter(e["registration"] for e in chosen)),
                       "exclusions": dict(Counter(e["exclusion_reason"] for e in excluded)),
                       "S94_evaluated_families": sum(e["evaluated_in_s94_design"] for e in chosen),
                       "outside_S94_not_implied_unexposed": sum(not e["evaluated_in_s94_design"] for e in chosen),
                       "source_support_granularity": dict(Counter(e["source_support_granularity"] for e in chosen)),
                       "newly_admitted": 0},
            "proposed_family_ids": [e["family_id"] for e in chosen],
            "excluded_family_ids": [e["family_id"] for e in excluded],
            "family_ledger": entries,
            "category_planned_denominators": {k: {"families": n, "per_language": n, "bilingual_cells": 2*n,
                "per_family_bilingual_weight": str(Fraction(1, 3*n)), "per_family_language_weight": str(Fraction(1, 6*n))} for k, n in sorted(counts.items())},
            "selection_uses_model_scores": False, "overall_scores_calculated": False,
            "case_categories_are_rubric_dimensions": False,
            "future_implementation_or_paid_authority": False,
            "preservation": baseline,
            "source_sha256": {p: digest(root / p) for p in sorted(paths)}}
        return result


def encoded(value):
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--save", action="store_true")
    group.add_argument("--check", action="store_true")
    args = parser.parse_args()
    value = generate()
    content = encoded(value)
    path = ROOT / OUTPUT
    if args.save:
        with path.open("x", encoding="utf-8") as stream:
            stream.write(content)
    elif args.check:
        require(path.read_text(encoding="utf-8") == content, "Manifest no longer reproduces")
    print(json.dumps({"status": "proposal_only", "counts": value["counts"], "manifest_matches": args.check,
                      "paid_calls": 0, "overall_scores_calculated": False}, indent=2))


if __name__ == "__main__":
    main()
