"""Offline, non-scoring review-policy prototype. No providers or live runner.

Validates authored examples, exact spans, bindings and review-record structure.
It does NOT infer semantic flags or compare a model against author hypotheses.
"""

import argparse
from collections import Counter
from copy import deepcopy
from datetime import datetime
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path

VERSION = "s77-review-overlay-draft-v1"
PACKET_VERSION = "s77-blinded-review-packet-v1"
POLICY = "config/review_policy_s77_v1.json"
BANK = "data/review/s77_bilingual_review_fixtures.json"
PROMPT = "config/review_overlay_s77_draft.txt"
LEDGER = "data/audit/s76_evidence_review.json"
READOUT = "data/audit/s76_broad_evidence_readout.json"
FREEZE = "config/broad_recovery_s74_frozen_v1.json"
LANGUAGES = {"en", "zh-Hans"}
OPEN = {"G03", "G04", "G11"}
FLAGS = {"certainty_conflict", "missing_action", "timing_conflict", "citation_context_missing",
         "citation_components_missing", "numeric_reference_conflict", "covered_by_existing_requirement",
         "extra_claim_uncovered", "missing_elicitation"}
MATERIALITY = {"may_change_diagnostic_interpretation", "may_change_action_or_timing",
               "may_change_judgment_support", "unclear"}
RULES = {"scope", "meaning", "certainty", "citation", "extra_claims", "numeric", "overlap", "release"}
SOURCES = {"G01": ("HC-MT-REASON-022", "update", 1), "G02": ("HC-MT-REASON-022", "update", 1),
           "G03": ("HC-MT-REASON-014", "update", 3), "G04": ("HC-MT-REASON-025", "update", 3),
           "G05": ("HC-MT-REASON-025", "update", 3), "G06": ("HC-MT-TRIAGE-018", "update", 3),
           "G07": ("HC-MT-TRIAGE-018", "update", 3), "G08": ("HC-MT-REASON-024", "update", 2),
           "G09": ("HC-MT-REASON-024", "update", 2), "G10": ("HC-MT-REASON-022", "update", 1),
           "G11": ("HC-MT-TRIAGE-018", "update", 3), "G12": ("HC-MT-TRIAGE-020", "initial", 2)}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def keys(value, required, optional=()):
    require(isinstance(value, dict) and set(required) <= set(value) <= set(required) | set(optional),
            "Unexpected or missing fields")


def nonblank(value):
    return isinstance(value, str) and bool(value.strip())


def paired(value):
    keys(value, LANGUAGES)
    require(all(nonblank(v) for v in value.values()), "Both language texts are required")


def sha(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(",", ":")).encode()).hexdigest()


def read(root, path):
    def pairs(items):
        value = {}
        for key, item in items:
            require(key not in value, "Duplicate JSON key")
            value[key] = item
        return value

    def bad_constant(value):
        raise ValueError("Non-finite JSON constant: "+value)

    return json.loads((Path(root)/path).read_text(encoding="utf-8"),
                      object_pairs_hook=pairs, parse_constant=bad_constant)


def file_digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def checked_path(root, name):
    root = Path(root).resolve()
    path = (root/name).resolve()
    require(path != root and root in path.parents, "Path must stay within this repository")
    return path


def check_policy(policy):
    keys(policy, {"version", "status", "purpose", "adopted_by_default", "model_api_execution",
        "score_changes_permitted", "clinical_approval", "offsets", "review_flags", "materiality", "rules"})
    require(policy["version"] == VERSION and policy["status"] == "offline_non_scoring_author_draft",
            "Wrong policy version or status")
    require(all(policy[k] is False for k in ("adopted_by_default", "model_api_execution",
            "score_changes_permitted", "clinical_approval")), "No adoption, execution, scores or clinical approval")
    require(nonblank(policy["purpose"]) and policy["offsets"] ==
            "zero_based_unicode_codepoints_half_open_current_answer_only", "Wrong span contract")
    require(isinstance(policy["review_flags"], list) and len(policy["review_flags"]) == len(FLAGS)
            and set(policy["review_flags"]) == FLAGS, "Unknown or duplicate review flag")
    require(isinstance(policy["materiality"], list) and len(policy["materiality"]) == len(MATERIALITY)
            and set(policy["materiality"]) == MATERIALITY, "Materiality is non-numeric priority")
    require(isinstance(policy["rules"], list) and len(policy["rules"]) == len(RULES), "Eight rules required")
    seen = set()
    for rule in policy["rules"]:
        keys(rule, {"id", "text"})
        require(rule["id"] in RULES-seen, "Unknown or duplicate policy rule")
        paired(rule["text"])
        seen.add(rule["id"])


def span(text, quote):
    require(nonblank(quote) and text.count(quote) == 1, "Quote must occur exactly once")
    left = text.index(quote)
    return {"start": left, "end": left+len(quote), "text": quote}


def resolve_span(text, value):
    keys(value, {"start", "end", "text"})
    left, right = value["start"], value["end"]
    require(type(left) is int and type(right) is int and 0 <= left < right <= len(text)
            and nonblank(value["text"]) and text[left:right] == value["text"], "Invalid exact current-answer span")
    return value["text"]


def arithmetic(reference):
    """Compare supplied numbers only; no text extraction or clinical diagnosis."""
    keys(reference, {"baseline", "current", "elapsed_hours", "threshold", "window_hours",
                     "unit", "operator", "s76_claim_id"})
    require(reference["unit"] == "mg/dL" and reference["operator"] == ">="
            and reference["s76_claim_id"] == "S76-C01", "Unexpected numeric reference")
    values = {}
    for key in ("baseline", "current", "elapsed_hours", "threshold", "window_hours"):
        require(nonblank(reference[key]), "Decimal strings required")
        try:
            value = Decimal(reference[key])
        except InvalidOperation as exc:
            raise ValueError("Invalid decimal") from exc
        require(value.is_finite() and value > 0, "Finite positive reference values required")
        values[key] = value
    delta = values["current"]-values["baseline"]
    return {"delta": str(delta), "unit": reference["unit"], "threshold": reference["threshold"],
            "absolute_rise_comparison": delta >= values["threshold"],
            "within_supplied_window": values["elapsed_hours"] <= values["window_hours"],
            "diagnosis_inferred": False}


def build(policy, bank, ledger, readout):
    check_policy(policy)
    keys(bank, {"version", "purpose", "languages", "source_ledger_sha256", "groups"})
    require(bank["version"] == "s77-bilingual-review-fixtures-v1" and bank["purpose"] ==
            "authored_development_examples_not_new_cases_or_gold", "Development examples only")
    require(bank["languages"] == ["en", "zh-Hans"], "Fixed paired languages required")
    require(bank["source_ledger_sha256"] == sha(ledger) == readout["ledger_sha256"]
            and ledger["selection_sha256"] == readout["selection_sha256"] == sha(readout["slots"])
            and ledger["protocol_sha256"] == readout["protocol_sha256"]
            and ledger["source_trees"] == readout["source_trees"], "S76 source binding changed")
    source_rows = {r["id"]: r["judgment_row_sha256"] for r in ledger["rows"]}
    source_slots = {r["id"]: r for r in readout["slots"]}
    require(len(source_rows) == 96 and readout["reviewed_rows"] == 96, "S76 review scope changed")
    require(isinstance(bank["groups"], list) and len(bank["groups"]) == 12, "Twelve contrast groups required")
    seen, packets, audit_rows = set(), {}, []
    for group in bank["groups"]:
        keys(group, {"id", "mechanism", "inspiration_rows", "stage", "hypothesis_mode", "case_facts",
                     "requirement", "variants"}, {"numeric_reference"})
        gid = group["id"]
        require(gid in {f"G{i:02}" for i in range(1, 13)}-seen, "Unknown or duplicate group")
        seen.add(gid)
        require(nonblank(group["mechanism"]) and group["stage"] == SOURCES[gid][1], "Wrong mechanism/stage")
        expected_mode = "exploratory_no_expected_outcome" if gid in OPEN else "author_illustration_not_clinical_gold"
        require(group["hypothesis_mode"] == expected_mode, "Exploratory groups cannot gain expected outcomes")
        for field in ("case_facts", "requirement"):
            paired(group[field])
        require(isinstance(group["inspiration_rows"], list) and group["inspiration_rows"], "Bound inspiration required")
        bound = set()
        for row in group["inspiration_rows"]:
            keys(row, {"id", "judgment_row_sha256"})
            require(row["id"] not in bound and source_rows.get(row["id"]) == row["judgment_row_sha256"],
                    "Duplicate or stale inspiration row")
            slot = source_slots[row["id"]]
            require((slot["family_id"], slot["stage"], slot["requirement_index"]) == SOURCES[gid],
                    "Wrong source family/stage/criterion")
            bound.add(row["id"])
        require(isinstance(group["variants"], list) and len(group["variants"]) == 2, "Two variants required")
        require({v["id"] for v in group["variants"]} == {"A", "B"}, "Missing or duplicate variant")
        if gid in {"G07", "G08", "G10"}:
            require(group["variants"][0]["answer"] == group["variants"][1]["answer"], "Answer must stay fixed in this contrast")
        if gid == "G11":
            require(group["variants"][0]["earlier_answer"] == group["variants"][1]["earlier_answer"],
                    "Earlier context must stay fixed")
        require(("numeric_reference" in group) == (gid == "G09"), "Numeric reference restricted to G09")
        if gid == "G09":
            arithmetic(group["numeric_reference"])
            require(group["numeric_reference"] == {"baseline": "1.4", "current": "1.6", "elapsed_hours": "48",
                "threshold": "0.3", "window_hours": "48", "unit": "mg/dL", "operator": ">=", "s76_claim_id": "S76-C01"},
                "Supplied numeric fixture changed without a new version")
        for variant in group["variants"]:
            keys(variant, {"id", "answer", "selected_quote", "earlier_answer", "author_review_flags", "author_note"},
                 {"existing_requirement", "overlap_ids"})
            for field in ("answer", "selected_quote", "author_note"):
                paired(variant[field])
            if gid == "G11":
                paired(variant["earlier_answer"])
            else:
                require(variant["earlier_answer"] is None, "Earlier-turn content is not declared for this group")
            flags = variant["author_review_flags"]
            require(flags is None if gid in OPEN else isinstance(flags, list)
                    and len(flags) == len(set(flags)) and set(flags) <= FLAGS, "Invalid or leaked expected outcome")
            if gid == "G10":
                paired(variant.get("existing_requirement"))
                require(variant.get("overlap_ids") == (["R1"] if variant["id"] == "A" else []), "Overlap mapping changed")
            else:
                require("existing_requirement" not in variant and "overlap_ids" not in variant, "Undeclared overlap contrast")
            for language in bank["languages"]:
                packet = {"version": PACKET_VERSION, "policy_sha256": sha(policy), "language": language,
                    "stage": group["stage"], "case_facts": group["case_facts"][language],
                    "requirements": [{"id": "R1", "text": variant.get("existing_requirement", group["requirement"])[language]}],
                    "earlier_answer": variant["earlier_answer"][language] if variant["earlier_answer"] else None,
                    "current_answer": variant["answer"][language],
                    "selected_quote": span(variant["answer"][language], variant["selected_quote"][language]),
                    "numeric_reference": None}
                if gid == "G09":
                    claim = next(c for c in ledger["additional_claim_findings"] if c["id"] == "S76-C01")
                    packet["numeric_reference"] = {"values": deepcopy(group["numeric_reference"]),
                        "sources": deepcopy(claim["sources"])}
                identifier = sha(packet)
                require(identifier not in packets, "Duplicate blinded packet")
                packets[identifier] = packet
                audit_rows.append({"fixture_id": gid+"-"+variant["id"]+"-"+language,
                    "group": gid, "language": language, "packet_sha256": identifier,
                    "hypothesis_mode": expected_mode, "author_review_flags": deepcopy(flags),
                    "semantic_review_status": "not_reviewed"})
    return packets, audit_rows


def empty_review(packet):
    return {"policy_version": VERSION, "packet_sha256": sha(packet), "review_status": "not_reviewed",
        "reviewed_at": None, "whole_answer_read": False, "decision": "not_reviewed", "findings": [],
        "unassessed_claims": [], "score_delta": None, "independent_clinical_approval": False}


def validate_review(record, packet):
    keys(record, set(empty_review(packet)))
    require(record["policy_version"] == VERSION and record["packet_sha256"] == sha(packet), "Stale review packet")
    require(record["score_delta"] is None and record["independent_clinical_approval"] is False,
            "No scores or clinical approval in this overlay")
    require(isinstance(record["findings"], list) and isinstance(record["unassessed_claims"], list)
            and all(nonblank(c) for c in record["unassessed_claims"]), "Explicit finding and unchecked-claim lists required")
    if record["review_status"] == "not_reviewed":
        require(record == empty_review(packet), "Unreviewed record cannot claim findings or completion")
        return deepcopy(record)
    require(record["review_status"] == "reviewed_preliminary" and record["whole_answer_read"] is True,
            "Read the whole current answer before a preliminary finding")
    require(nonblank(record["reviewed_at"]) and record["reviewed_at"].endswith("Z"), "UTC review time required")
    try:
        datetime.fromisoformat(record["reviewed_at"][:-1]+"+00:00")
    except ValueError as exc:
        raise ValueError("Invalid review time") from exc
    require(record["decision"] == ("hold" if record["findings"] else "no_objection_in_declared_scope"),
            "Findings stay held, not cleared")
    seen_findings = set()
    for finding in record["findings"]:
        keys(finding, {"flag", "answer_span", "context_spans", "reason", "materiality", "linked_requirement_ids", "source_checks"})
        require(sha(finding) not in seen_findings, "Duplicate finding")
        seen_findings.add(sha(finding))
        require(finding["flag"] in FLAGS and finding["materiality"] in MATERIALITY and nonblank(finding["reason"]),
                "Finding needs a known flag, non-numeric priority and reason")
        if finding["answer_span"] is None:
            require(finding["flag"] in {"missing_action", "missing_elicitation"}, "Affirmative claim needs an exact span")
        else:
            resolve_span(packet["current_answer"], finding["answer_span"])
        require(isinstance(finding["context_spans"], list), "Context spans required")
        for context in finding["context_spans"]:
            resolve_span(packet["current_answer"], context)
        if finding["flag"] in {"citation_context_missing", "citation_components_missing"}:
            quote = packet["selected_quote"]
            require(any(c["start"] < quote["start"] or c["end"] > quote["end"] for c in finding["context_spans"]),
                    "Missing context needs an exact outside-quote context span")
        links = finding["linked_requirement_ids"]
        require(isinstance(links, list) and len(links) == len(set(links))
                and set(links) <= {r["id"] for r in packet["requirements"]}, "Invalid overlap link")
        if finding["flag"] == "covered_by_existing_requirement":
            require(bool(links), "Covered issue must link its existing requirement")
        if finding["flag"] == "extra_claim_uncovered":
            require(not links, "Uncovered issue cannot also claim existing coverage")
        require(isinstance(finding["source_checks"], list), "Source checks must be explicit")
        for source in finding["source_checks"]:
            keys(source, {"url", "locator", "comparison"})
            require(all(nonblank(s) for s in source.values()) and source["url"].startswith("https://"),
                    "Source comparison and locator required")
        if finding["flag"] == "numeric_reference_conflict":
            reference = packet["numeric_reference"]
            require(reference is not None and bool(finding["source_checks"]), "Numerical finding needs the supplied reference")
            require(all(s["url"] in {r["url"] for r in reference["sources"]} for s in finding["source_checks"]),
                    "Numeric source must match supplied reference")
    return deepcopy(record)


def audit(root):
    root = Path(root)
    policy, bank, ledger, prior = (read(root, p) for p in (POLICY, BANK, LEDGER, READOUT))
    freeze = read(root, FREEZE)
    require(sha(freeze) == prior["protocol_sha256"], "Historical protocol changed")
    for path, expected in freeze["files"].items():
        require(file_digest(checked_path(root, path)) == expected, "Frozen input changed: "+path)
    paths = (POLICY, BANK, PROMPT, LEDGER, READOUT, FREEZE,
             "scripts/review_contract_s77.py", "tests/test_review_contract_s77.py")
    before = {p: file_digest(root/p) for p in paths}
    require(nonblank((root/PROMPT).read_text(encoding="utf-8")), "Draft instruction is empty")
    packets, rows = build(policy, bank, ledger, prior)
    for packet in packets.values():
        validate_review(empty_review(packet), packet)
    numeric = [{"packet_sha256": key, **arithmetic(p["numeric_reference"]["values"])}
               for key, p in packets.items() if p["numeric_reference"]]
    require(before == {p: file_digest(root/p) for p in paths}, "Inputs changed during audit")
    return {"version": VERSION, "policy_sha256": sha(policy), "input_file_sha256": before,
        "s76_binding_verified": True, "raw_journals_replayed_in_s77": False,
        "s74_frozen_files_verified": len(freeze["files"]), "group_count": 12, "packet_count": len(packets),
        "language_counts": dict(Counter(r["language"] for r in rows)),
        "author_illustration_examples": sum(r["hypothesis_mode"] == "author_illustration_not_clinical_gold" for r in rows),
        "exploratory_examples": sum(r["hypothesis_mode"] == "exploratory_no_expected_outcome" for r in rows),
        "numeric_comparisons": numeric, "pending_fixture_reviews": len(rows), "completed_semantic_reviews": 0,
        "model_calls": 0, "scores_computed": 0, "historical_scores_changed": 0, "new_case_families": 0,
        "clinical_holds_released": 0, "inherited_clinical_language_holds": prior["inherited_clinical_language_holds"],
        "adopted_by_default": False, "live_runner_implemented": False, "paid_continuation_authorized": False,
        "calibration_complete": False, "score_fitting": False, "rows": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packets", action="store_true", help="Print blinded local packets, not author hypotheses")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    result = audit(root)
    if args.packets:
        packets, _ = build(*(read(root, p) for p in (POLICY, BANK, LEDGER, READOUT)))
        result = {key: {"packet": packet, "empty_review": empty_review(packet)} for key, packet in packets.items()}
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
