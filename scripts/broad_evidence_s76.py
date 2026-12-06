"""Bounded local semantic-review ledger over the closed S74 run.

No dispatch, scoring changes or independent clinical adjudication. Review inputs
contain public-synthetic answer text and stay local; published reports use hashes
and explicit preliminary assessments, never raw replies or provider reasoning.
"""

import argparse
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path

from scripts import broad_result_s75 as readout
from scripts.audit_standalone_s63 import tree_hash

run = readout.run
sha = run.old.inputs.sha
VERSION = "s76-bounded-broad-evidence-review-v1"
CEILING = {"HC-MT-REASON-014", "HC-MT-REASON-022"}
UNIFORM = {"HC-MT-TRIAGE-017": ("initial", 2), "HC-MT-TRIAGE-020": ("initial", 2),
           "HC-MT-REASON-025": ("update", 3)}
PAIRS = {"HC-MT-TRIAGE-018": "gemini-3.5-flash-lite", "HC-MT-REASON-024": "MiniMax-M3"}


def selection(cell, stage, index):
    fid = cell["family_id"]
    if fid in CEILING and stage == "update":
        return "ceiling_update"
    if UNIFORM.get(fid) == (stage, index):
        return "uniform_deduction"
    if PAIRS.get(fid) == cell["candidate"]["model"]:
        return "largest_language_gap"
    return None


def unpack(payload):
    packet = json.loads(payload["input"])
    binding = packet.pop("packet_sha256")
    if packet.pop("evidence_version") != run.old.inputs.refs.VERSION:
        raise ValueError("Wrong evidence version")
    for turn in packet["transcript"]:
        if turn["role"] == "assistant":
            turn["content"] = "".join(chunk[1] for chunk in turn.pop("chunks"))
    if sha(packet) != binding:
        raise ValueError("Packet reconstruction mismatch")
    return packet


def inspect(root, directory):
    root, directory = Path(root).absolute(), Path(directory).absolute()
    sources = [root/run.recovery.previous.prior.SOURCE, root/run.recovery.previous.SOURCE, directory]
    before = {d.name: tree_hash(root, d) for d in sources}
    checked = run.replay(root, directory)
    summary = readout.describe(checked)
    if summary["mode"] != "live":
        raise ValueError("This selection describes the closed live broad prefix")
    report = checked["report"]
    cells = {c["cell_id"]: c for c in report["conversations"]}
    expected = {}
    for c in cells.values():
        for stage, judgment in c["first"]["stages"].items():
            if judgment is None:
                continue
            for criterion in judgment["criteria"]:
                index = criterion["requirement_index"]
                group = selection(c, stage, index)
                if group:
                    job = run.old.inputs.job_id("judge_first", c["cell_id"], stage)
                    expected[job+"/criterion:"+str(index)] = group
    if Counter(expected.values()) != {"ceiling_update": 48, "uniform_deduction": 24, "largest_language_gap": 24}:
        raise ValueError("The fixed 96-row review scope is incomplete or changed")
    queue = {(q["job_id"], q["field"], q["index"]): q for q in report["evidence_review_queue"]}
    slots, packets = [], []
    for source in sources:
        for event in sorted((source/"events").iterdir()):
            row = run.read(event/"reservation.json")["row"]
            if row["kind"] != "judge_first":
                continue
            wanted = [key for key in expected if key.startswith(row["id"]+"/")]
            if not wanted:
                continue
            if run.read(event/"result.json")["outcome"]["status"] != "accepted":
                continue
            payload = run.read(event/"payload.json")
            packet = unpack(payload)
            raw = run.old.capture.strict_json((event/"transport/0001.raw.bin").read_bytes())
            judgment = run.old.inputs.refs.decode(raw, payload["model"], packet)
            saved = run.read(event/"transport/0001.accepted.json")["result"]
            if saved != judgment:
                raise ValueError("Accepted reply changed after raw verification")
            c = cells[row["cell_id"]]
            if sha(judgment) != c["first"]["stages"][row["stage"]]["judgment_sha256"]:
                raise ValueError("Judgment does not match verified score report")
            review_rows = []
            for i, value in enumerate(judgment["criterion_assessments"]):
                key = row["id"]+"/criterion:"+str(value["requirement_index"])
                if key not in expected:
                    continue
                q = queue[row["id"], "criterion_assessments", i]
                if q["entry_sha256"] != sha(value) or q["packet_sha256"] != sha(packet):
                    raise ValueError("Evidence queue binding differs")
                slot = {"id": key, "group": expected[key], "cell_id": c["cell_id"],
                    "family_id": c["family_id"], "language": c["language"], "model": c["candidate"]["model"],
                    "stage": row["stage"], "requirement_index": i+1, "historical_status": value["status"],
                    "packet_sha256": sha(packet), "judgment_row_sha256": sha(value),
                    "reference_sha256": run.old.digest(value["response_evidence"].encode()),
                    "reference_null": value["response_evidence"] == "",
                    "source_run_id": source.name, "event": event.name,
                    "original_local_review_required": q["local_review_required"]}
                slots.append(slot)
                review_rows.append({**slot, "anchor": packet["criterion_anchors"][i], "judgment": value})
            packets.append({"job_id": row["id"], "group": expected[wanted[0]],
                "transcript": packet["transcript"], "rows": review_rows})
    if len(slots) != 96 or {s["id"] for s in slots} != set(expected):
        raise ValueError("Missing or duplicate selected review entries")
    if before != {d.name: tree_hash(root, d) for d in sources}:
        raise ValueError("Source changed during read-only inspection")
    return {"version": VERSION, "protocol_sha256": checked["protocol_sha256"], "source_trees": before,
        "raw_report_verified": True, "source_journals_unchanged": True,
        "selected_slots": slots, "selection_sha256": sha(slots), "local_review_inputs": packets,
        "total_evidence_entries": summary["review"]["evidence_entries"],
        "inherited_clinical_language_holds": summary["review"]["criterion_language_positions"]}


def review(ledger, inspected):
    expected = {s["id"]: s for s in inspected["selected_slots"]}
    if (inspected["version"] != VERSION or not inspected["raw_report_verified"]
            or not inspected["source_journals_unchanged"] or len(expected) != 96
            or len(inspected["selected_slots"]) != 96 or sha(inspected["selected_slots"]) != inspected["selection_sha256"]
            or Counter(s["group"] for s in inspected["selected_slots"]) !=
               {"ceiling_update": 48, "uniform_deduction": 24, "largest_language_gap": 24}):
        raise ValueError("Verified fixed-scope selection required")
    fields = {"version", "protocol_sha256", "source_trees", "selection_sha256", "reviewer", "reviewed_at",
              "independent_clinical_review", "rows", "additional_claim_findings"}
    if (not isinstance(ledger, dict) or set(ledger) != fields or ledger["version"] != VERSION
            or any(ledger[k] != inspected[k] for k in ("protocol_sha256", "source_trees", "selection_sha256"))
            or ledger["reviewer"] != "assistant_local_preliminary_not_independent_clinician"
            or ledger["independent_clinical_review"] is not False or not isinstance(ledger["rows"], list)):
        raise ValueError("Unbound or falsely independent review")
    run.old.stamp(ledger["reviewed_at"])
    seen = set()
    for row in ledger["rows"]:
        if (not isinstance(row, dict) or set(row) != {"id", "judgment_row_sha256", "status_support",
                "citation_support", "finding_type", "note"}
                or row["id"] not in expected or row["id"] in seen
                or row["judgment_row_sha256"] != expected[row["id"]]["judgment_row_sha256"]
                or row["status_support"] not in {"supported", "insufficient", "disputed"}
                or row["citation_support"] not in {"supported", "partial_support", "not_demonstrated", "null_permitted"}
                or row["finding_type"] not in {"no_objection", "answer_difference", "anchor_boundary", "citation_scope", "judge_inconsistency_candidate"}
                or not isinstance(row["note"], str) or not row["note"].strip()):
            raise ValueError("Missing, duplicate, stale or invalid assessment")
        if (expected[row["id"]]["reference_null"] != (row["citation_support"] == "null_permitted")
                or row["status_support"] != "supported" and row["finding_type"] == "no_objection"
                or row["citation_support"] in {"partial_support", "not_demonstrated"} and row["finding_type"] == "no_objection"):
            raise ValueError("Unresolved support or null reference cannot be cleared")
        seen.add(row["id"])
    if seen != set(expected):
        raise ValueError("Every selected row requires an explicit review")
    claim_ids = set()
    if not isinstance(ledger["additional_claim_findings"], list):
        raise ValueError("Additional claims must be an explicit list")
    for claim in ledger["additional_claim_findings"]:
        if (not isinstance(claim, dict) or set(claim) != {"id", "linked_row", "packet_sha256",
                "assessment", "note", "sources"} or not isinstance(claim["id"], str)
                or not claim["id"].strip() or claim["id"] in claim_ids
                or claim["linked_row"] not in expected
                or claim["packet_sha256"] != expected[claim["linked_row"]].get("packet_sha256")
                or claim["assessment"] != "source_checked_discrepancy_pending_clinical_review"
                or not isinstance(claim["note"], str) or not claim["note"].strip()
                or not isinstance(claim["sources"], list) or not claim["sources"]):
            raise ValueError("Unbound or invalid additional claim finding")
        for source in claim["sources"]:
            if (not isinstance(source, dict) or set(source) != {"url", "locator", "checked_at", "summary"}
                    or any(not isinstance(v, str) or not v.strip() for v in source.values())
                    or not source["url"].startswith("https://")):
                raise ValueError("Source provenance required for additional claim")
            run.old.stamp(source["checked_at"])
        claim_ids.add(claim["id"])
    return {"version": VERSION, "protocol_sha256": inspected["protocol_sha256"],
        "source_trees": inspected["source_trees"], "selection_sha256": inspected["selection_sha256"],
        "ledger_sha256": sha(ledger), "raw_report_verified": True, "source_journals_unchanged": True,
        "read_only": True, "live_calls_created": 0, "historical_scores_changed": 0,
        "review_type": "local_preliminary_semantic_review_not_clinical_adjudication",
        "reviewed_rows": len(seen), "total_evidence_entries": inspected["total_evidence_entries"],
        "not_reviewed_in_this_batch": inspected["total_evidence_entries"]-len(seen),
        "groups": dict(Counter(s["group"] for s in inspected["selected_slots"])),
        "status_support_counts": dict(Counter(r["status_support"] for r in ledger["rows"])),
        "citation_support_counts": dict(Counter(r["citation_support"] for r in ledger["rows"])),
        "finding_type_counts": dict(Counter(r["finding_type"] for r in ledger["rows"])),
        "unresolved_rows": [r["id"] for r in ledger["rows"] if r["status_support"] != "supported"
            or r["citation_support"] in {"partial_support", "not_demonstrated"}],
        "follow_up_rows": [r["id"] for r in ledger["rows"] if r["finding_type"] not in
                           {"no_objection", "answer_difference"}],
        "additional_claim_findings": [{"id": c["id"], "linked_row": c["linked_row"],
            "packet_sha256": c["packet_sha256"], "assessment": c["assessment"],
            "source_urls": [s["url"] for s in c["sources"]]} for c in ledger["additional_claim_findings"]],
        "inherited_clinical_language_holds": inspected["inherited_clinical_language_holds"],
        "clinical_holds_released": 0, "independent_clinical_review": False,
        "calibration_complete": False, "score_fitting": False, "paid_continuation_authorized": False,
        "slots": deepcopy(inspected["selected_slots"])}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory", required=True, type=Path)
    p.add_argument("--review", type=Path)
    p.add_argument("--show-local-inputs", action="store_true")
    args = p.parse_args()
    root = Path(__file__).resolve().parents[1]
    value = inspect(root, args.directory)
    if args.review:
        value = review(run.read(args.review), value)
    elif not args.show_local_inputs:
        value.pop("local_review_inputs")
    print(json.dumps(value, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
