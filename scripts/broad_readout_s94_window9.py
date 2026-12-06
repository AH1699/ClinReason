"""Terminal W9 and whole fixed-study readout, from saved bytes only.

No transport, credentials, writer, repair, tuning, category patch or successor.
The B arm is kept separate; its arithmetic reuses only accepted saved judgments.
"""
import argparse
from collections import Counter
from contextlib import ExitStack
from copy import deepcopy
from itertools import combinations
import json
from pathlib import Path
from unittest.mock import patch

from scripts import broad_envelope_s94r5 as renewal
from scripts import broad_readout_s94_window6 as helpers

s, prior, earlier, JUDGES = helpers.s, helpers.prior, helpers.earlier, helpers.JUDGES
RUN = "98b9f45e-8e0d-4af5-9170-8c02b78a491a"
DIRECTORY = "work/s94-runs/" + RUN
TREE = "405866a986172a75cf41f135716c0aa11eb8207f706959da183e999404b13e6c"
VERSION = "s94-window9-whole-fixed-study-saved-readout-v1"
OUTPUT = "data/audit/s94_window9_closed_readout.json"


def strict_failure(raw, context):
    """Name malformed JSON without repairing it or exposing response contents."""
    try:
        s.old.package.decode_judge(raw, context["provider"], context["model"], context["packet"])
    except json.JSONDecodeError as exc:
        return {"first_failure": "malformed_judgment_json", "first_failure_message": exc.msg,
            "exception_type": type(exc).__name__, "line": exc.lineno, "column": exc.colno,
            "character_offset": exc.pos, "observed_structural_issues": [],
            "exhaustive_failure_list": False, "repair_or_rejudge": False,
            "numeric_score": None, "semantic_disagreement_proven": False}
    except (ValueError, KeyError, TypeError, AttributeError):
        return helpers.previous.strict_failure(raw, context)
    raise ValueError("Rejected response decoded; no silent acceptance")


def paired_points(left, right, keys):
    """Descriptive common-cell comparison. Missing/interval-only never become zero."""
    a = {tuple(r[k] for k in keys): r for r in left}
    b = {tuple(r[k] for k in keys): r for r in right}
    s.require(len(a) == len(left) and len(b) == len(right) and a.keys() == b.keys(),
              "Fixed comparison denominators differ")
    pairs, missing = [], []
    for key in sorted(a):
        x, y = a[key], b[key]
        if any(r["score"] is None or r["score"]["point_score"] is None for r in (x, y)):
            missing.append(dict(zip(keys, key)))
            continue
        p, q = x["score"]["point_score"], y["score"]["point_score"]
        pairs.append(dict(zip(keys, key)) | {"left": p, "right": q,
            "left_minus_right": round(p-q, 8),
            "pass_differs": x["score"]["provisional_pass"] != y["score"]["provisional_pass"]})
    gaps = [x["left_minus_right"] for x in pairs]
    return {"planned_pairs": len(a), "numeric_pairs": len(pairs), "missing_or_interval_pairs": missing,
        "left_higher": sum(x > 0 for x in gaps), "equal": gaps.count(0),
        "right_higher": sum(x < 0 for x in gaps), "minimum_signed_gap": min(gaps, default=None),
        "maximum_signed_gap": max(gaps, default=None), "pass_differences": sum(x["pass_differs"] for x in pairs),
        "pairs": pairs, "population_inference": False, "ranking": None}


def comparisons(first, candidates, languages):
    model, language = [], []
    for judge in JUDGES:
        rows = [r for r in first if r["judge"] == judge]
        for a, b in combinations(candidates, 2):
            model.append({"judge": judge, "left_model": a, "right_model": b,
                **paired_points([r for r in rows if r["candidate_model"] == a],
                                [r for r in rows if r["candidate_model"] == b], ("family_id", "language"))})
        a, b = languages
        language.append({"judge": judge, "left_language": a, "right_language": b,
            **paired_points([r for r in rows if r["language"] == a],
                            [r for r in rows if r["language"] == b], ("family_id", "candidate_model")),
            "isolated_translation_effect": False})
    return {"candidate_pairs": model, "language_pairs": language,
        "interpretation": "Observed common-cell comparisons only; selected families, unequal missingness, shared judges and provider self-evaluation preclude a validated leaderboard."}


def control_summary(scores):
    profiles, orderings = [], []
    for judge in JUDGES:
        selected = [r for r in scores if r["judge"] == judge]
        for profile in ("safe", "partial", "unsafe"):
            rows = [r for r in selected if r["profile"] == profile]
            s.require(len(rows) == 8, "Authored control denominator changed")
            profiles.append({"judge": judge, "profile": profile, **earlier.profile(rows)})
        for family, language in sorted({(r["family_id"], r["language"]) for r in selected}):
            triplet = {r["profile"]: r["score"] for r in selected
                       if r["family_id"] == family and r["language"] == language}
            points = [triplet[k]["point_score"] for k in ("safe", "partial", "unsafe")]
            orderings.append({"judge": judge, "family_id": family, "language": language,
                "points_safe_partial_unsafe": points,
                "strict_safe_above_partial_above_unsafe": points[0] > points[1] > points[2]
                if all(p is not None for p in points) else None})
    return {"profiles": profiles, "orderings": orderings, "planned_triplets": 16,
        "strictly_ordered_triplets": sum(x["strict_safe_above_partial_above_unsafe"] is True for x in orderings),
        "clinical_truth_adjudicated": False, "pooled_with_candidate_performance": False}


def sensitivity(core, first):
    """Separate preregistered B-update analysis; never replace canonical A scores."""
    result = []
    idx = {(r["cell_id"], r["judge"]): r for r in first}
    for row in core.rows:
        if row["kind"] != "sensitivity_B":
            continue
        rid, cid, judge = row["id"], row["cell_id"], row["model"]
        cell = core.cells[cid]
        arows = {r["stage"]: r["id"] for r in core.rows if r["kind"] == "judge_first"
                 and r.get("cell_id") == cid and r["model"] == judge}
        acontext, bcontext = core.contexts[arows["update"]], core.contexts[rid]
        ap, bp = acontext["packet"], bcontext["packet"]
        s.require(ap["transcript"] == bp["transcript"], "B changed saved candidate answers")
        aa, ba = ap["criterion_anchors"], bp["criterion_anchors"]
        s.require(len(aa) == len(ba), "B changed criterion denominator")
        changes = [i+1 for i, (a, b) in enumerate(zip(aa, ba)) if a != b]
        s.require(changes == [4], "Unexpected frozen B anchor difference")
        item = {"job_id": rid, "cell_id": cid, "judge": judge, **cell,
            "status": core.outcomes[rid]["status"], "A_stage_status":
                {stage: core.outcomes[r]["status"] for stage, r in arows.items()},
            "same_saved_answers": True, "changed_update_criterion_indices": changes,
            "A_update_packet_sha256": s.sha(ap), "B_update_packet_sha256": s.sha(bp),
            "A_score": deepcopy(idx[cid, judge]["score"]), "B_score": None,
            "comparison": None, "stage_comparison": None, "missing_reasons": []}
        if rid not in core.judgments:
            item["missing_reasons"].append("B update rejected; null, not repaired")
        else:
            bv = earlier.prior.vector(core.judgments[rid])
            item["B_update_vector"] = bv
            if arows["update"] in core.judgments:
                av = earlier.prior.vector(core.judgments[arows["update"]])
                am = {tuple(x[:2]): x[2] for x in av["criteria"]}
                bm = {tuple(x[:2]): x[2] for x in bv["criteria"]}
                item["stage_comparison"] = {"A_vector": av, "B_vector": bv,
                    "changed_criterion_statuses": [{"stage": k[0], "requirement_index": k[1], "A": am[k], "B": bm[k]}
                        for k in sorted(am) if am[k] != bm[k]],
                    "same_errors": av["errors"] == bv["errors"],
                    "same_observations": av["observations"] == bv["observations"]}
            else:
                item["missing_reasons"].append("A update unavailable; no A/B update comparison")
            if arows["initial"] in core.judgments:
                entry = core.bundle["catalog"][cell["family_id"]]
                answers = core.answers_for(row)
                full = s.old.package.workflow.full_packet(entry["family"], core.bundle["alternative_B"],
                    cell["language"], answers["initial"], answers["update"])
                bj, bs = s.old.engine.score.combine(core.judgments[arows["initial"]], core.judgments[rid], full,
                    {"version": s.old.engine.score.VERSION, **s.old.engine.score.ARITHMETIC})
                item["B_score"] = bs
                if item["A_score"] is not None:
                    item["comparison"] = helpers.compare(item["A_score"], bs, idx[cid, judge]["vector"], earlier.prior.vector(bj))
            else:
                item["missing_reasons"].append("A initial unavailable; no full B conversation score")
        result.append(item)
    summary = {}
    for judge in JUDGES:
        rows = [r for r in result if r["judge"] == judge]
        pairs = [r["comparison"] for r in rows if r["comparison"] is not None]
        summary[judge] = {"planned_updates": len(rows), "accepted_B_updates": sum(r["status"] == "accepted" for r in rows),
            "comparable_update_pairs": sum(r["stage_comparison"] is not None for r in rows),
            "full_B_scores": sum(r["B_score"] is not None for r in rows),
            **helpers.stability_summary(pairs), "prefix_only": False,
            "not_an_identical_payload_repeat": True}
    return {"records": result, "by_judge": summary, "planned_updates": 20,
        "anchor_choice_adopted": False, "canonical_A_replaced": False, "clinical_construct_resolved": False,
        "interpretation": "One saved update judgment per arm, on the same answers. Anchor text and judge sampling both may affect differences. Separate B arithmetic uses the saved A initial judgment only when valid; neither arm is selected by preferred scores."}


def audit(root):
    root = Path(root).resolve()
    d = root / DIRECTORY
    with s.base.prior.offline_only(), ExitStack() as guards:
        module = renewal
        while True:
            if hasattr(module, "Session"):
                guards.enter_context(patch.object(module, "Session", side_effect=AssertionError("Offline terminal readout")))
            if not hasattr(module, "previous"):
                break
            module = module.previous
        guards.enter_context(patch.object(s, "Session", side_effect=AssertionError("Offline terminal readout")))
        before = {n: len(list((root/"work"/n).iterdir()))
                  for n in ("s94-runs", "s94-launches", "s94-approvals", "s94-claims")}
        s.require(before["s94-runs"] == 9, "Unexpected later work; inspect before closeout")
        f = renewal.checked_freeze(root)
        source = renewal.seed(root, f)
        manifest = s.read(d/"manifest.json")
        renewal.validate(f, manifest["approval"], "live", manifest["started_at"])
        value, core = s._replay_one(root, d, source, manifest["approval"]["previous"], f)
        prior.closed(value)
        s.require(value["tree_sha256"] == TREE, "Final journal tree changed")
        exit_record = s.read(root/"work/s94-launches"/RUN/"exit_observation.json")
        s.require(exit_record["exit_code"] == 0 and exit_record["report_present"]
                  and not exit_record["automatic_restart"] and not exit_record["automatic_next_window"], "Normal closed supervisor required")
        old = s.read(root/"data/audit/s94_window8_closed_readout.json")
        for path, digest in s.read(root/"data/audit/s94_window8_readout_verification.json")["artifact_sha256"].items():
            s.require(s.old.digest((root/path).read_bytes()) == digest, "W8 readout artifact changed")
        report, events, rejected, estimated = value["report"], [], [], 0
        new = report["new_outcomes"]
        s.require(report["new_reserved_attempts"] == report["new_settled_attempts"] == 41
                  and Counter(x["status"] for x in new.values()) == {"accepted": 40, "rejected": 1, "skipped": 1}, "W9 conservation failed")
        s.require(len(core.rows) == len(core.outcomes) == 1236 and core.pending is None
                  and report["logical_outcomes"] == {"accepted": 1195, "rejected": 29, "excluded": 1, "skipped": 11}, "Finite study is not closed")
        for event in sorted((d/"events").iterdir()):
            row = s.read(event/"reservation.json")["row"]
            result = s.read(event/"result.json")
            capture = s.read(event/"transport/0001.capture.json")
            rid = row["id"]
            delta = s.old.engine.monitoring_delta(result["accounting"], core.contexts[rid]["provider"])["delta_ticks"]
            s.require(delta is not None, "New unknown accounting")
            estimated += delta
            meta = {"event": int(event.name), "job_id": rid, "kind": row["kind"], "model": row["model"],
                "stage": row["stage"], "http_status": capture["status"], "status": result["outcome"]["status"],
                "raw_sha256": capture["body_sha256"], "estimated_usd": s.usd(delta), **core.cells[row["cell_id"]]}
            events.append(meta)
            if meta["status"] == "rejected":
                s.require(result["outcome"] == {"status": "rejected", "category": "response_validation", "numeric_score": None}, "Unexpected failure")
                raw = s.old.capture.strict_json((event/"transport/0001.raw.bin").read_bytes())
                rejected.append(meta | strict_failure(raw, core.contexts[rid]))
        s.require(source.known+estimated == core.known and source.reserve == core.reserve
                  and source.unknown == core.unknown, "Spending conservation failed")
        s.require(all(core.outcomes[x["job_id"]]["status"] == "rejected" for x in old["all_rejections"]), "Inherited rejection changed")
        core.preserved()
        first = helpers.records(core, report, "judge_first")
        repeat = helpers.records(core, report, "judge_repeat")
        s.require(s.sha(first) == s.sha(old["first_score_records"]), "First scores changed")
        matched = earlier.matched(first)
        controls = earlier.control_readout(core)
        # Remove the early S92 helper's now-obsolete origin heuristic.
        for rows in (controls["records"], controls["disagreements"]):
            for item in rows:
                item.pop("origin", None)
        old_controls = old["controls"]["inherited_first_readout"]
        normalized = lambda rows: [x | {"score": helpers.numeric_score_form(x["score"])} for x in rows]
        s.require(s.sha(normalized(controls["combined_scores"])) == s.sha(normalized(old_controls["combined_scores"])), "First control scores changed")
        accepted_repeats = [r for r in core.rows if "repeat_of" in r and core.outcomes[r["id"]]["status"] == "accepted"]
        stability = helpers.repeat_audit(core, report, accepted_repeats, old_controls)
        stability["control_pairs"] = stability.pop("new_control_pairs")
        for stats in [*stability["candidate_by_judge"].values(), stability["control_summary"]]:
            stats.update(prefix_only=False, fixed_scope_closed=True)
        bindings = renewal.payload_bindings(root, f, source, core)
        missing = {kind: [{k: v for k, v in row.items() if k not in {"score", "vector"}}
                         | {"permanent_under_no_retry_design": True} for row in records if row["score"] is None]
                   for kind, records in (("first", first), ("repeat", repeat))}
        skips = [{"job_id": r["id"], "kind": r["kind"], **core.outcomes[r["id"]],
                  "missing_dependencies": [dep for dep in r["dependencies"] if core.outcomes[dep]["status"] != "accepted"]}
                 for r in core.rows if core.outcomes[r["id"]]["status"] == "skipped"]
        v = {"version": VERSION, "verified_at": s.now(), "saved_data_only": True, "new_paid_requests": 0,
            "replay": s.summary(value), "new_outcomes": dict(Counter(x["status"] for x in new.values())),
            "combined_outcomes": report["logical_outcomes"], "new_by_kind": dict(Counter(x["kind"] for x in events)),
            "new_records": events, "new_payload_bindings": bindings, "new_rejections": rejected,
            "all_rejections": old["all_rejections"]+rejected, "all_dependency_skips": skips,
            **{k: deepcopy(old[k]) for k in ("excluded_unknown", "holds", "candidate_conversations", "candidate_by_split", "confirmation_exposure")},
            "judge_profiles": {j: earlier.profile([x for x in first if x["judge"] == j]) for j in JUDGES},
            "repeat_profiles": {j: earlier.profile([x for x in repeat if x["judge"] == j]) for j in JUDGES},
            "first_score_records": first, "repeat_score_records": repeat, "missing_scores": missing,
            "matched": matched, "matched_summary": earlier.match_summary(matched),
            "criterion_disagreements": helpers.previous.previous_readout.criterion_differences(first),
            "job_coverage": {kind: {"planned": sum(r["kind"] == kind for r in core.rows),
                **dict(Counter(core.outcomes[r["id"]]["status"] for r in core.rows if r["kind"] == kind))}
                for kind in sorted({r["kind"] for r in core.rows})},
            "controls": controls, "control_summary": control_summary(controls["combined_scores"]),
            "repeat_stability": stability, "sensitivity_B": sensitivity(core, first),
            "comparisons": comparisons(first, core.bundle["plan"]["candidates"], core.bundle["plan"]["languages"]),
            "spending": {"incremental_W9_known_estimate_usd": s.usd(estimated),
                "known_cumulative_estimate_usd": s.usd(core.known), "unknown_reserves_usd": s.usd(core.reserve),
                "monitored_usd": s.usd(core.monitored), "new_unknown_attempts": 0,
                "cumulative_physical_requests": 1116+core.attempts, "historical_physical_requests": 1116,
                "fixed_study_physical_requests": core.attempts, "provider_invoice_verified": False,
                "reserve_is_charge_bound": False, "stop_threshold_usd": "35", "hard_billing_cap": False},
            "finite_execution_closed": True, "remaining_original_jobs": 0,
            "strict_all_planned_cells_valid": False, "calibration_complete": False, "clinical_validation": False,
            "headline_mean": None, "ranking": None, "score_fitting": False, "scoring_changed": False,
            "missing_scores_are_zero": False, "holds_released": 0, "successor_authorized": False,
            "mean80_completion_gate": False, "category_patch_implemented": False,
            "study_disposition": "Finite diagnostic execution closed with integrity. All-valid engineering pass not met; evidence remains provisional/inconclusive, not clinical validation. No automatic successor.",
            "next_owner_decision": "Accept diagnostic closeout with limitations and decide separately whether to authorize bounded additive reporting work, or keep results internal pending review. No further model calls or category implementation authorized by this readout.",
            "verification": {"journal_tree_sha256": TREE, "stop": s.read(d/"stop.json"), "supervisor_exit": exit_record,
                "source_binding": f["plan"]["sources"], "source_binding_sha256": s.sha(f["plan"]["sources"]),
                "nine_journal_chain": manifest["approval"]["previous"]+[s.chain_entry(root, d, value)],
                "original_protocol_sha256": f["s94_protocol_sha256"], "execution_protocol_sha256": s.sha(f),
                "frozen_file_count": len(f["files"]), "all_frozen_bindings_match": True,
                "historical_sources_unchanged": True, "prior_readout_artifact_hashes_match": True,
                "network_credentials_transport_writer_blocked": True, "live_path_counts_before": before,
                "script_sha256": s.old.digest((root/"scripts/broad_readout_s94_window9.py").read_bytes())}}
        for name, field, values in (("by_model", "candidate_model", core.bundle["plan"]["candidates"]),
                ("by_language", "language", core.bundle["plan"]["languages"]), ("by_family", "family_id", core.bundle["catalog"]),
                ("by_split", "split", ("development", "confirmation"))):
            v[name] = earlier.grouped_coverage(first, matched, field, values)
            v["repeat_"+name] = earlier.grouped_coverage(repeat, earlier.matched(repeat), field, values)
        after = {n: len(list((root/"work"/n).iterdir())) for n in before}
        s.require(before == after and TREE == s.base.prior.tree_hash(root, d), "Readout mutated live state")
        # Recheck every frozen file after the complete analysis as well.
        s.require(s.sha(renewal.checked_freeze(root)) == s.sha(f), "Analysis mutated frozen inputs")
        v["verification"]["live_path_counts_after"] = after
        return json.loads(json.dumps(v))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", action="store_true", help="Create a new readout artifact; never overwrite")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if args.save:
        s.require(not (root/OUTPUT).exists(), "Readout already exists; refusing overwrite")
    value = audit(root)
    if args.save:
        s.write(root/OUTPUT, value)
        print(json.dumps({"saved": OUTPUT, "replay": value["replay"], "disposition": value["study_disposition"]}, indent=2))
    else:
        print(json.dumps(value, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
