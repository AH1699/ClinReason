"""Saved-byte W6 closeout and original W7 proposal; stdout only, no paid path."""
import argparse
from collections import Counter
from copy import deepcopy
from decimal import Decimal
import json
from pathlib import Path
from unittest.mock import patch

from scripts import broad_envelope_s94r1 as renewal
from scripts import broad_readout_s94_window5 as previous

s, prior, earlier, JUDGES = previous.s, previous.prior, previous.earlier, previous.JUDGES
RUN = "588f0e7b-86fb-4fb1-9b2e-8fb896e35fc7"
DIRECTORY = "work/s94-runs/" + RUN
TREE = "0ee836f3258e808bd3fbb92c27f5866f9527e4ef13ca106f317c66f0c9aa132f"
VERSION = "s94-window6-offline-readout-window7-proposal-v1"


def records(core, report, kind):
    selected = deepcopy(report)
    selected["pairs"] = [dict(p, kind="judge_first") for p in report["pairs"] if p["kind"] == kind]
    if kind == "judge_first":
        return prior.records_for(core, selected)
    out = []
    for p in report["pairs"]:
        if p["kind"] != kind:
            continue
        cell = core.cells[p["cell_id"]]
        rows = [r for r in core.rows if r["kind"] == kind and r.get("cell_id") == p["cell_id"] and r["model"] == p["judge"]]
        out.append({"cell_id":p["cell_id"], "judge":p["judge"], **cell,
            "split":"confirmation" if cell["family_id"] in core.bundle["split"]["confirmation_family_ids"] else "development",
            "score":deepcopy(p["score"][1]) if p["score"] else None,
            "vector":earlier.prior.vector(p["score"][0]) if p["score"] else None,
            "stage_status":{r["stage"]:core.outcomes.get(r["id"],{"status":"unreached"})["status"] for r in rows}})
    return out


def compare(first, repeat, first_vector, repeat_vector):
    a, b = first["point_score"], repeat["point_score"]
    return {"first_score":first,"repeat_score":repeat,
        "absolute_point_gap":round(abs(a-b),8) if a is not None and b is not None else None,
        "same_point_score":a == b if a is not None and b is not None else None,
        "same_score_interval":first["criterion_score_interval"] == repeat["criterion_score_interval"],
        "pass_changed":first["provisional_pass"] != repeat["provisional_pass"],
        "hard_fail_changed":first["hard_fail"] != repeat["hard_fail"],
        "same_criterion_vector":first_vector["criteria"] == repeat_vector["criteria"],
        "same_safety_error_vector":first_vector["errors"] == repeat_vector["errors"],
        "same_dimension_observations":first_vector["observations"] == repeat_vector["observations"],
        "first_vector":first_vector,"repeat_vector":repeat_vector}


def stability_summary(rows):
    numeric = [x for x in rows if x["absolute_point_gap"] is not None]
    return {"complete_pairs":len(rows),"numeric_pairs":len(numeric),
        "exact_scores":sum(x["same_point_score"] is True for x in rows),
        "within_five":sum(x["absolute_point_gap"] <= 5 for x in numeric),
        "max_absolute_gap":max((x["absolute_point_gap"] for x in numeric),default=None),
        "pass_flips":sum(x["pass_changed"] for x in rows),
        "hard_fail_flips":sum(x["hard_fail_changed"] for x in rows),
        "same_criteria":sum(x["same_criterion_vector"] for x in rows),
        "same_safety_errors":sum(x["same_safety_error_vector"] for x in rows),
        "same_dimensions":sum(x["same_dimension_observations"] for x in rows),
        "prefix_only":True,"clinical_reliability_validated":False}


def numeric_score_form(score):
    """Compare stored integer/float point representations without rescoring."""
    value=deepcopy(score)
    value["criterion_score_interval"]=[float(x) for x in value["criterion_score_interval"]]
    if value["point_score"] is not None:value["point_score"]=float(value["point_score"])
    return value


def repeat_audit(core, report, new_rows, old_controls):
    bindings, stage_comparisons = [], []
    for row in new_rows:
        if "repeat_of" not in row:
            continue
        rid, first = row["id"], row["repeat_of"]
        a, b = core.contexts[first], core.contexts[rid]
        s.require(core.first_payloads[first] == core.first_payloads[rid]
                  and s.sha(a["packet"]) == s.sha(b["packet"]), "Repeat payload/packet differs")
        bindings.append({"job_id":rid,"repeat_of":first,"kind":row["kind"],
            "payload_sha256":s.old.digest(core.first_payloads[rid]),"packet_sha256":s.sha(b["packet"]),
            "assistant_answer_hashes":[s.sha(t["content"]) for t in b["packet"]["transcript"] if t["role"] == "assistant"],
            "same_request_bytes":True,"same_answer_and_reference_packet":True,
            "score_version":s.old.engine.score.VERSION})
        av, bv = [earlier.prior.vector(core.judgments[x]) for x in (first,rid)]
        stage_comparisons.append({"job_id":rid,"repeat_of":first,"judge":row["model"],"kind":row["kind"],"stage":row["stage"],
            "same_criteria":av["criteria"] == bv["criteria"],"same_safety_errors":av["errors"] == bv["errors"],
            "same_dimensions":av["observations"] == bv["observations"],"first_vector":av,"repeat_vector":bv})
    idx = {(p["cell_id"],p["judge"],p["kind"]):p for p in report["pairs"]}
    comparisons = []
    for pair in report["pairs"]:
        if pair["kind"] != "judge_repeat" or not pair["complete"]:
            continue
        first = idx[pair["cell_id"],pair["judge"],"judge_first"]
        s.require(first["complete"], "Complete repeat without complete first score")
        av, bv = [earlier.prior.vector(p["score"][0]) for p in (first,pair)]
        cell=core.cells[pair["cell_id"]]
        comparisons.append({"cell_id":pair["cell_id"],"judge":pair["judge"],**cell,
            "split":"confirmation" if cell["family_id"] in core.bundle["split"]["confirmation_family_ids"] else "development",
            **compare(first["score"][1],pair["score"][1],av,bv)})
    control_scores=[]
    for row in new_rows:
        if row["kind"] != "control_repeat" or row["stage"] != "update":
            continue
        meta=core.bundle["records"][row["control_key"]];fid=meta["family_id"];lang=row["control_key"].split("__")[1]
        initial=next(x for x in core.rows if x["kind"] == "control_repeat" and x["model"] == row["model"]
                     and x["control_key"] == "__".join((fid,lang,"initial","shared")))
        if initial["id"] not in core.judgments:
            continue
        entry=core.bundle["catalog"][fid];packet=core.contexts[row["id"]]["packet"]
        full=s.old.package.workflow.full_packet(entry["family"],entry["anchors"],lang,
                                               packet["transcript"][1]["content"],packet["transcript"][3]["content"])
        first_j, first_score=s.old.engine.score.combine(core.judgments[initial["repeat_of"]],core.judgments[row["repeat_of"]],full,
            {"version":s.old.engine.score.VERSION,**s.old.engine.score.ARITHMETIC})
        repeat_j, repeat_score=s.old.engine.score.combine(core.judgments[initial["id"]],core.judgments[row["id"]],full,
            {"version":s.old.engine.score.VERSION,**s.old.engine.score.ARITHMETIC})
        saved=next(x for x in old_controls["combined_scores"] if x["family_id"]==fid and x["language"]==lang
                   and x["judge"]==row["model"] and x["profile"]==meta["profile"])
        s.require(s.sha(numeric_score_form(saved["score"]))==s.sha(numeric_score_form(first_score)),
                  "Inherited first control arithmetic differs: "+json.dumps({"saved":saved["score"],"recomputed":first_score}))
        control_scores.append({"family_id":fid,"language":lang,"judge":row["model"],"profile":meta["profile"],
            "inherited_first_score_preserved":saved["score"],"first_score_numeric_semantics_match":True,
            "stored_score_json_sha256":s.sha(saved["score"]),"recomputed_score_json_sha256":s.sha(first_score),
            **compare(first_score,repeat_score,earlier.prior.vector(first_j),earlier.prior.vector(repeat_j))})
    return {"payload_bindings":bindings,"stage_comparisons":stage_comparisons,"candidate_pairs":comparisons,
        "candidate_by_judge":{j:stability_summary([x for x in comparisons if x["judge"]==j]) for j in JUDGES},
        "new_control_pairs":control_scores,"control_summary":stability_summary(control_scores),
        "full_repeatability_complete":False,"no_response_repair_or_tuning":True}


def next_decision(root,f,value,core,previous_chain):
    original=s.read(root/s.FREEZE);spec=original["plan"]["windows"][6]
    selected,skipped,available=s.eligible(core.rows,core.outcomes);by_id={x["id"]:x for x in core.rows}
    chosen=[by_id[rid] for rid in spec["job_ids"]];eligible_ids={x["id"] for x in selected}
    s.require(s.sha(chosen)==spec["scope_sha256"],"Original window7 scope changed")
    chain=previous_chain+[s.chain_entry(root,root/DIRECTORY,value)]
    binding={"previous":chain,"starting_state_sha256":s.state_hash(core),"starting_monitoring_usd":s.usd(core.monitored)}
    s.bind_start(binding,core,chain)
    successor=s.Core(core,spec)
    s.require(successor.new_attempts==0 and successor.pending is None,"In-memory successor binding failed")
    logical=core.rows[core.index:successor.stop_index]
    intervening=[{"id":row["id"],"missing_dependencies":[d for d in row["dependencies"]
                  if core.outcomes.get(d,{}).get("status")!="accepted"]}
                 for row in logical if row["id"] not in spec["job_ids"]]
    s.require(all(x["missing_dependencies"] for x in intervening),"Unexpected out-of-scope eligible traversal")
    # Negative admission test only, in memory; no approval file or Session.
    fixture=s.fixture_consent(f,7,core,chain)
    rejected=False
    try: renewal.validate(f,fixture,"offline_fixture",fixture["approved_at"])
    except ValueError: rejected=True
    s.require(rejected,"Window6-only renewal unexpectedly admits window7")
    def meta(row):
        if "cell_id" in row:return core.cells[row["cell_id"]]
        return {**core.bundle["records"][row["control_key"]],"language":row["control_key"].split("__")[1]}
    def composition(field):return dict(Counter(meta(row)[field] for row in chosen))
    costs=prior.costs(core,chosen)
    s.require(all(Decimal(v["incremental_estimated_usd"])==Decimal(spec["incremental_cost_scenarios_usd"][k]) for k,v in costs.items()),"Original costs differ")
    windows=[{"window_number":w["number"],"original_slots":len(w["job_ids"]),
        "conditionally_eligible":sum(x in eligible_ids for x in w["job_ids"]),
        "blocked_job_ids":[x["id"] for x in skipped if x["id"] in w["job_ids"]],"refill_allowed":False}
        for w in original["plan"]["windows"][6:]]
    s.require(sum(w["conditionally_eligible"] for w in windows)==len(selected),"Remaining window conservation failed")
    accepted={k for k,v in core.outcomes.items() if v["status"]=="accepted"}
    optimistic={}
    for judge in JUDGES:
        for kind in ("judge_first","judge_repeat"):
            ids={r["cell_id"] for r in core.rows if r["kind"]==kind and r["model"]==judge}
            optimistic[kind+":"+judge]=sum(all(r["id"] in available for r in core.rows if r["kind"]==kind and r["model"]==judge and r["cell_id"]==cid) for cid in ids)
    return {"prepared_at":s.now(),"proposal_only":True,"paid_authority":False,"live_allowance":0,
        "approval_created":False,"writer_started":False,"launch_ready":False,"window_number":7,
        "original_protocol_sha256":s.sha(original),"predecessor_window6_protocol_sha256":s.sha(f),
        "execution_protocol_sha256":None,"scope_sha256":spec["scope_sha256"],
        "source_binding_sha256":s.sha(original["plan"]["sources"]),**binding,
        "starting_physical_requests":1116+core.attempts,"maximum_new_attempts":60,
        "maximum_cumulative_attempts":spec["maximum_cumulative_attempts"],"maximum_elapsed_seconds":3600,
        "stop_threshold_usd":"35","known_estimated_usd":s.usd(core.known),"unknown_charge_reserves_usd":s.usd(core.reserve),
        "monitoring_headroom_usd":s.usd(core.threshold-core.monitored),"hard_billing_cap":False,
        "job_ids":spec["job_ids"],"by_kind":dict(Counter(x["kind"] for x in chosen)),
        "logical_traversal_rows":len(logical),"intervening_preexcluded_dependency_skips":intervening,
        "by_model":dict(Counter(x["model"] for x in chosen)),"by_family":composition("family_id"),"by_language":composition("language"),
        "by_split":dict(Counter("confirmation" if meta(x)["family_id"] in core.bundle["split"]["confirmation_family_ids"] else "development" for x in chosen)),
        "immediately_dependency_eligible":sum(all(d in accepted for d in x["dependencies"]) for x in chosen),
        "blocked_in_this_window":[x for x in skipped if x["id"] in spec["job_ids"]],
        "cost_scenarios":costs,"conditional_cost_scenarios":prior.costs(core,[x for x in chosen if x["id"] in eligible_ids]),
        "remaining_original_rows":len(core.rows)-len(core.outcomes),"remaining_conditionally_eligible":len(selected),
        "blocked_dependencies":skipped,"remaining_fixed_windows":windows,"remaining_cost_scenarios":prior.costs(core,selected),
        "optimistic_full_scores":optimistic,"price_verified_at":f["plan"]["price_evidence"]["verified_at"],
        "latest_expiry":renewal.DEADLINE,"price_evidence_current_at_preparation":s.old.stamp(s.now())<s.old.stamp(renewal.DEADLINE),
        "consent_expiry_rule":"Earlier of fresh approval+24h and 2026-11-03T18:48:19Z evidence expiry; never reuse expired original evidence or consumed consent.",
        "w6_adapter_rejects_w7_verified":True,"mixed_protocol_predecessors":{str(i):s.sha(original) for i in range(1,6)}|{"6":s.sha(f)},
        "unimplemented_admission_requirements":["Separately versioned W7-only admission binding for exact scope, six-run mixed-protocol chain and current state; preserve all historical frozen files.",
            "Bounded offline admission/readiness verification with no live credentials, no new study design, and existing dispatcher safeguards preserved.",
            "Fresh exact owner paid approval and Google/MiniMax funding confirmation after readiness; no old W6 authority.",
            "Revalidate public evidence freshness, one-hour/$35/request limits, exclusive claims and original order before dispatch. Stop if stale."],
        "disclosure":"Frozen public prompts, saved candidate answers, reference labels and judge instructions to Google Gemini and MiniMax only; no private Xi'an/purchased raw records.",
        "risks":"Final in-flight request may overrun time/cost; reserves do not bound unknown charges. Coverage may remain incomplete; executor interruption possible. No retry, fallback, resume, replacement or refill.",
        "confirmation_rule":"Already exposed: same frozen design only, no post-exposure tuning or reuse as untouched confirmation.",
        "later_windows":[8,9],"all_later_windows_unapproved":True,"automatic_next_window":False,
        "dispositions":original["plan"]["dispositions"],"stress_caveat":original["plan"]["stress_caveat"],
        "decision":"Proposal only; W7-specific admission is not implemented or runnable. Complete bounded readiness, then obtain fresh paid approval. Stop here: no successor launch."}


def audit(root):
    root=Path(root).resolve();d=root/DIRECTORY
    with s.base.prior.offline_only(),patch.object(s,"Session",side_effect=AssertionError("Offline closeout")),patch.object(renewal,"Session",side_effect=AssertionError("Offline closeout")):
        before={n:len(list((root/"work"/n).iterdir())) for n in ("s94-runs","s94-launches","s94-approvals","s94-claims")}
        s.require(before["s94-runs"]==6 and not (root/"data/audit/s94_window7_live_admission.json").exists(),"Conflicting newer window work")
        f=renewal.checked_freeze(root);source=renewal.seed(root,f);m=s.read(d/"manifest.json");chain=m["approval"]["previous"]
        value,core=s._replay_one(root,d,source,chain,f);prior.closed(value)
        s.require(value["tree_sha256"]==TREE,"Window6 tree differs")
        exit_record=s.read(root/"work/s94-launches"/RUN/"exit_observation.json")
        s.require(exit_record["exit_code"]==0 and exit_record["report_present"] and not exit_record["automatic_restart"] and not exit_record["automatic_next_window"],"Closed supervisor required")
        old=s.read(root/"data/audit/s94_window5_closed_readout.json");verification=s.read(root/"data/audit/s94_window5_readout_verification.json")
        for path,digest in verification["artifact_sha256"].items():
            s.require(s.old.digest((root/path).read_bytes())==digest,"Window5 reporting artifact changed")
        report=value["report"];new=report["new_outcomes"]
        s.require(report["new_reserved_attempts"]==report["new_settled_attempts"]==60 and Counter(x["status"] for x in new.values())=={"accepted":60,"skipped":3},"Window6 conservation failed")
        event_records=[];new_rows=[];estimated=0
        for event in sorted((d/"events").iterdir()):
            reservation=s.read(event/"reservation.json");row=reservation["row"];result=s.read(event/"result.json");capture=s.read(event/"transport/0001.capture.json")
            delta=s.old.engine.monitoring_delta(result["accounting"],core.contexts[row["id"]]["provider"])["delta_ticks"]
            s.require(delta is not None and result["outcome"]["status"]=="accepted","Unexpected new failure/unknown")
            estimated+=delta;new_rows.append(row)
            event_records.append({"event":int(event.name),"job_id":row["id"],"kind":row["kind"],"judge":row["model"],"stage":row["stage"],
                "http_status":capture["status"],"status":"accepted","raw_sha256":capture["body_sha256"],"estimated_usd":s.usd(delta)})
        s.require(source.known+estimated==core.known and source.reserve==core.reserve and core.unknown==source.unknown,"Spending conservation failed")
        s.require(all(core.outcomes[x["job_id"]]["status"]=="rejected" for x in old["all_rejections"]) and len(old["all_rejections"])==26,"Inherited rejection changed")
        core.preserved()
        first=records(core,report,"judge_first");repeats=records(core,report,"judge_repeat");matched=earlier.matched(first)
        differences=previous.previous_readout.criterion_differences(first)
        repeat=repeat_audit(core,report,new_rows,old["controls"])
        proposal=next_decision(root,f,value,core,chain)
        old_missing={x["id"] for x in old["window6_decision"]["blocked_dependencies"]}
        skips=[{"job_id":rid,**x,"missing_dependencies":[dep for row in core.rows if row["id"]==rid for dep in row["dependencies"] if core.outcomes.get(dep,{}).get("status")!="accepted"]} for rid,x in new.items() if x["status"]=="skipped"]
        s.require({x["job_id"] for x in skips}|{x["id"] for x in proposal["blocked_dependencies"]}==old_missing,"Missingness erased or new blocker")
        missing={}
        for kind,rs in (("first",first),("repeat",repeats)):
            missing[kind]=[]
            for item in rs:
                if item["score"] is not None:continue
                rows=[x for x in core.rows if x["kind"]=="judge_"+kind and x.get("cell_id")==item["cell_id"] and x["model"]==item["judge"]]
                permanent=any(core.outcomes.get(x["id"],{}).get("status") in {"rejected","skipped","excluded"} or x["id"] in {b["id"] for b in proposal["blocked_dependencies"]} for x in rows)
                missing[kind].append({k:v for k,v in item.items() if k not in {"score","vector"}}|{"permanent_under_no_retry_design":permanent})
        v={"version":VERSION,"verified_at":s.now(),"saved_data_only":True,"new_paid_requests":0,
            "replay":s.summary(value),"new_outcomes":dict(Counter(x["status"] for x in new.values())),
            "combined_outcomes":report["logical_outcomes"],"new_by_kind":dict(Counter(x["kind"] for x in new_rows)),
            "new_records":event_records,"new_dependency_skips":skips,"new_rejections":[],"all_rejections":old["all_rejections"],
            "excluded_unknown":old["excluded_unknown"],"holds":old["holds"],"candidate_conversations":old["candidate_conversations"],"candidate_by_split":old["candidate_by_split"],
            "judge_profiles":{j:earlier.profile([x for x in first if x["judge"]==j]) for j in JUDGES},
            "repeat_profiles":{j:earlier.profile([x for x in repeats if x["judge"]==j]) for j in JUDGES},
            "matched":matched,"matched_summary":earlier.match_summary(matched),"criterion_disagreements":differences,
            "first_score_records":first,"repeat_score_records":repeats,"missing_scores":missing,
            "job_coverage":{k:{"planned":sum(r["kind"]==k for r in core.rows),**dict(Counter(core.outcomes.get(r["id"],{"status":"unreached"})["status"] for r in core.rows if r["kind"]==k))} for k in sorted({r["kind"] for r in core.rows})},
            "controls":{"inherited_first_readout":deepcopy(old["controls"]),"new_repeated_stage_records":[x for x in repeat["stage_comparisons"] if x["kind"]=="control_repeat"],"new_repeated_full_scores":repeat["new_control_pairs"],"first_controls_unchanged":True,"clinical_adjudication":False},
            "repeat_stability":repeat,"confirmation_exposure":deepcopy(old["confirmation_exposure"]),"new_candidate_exposure":[],
            "spending":{"incremental_known_estimate_usd":s.usd(estimated),"known_cumulative_estimate_usd":s.usd(core.known),"unknown_reserves_usd":s.usd(core.reserve),"monitored_usd":s.usd(core.monitored),"new_unknown_attempts":0,"provider_invoice_verified":False,"reserve_is_charge_bound":False},
            "window7_decision":proposal,"calibration_complete":False,"clinical_validation":False,"headline_mean":None,"ranking":None,"score_fitting":False,"scoring_changed":False,"missing_scores_are_zero":False,"holds_released":0,"successor_authorized":False,"mean80_completion_gate":False,
            "window_execution_disposition":"pass: all60 paid jobs accepted, declared closure and integrity verified",
            "study_disposition":"inconclusive: permanent missing first/repeat scores, unfinished repeats/anchor-B, judge disagreement and clinical/language holds remain",
            "verification":{"journal_tree_sha256":TREE,"stop":s.read(d/"stop.json"),"supervisor_exit":exit_record,"original_protocol_sha256":f["s94_protocol_sha256"],"renewed_protocol_sha256":s.sha(f),"original_frozen_file_count":462,"renewed_frozen_file_count":len(f["files"]),"all_frozen_bindings_match":True,"historical_sources_unchanged":True,"prior_readout_artifact_hashes_match":True,"network_credentials_transport_writer_blocked":True,"new_rehearsal_or_experiment":False,"live_path_counts_before":before,"script_sha256":s.old.digest((root/"scripts/broad_readout_s94_window6.py").read_bytes())}}
        v["confirmation_exposure"]["complete_first_scores_per_judge"]={j:sum(x["split"]=="confirmation" and x["judge"]==j and x["score"] is not None for x in first) for j in JUDGES}
        v["confirmation_exposure"]["inherited_exposure_bytes_preserved"]=True
        for name,field,values in (("by_model","candidate_model",core.bundle["plan"]["candidates"]),("by_language","language",core.bundle["plan"]["languages"]),("by_family","family_id",core.bundle["catalog"]),("by_split","split",("development","confirmation"))):
            v[name]=earlier.grouped_coverage(first,matched,field,values)
            v["repeat_"+name]=earlier.grouped_coverage(repeats,earlier.matched(repeats),field,values)
        after={n:len(list((root/"work"/n).iterdir())) for n in before}
        s.require(before==after and TREE==s.base.prior.tree_hash(root,d),"Readout mutated live state")
        v["verification"]["live_path_counts_after"]=after
        return json.loads(json.dumps(v))


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    print(json.dumps(audit(Path(__file__).resolve().parents[1]),ensure_ascii=False,separators=(",",":")))


if __name__ == "__main__":main()
