"""Bounded saved-byte window-3 closeout and original window-4 proposal.

Stdout only. Reuses strict replay/reporting; no writer, credentials, transport,
response repair, scoring change, new panel or category implementation.
"""
import argparse
from collections import Counter
from copy import deepcopy
from datetime import timedelta
from decimal import Decimal
import json
from pathlib import Path
from unittest.mock import patch

from scripts import broad_readout_s94_window2 as previous_readout

prior = previous_readout.prior
s, earlier, JUDGES = prior.s, prior.earlier, prior.JUDGES
RUN = "245b0cda-5396-4cb1-8261-c32848f74592"
DIRECTORY = "work/s94-runs/" + RUN
TREE = "f49f4f5eba7d83438b8a1ae72781529ec10be6e825019a346df642218d481b5a"
VERSION = "s94-window3-offline-readout-window4-decision-v1"


def strict_failure(raw, context):
    detail = earlier.prior.rejection_detail(raw, context)
    try:
        s.old.package.decode_judge(raw, context["provider"], context["model"], context["packet"])
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        message = str(exc)
    else:
        raise ValueError("Rejected response decoded; no silent acceptance")
    s.require(message in {"Unknown or malformed compact reference", "Evidence range or turn invalid"},
              "New first failure requires review")
    detail["first_failure_message"] = message
    if message == "Evidence range or turn invalid":
        detail["first_failure"] = "evidence_range_or_turn_invalid"
        packet = context["packet"]
        text = s.old.package.workflow.decode_candidate(raw, context["provider"], context["model"])["text"]
        value = s.old.capture.strict_json(text.encode())
        lookup = {x["id"]: x for x in s.old.package.old.refs.catalog(packet)["spans"]}
        current = 1 if packet["scoring_stage"] == "initial" else 2
        for field in ("criterion_assessments", "dimension_observations"):
            for i, row in enumerate(value.get(field, []), 1):
                ref = row["response_evidence_ref"]
                if ref is None:
                    continue
                first, last = lookup[ref["first"]], lookup[ref["last"]]
                reasons = {"crosses_assistant_turns": first["assistant_turn"] != last["assistant_turn"],
                           "reversed_range": first["start"] > last["start"],
                           "criterion_wrong_scored_turn": field == "criterion_assessments" and first["assistant_turn"] != current}
                if any(reasons.values()):
                    detail["observed_structural_issues"].append({"field": field, "row_index": i,
                        "issue": "evidence_range_or_turn_invalid", **reasons,
                        "first_assistant_turn": first["assistant_turn"], "last_assistant_turn": last["assistant_turn"],
                        "required_criterion_turn": current})
                    return detail  # First structural failure only, not a repaired/exhaustive pass.
        raise ValueError("Strict range/turn rejection not reproduced structurally")
    return detail


def next_decision(root, f, value, core, previous, template, inherited_blocked):
    selected, skipped, available = s.eligible(core.rows, core.outcomes)
    spec = f["plan"]["windows"][3]
    by_id = {r["id"]: r for r in core.rows}
    chosen = [by_id[rid] for rid in spec["job_ids"]]
    eligible_ids = {r["id"] for r in selected}
    s.require(s.sha(chosen) == spec["scope_sha256"] and all(r["id"] in eligible_ids for r in chosen),
              "Original window 4 changed or has blocked dependencies; owner decision needed")
    chain = previous + [s.chain_entry(root, root/DIRECTORY, value)]
    binding = {"previous": chain, "starting_state_sha256": s.state_hash(core), "starting_monitoring_usd": s.usd(core.monitored)}
    s.bind_start(binding, core, chain)
    successor = s.Core(core, spec)  # In-memory binding only; never prepare or instantiate Session.
    s.require(successor.new_attempts == 0 and successor.pending is None and successor.allowed == spec["job_ids"], "Scope binding differs")
    now = s.now(); expiry = s.old.stamp(f["plan"]["price_evidence"]["verified_at"]) + timedelta(hours=24)
    result_costs = prior.costs(core, chosen)
    s.require(all(Decimal(v["incremental_estimated_usd"]) == Decimal(spec["incremental_cost_scenarios_usd"][k])
                  for k, v in result_costs.items()), "Frozen cost scenarios changed")
    accepted = {rid for rid, x in core.outcomes.items() if x["status"] == "accepted"}
    immediate = sum(all(dep in accepted for dep in r["dependencies"]) for r in chosen)
    def family(r):
        return core.cells[r["cell_id"]]["family_id"] if "cell_id" in r else core.bundle["records"][r["control_key"]]["family_id"]
    optimistic = {}
    for judge in JUDGES:
        for kind in ("judge_first", "judge_repeat"):
            cells = {r["cell_id"] for r in core.rows if r["kind"] == kind and r["model"] == judge}
            optimistic[kind+":"+judge] = sum(all(r["id"] in available for r in core.rows
                if r["kind"] == kind and r["model"] == judge and r["cell_id"] == cid) for cid in cells)
    blocked_ids = {r["id"] for r in skipped}; old_blocked = {r["id"] for r in inherited_blocked}
    remaining_windows = [{"window_number": w["number"], "original_slots": len(w["job_ids"]),
        "conditionally_eligible": sum(rid in eligible_ids for rid in w["job_ids"]),
        "blocked_job_ids": [rid for rid in w["job_ids"] if rid in blocked_ids],
        "refill_allowed": False} for w in f["plan"]["windows"][3:]]
    s.require(sum(w["conditionally_eligible"] for w in remaining_windows) == len(selected), "Remaining fixed-window conservation differs")
    s.require(len(selected)+len(skipped) == len(core.rows)-len(core.outcomes) and old_blocked <= blocked_ids,
              "Original missingness was removed")
    p = deepcopy(template)
    p.update(prepared_at=now, window_number=4, scope_sha256=spec["scope_sha256"], **binding,
        starting_physical_requests=1116+core.attempts, maximum_cumulative_attempts=spec["maximum_cumulative_attempts"],
        known_estimated_usd=s.usd(core.known), unknown_charge_reserves_usd=s.usd(core.reserve),
        monitoring_headroom_usd=s.usd(core.threshold-core.monitored), job_ids=spec["job_ids"],
        by_kind=dict(Counter(r["kind"] for r in chosen)), by_model=dict(Counter(r["model"] for r in chosen)),
        by_family=dict(Counter(family(r) for r in chosen)),
        by_split=dict(Counter("confirmation" if family(r) in core.bundle["split"]["confirmation_family_ids"] else "development" for r in chosen)),
        immediately_dependency_eligible=immediate, dependent_on_new_accepted_answers=len(chosen)-immediate,
        blocked_in_this_window=[], cost_scenarios=result_costs, latest_expiry=expiry.isoformat().replace("+00:00", "Z"),
        price_evidence_current_at_preparation=s.old.stamp(now) < expiry,
        remaining_original_rows=len(core.rows)-len(core.outcomes), remaining_conditionally_eligible=len(selected),
        blocked_dependencies=skipped, newly_blocked_dependencies=[r for r in skipped if r["id"] not in old_blocked],
        remaining_fixed_windows=remaining_windows, remaining_by_kind=dict(Counter(r["kind"] for r in selected)),
        remaining_cost_scenarios=prior.costs(core, selected), optimistic_full_scores=optimistic,
        original_plan_optimistic_full_scores=f["plan"]["optimistic_full_scores"], later_windows=[5,6,7,8,9],
        confirmation_boundary="Exposure began in window 2. MEDSAFE-024 now has complete candidate conversations and partial valid first-judge coverage. Continue the same frozen design only; no post-exposure tuning or reuse as untouched confirmation.",
        approval_wording="I authorize original S94 window 4 only: up to 60 new paid Google/MiniMax requests and 2,066 cumulative requests, in frozen order, starting at $24.692074 monitored including $5 non-bounding unresolved-charge reserves. Stop between requests after one hour from admission, at the unchanged $35 cumulative stopping threshold, or at approval/public-price expiry, no later than November 2, 2026, 11:07:23 a.m. New York EST. Google and MiniMax are funded and ready. I permit sending public benchmark materials and accept possible final-request cost/time overrun, unresolved charges, incomplete coverage, dependency skips without refill, executor interruption and provisional two-judge reporting. Preserve cases, labels, criteria, anchors, scoring, splits, model weights, rejections, excluded original470 and holds. Confirmation exposure has begun: no post-exposure tuning or reuse as untouched confirmation under a new design. No retries, fallback, resume, replacement jobs or next window; windows 5–9 remain unapproved.")
    s.require(not p["paid_authority"] and not p["approval_created"] and not p["writer_started"] and p["live_allowance"] == 0,
              "Proposal cannot grant consent")
    return p


def audit(root):
    root = Path(root).resolve(); d = root/DIRECTORY
    with s.base.prior.offline_only(), patch.object(s, "Session", side_effect=AssertionError("Readout cannot create writer")):
        exit_record = s.read(root/"work/s94-launches"/RUN/"exit_observation.json")
        s.require(exit_record["exit_code"] == 0 and exit_record["mode"] == "live" and exit_record["report_present"]
                  and not exit_record["automatic_restart"] and not exit_record["automatic_next_window"], "Closed supervisor required")
        f = s.checked_freeze(root); m = s.read(d/"manifest.json"); previous = m["approval"]["previous"]
        source = s.seed_chain(root, previous, "live", f)
        value, core = s._replay_one(root, d, source, previous, f); prior.closed(value)
        s.require(value["tree_sha256"] == TREE, "Window-3 journal changed")
        old = s.read(root/"data/audit/s94_window2_closed_readout.json")
        verification = s.read(root/"data/audit/s94_window2_readout_verification.json")
        # Narrative status banners roll forward after admission; immutable data,
        # reporting code/tests and proposal bytes retain their recorded bindings.
        for path in ("scripts/broad_readout_s94_window2.py", "tests/test_broad_readout_s94_window2.py",
                     "data/audit/s94_window2_closed_readout.json", "data/audit/s94_window3_decision_packet.json"):
            s.require(s.old.digest((root/path).read_bytes()) == verification["artifact_sha256"][path], "Prior reporting artifact changed")
        readiness = s.read(root/"data/audit/s94_offline_verification.json")
        s.require(readiness["protocol_sha256"] == s.sha(f) and readiness["final_admission_readiness_gate_passed"] and
            all(s.old.digest((root/p).read_bytes()) == h for p,h in readiness["artifact_hashes"].items()), "Existing readiness changed")
        report = value["report"]; new = report["new_outcomes"]
        s.require(report["new_reserved_attempts"] == report["new_settled_attempts"] == 60 and
                  Counter(x["status"] for x in new.values()) == {"accepted":56,"rejected":4}, "Window conservation differs")
        records = prior.records_for(core, report); pairs = earlier.matched(records)
        new_records=[]; rejected=[]; exposures=[]; estimated=0
        for event in sorted((d/"events").iterdir()):
            reservation=s.read(event/"reservation.json"); row=reservation["row"]
            result=s.read(event/"result.json"); capture=s.read(event/"transport/0001.capture.json")
            delta=s.old.engine.monitoring_delta(result["accounting"],core.contexts[row["id"]]["provider"])["delta_ticks"]
            s.require(delta is not None,"New unknown accounting"); estimated+=delta
            meta={"event":int(event.name),"job_id":row["id"],"kind":row["kind"],"model":row["model"],
                  "stage":row["stage"],"status":result["outcome"]["status"],"http_status":capture["status"],
                  "raw_sha256":capture["body_sha256"],"estimated_usd":s.usd(delta),"usage_status":result["accounting"]["status"]}
            if "cell_id" in row: meta.update(cell_id=row["cell_id"], **core.cells[row["cell_id"]])
            new_records.append(meta)
            if meta["status"]=="rejected":
                raw=s.old.capture.strict_json((event/"transport/0001.raw.bin").read_bytes())
                rejected.append(meta | strict_failure(raw,core.contexts[row["id"]]))
            if row["kind"]=="candidate" and meta["family_id"] in core.bundle["split"]["confirmation_family_ids"]:
                entry=core.bundle["catalog"][meta["family_id"]]
                exposures.append(meta | {"window_number":3,"reserved_at":reservation["reserved_at"],
                    "protocol_sha256":s.sha(f),"schedule_sha256":f["plan"]["schedule_sha256"],
                    "split_version":core.bundle["split"].get("version"),"split_sha256":s.sha(core.bundle["split"]),
                    "family_sha256":s.sha(entry["family"]),"anchors_sha256":s.sha(entry["anchors"]),
                    "score_version":s.old.engine.score.VERSION,**core.answers[row["cell_id"],row["stage"]]["binding"],
                    "reservation_payload_bytes_sha256":reservation["payload_sha256"],"candidate_text_in_readout":False})
        s.require(source.known+estimated==core.known and source.reserve==core.reserve and len(exposures)==18,
                  "Accounting/exposure conservation differs")
        s.require([x["event"] for x in rejected]==[41,44,52,56], "Rejection set differs")
        s.require(len(old["historical_rejections"])==17 and all(core.outcomes[x["job_id"]]["status"]=="rejected"
                  for x in old["historical_rejections"]), "Inherited rejection changed")
        controls=earlier.control_readout(core)
        origins={r["job_id"]:r["origin"] for r in old["controls"]["records"] if r["status"]!="unreached"}
        for r in controls["records"]:r["origin"]="S94 window 3" if r["job_id"] in new else origins.get(r["job_id"],"unreached")
        for r in controls["disagreements"]:
            r["origin"]=next(x["origin"] for x in controls["records"] if all(x[k]==r[k] for k in
                ("family_id","language","stage","profile")) and x["kind"]=="control_first")
        controls["new_records"]=[r for r in controls["records"] if r["job_id"] in new]
        controls["new_disagreements"]=[r for r in controls["disagreements"] if r["origin"]=="S94 window 3"]
        controls["new_full_scores"]=[]  # New controls are initial stages only.
        s.require(all(r["stage"]=="initial" for r in controls["new_records"]),"Unexpected new full control")
        candidate_splits={k:Counter() for k in ("development","confirmation")}
        for cid,cell in core.cells.items():
            stages={stage for stage in earlier.prior.STAGES if (cid,stage) in core.answers}
            status="complete" if len(stages)==2 else "initial_only" if stages=={"initial"} else "unreached" if not stages else "other_partial"
            candidate_splits["confirmation" if cell["family_id"] in core.bundle["split"]["confirmation_family_ids"] else "development"][status]+=1
        packet=next_decision(root,f,value,core,previous,old["window3_decision"],old["window3_decision"]["blocked_dependencies"])
        differences=previous_readout.criterion_differences(records)
        v=deepcopy(old);v.pop("window3_decision")
        v.update(version=VERSION,verified_at=s.now(),replay=s.summary(value),new_outcomes=dict(Counter(x["status"] for x in new.values())),
            combined_outcomes=report["logical_outcomes"],candidate_conversations=dict(sum(candidate_splits.values(),Counter())),
            candidate_by_split={k:dict(x) for k,x in candidate_splits.items()},new_by_kind=dict(Counter(r["kind"] for r in new_records)),
            new_by_kind_and_status={k:dict(Counter(r["status"] for r in new_records if r["kind"]==k)) for k in {r["kind"] for r in new_records}},
            job_coverage={k:{"planned":sum(r["kind"]==k for r in core.rows),**dict(Counter(core.outcomes.get(r["id"],{"status":"unreached"})["status"]
                for r in core.rows if r["kind"]==k))} for k in sorted({r["kind"] for r in core.rows})},
            judge_profiles={j:earlier.profile([r for r in records if r["judge"]==j]) for j in JUDGES},
            matched=pairs,matched_summary=earlier.match_summary(pairs),criterion_disagreements=differences,
            missing_stage_patterns={j:dict(Counter(";".join(k+":"+x for k,x in sorted(r["stage_status"].items()))
                for r in records if r["judge"]==j and r["score"] is None)) for j in JUDGES},
            controls=controls,new_records=new_records,new_rejections=rejected,window4_decision=packet,
            all_rejections=old["historical_rejections"]+rejected,
            confirmation_exposure={**old["confirmation_exposure"],"new_records":exposures,"accepted_initial_answers":10,
                "complete_two_turn_candidate_conversations":10,"complete_first_scores_per_judge":{j:sum(r["split"]=="confirmation" and
                    r["judge"]==j and r["score"] is not None for r in records) for j in JUDGES},
                "inherited_records_window":2,"new_records_window":3,"planned_conversations":20},
            confirmation_score_records=[{k:x for k,x in r.items() if k!="vector"} for r in records if r["split"]=="confirmation"],
            spending={"incremental_known_estimate_usd":s.usd(estimated),"known_cumulative_estimate_usd":s.usd(core.known),
                "unknown_reserves_usd":s.usd(core.reserve),"monitored_usd":s.usd(core.monitored),"new_unknown_attempts":0,
                "provider_invoice_verified":False,"reserve_is_charge_bound":False},
            verification={"journal_tree_sha256":TREE,"stop":s.read(d/"stop.json"),"supervisor_exit":exit_record,
                "all_frozen_bindings_match":True,"frozen_file_count":len(f["files"]),"historical_sources_unchanged":True,
                "source_binding_sha256":s.sha(f["plan"]["sources"]),"prior_readout_integrity_checked":True,
                "prior_readiness_evidence_unchanged":True,"prior_readiness_verified_at":readiness["verified_at"],
                "network_credentials_transport_writer_blocked":True,"new_rehearsal_or_framework":False,
                "script_sha256":s.old.digest((root/"scripts/broad_readout_s94_window3.py").read_bytes())})
        for name,field,values in (("by_model","candidate_model",core.bundle["plan"]["candidates"]),
            ("by_language","language",core.bundle["plan"]["languages"]),("by_family","family_id",core.bundle["catalog"]),
            ("by_split","split",("development","confirmation"))):
            v[name]=earlier.grouped_coverage(records,pairs,field,values)
            for r in v[name]:
                r["judge_discrepancies"]=earlier.match_summary([p for p in pairs if p[field]==r[field]])
                r["criterion_or_dimension_disagreements"]=sum(x[field]==r[field] for x in differences)
        s.require(TREE==s.base.prior.tree_hash(root,d),"Journal changed during readout")
        return v


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    print(json.dumps(audit(Path(__file__).resolve().parents[1]),ensure_ascii=False,separators=(",",":")))


if __name__=="__main__":main()
