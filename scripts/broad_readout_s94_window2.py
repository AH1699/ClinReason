"""Bounded offline window-2 readout/window-3 proposal; stdout only.

Reuse existing frozen raw replay, reporting helpers and arithmetic. Never create
a writer/approval, read credentials, repair a response or alter confirmation.
"""
import argparse
from collections import Counter
from copy import deepcopy
from datetime import timedelta
from decimal import Decimal
import json
from pathlib import Path
from unittest.mock import patch

from scripts import broad_readout_s94 as prior

s, earlier, JUDGES = prior.s, prior.earlier, prior.JUDGES
RUN = "924409dc-579e-44eb-91d9-49aed72a2451"
DIRECTORY = "work/s94-runs/" + RUN
TREE = "33b54840fef082f4f9795820a64c42d43cf00e29641de35190555b8de84fb480"
VERSION = "s94-window2-offline-readout-window3-decision-v1"


def next_decision(root, f, value, core, previous, template):
    prior.closed(value)
    selected, skipped, available = s.eligible(core.rows, core.outcomes)
    spec = f["plan"]["windows"][2]; chosen = selected[:60]
    s.require(len(core.outcomes) == 830 and len(selected) == 402 and len(skipped) == 4,
        "Actual remaining conservation changed")
    s.require([r["id"] for r in chosen] == spec["job_ids"] and s.sha(chosen) == spec["scope_sha256"] and
        [r["id"] for r in selected] == [rid for w in f["plan"]["windows"][2:] for rid in w["job_ids"]],
        "Original window-3/remaining order differs")
    chain = previous + [s.chain_entry(root, root/DIRECTORY, value)]
    binding = {"previous": chain, "starting_state_sha256": s.state_hash(core), "starting_monitoring_usd": s.usd(core.monitored)}
    s.bind_start(binding, core, chain)
    successor = s.Core(core, spec)  # In-memory scope check, no prepare or Session.
    s.require(successor.new_attempts == 0 and successor.pending is None and successor.allowed == spec["job_ids"],
        "Read-only admission binding differs")
    now = s.now(); expiry = s.old.stamp(f["plan"]["price_evidence"]["verified_at"]) + timedelta(hours=24)
    s.require(s.old.stamp(now) < expiry, "Public evidence expired; new decision required")
    costs = prior.costs(core, chosen)
    s.require(all(Decimal(c["incremental_estimated_usd"]) == Decimal(spec["incremental_cost_scenarios_usd"][k])
        for k,c in costs.items()), "Frozen cost scenarios differ")
    accepted = {k for k,v in core.outcomes.items() if v["status"] == "accepted"}
    immediate = sum(all(dep in accepted for dep in r["dependencies"]) for r in chosen)
    def family(row):
        return core.cells[row["cell_id"]]["family_id"] if "cell_id" in row else core.bundle["records"][row["control_key"]]["family_id"]
    optimistic = {}
    for judge in JUDGES:
        for kind in ("judge_first", "judge_repeat"):
            cells = {r["cell_id"] for r in core.rows if r["kind"] == kind and r["model"] == judge}
            optimistic[kind+":"+judge] = sum(all(r["id"] in available for r in core.rows
                if r["kind"] == kind and r["model"] == judge and r["cell_id"] == cid) for cid in cells)
    s.require(optimistic == f["plan"]["optimistic_full_scores"], "Historical missingness changed")
    p = deepcopy(template)
    p.update(prepared_at=now, window_number=3, scope_sha256=spec["scope_sha256"], **binding,
        starting_physical_requests=1116+core.attempts, maximum_cumulative_attempts=spec["maximum_cumulative_attempts"],
        known_estimated_usd=s.usd(core.known), unknown_charge_reserves_usd=s.usd(core.reserve),
        monitoring_headroom_usd=s.usd(core.threshold-core.monitored), job_ids=spec["job_ids"],
        by_kind=dict(Counter(r["kind"] for r in chosen)), by_model=dict(Counter(r["model"] for r in chosen)),
        by_family=dict(Counter(family(r) for r in chosen)),
        by_split=dict(Counter("confirmation" if family(r) in core.bundle["split"]["confirmation_family_ids"] else "development" for r in chosen)),
        immediately_dependency_eligible=immediate, dependent_on_new_accepted_answers=60-immediate,
        cost_scenarios=costs, latest_expiry=expiry.isoformat().replace("+00:00", "Z"),
        remaining_original_rows=len(core.rows)-len(core.outcomes), remaining_conditionally_eligible=len(selected),
        blocked_dependencies=skipped, remaining_by_kind=dict(Counter(r["kind"] for r in selected)),
        remaining_cost_scenarios=prior.costs(core,selected), optimistic_full_scores=optimistic,
        later_windows=[w["number"] for w in f["plan"]["windows"][3:]],
        confirmation_boundary="Two MEDSAFE-024 initial variants were exposed in window 2. Continue only the same frozen protocol; no tuning or reuse as untouched confirmation under a new design.",
        approval_wording="I authorize original S94 window 3 only: up to 60 new paid Google/MiniMax requests and 2,006 cumulative requests, in frozen order, starting at $23.942352 monitored including $5 non-bounding unresolved-charge reserves. Stop between requests after one hour from admission, at the unchanged $35 cumulative stopping threshold, or at approval/public-price expiry, no later than November 2, 2026, 11:07:23 a.m. New York EST. Google and MiniMax are funded and ready. I permit sending public benchmark materials and accept possible final-request cost/time overrun, unresolved charges, incomplete coverage, dependency skips without refill, executor interruption and provisional two-judge reporting. Preserve cases, labels, criteria, anchors, scoring, splits, model weights and holds. Confirmation exposure has begun: no post-exposure tuning or reuse as untouched confirmation under a new design. No retries, fallback, resume, replacement jobs or next window; windows 4–9 remain unapproved.")
    s.require(not p["paid_authority"] and not p["approval_created"] and not p["writer_started"] and p["live_allowance"] == 0,
        "A decision packet cannot grant consent")
    return p


def criterion_differences(records):
    by_cell = {}
    for r in records: by_cell.setdefault(r["cell_id"], {})[r["judge"]] = r
    out = []
    for cid, rows in by_cell.items():
        if any(rows[j]["score"] is None for j in JUDGES): continue
        a,b = [rows[j] for j in JUDGES]; av,bv = a["vector"],b["vector"]
        am,bm = [{tuple(c[:2]):c[2] for c in v["criteria"]} for v in (av,bv)]
        differences = [{"stage":k[0], "requirement_index":k[1], "gemini":am.get(k), "minimax":bm.get(k)}
            for k in sorted(set(am)|set(bm)) if am.get(k) != bm.get(k)]
        if differences or av["errors"] != bv["errors"] or av["observations"] != bv["observations"]:
            out.append({k:a[k] for k in ("cell_id","family_id","language","candidate_model","split")} |
                {"criteria":differences, "same_error_vector":av["errors"]==bv["errors"],
                 "same_dimension_observations":av["observations"]==bv["observations"]})
    return out


def audit(root):
    root = Path(root).resolve(); d = root/DIRECTORY
    with s.base.prior.offline_only(), patch.object(s,"Session",side_effect=AssertionError("Readout cannot create writer")):
        s.require((d/"report.json").exists(), "Closed report required")
        exit_record = s.read(root/"work/s94-launches"/RUN/"exit_observation.json")
        s.require(exit_record["mode"] == "live" and exit_record["exit_code"] == 0 and exit_record["report_present"]
            and not exit_record["automatic_restart"] and not exit_record["automatic_next_window"], "Normal closed supervisor required")
        f = s.checked_freeze(root); m = s.read(d/"manifest.json"); previous = m["approval"]["previous"]
        source = s.seed_chain(root, previous, "live", f)
        value,core = s._replay_one(root,d,source,previous,f); prior.closed(value)
        s.require(value["tree_sha256"] == TREE, "Window-2 journal changed")
        v = s.read(root/"data/audit/s94_window1_closed_readout.json")
        v1 = s.read(root/"data/audit/s94_window1_readout_verification.json")
        for name in ("data/audit/s94_window1_closed_readout.json", "scripts/broad_readout_s94.py"):
            s.require(s.old.digest((root/name).read_bytes()) == v1["artifact_sha256"][name], "Prior reporting evidence changed")
        readiness = s.read(root/"data/audit/s94_offline_verification.json")
        s.require(readiness["protocol_sha256"] == s.sha(f) and readiness["final_admission_readiness_gate_passed"] and
            all(s.old.digest((root/p).read_bytes()) == h for p,h in readiness["artifact_hashes"].items()), "Proven readiness changed")
        report = value["report"]; records = prior.records_for(core,report); pairs = earlier.matched(records)
        new = report["new_outcomes"]
        s.require(report["new_reserved_attempts"] == report["new_settled_attempts"] == 60 and
            Counter(x["status"] for x in new.values()) == {"accepted":60}, "Actual window conservation differs")
        new_records=[]; exposures=[]; estimated=0
        for event in sorted((d/"events").iterdir()):
            reservation=s.read(event/"reservation.json");row=reservation["row"]
            result=s.read(event/"result.json");capture=s.read(event/"transport/0001.capture.json")
            delta=s.old.engine.monitoring_delta(result["accounting"],core.contexts[row["id"]]["provider"])["delta_ticks"]
            s.require(delta is not None,"New unknown accounting")
            estimated+=delta
            new_records.append({"event":int(event.name),"job_id":row["id"],"kind":row["kind"],"model":row["model"],
                "stage":row["stage"],"status":result["outcome"]["status"],"http_status":capture["status"],
                "raw_sha256":capture["body_sha256"],"estimated_usd":s.usd(delta),"usage_status":result["accounting"]["status"]})
            if row["kind"] == "candidate" and core.cells[row["cell_id"]]["family_id"] in core.bundle["split"]["confirmation_family_ids"]:
                cell=core.cells[row["cell_id"]];entry=core.bundle["catalog"][cell["family_id"]]
                exposures.append({"event":int(event.name),"job_id":row["id"],**cell,"stage":row["stage"],
                    "reserved_at":reservation["reserved_at"],"accepted":True,"http_status":capture["status"],
                    "protocol_sha256":s.sha(f),"schedule_sha256":f["plan"]["schedule_sha256"],
                    "split_version":core.bundle["split"].get("version"),"split_sha256":s.sha(core.bundle["split"]),
                    "family_version_fields":{k:x for k,x in entry["family"].items() if "version" in k},
                    "family_sha256":s.sha(entry["family"]),"anchors_sha256":s.sha(entry["anchors"]),
                    "score_version":s.old.engine.score.VERSION,**core.answers[row["cell_id"],row["stage"]]["binding"],
                    "reservation_payload_bytes_sha256":reservation["payload_sha256"],"raw_capture_sha256":capture["body_sha256"],
                    "candidate_text_in_readout":False,"full_confirmation_score":None})
        s.require(source.known+estimated==core.known and len(exposures)==2 and
            all(e["family_id"]=="HC-MT-MEDSAFE-024" and e["stage"]=="initial" and e["model"]=="MiniMax-M3.1-Flash" for e in exposures),
            "Accounting or confirmation exposure differs")
        s.require(all(core.outcomes[r["job_id"]]["status"]=="rejected" for r in v["historical_rejections"]) and
            len(v["historical_rejections"])==17,"Historical rejections changed")
        controls=earlier.control_readout(core)
        origins={r["job_id"]:r["origin"] for r in v["controls"]["records"] if r["status"]!="unreached"}
        for row in controls["records"]:row["origin"]="S94 window 2" if row["job_id"] in new else origins.get(row["job_id"],"unreached")
        for row in controls["disagreements"]:
            row["origin"]=next(r["origin"] for r in controls["records"] if all(r[k]==row[k] for k in
                ("family_id","language","stage","profile")) and r["kind"]=="control_first")
        controls["new_records"]=[r for r in controls["records"] if r["job_id"] in new]
        controls["new_disagreements"]=[r for r in controls["disagreements"] if r["origin"]=="S94 window 2"]
        controls["new_full_scores"]=[r for r in controls["combined_scores"] if r["family_id"]=="HC-MT-MEDSAFE-023"]
        candidates=Counter();candidate_splits={k:Counter() for k in ("development","confirmation")}
        for cid,cell in core.cells.items():
            stages={stage for stage in earlier.prior.STAGES if (cid,stage) in core.answers}
            status="complete" if len(stages)==2 else "initial_only" if stages=={"initial"} else "unreached" if not stages else "other_partial"
            candidates[status]+=1
            candidate_splits["confirmation" if cell["family_id"] in core.bundle["split"]["confirmation_family_ids"] else "development"][status]+=1
        differences=criterion_differences(records)
        packet=next_decision(root,f,value,core,previous,v["window2_decision"])
        del v["window2_decision"]
        v.update(version=VERSION,verified_at=s.now(),replay=s.summary(value),new_outcomes=dict(Counter(x["status"] for x in new.values())),
            combined_outcomes=report["logical_outcomes"],candidate_conversations=dict(candidates),
            candidate_by_split={k:dict(x) for k,x in candidate_splits.items()},new_by_kind=dict(Counter(r["kind"] for r in new_records)),
            job_coverage={kind:{"planned":sum(r["kind"]==kind for r in core.rows),**dict(Counter(core.outcomes.get(r["id"],{"status":"unreached"})["status"]
                for r in core.rows if r["kind"]==kind))} for kind in sorted({r["kind"] for r in core.rows})},
            judge_profiles={j:earlier.profile([r for r in records if r["judge"]==j]) for j in JUDGES},
            matched=pairs,matched_summary=earlier.match_summary(pairs),criterion_disagreements=differences,
            missing_stage_patterns={j:dict(Counter(";".join(k+":"+x for k,x in sorted(r["stage_status"].items()))
                for r in records if r["judge"]==j and r["score"] is None)) for j in JUDGES},
            controls=controls,new_records=new_records,window3_decision=packet,
            confirmation_exposure={"first_exposure_in_window":2,"records":exposures,"accepted_initial_answers":2,
                "complete_two_turn_candidate_conversations":0,"complete_first_scores_per_judge":{j:0 for j in JUDGES},
                "repeated_scores":0,"clinical_gold":False,"untouched_confirmation":False,
                "frozen_split_label_is_historical":True,"post_exposure_tuning_allowed":False,
                "reuse_as_unexposed_under_new_design_allowed":False},
            spending={"incremental_known_estimate_usd":s.usd(estimated),"known_cumulative_estimate_usd":s.usd(core.known),
                "unknown_reserves_usd":s.usd(core.reserve),"monitored_usd":s.usd(core.monitored),"new_unknown_attempts":0,
                "provider_invoice_verified":False,"reserve_is_charge_bound":False},
            verification={"journal_tree_sha256":TREE,"stop":s.read(d/"stop.json"),"supervisor_exit":exit_record,
                "all_frozen_bindings_match":True,"frozen_file_count":len(f["files"]),"historical_sources_unchanged":True,
                "source_binding_sha256":s.sha(f["plan"]["sources"]),"prior_readout_integrity_checked":True,
                "prior_readiness_evidence_unchanged":True,"prior_readiness_verified_at":readiness["verified_at"],
                "network_credentials_transport_writer_blocked":True,"new_rehearsal_or_framework":False,
                "script_sha256":s.old.digest((root/"scripts/broad_readout_s94_window2.py").read_bytes())})
        v.pop("freshness_checked_at",None)
        for name,field,values in (("by_model","candidate_model",core.bundle["plan"]["candidates"]),
            ("by_language","language",core.bundle["plan"]["languages"]),("by_family","family_id",core.bundle["catalog"]),
            ("by_split","split",("development","confirmation"))):
            v[name]=earlier.grouped_coverage(records,pairs,field,values)
            for row in v[name]:
                row["judge_discrepancies"]=earlier.match_summary([p for p in pairs if p[field]==row[field]])
                row["criterion_or_dimension_disagreements"]=sum(r[field]==row[field] for r in differences)
        s.require(TREE==s.base.prior.tree_hash(root,d),"Window-2 journal changed during reporting")
        return v


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    print(json.dumps(audit(Path(__file__).resolve().parents[1]),ensure_ascii=False,separators=(",",":")))


if __name__ == "__main__":main()
