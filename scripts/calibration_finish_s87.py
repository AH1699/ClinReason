"""Offline unadopted v2 illustration, not a writer, replay verifier or scorer.

Uses synthetic combined-score fixtures to test proposed point-band/precision
rules. Rejects real-run application until a later separately frozen design and
replay integration exist. Never relabels history. No credential/dispatch API.
"""
from __future__ import annotations

import argparse
from collections import Counter
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path
from statistics import mean, variance

ROOT = Path(__file__).resolve().parents[1]
CONFIG = "config/calibration_finish_s87_v2.json"
VERSION = "s87-finish-line-proposal-v2"
SPEC_SHA256 = "98816311f3e2b6b48fb7c9e63e95ca801f0e48f64cef98854ec5690d8983744c"


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                    separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def read(path):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("Duplicate JSON key")
            result[key] = value
        return result
    def bad(value):
        raise ValueError("Non-finite JSON: " + value)
    return json.loads(Path(path).read_text(), object_pairs_hook=pairs, parse_constant=bad)


def number(x):
    return type(x) in (int, float) and math.isfinite(x) and 0 <= x <= 100


def proposal(root=ROOT):
    p = read(root / CONFIG)
    if digest(p) != SPEC_SHA256:
        raise ValueError("Unadopted proposal specification changed; requires a new reviewed version")
    old = read(root / "config/broad_test_s85_plan_v1.json")
    prices = read(root / "config/broad_pricing_s85_2026-10-31.json")
    rates = {r["model"]: r for r in prices["models"]}
    n, repeats, controls = (p["illustrative_confirmation"][k] for k in
                            ("families", "repeat_families", "control_families"))
    m, l, j, stages = len(p["candidates"]), 2, 2, 2
    counts = {"candidate": n*m*l*stages, "first_judge": n*m*l*stages*j,
              "repeat_judge": repeats*m*l*stages*j,
              "control_first": controls*l*4*j, "control_repeat": controls*l*4*j}
    costs = {}
    start = Decimal("14.269913")
    for name, s in old["budget"]["scenarios"].items():
        lines = {}
        for model in p["candidates"]:
            r = rates[model]
            token_cost = (Decimal(r["input_per_million"]) * s["candidate_input"] +
                          Decimal(r["output_per_million"]) * s["candidate_output"][p["candidates"].index(model)]) / 1000000
            lines["candidate:"+model] = token_cost * (n*l*stages)
        judge_count = sum(counts[k] for k in counts if k != "candidate") // j
        for judge in p["judges"]:
            r = rates[judge]
            lines["judge:"+judge] = judge_count * (Decimal(r["input_per_million"])*s["judge_input"] +
                                      Decimal(r["output_per_million"])*s["judge_output"]) / 1000000
        total = sum(lines.values(), Decimal(0))
        costs[name] = {"line_items_usd": {k: str(v) for k,v in lines.items()},
                       "incremental_usd": str(total), "cumulative_monitored_usd": str(start+total),
                       "would_exceed_existing_35": start+total > 35,
                       "would_exceed_illustrative_100": start+total > 100}
    return {"version": p["version"], "protocol_sha256": digest(p), "counts": counts,
            "kind": "illustrative_later_sizing_not_current_adoption_or_dispatch_request",
            "next_proposed_diagnostic": p["current_next_step"],
            "target_rule": p["target_rule"], "estimand": p["estimand"],
            "denominators": p["denominators"], "uncertainty": p["uncertainty"],
            "alternative_not_selected": p["alternative_not_selected"],
            "new_physical_requests": sum(counts.values()),
            "cumulative_if_no_intervening_calls": 1116+sum(counts.values()),
            "sizing_bank_caveat": "Illustrative old-bank arithmetic only. S86 is next proposed; if it runs, later confirmation counts/budget must use its actual resulting bank, not this total.",
            "base_conversations_per_judge": n*m*l, "repeat_conversations_per_judge": repeats*m*l,
            "scenario_costs": costs, "price_snapshot_date": prices["verified_at"],
            "current_live_allowance": 0, "dispatch_ready": False,
            "blockers": ["S86 diagnostic outcome and later independent design decision pending",
                         "Illustrative 60-family preparation is NOT authorized; no successor committed",
                         "A final untouched confirmation design and its exact hashes/criteria must be separately frozen after diagnosis",
                         "Real replay integration is absent; decision aid is synthetic-only",
                         "Separate later prices, actual starting bank, funding and explicit paid approval required"],
            "existing_cumulative_stop_usd": "35.00", "illustrative_later_stop_usd": "100.00",
            "unknown_reserve_is_not_cost_bound": True, "no_automatic_followup": True}


def decide(p, manifest, evidence):
    """Deterministic hypothetical metrics/exit, restricted to synthetic fixtures.

    Manifest: 60 families {family_id, category, mechanism_group, quota,
    unexposed, excluded_from_prior_sets, repeat, control, requirement_count},
    fixture_only, frozen_before_outputs and protocol_sha256. Scores contain
    family_id/model/language/judge/score/vector/repeat_score/repeat_vector.
    Controls contain family_id/language/judge/kind/first_matches/repeat_matches.
    Null values remain missing, never score zero. Attestations are not verified
    here; real-run use is blocked, not enabled by self-asserted replay booleans.
    """
    result = {"version": p["version"], "decision": "stop_inconclusive", "reasons": [],
              "fixture_only": manifest.get("fixture_only") is True,
              "application_status": "unadopted_illustration_not_actual_calibration_acceptance",
              "clinical_validation": False, "historical_scores_changed": False,
              "new_call_authority": 0, "metrics": {}}
    def stop(reason):
        result["reasons"].append(reason)
        return result
    if p.get("version") != VERSION or p.get("target_rule") != {
        "selected": "point_estimate_band_each_judge", "inclusive": True,
        "precision_gate_separate": True, "whole_interval_containment_required": False,
    }:
        return stop("unsupported_or_superseded_target_contract")
    if digest(p) != SPEC_SHA256:
        return stop("changed_fixed_specification_requires_new_version")
    if manifest.get("fixture_only") is not True:
        return stop("unadopted_illustration_not_applicable_to_real_runs")
    if (manifest.get("protocol_sha256") != digest(p) or evidence.get("protocol_sha256") != digest(p)
            or evidence.get("manifest_sha256") != digest(manifest)):
        return stop("unbound_protocol_or_manifest")
    if any(evidence.get(k) is not True for k in ("closed", "raw_replay_verified", "precommitted_before_outputs")):
        return stop("active_unverified_or_posthoc_records")
    if manifest.get("frozen_before_outputs") is not True:
        return stop("manifest_not_precommitted")
    revision = evidence.get("revision_index")
    if type(revision) is not int or revision not in (0, 1):
        return stop("finite_revision_limit_invalid")
    if evidence.get("rubric_ambiguities") != []:
        return stop("unresolved_construct_or_anchor_ambiguity")
    families = manifest.get("families", [])
    if not isinstance(families, list) or len(families) != 60:
        return stop("insufficient_confirmation_breadth")
    required = {"family_id", "category", "mechanism_group", "quota", "unexposed",
                "excluded_from_prior_sets", "repeat", "control", "requirement_count"}
    if any(not isinstance(f, dict) or set(f) != required for f in families):
        return stop("malformed_family_manifest")
    if len({f["family_id"] for f in families}) != 60 or len({f["mechanism_group"] for f in families}) != 60:
        return stop("duplicate_ids_or_mechanisms")
    if any(f["unexposed"] is not True or f["excluded_from_prior_sets"] is not True or
           type(f["repeat"]) is not bool or type(f["control"]) is not bool or
           type(f["requirement_count"]) is not int or f["requirement_count"] < 1 for f in families):
        return stop("exposed_or_invalid_manifest")
    for c in p["categories"]:
        group = [f for f in families if f["category"] == c]
        if (len(group) != 20 or sum(f["repeat"] for f in group) != 4 or sum(f["control"] for f in group) != 2 or
            dict(Counter(f["quota"] for f in group)) != p["illustrative_confirmation"]["quotas_per_category"]):
            return stop("category_quota_or_repeat_control_mismatch")
    fby = {f["family_id"]: f for f in families}
    expected = {(fid,m,l,j) for fid in fby for m in p["candidates"] for l in p["languages"] for j in p["judges"]}
    scores = {}
    fields = {"family_id", "model", "language", "judge", "score", "vector", "repeat_score", "repeat_vector"}
    for row in evidence.get("scores", []):
        if not isinstance(row, dict) or set(row) != fields:
            return stop("malformed_score_row")
        key = tuple(row[k] for k in ("family_id", "model", "language", "judge"))
        if key not in expected or key in scores:
            return stop("extra_or_duplicate_score_row")
        scores[key] = row
    missing = len(expected - scores.keys()) + sum(not number(r["score"]) for r in scores.values())
    result["metrics"]["numeric_scores"] = {"required": len(expected), "missing": missing}
    if missing:
        return stop("missing_or_invalid_scores_no_imputation")
    statuses = {"met", "partial", "missed"}
    def valid_vector(v, fid):
        return (isinstance(v, list) and len(v) == fby[fid]["requirement_count"] and
                all(isinstance(x, str) and x in statuses for x in v))
    for key, row in scores.items():
        if not valid_vector(row["vector"], key[0]):
            return stop("missing_unclear_or_invalid_criterion_vector")
        if fby[key[0]]["repeat"]:
            if not number(row["repeat_score"]) or not valid_vector(row["repeat_vector"], key[0]):
                return stop("missing_or_invalid_mandatory_repeat")
        elif row["repeat_score"] is not None or row["repeat_vector"] is not None:
            return stop("unplanned_repeat")
    ce = {(f["family_id"],l,j,k) for f in families if f["control"] for l in p["languages"]
          for j in p["judges"] for k in p["illustrative_confirmation"]["control_kinds"]}
    controls = {}
    for r in evidence.get("controls", []):
        if not isinstance(r, dict) or set(r) != {"family_id", "language", "judge", "kind", "first_matches", "repeat_matches"}:
            return stop("malformed_control")
        key = tuple(r[k] for k in ("family_id", "language", "judge", "kind"))
        if key not in ce or key in controls:
            return stop("extra_or_duplicate_control")
        controls[key] = r
    result["metrics"]["controls"] = {j: {
        "required_pairs": sum(key[2] == j for key in ce),
        "first_matching": sum(r["first_matches"] is True for k,r in controls.items() if k[2] == j),
        "repeat_matching": sum(r["repeat_matches"] is True for k,r in controls.items() if k[2] == j),
    } for j in p["judges"]}
    if controls.keys() != ce or any(r["first_matches"] is not True or r["repeat_matches"] is not True for r in controls.values()):
        return stop("missing_or_mismatched_control_including_repeats")
    t = p["thresholds"]
    judges = p["judges"]
    diffs = [scores[f,m,l,judges[0]]["score"]-scores[f,m,l,judges[1]]["score"]
             for f in fby for m in p["candidates"] for l in p["languages"]]
    flips = [((scores[f,m,l,judges[0]]["score"] >= 70) != (scores[f,m,l,judges[1]]["score"] >= 70))
             for f in fby for m in p["candidates"] for l in p["languages"]]
    disagreement = {"matched_pair_denominator": len(diffs), "family_cluster_count": len(families),
                    "mae": mean(abs(x) for x in diffs), "signed_bias": mean(diffs),
                    "fraction_within_10": mean(abs(x) <= 10 for x in diffs), "pass_flip_fraction": mean(flips)}
    result["metrics"]["judge_disagreement"] = disagreement
    failures = []
    if (disagreement["mae"] > t["judge_mean_absolute_difference"] or abs(disagreement["signed_bias"]) > t["judge_signed_bias"] or
        disagreement["fraction_within_10"] < t["judge_fraction_within_10"] or disagreement["pass_flip_fraction"] > t["judge_pass_flip_fraction"]):
        failures.append("judge_disagreement")
    out_of_band, ceiling = [], []
    for j in judges:
        selected = [r for k,r in scores.items() if k[3] == j]
        rep = [r for r in selected if fby[r["family_id"]]["repeat"]]
        rd = [abs(r["score"]-r["repeat_score"]) for r in rep]
        repeats = {"n": len(rep), "family_clusters": sum(f["repeat"] for f in families),
                   "fraction_within_5": mean(d <= 5 for d in rd),
                   "exact_vector_fraction": mean(r["vector"] == r["repeat_vector"] for r in rep),
                   "max_difference": max(rd), "pass_flips": sum((r["score"] >= 70) != (r["repeat_score"] >= 70) for r in rep)}
        if (repeats["fraction_within_5"] < t["repeat_fraction_within_5"] or repeats["exact_vector_fraction"] < t["repeat_exact_vector_fraction"] or
            repeats["max_difference"] > t["repeat_max_difference"] or repeats["pass_flips"] > t["repeat_pass_flips"]):
            failures.append("repeatability:"+j)
        # Keep every candidate/language observation in its family cluster;
        # model/language rows and judges are never independent sampling units.
        fm = {fid: mean(mean(scores[fid,m,l,j]["score"] for l in p["languages"])
                        for m in p["candidates"]) for fid in fby}
        strata = [[fm[f["family_id"]] for f in families if f["category"] == c] for c in p["categories"]]
        avg = mean(mean(x) for x in strata)
        half = t["interval_multiplier"] * math.sqrt(sum(variance(x)/len(x) for x in strata)/9)
        lo, hi = avg-half, avg+half
        gap = mean(scores[f,m,"en",j]["score"]-scores[f,m,"zh-Hans",j]["score"] for f in fby for m in p["candidates"])
        perfect = mean(r["score"] == 100 for r in selected)
        result["metrics"][j] = {"reference_mean": avg, "interval": [lo,hi], "halfwidth": half,
            "point_estimate_in_target_band": t["target_mean_low"] <= avg <= t["target_mean_high"],
            "precision_adequate": half <= t["max_interval_halfwidth"],
            "interval_containment_used_for_decision": False,
            "first_conversation_denominator": len(selected), "perfect_score_denominator": len(selected),
            "perfect_count": sum(r["score"] == 100 for r in selected),
            "uncertainty_family_clusters": len(families), "family_clusters_per_category": [len(x) for x in strata],
            "language_mean_gap_en_minus_zh": gap, "perfect_fraction": perfect, "repeat": repeats,
            "per_model": {m: mean(scores[f,m,l,j]["score"] for f in fby for l in p["languages"]) for m in p["candidates"]},
            "per_category": {c: mean(x) for c,x in zip(p["categories"],strata)},
            "per_language": {l: mean(scores[f,m,l,j]["score"] for f in fby for m in p["candidates"]) for l in p["languages"]}}
        if half > t["max_interval_halfwidth"]:
            failures.append("insufficient_precision:"+j)
        if abs(gap) > t["language_mean_gap"]:
            failures.append("language_gap:"+j)
        if perfect > t["max_perfect_fraction"]:
            ceiling.append(j)
        # V2 tests the observed mean. Crossing an interval endpoint is NOT a
        # failure; equivalence-style interval containment is not selected.
        if avg < t["target_mean_low"] or avg > t["target_mean_high"]:
            out_of_band.append(j)
    if failures:
        result["reasons"] = failures
    elif out_of_band or ceiling:
        result["decision"] = "one_bounded_revision_proposal" if revision == 0 else "stop_inconclusive"
        result["reasons"] = ["complete_stable_panel_point_target_or_ceiling_fail"]
        result["target_failure_interpretation"] = "Observed design target failed; not proof the underlying mean lies outside75–85."
        result["revision_scope"] = "One source-justified difficulty/anchor package proposal only; no score rescaling, rerun or new cases authorized."
    else:
        result["decision"] = "accept_provisional_scope"
        result["reasons"] = ["point_target_and_separate_precision_reliability_gates_met"]
    if result["fixture_only"]:
        result["claim"] = "Synthetic decision-path test only; no actual calibration acceptance."
    else:
        result["claim"] = "Real application is not supported by this unadopted illustration."
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["proposal", "decide"])
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--evidence", type=Path)
    args = parser.parse_args()
    if args.command == "proposal":
        out = proposal()
    else:
        if args.manifest is None or args.evidence is None:
            parser.error("decide requires --manifest and --evidence; never pass S83/S84")
        out = decide(read(ROOT/CONFIG), read(args.manifest), read(args.evidence))
    print(json.dumps(out, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
