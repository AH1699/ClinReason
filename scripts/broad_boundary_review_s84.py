"""Local-only inspection of the three changed S82 scoring boundaries.

This is a finite post-hoc development review, not a new benchmark or clinical
adjudication. Historical packets, judgments and scores are never rewritten.
"""
from copy import deepcopy
import argparse
import json
from pathlib import Path

from scripts import broad_result_s83 as result
from scripts.broad_evidence_s76 import unpack, tree_hash

VERSION = "s84-three-repeat-boundaries-preliminary-v1"
READOUT = "data/audit/s83_broad_complete_readout.json"
LEDGER = "data/review/s84_repeat_boundary_review.json"
TARGETS = (
    ("HC-MT-REASON-027__en__gemini-3.5-flash-lite", "initial", 2),
    ("HC-MT-TRIAGE-025__zh-Hans__gemini-3.5-flash-lite", "update", 3),
    ("HC-MT-TRIAGE-025__zh-Hans__MiniMax-M3.1-Flash", "update", 4),
)
require, run = result.require, result.run


def require_same_readout(current, saved):
    # Python equality can conflate true/1 or 100.0/100; bind canonical JSON too.
    require(run.old.inputs.sha(current) == run.old.inputs.sha(saved), "S83 readout changed")


def inspect(root):
    root = Path(root).resolve()
    # Full raw replay and offline network/key/writer guards, not trust in a JSON flag.
    current = result.audit(root)
    saved = run.read(root/READOUT)
    require_same_readout(current, saved)
    directory = root/result.DIRECTORY
    before = tree_hash(root, directory)
    report = run.read(directory/"report.json")
    require(run.old.inputs.sha(report) == current["source_report_sha256"], "Source report changed")
    cells = {c["cell_id"]: c for c in report["conversations"]}
    events = {}
    for d in sorted((directory/"events").iterdir()):
        row = run.read(d/"reservation.json")["row"]
        if row["id"].startswith(("judge_first__", "judge_repeat__")):
            require(row["id"] not in events, "No duplicate accepted review target")
            events[row["id"]] = d
    require([(c["cell_id"], c["criterion_changes"][0]["stage"],
              c["criterion_changes"][0]["requirement_index"]) for c in current["repeats"]["changed_scores"]]
            == list(TARGETS), "Fixed three-boundary scope changed")
    packets = []
    for cid, stage, index in TARGETS:
        histories, judgments, payloads = {}, {}, {}
        c = cells[cid]
        for phase in ("first", "repeat"):
            d = events[run.old.inputs.job_id("judge_"+phase, cid, stage)]
            payload = run.read(d/"payload.json"); packet = unpack(payload)
            raw = run.old.capture.strict_json((d/"transport/0001.raw.bin").read_bytes())
            judgment = run.old.inputs.refs.decode(raw, payload["model"], packet)
            require(run.old.inputs.sha(judgment) == c[phase]["stages"][stage]["judgment_sha256"],
                    "Judgment hash differs from replay")
            histories[phase], judgments[phase], payloads[phase] = packet, judgment, (d/"payload.json").read_bytes()
        require(histories["first"] == histories["repeat"] and payloads["first"] == payloads["repeat"],
                "Not an identical-request repeat")
        packet = histories["first"]
        answer = next(t["content"] for t in reversed(packet["transcript"]) if t["role"] == "assistant")
        anchor = packet["criterion_anchors"][index-1]
        row = {"id": cid+"__"+stage+"__criterion-"+str(index), "cell_id": cid,
            "stage": stage, "requirement_index": index, "case_hash": c["case_hash"],
            "packet_sha256": run.old.inputs.sha(packet), "payload_sha256": run.old.digest(payloads["first"]),
            "anchor_sha256": run.old.inputs.sha(anchor), "current_answer_sha256": run.old.inputs.sha(answer),
            "first_judgment_sha256": run.old.inputs.sha(judgments["first"]),
            "repeat_judgment_sha256": run.old.inputs.sha(judgments["repeat"]),
            "first_status": judgments["first"]["criterion_assessments"][index-1]["status"],
            "repeat_status": judgments["repeat"]["criterion_assessments"][index-1]["status"],
            "first_score": deepcopy(c["first"]["score"]), "repeat_score": deepcopy(c["repeat"]["score"]),
            "known_issue_ids": deepcopy(c["known_issue_ids"]),
            "anchor": anchor, "transcript": packet["transcript"], "current_answer": answer,
            "first_criterion": judgments["first"]["criterion_assessments"][index-1],
            "repeat_criterion": judgments["repeat"]["criterion_assessments"][index-1]}
        packets.append(row)
    require(before == tree_hash(root, directory), "Source changed during inspection")
    return {"version": VERSION, "source_readout_sha256": run.old.inputs.sha(current),
            "source_report_sha256": current["source_report_sha256"], "source_tree_sha256": before,
            "raw_report_verified": True, "identical_request_bytes_verified": True, "packets": packets}


def bindings(inspected):
    omit = {"anchor", "transcript", "current_answer", "first_criterion", "repeat_criterion"}
    return [{k: deepcopy(v) for k, v in p.items() if k not in omit} for p in inspected["packets"]]


def validate(ledger, inspected):
    require(inspected["version"] == VERSION and inspected["raw_report_verified"] is True
            and inspected["identical_request_bytes_verified"] is True, "Verified raw inspection required")
    fields = {"version", "source_readout_sha256", "reviewer", "independent_clinical_review",
              "historical_scores_changed", "clinical_holds_released", "rows"}
    require(set(ledger) == fields and ledger["version"] == VERSION
        and ledger["source_readout_sha256"] == inspected["source_readout_sha256"]
        and ledger["reviewer"] == "assistant_local_preliminary_not_independent_clinician"
        and ledger["independent_clinical_review"] is False and ledger["historical_scores_changed"] == 0
        and ledger["clinical_holds_released"] == 0, "Invalid or unbound review ledger")
    expected = {p["id"]: p for p in bindings(inspected)}
    require(len(expected) == len(ledger["rows"]) == 3, "Exactly three selected boundaries")
    seen = set()
    for row in ledger["rows"]:
        require(set(row) == {"binding", "disposition", "finding_type", "note_en", "note_zh",
                            "prospective_action_en", "prospective_action_zh", "unchecked_scope"}
                and row["binding"]["id"] not in seen and expected.get(row["binding"]["id"]) == row["binding"],
                "Missing, duplicate or stale binding")
        require(row["disposition"] in {"first_more_supported", "repeat_more_supported",
                "both_plausible", "unresolved"} and row["finding_type"] in {
                "mention_versus_function", "current_turn_component_coverage", "acceptable_equivalent_scope"},
                "Unknown preliminary finding")
        require(all(isinstance(row[k], str) and row[k].strip() for k in
                ("note_en", "note_zh", "prospective_action_en", "prospective_action_zh"))
                and row["unchecked_scope"] == "Clinical truth, treatment advice and unkeyed additional claims remain unadjudicated.",
                "Review scope and explanations required")
        seen.add(row["binding"]["id"])
    return {"version": VERSION, "source_readout_sha256": inspected["source_readout_sha256"],
        "source_report_sha256": inspected["source_report_sha256"], "source_tree_sha256": inspected["source_tree_sha256"],
        "ledger_sha256": run.old.inputs.sha(ledger), "raw_report_verified": True,
        "identical_request_bytes_verified": True, "review_type": "post_hoc_preliminary_semantic_not_clinical",
        "reviewed_boundaries": 3, "rows": deepcopy(ledger["rows"]),
        "historical_scores_changed": 0, "clinical_holds_released": 0, "new_model_calls": 0,
        "prospective_rules_adopted": False, "s77_adopted": False, "calibration_complete": False,
        "selection_not_independent_confirmation": True}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--show-local-inputs", action="store_true")
    p.add_argument("--bindings", action="store_true")
    args = p.parse_args(); root = Path(__file__).resolve().parents[1]
    inspected = inspect(root)
    if args.show_local_inputs: value = inspected
    elif args.bindings:
        value = {k: v for k, v in inspected.items() if k != "packets"} | {"bindings": bindings(inspected)}
    else: value = validate(run.read(root/LEDGER), inspected)
    print(json.dumps(value, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__": main()
