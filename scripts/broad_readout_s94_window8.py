"""Saved-byte W8 closeout and original W9 proposal. No paid execution path."""
import argparse
from collections import Counter
from copy import deepcopy
from contextlib import ExitStack
from decimal import Decimal
import json
from pathlib import Path
from unittest.mock import patch

from scripts import broad_envelope_s94r3 as renewal
from scripts import broad_readout_s94_window6 as previous

s, prior, earlier, JUDGES = previous.s, previous.prior, previous.earlier, previous.JUDGES
RUN = "45a24086-91d4-4125-b146-6e3761e603fe"
DIRECTORY = "work/s94-runs/" + RUN
TREE = "0de1eb9be239e4adad5290caa35ea04e70615bf67b52b04f0646b58a18fda73b"
VERSION = "s94-window8-offline-readout-window9-proposal-v1"

def next_decision(root,f,value,core,previous_chain):
    original=s.read(root/s.FREEZE);spec=original["plan"]["windows"][8]
    selected,skipped,available=s.eligible(core.rows,core.outcomes);by_id={x["id"]:x for x in core.rows}
    chosen=[by_id[rid] for rid in spec["job_ids"]];eligible_ids={x["id"] for x in selected}
    s.require(s.sha(chosen)==spec["scope_sha256"],"Original window9 scope changed")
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
    fixture=s.fixture_consent(f,9,core,chain)
    rejected=False
    try: renewal.validate(f,fixture,"offline_fixture",fixture["approved_at"])
    except ValueError: rejected=True
    s.require(rejected,"Window8-only renewal unexpectedly admits window9")
    def meta(row):
        if "cell_id" in row:return core.cells[row["cell_id"]]
        return {**core.bundle["records"][row["control_key"]],"language":row["control_key"].split("__")[1]}
    def composition(field):return dict(Counter(meta(row)[field] for row in chosen))
    costs=prior.costs(core,chosen)
    s.require(all(Decimal(v["incremental_estimated_usd"])==Decimal(spec["incremental_cost_scenarios_usd"][k]) for k,v in costs.items()),"Original costs differ")
    windows=[{"window_number":w["number"],"original_slots":len(w["job_ids"]),
        "conditionally_eligible":sum(x in eligible_ids for x in w["job_ids"]),
        "blocked_job_ids":[x["id"] for x in skipped if x["id"] in w["job_ids"]],"refill_allowed":False}
        for w in original["plan"]["windows"][8:]]
    s.require(sum(w["conditionally_eligible"] for w in windows)==len(selected),"Remaining window conservation failed")
    accepted={k for k,v in core.outcomes.items() if v["status"]=="accepted"}
    optimistic={}
    for judge in JUDGES:
        for kind in ("judge_first","judge_repeat"):
            ids={r["cell_id"] for r in core.rows if r["kind"]==kind and r["model"]==judge}
            optimistic[kind+":"+judge]=sum(all(r["id"] in available for r in core.rows if r["kind"]==kind and r["model"]==judge and r["cell_id"]==cid) for cid in ids)
    return {"prepared_at":s.now(),"proposal_only":True,"paid_authority":False,"live_allowance":0,
        "approval_created":False,"writer_started":False,"launch_ready":False,"window_number":9,
        "original_protocol_sha256":s.sha(original),"predecessor_window8_protocol_sha256":s.sha(f),
        "execution_protocol_sha256":None,"scope_sha256":spec["scope_sha256"],
        "source_binding_sha256":s.sha(original["plan"]["sources"]),**binding,
        "starting_physical_requests":1116+core.attempts,"maximum_new_attempts":42,
        "maximum_cumulative_attempts":spec["maximum_cumulative_attempts"],
        "conditionally_eligible_in_this_window":sum(x["id"] in eligible_ids for x in chosen),
        "eligible_job_ids":[x["id"] for x in chosen if x["id"] in eligible_ids],
        "effective_maximum_paid_requests_without_refill":sum(x["id"] in eligible_ids for x in chosen),
        "effective_cumulative_if_all_eligible_attempted":1116+core.attempts+sum(x["id"] in eligible_ids for x in chosen),"maximum_elapsed_seconds":3600,
        "stop_threshold_usd":"35","known_estimated_usd":s.usd(core.known),"unknown_charge_reserves_usd":s.usd(core.reserve),
        "monitoring_headroom_usd":s.usd(core.threshold-core.monitored),"hard_billing_cap":False,
        "job_ids":spec["job_ids"],"by_kind":dict(Counter(x["kind"] for x in chosen)),
        "logical_traversal_rows":len(logical),"intervening_preexcluded_dependency_skips":intervening,
        "eligible_by_kind":dict(Counter(x["kind"] for x in chosen if x["id"] in eligible_ids)),
        "eligible_by_model":dict(Counter(x["model"] for x in chosen if x["id"] in eligible_ids)),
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
        "w8_adapter_rejects_w9_verified":True,"mixed_protocol_predecessors":{str(i):s.sha(original) for i in range(1,6)}|{"6":s.read(root/renewal.previous.FREEZE)["window6_protocol_sha256"],"7":f["window7_protocol_sha256"],"8":s.sha(f)},
        "unimplemented_admission_requirements":["Separately versioned W9-only admission binding for exact scope, eight-run mixed-protocol chain and current state; preserve all historical frozen files.",
            "Bounded offline admission/readiness verification with no live credentials, no new study design, and existing dispatcher safeguards preserved.",
            "Fresh exact owner paid approval and Google/MiniMax funding confirmation after readiness; no old W8 authority.",
            "Revalidate public evidence freshness, one-hour/$35/request limits, exclusive claims and original order before dispatch. Stop if stale."],
        "disclosure":"Frozen public prompts, saved candidate answers, reference labels and judge instructions to Google Gemini and MiniMax only; no private Xi'an/purchased raw records.",
        "risks":"Final in-flight request may overrun time/cost; reserves do not bound unknown charges. Coverage may remain incomplete; executor interruption possible. No retry, fallback, resume, replacement or refill.",
        "confirmation_rule":"Already exposed: same frozen design only, no post-exposure tuning or reuse as untouched confirmation.",
        "later_windows":[],"all_later_windows_unapproved":True,"automatic_next_window":False,
        "dispositions":original["plan"]["dispositions"],"stress_caveat":original["plan"]["stress_caveat"],
        "decision":"Proposal only; W9-specific admission is not implemented or runnable. Complete bounded readiness, then obtain fresh paid approval. Stop here: no successor launch."}



def audit(root):
    root=Path(root).resolve();d=root/DIRECTORY
    with s.base.prior.offline_only(), ExitStack() as guards:
        for module in (s, renewal, renewal.previous, renewal.previous.previous):
            guards.enter_context(patch.object(module,"Session",side_effect=AssertionError("Offline closeout")))
        before={n:len(list((root/"work"/n).iterdir())) for n in ("s94-runs","s94-launches","s94-approvals","s94-claims")}
        s.require(before["s94-runs"]==8 and not (root/"data/audit/s94_window9_live_admission.json").exists(),"Conflicting newer window work")
        f=renewal.checked_freeze(root);source=renewal.seed(root,f);m=s.read(d/"manifest.json");chain=m["approval"]["previous"]
        value,core=s._replay_one(root,d,source,chain,f);prior.closed(value)
        s.require(value["tree_sha256"]==TREE,"Window8 tree differs")
        exit_record=s.read(root/"work/s94-launches"/RUN/"exit_observation.json")
        s.require(exit_record["exit_code"]==0 and exit_record["report_present"] and not exit_record["automatic_restart"] and not exit_record["automatic_next_window"],"Closed supervisor required")
        old=s.read(root/"data/audit/s94_window7_closed_readout.json")
        verification=s.read(root/"data/audit/s94_window7_readout_verification.json")
        for path,digest in verification["artifact_sha256"].items():
            s.require(s.old.digest((root/path).read_bytes())==digest,"Window7 reporting artifact changed")
        report=value["report"];new=report["new_outcomes"]
        s.require(report["new_reserved_attempts"]==report["new_settled_attempts"]==54 and Counter(x["status"] for x in new.values())=={"accepted":53,"rejected":1,"skipped":6},"Window8 conservation failed")
        event_records=[];new_rows=[];accepted_rows=[];rejected=[];estimated=0;bindings=[]
        for event in sorted((d/"events").iterdir()):
            reservation=s.read(event/"reservation.json");row=reservation["row"];rid=row["id"]
            result=s.read(event/"result.json");capture=s.read(event/"transport/0001.capture.json")
            delta=s.old.engine.monitoring_delta(result["accounting"],core.contexts[rid]["provider"])["delta_ticks"]
            s.require(delta is not None,"Unexpected unknown accounting")
            estimated+=delta;new_rows.append(row)
            meta={"event":int(event.name),"job_id":rid,"kind":row["kind"],"model":row["model"],"stage":row["stage"],
                "http_status":capture["status"],"status":result["outcome"]["status"],"raw_sha256":capture["body_sha256"],"estimated_usd":s.usd(delta)}
            if "cell_id" in row:meta.update(cell_id=row["cell_id"],**core.cells[row["cell_id"]])
            event_records.append(meta)
            first=row["repeat_of"];a,b=core.contexts[first],core.contexts[rid]
            s.require(core.first_payloads[first]==core.first_payloads[rid] and s.sha(a["packet"])==s.sha(b["packet"]),"Repeat payload/packet differs")
            bindings.append({"job_id":rid,"repeat_of":first,"kind":row["kind"],"outcome":meta["status"],
                "payload_sha256":s.old.digest(core.first_payloads[rid]),"packet_sha256":s.sha(b["packet"]),
                "assistant_answer_hashes":[s.sha(t["content"]) for t in b["packet"]["transcript"] if t["role"]=="assistant"],
                "same_request_bytes":True,"same_answer_and_reference_packet":True,"score_version":s.old.engine.score.VERSION})
            if meta["status"]=="accepted":accepted_rows.append(row)
            else:
                s.require(result["outcome"]=={"status":"rejected","category":"response_validation","numeric_score":None},"Unexpected rejection disposition")
                raw=s.old.capture.strict_json((event/"transport/0001.raw.bin").read_bytes())
                rejected.append(meta | previous.previous.strict_failure(raw,core.contexts[rid]) |
                    {"direct_later_dependents":[x["id"] for x in core.rows if rid in x["dependencies"]],
                     "numeric_score":None,"can_form_full_score_without_rejected_stage":False})
        s.require(source.known+estimated==core.known and source.reserve==core.reserve and source.unknown==core.unknown,"Spending conservation failed")
        s.require(all(core.outcomes[x["job_id"]]["status"]=="rejected" for x in old["all_rejections"]) and len(old["all_rejections"])==27,"Inherited rejection changed")
        core.preserved()
        first=previous.records(core,report,"judge_first");repeats=previous.records(core,report,"judge_repeat");matched=earlier.matched(first)
        differences=previous.previous.previous_readout.criterion_differences(first)
        repeat=previous.repeat_audit(core,report,accepted_rows,old["controls"]["inherited_first_readout"])
        repeat["payload_bindings"]=bindings
        repeat["rejected_stage_vectors_omitted"]=len(rejected)
        repeat["inherited_control_repeat_pairs"]=deepcopy(old["repeat_stability"]["inherited_control_repeat_pairs"] + old["repeat_stability"]["new_control_pairs"])
        proposal=next_decision(root,f,value,core,chain)
        old_missing={x["id"] for x in old["window8_decision"]["blocked_dependencies"]}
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
            "replay":s.summary(value),"new_outcomes":dict(Counter(x["status"] for x in new.values())),"combined_outcomes":report["logical_outcomes"],
            "new_by_kind":dict(Counter(x["kind"] for x in new_rows)),"new_records":event_records,"new_dependency_skips":skips,
            "new_rejections":rejected,"all_rejections":old["all_rejections"]+rejected,
            "excluded_unknown":old["excluded_unknown"],"holds":old["holds"],"candidate_conversations":old["candidate_conversations"],"candidate_by_split":old["candidate_by_split"],
            "judge_profiles":{j:earlier.profile([x for x in first if x["judge"]==j]) for j in JUDGES},
            "repeat_profiles":{j:earlier.profile([x for x in repeats if x["judge"]==j]) for j in JUDGES},
            "matched":matched,"matched_summary":earlier.match_summary(matched),"criterion_disagreements":differences,
            "first_score_records":first,"repeat_score_records":repeats,"missing_scores":missing,
            "job_coverage":{k:{"planned":sum(r["kind"]==k for r in core.rows),**dict(Counter(core.outcomes.get(r["id"],{"status":"unreached"})["status"] for r in core.rows if r["kind"]==k))} for k in sorted({r["kind"] for r in core.rows})},
            "controls":{"inherited_first_readout":deepcopy(old["controls"]["inherited_first_readout"]),
                "inherited_repeat_readout":deepcopy(old["controls"]),
                "new_repeated_stage_records":[x for x in repeat["stage_comparisons"] if x["kind"]=="control_repeat"],
                "new_repeated_full_scores":repeat["new_control_pairs"],"first_controls_unchanged":True,"clinical_adjudication":False},
            "repeat_stability":repeat,"confirmation_exposure":deepcopy(old["confirmation_exposure"]),"new_candidate_exposure":[],
            "spending":{"incremental_known_estimate_usd":s.usd(estimated),"known_cumulative_estimate_usd":s.usd(core.known),
                "unknown_reserves_usd":s.usd(core.reserve),"monitored_usd":s.usd(core.monitored),"new_unknown_attempts":0,
                "provider_invoice_verified":False,"reserve_is_charge_bound":False},
            "window9_decision":proposal,"calibration_complete":False,"clinical_validation":False,"headline_mean":None,"ranking":None,
            "score_fitting":False,"scoring_changed":False,"missing_scores_are_zero":False,"holds_released":0,"successor_authorized":False,"mean80_completion_gate":False,
            "window_execution_disposition":"declared closure and integrity verified; 53 accepted, one rejected, six no-call skips",
            "study_disposition":"inconclusive: missing scores, unfinished repeats/anchor-B, judge disagreement and clinical/language holds remain",
            "verification":{"journal_tree_sha256":TREE,"stop":s.read(d/"stop.json"),"supervisor_exit":exit_record,
                "original_protocol_sha256":f["s94_protocol_sha256"],"window8_protocol_sha256":s.sha(f),
                "original_frozen_file_count":462,"window8_frozen_file_count":len(f["files"]),
                "all_frozen_bindings_match":True,"historical_sources_unchanged":True,"prior_readout_artifact_hashes_match":True,
                "network_credentials_transport_writer_blocked":True,"live_path_counts_before":before,
                "script_sha256":s.old.digest((root/"scripts/broad_readout_s94_window8.py").read_bytes())}}
        for name,field,values in (("by_model","candidate_model",core.bundle["plan"]["candidates"]),("by_language","language",core.bundle["plan"]["languages"]),("by_family","family_id",core.bundle["catalog"]),("by_split","split",("development","confirmation"))):
            v[name]=earlier.grouped_coverage(first,matched,field,values)
            v["repeat_"+name]=earlier.grouped_coverage(repeats,earlier.matched(repeats),field,values)
        after={n:len(list((root/"work"/n).iterdir())) for n in before}
        s.require(before==after and TREE==s.base.prior.tree_hash(root,d),"Readout mutated live state")
        v["verification"]["live_path_counts_after"]=after
        return json.loads(json.dumps(v))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save",action="store_true",help="Create new closeout/proposal artifacts; never overwrite")
    args=parser.parse_args();root=Path(__file__).resolve().parents[1]
    paths=[root/"data/audit/s94_window8_closed_readout.json",root/"data/audit/s94_window9_decision_packet.json"]
    if args.save:s.require(not any(p.exists() for p in paths),"New reporting artifacts only; no overwrite")
    value=audit(root)
    if args.save:
        for p,v in zip(paths,(value,value["window9_decision"])):s.write(p,v)
        print(json.dumps({"artifacts":[str(p) for p in paths],"replay":value["replay"],"spending":value["spending"]}))
    else:print(json.dumps(value,ensure_ascii=False,separators=(",",":")))


if __name__=="__main__":main()
