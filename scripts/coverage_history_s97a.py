"""Bounded S97 addendum: historical request proof, never new scores or calls."""
import argparse
from collections import Counter, defaultdict
from contextlib import ExitStack, contextmanager
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
from unittest.mock import patch

from scripts import coverage_results_s97 as prior
from scripts import broad_engine_s69 as broad
from scripts import standalone_engine_s61 as standalone

ROOT = prior.ROOT
OUTPUT = "data/audit/s97a_history_addendum.json"
RECEIPT = "data/audit/s97_coverage_verification.json"
RUNS83 = [
    "work/s69-runs/a1c8892f-070e-401b-8ebd-60c50ab38fce",
    "work/s71-runs/24722937-6820-49ef-824e-c9a67c6d526b",
    "work/s74-runs/afd4c033-2f58-4a2e-a7ce-5bf3b33899c8",
    "work/s80-runs/d1ee9cab-151e-4cd1-886d-6f0a80c6bc8e",
    str(Path(prior.OLD_REPORT).parent),
]
PROVENANCE = ["data/multiturn/batch_f_provenance.json",
              "data/multiturn/batch_g_provenance.json",
              "data/authoring/batch_r_provenance.json"]
read, require, digest, sha = prior.read, prior.require, prior.digest, prior.sha


@contextmanager
def evidence_only():
    with prior.reporting_only(), ExitStack() as stack:
        # Only pure historical context construction and candidate text decoding.
        # Never run/replay an engine or reinterpret judge replies into scores.
        for cls in (broad.Engine, standalone.Engine):
            for method in ("__init__", "prepare", "consume", "report", "decode"):
                stack.enter_context(patch.object(cls, method, side_effect=AssertionError("No execution/regrading")))
        stack.enter_context(patch.object(broad.inputs.refs, "decode", side_effect=AssertionError("No judge redecoding")))
        yield


def file_maps(value, prefix=""):
    result = []
    if isinstance(value, dict):
        if isinstance(value.get("files"), dict):
            result.append((prefix + "/files", value["files"]))
        for key, item in value.items():
            if key != "files": result.extend(file_maps(item, prefix + "/" + key))
    elif isinstance(value, list):
        for i, item in enumerate(value): result.extend(file_maps(item, prefix + "/" + str(i)))
    return result


def v1_binding(root):
    receipt = read(root / RECEIPT)
    paths = {**receipt["artifact_sha256"], RECEIPT: digest(root / RECEIPT)}
    for path, expected in paths.items():
        require(digest(root / path) == expected, "S97 v1 changed: " + path)
    return paths


def freezes(root):
    result = {name: read(root / run / "manifest.json")["snapshot"]
              for name, run in (("S83", RUNS83[0]), ("S63", prior.STANDALONE_RUN))}
    s60 = read(root / "data/audit/s60_standalone_pilot_manifest.json")
    require(sha(s60) == result["S63"]["s61"]["s60_manifest_sha256"], "S60 nested binding")
    result["S63"]["inherited_S60"] = s60
    for name, value in result.items():
        for _, files in file_maps(value):
            for path, expected in files.items():
                require(path.startswith(("scripts/", "benchmark/", "config/", "tests/", "data/", "docs/")), "Non-public freeze path")
                require(digest(root / path) == expected, name + " frozen code/data changed: " + path)
    return result


def verified_trees(root):
    parent = read(root / prior.S83)["source_binding"]
    expected = {RUNS83[-1]: parent["current"]}
    ancestor = parent["source"]
    for path in reversed(RUNS83[:-1]):
        require(Path(path).name == ancestor["run_id"], "Unexpected named ancestor")
        expected[path] = ancestor["tree_sha256"]
        ancestor = ancestor.get("ancestor")
    require(ancestor is None, "Uninspected extra ancestor")
    expected[prior.STANDALONE_RUN] = read(root / prior.S63)["source_journal_sha256"]
    for path, value in expected.items():
        require(prior.tree_hash(root, root / path) == value, "Named journal changed: " + path)
    return expected


def scan(root, paths):
    events = []
    for path in paths:
        for event in sorted((root / path / "events").iterdir()):
            reservation = read(event / "reservation.json")
            row = reservation["row"]
            if row["kind"] not in ("candidate", "judge_first"): continue
            payload = read(event / "payload.json")
            require(digest(event / "payload.json") == reservation["payload_sha256"], "Reserved bytes changed")
            result = read(event / "result.json")
            for file, expected in result["capture_hashes"].items():
                require(digest(event / "transport" / file) == expected, "Capture binding changed")
            require((event / "payload.json").read_bytes() == (event / "transport/0001.payload.json").read_bytes(), "Transport payload changed")
            accepted = event / "transport/0001.accepted.json"
            parsed = read(accepted) if accepted.exists() else None
            require((parsed is not None) == (result["outcome"]["status"] == "accepted"), "Acceptance differs")
            if parsed:
                require(digest(event / "transport/0001.raw.bin") == parsed["raw_sha256"], "Raw reply binding changed")
            events.append({"path": str(event.relative_to(root)), "reservation": reservation,
                           "payload": payload, "result": result, "parsed": parsed,
                           "accepted_file_sha256": digest(accepted) if parsed else None})
    return events


def make_context_reader(root, name, report):
    cls = broad.Engine if name == "S83" else standalone.Engine
    obj = object.__new__(cls)
    obj.root = root
    if name == "S83": obj.spec, obj.catalog, _, _, _ = prior.older.load(root)
    else: obj.spec, obj.catalog, _, _ = prior.standalone.inputs(root)
    obj.policy = standalone.policy(root)
    obj.cells = {c["cell_id"]: deepcopy(c) for c in report["conversations"]}
    obj.answers, obj.contexts, obj.outcomes = {}, {}, {}
    return obj


def audit_history(root, name, paths):
    report = read(root / paths[-1] / "report.json")
    obj = make_context_reader(root, name, report)
    events = scan(root, paths)
    by_job, traces, settings = defaultdict(list), [], {}
    for event in events:
        row = event["reservation"]["row"]
        by_job[row["id"]].append(event)
        # Constructor reads only this candidate's accepted visible initial text.
        context = obj.context(row)
        require(context["payload"] == event["payload"], "Historical request mismatch: " + event["path"])
        require(sha(context) == event["reservation"]["context_sha256"], "Context/packet binding mismatch")
        parsed = event["parsed"]["result"] if event["parsed"] else None
        if row["kind"] == "candidate" and parsed is not None:
            require(row["id"] not in obj.answers, "Duplicate accepted candidate; no substitution")
            raw = read(root / event["path"] / "transport/0001.raw.bin")
            require(standalone.workflow.decode_candidate(raw, context["provider"], context["model"]) == parsed,
                    "Saved candidate text differs from original raw response")
            cell = obj.cells[row["cell_id"]]
            obj.contexts[row["id"]] = context
            obj.outcomes[row["id"]] = event["result"]["outcome"]
            obj.answers[row["id"]] = {"answer": parsed, "binding": {
                "cell_id": row["cell_id"], "stage": row["stage"], **cell["candidate"],
                "case_content_hash": prior.standalone.variant_hash(obj.catalog[cell["family_id"]]["family"], cell["language"]),
                "answer_sha256": sha(parsed), "payload_sha256": sha(context["payload"])}}
        profile = prior.settings_profile(event["payload"])
        settings[sha(profile)] = profile
        traces.append({"event": event["path"], "job_id": row["id"], "kind": row["kind"], "stage": row["stage"],
            "cell_id": row["cell_id"], "payload_file_sha256": event["reservation"]["payload_sha256"],
            "reservation_sha256": digest(root / event["path"] / "reservation.json"),
            "settlement_sha256": digest(root / event["path"] / "result.json"),
            "raw_reply_sha256": digest(root / event["path"] / "transport/0001.raw.bin"),
            "context_sha256": sha(context), "packet_sha256": sha(context["packet"]) if context["packet"] else None,
            "settings_sha256": sha(profile), "outcome": deepcopy(event["result"]["outcome"]),
            "accepted_file_sha256": event["accepted_file_sha256"],
            "accepted_result_sha256": sha(parsed) if parsed is not None else None,
            "candidate_text_raw_verified": row["kind"] == "candidate" and parsed is not None,
            "judge_decoded_or_graded": False, "historical_request_binding": "verified"})
    records = []
    for cell in report["conversations"]:
        cid = cell["cell_id"]
        candidate, judgments = {}, {}
        for stage in prior.STAGES:
            for kind, destination in (("candidate", candidate), ("judge_first", judgments)):
                job = "__".join((kind, cid, stage)); attempted = by_job[job]
                valid = [e for e in attempted if e["parsed"] is not None]
                require(len(valid) <= 1, "Duplicate accepted result")
                destination[stage] = {"attempted_events": [e["path"] for e in attempted],
                    "physical_attempts": len(attempted), "accepted": bool(valid),
                    "outcomes": [deepcopy(e["result"]["outcome"]) for e in attempted]}
                if kind == "judge_first":
                    saved = valid[0]["parsed"]["result"] if valid else None
                    observed = broad.judgment_summary(saved) if name == "S83" else saved
                    expected = cell["first"]["stages" if name == "S83" else "judgments"][stage]
                    require(observed == expected, "Saved first judgment/report mismatch")
                    destination[stage]["saved_first_report_matches"] = True
                elif name == "S83":
                    require(cell["candidate_stages"][stage]["status"] == ("accepted" if valid else "rejected"), "Candidate status differs")
                elif bool(valid) != (stage in cell["answer_stages_present"]):
                    raise ValueError("Saved candidate-stage presence differs")
        available = cell["first"]["score"] is not None
        require(available == all(judgments[s]["accepted"] for s in prior.STAGES), "Score availability changed")
        missing = [f"{kind}:{s}" for kind, values in (("candidate", candidate), ("first_judge", judgments))
                   for s in prior.STAGES if not values[s]["accepted"]]
        records.append({"cell_id": cid, "family_id": cell["family_id"], "language": cell["language"],
            "candidate_model": cell["candidate"]["model"], "historical_score_available": available,
            "saved_first_score_sha256": sha(cell["first"]["score"]),
            "candidate_stages": candidate, "first_judge_stages": judgments,
            "historical_available_requests_verified": True,
            "complete_accepted_answer_and_first_judge_history": not missing,
            "unavailable_accepted_stages": missing,
            "no_call_jobs": ["__".join((k, cid, s)) for k in ("candidate", "judge_first") for s in prior.STAGES if not by_job["__".join((k, cid, s))]],
            "settings_against_original_protocol": "verified_for_all_available_requests",
            "future_settings_compatibility": "unadopted_not_certified"})
    dates = [e["reservation"]["reserved_at"] for e in events if "reserved_at" in e["reservation"]]
    return {"records": records, "request_traces": traces, "settings_profiles": settings,
        "saved_terminal_report_sha256": digest(root / paths[-1] / "report.json"),
        "first_observed_reserved_at": min(dates) if dates else None,
        "last_observed_reserved_at": max(dates) if dates else None,
        "missing_event_timestamp_not_inferred": not bool(dates),
        "counts": {"conversations": len(records), "usable_first_scores_preserved": sum(r["historical_score_available"] for r in records),
                  "physical_requests_checked": len(traces),
                  "by_kind": dict(Counter(t["kind"] for t in traces)),
                  "physical_outcomes": dict(Counter(t["outcome"]["status"] for t in traces)),
                  "candidate_visible_texts_bound_to_raw": sum(t["candidate_text_raw_verified"] for t in traces),
                  "no_call_stage_jobs": sum(len(r["no_call_jobs"]) for r in records),
                  "incomplete_accepted_histories": sum(bool(r["unavailable_accepted_stages"]) for r in records)},
        "judge_raw_semantics": "Existing accepted capture/report identity checked; raw judge validation not rerun; no grade recalculation"}


def source_check(root, frozen):
    # Exact three public provenance files only; no repository-wide history search.
    packages = {"S94": read(root / "config/broad_runner_s86_frozen_v1.json"), **frozen}
    packages.update({"S83_ancestor_"+str(i): read(root / p / "manifest.json")["snapshot"] for i,p in enumerate(RUNS83[1:])})
    findings = []
    for path in PROVENANCE:
        bindings = [{"package": name, "pointer": pointer + "/" + path, "sha256": files[path]}
                    for name, package in packages.items() for pointer, files in file_maps(package) if path in files]
        history = subprocess.run(["git", "log", "-1", "--format=%H%x09%cI", "--before=2026-10-31T16:08:34Z", "--", path],
                                 cwd=root, check=True, text=True, capture_output=True).stdout.strip()
        old = None
        if history:
            commit, committed_at = history.split("\t")
            blob = subprocess.run(["git", "show", commit+":"+path], cwd=root, check=True, capture_output=True).stdout
            old = {"commit": commit, "committed_at": committed_at, "blob_sha256": hashlib.sha256(blob).hexdigest(),
                   "matches_current": hashlib.sha256(blob).hexdigest() == digest(root/path)}
        findings.append({"path": path, "current_sha256": digest(root/path), "current_file_exists": True,
            "execution_freeze_bindings_in_named_packages": bindings, "repository_history": old,
            "repository_history_query_cutoff": "2026-10-31T16:08:34Z",
            "historical_existence_is_not_execution_binding": True,
            "limitation": "No execution-bound provenance record in inspected maps" if not bindings else "Binding must be attributed to its exact package, not earlier calls",
            "search_exhausted": "Named execution snapshots, their embedded file maps, inherited S60 manifest and one latest pre-S94 commit per exact public file only"})
    return findings


def partition(ledger, histories):
    rows = []
    lookup = {name: {r["cell_id"]: r for r in h["records"]} for name,h in histories.items()}
    for cell in ledger["cells"]:
        if cell["frame_state"] != "unaudited": continue
        eligible = [e for e in cell["evidence"] if e["historical_score_available"] and e["state"] == "unaudited"]
        chosen = next((e for e in eligible if e["source"] == "S94"), eligible[0])
        before = ("older_history_check" if chosen["source"] != "S94" else
                  "historical_provenance_unproven" if chosen["checks"]["source"]["state"] == "unaudited" else "future_policy_only")
        cid = "__".join((cell["family_id"],cell["language"],cell["candidate_model"]))
        history = lookup[chosen["source"]][cid] if chosen["source"] != "S94" else None
        require(history is None or history["complete_accepted_answer_and_first_judge_history"], "Available score without full historical proof")
        after = "historical_provenance_unproven" if chosen["checks"]["source"]["state"] == "unaudited" else "future_policy_only"
        rows.append({"family_id":cell["family_id"],"language":cell["language"],"candidate_model":cell["candidate_model"],"judge":cell["judge"],
            "chosen_evidence_source": chosen["source"], "other_available_sources": [e["source"] for e in eligible if e is not chosen],
            "before": before, "after": after, "historical_request_check": "verified",
            "future_score_certified": False, "provenance_not_repaired": chosen["checks"]["source"]["state"] == "unaudited"})
    return {"selection": "Among usable v1 unaudited records: S94 first, otherwise S83 then S63 in v1 order; diagnostic partition only, not score pooling or admission",
            "cells":rows,"before":dict(Counter(r["before"] for r in rows)),"after":dict(Counter(r["after"] for r in rows))}


def generate(root=ROOT):
    root=Path(root)
    with evidence_only():
        original=v1_binding(root); preservation=prior.proposal.preserve(root)
        frozen=freezes(root); trees=verified_trees(root)
        histories={"S83":audit_history(root,"S83",RUNS83),"S63":audit_history(root,"S63",[prior.STANDALONE_RUN])}
        ledger=read(root/prior.LEDGER)
        result={"version":"s97a-bounded-history-completion-v1","status":"offline_addendum_no_policy_adoption",
            "preserved_S97_v1_sha256":original,"snapshot_unchanged":preservation,"verified_named_journal_trees":trees,
            "scope":"Same S83/S63 histories including only their already-bound ancestors; no other experiment discovery",
            "histories":histories,"provenance":source_check(root,frozen),"decision_partition":partition(ledger,histories),
            "v1_frame_states_unchanged":deepcopy(ledger["frame_state_counts"]),
            "historical_case_anchor_mismatches_not_repaired": ["HC-MT-REASON-024","HC-MT-MEDSAFE-020","HC-MT-REASON-027","HC-MT-TRIAGE-025"],
            "source_sha256": {p:digest(root/p) for p in [prior.S83,prior.S63,prior.OLD_REPORT,
                "config/broad_run_s69_frozen_v1.json","config/standalone_live_s62_frozen_v1.json",
                "data/audit/s60_standalone_pilot_manifest.json","config/broad_runner_s86_frozen_v1.json",
                *[run+"/manifest.json" for run in RUNS83+[prior.STANDALONE_RUN]]]},
            "correction":{"S97_v1_claim":"S83 lacked adaptive MiniMax thinking/M3.1 maximum effort",
                "corrected":"False: saved S83 and S63 payloads already contain adaptive thinking and M3.1 maximum effort. Exact settings are exported per request. S63 candidate cap is 8192; S83 candidate cap is 32768. S63 judge contract is exact-quote; S83 is compact-reference.",
                "score_impact":"None. V1 preserved; tested-model list and S95 scores unchanged."},
            "proposed_34_family_overall":None,"future_contract_adopted":False,"certified_future_beta_scores":0,
            "new_paid_calls":0,"rescored_answers":0,"new_overall_arithmetic":False,"rankings":None,
            "spending_unchanged":read(root/prior.LIST)["spending"],
            "finite_exhaustion":"All saved candidate/first-judge attempts in named histories checked once per generation; missing/rejected/skipped proofs retained, no retries or repair. Raw judge outputs are not revalidated or regraded. No further history hunt implied."}
        require(original==v1_binding(root),"V1 changed during audit")
        require(trees==verified_trees(root),"Historical journal changed during audit")
        require(preservation==prior.proposal.preserve(root),"Frozen state changed")
        return result


def main():
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group()
    g.add_argument("--save",action="store_true");g.add_argument("--check",action="store_true")
    args=p.parse_args();result=generate();text=prior.proposal.encoded(result);path=ROOT/OUTPUT
    if args.save:
        with path.open("x",encoding="utf-8") as stream:stream.write(text)
    if args.check:require(path.read_text()==text,"Addendum differs")
    print(json.dumps({"counts":{k:v["counts"] for k,v in result["histories"].items()},
        "partition_before":result["decision_partition"]["before"],"partition_after":result["decision_partition"]["after"],
        "provenance":result["provenance"],"exports_match":args.check,"paid_calls":0},indent=2))


if __name__=="__main__":main()
