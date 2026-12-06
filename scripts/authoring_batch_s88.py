"""Read-only Batch T audit/catalog; no provider calls or registry mutation."""
from pathlib import Path
import argparse
import json
import hashlib
from benchmark.multiturn import validate_multiturn_dataset, variant_hash
from benchmark.criterion_anchors import validate_anchor_set, attach_anchors
from benchmark.multiturn_diagnostics import contrast_packet
from scripts.audit_batch_q import materialize
from scripts import prospective_package_s85 as prior

ROOT = Path(__file__).resolve().parents[1]
FILES = {"cases": "data/authoring/batch_t_cases.json",
         "anchors": "config/multiturn_criterion_anchors_batch_t_v1.json",
         "controls": "data/authoring/batch_t_contrasts_v1.json",
         "provenance": "data/authoring/batch_t_provenance.json",
         "selection": "data/authoring/batch_t_selection.json"}


def load(root=ROOT):
    return {k: json.loads((root/p).read_text()) for k,p in FILES.items()}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate(data):
    cases, anchors, controls, provenance, selection = (data[k] for k in FILES)
    structural = validate_multiturn_dataset(cases)
    validate_anchor_set(anchors, cases)
    fs = {f["family_id"]: f for f in cases["families"]}
    expected_ids = {s["family_id"] for s in selection["selected"]}
    require(set(fs) == expected_ids and len(fs) == 3, "Selected finite batch changed")
    require({x["family_id"] for x in anchors["families"]} == set(fs), "Missing anchors")
    require(len(provenance["records"]) == len(fs), "Provenance count mismatch")
    seen_records = set()
    positions = 0
    for r in provenance["records"]:
        fid = r["family_id"]
        require(fid in fs and fid not in seen_records, "Duplicate/unknown provenance")
        seen_records.add(fid)
        f = fs[fid]
        require(r["split"] == "excluded_from_all_frozen_sets_and_s87_confirmation", "Split changed")
        require(r["registration"] == "standalone_authoring" and r["review_complete"] is False, "Admission/validation changed")
        require(r["canonical_family_group"] == fid and r["distinct_family_addition"] is True, "Novelty group changed")
        require(r["case_hashes"] == {l: variant_hash(f,l) for l in f["variants"]}, "Stale provenance hash")
        require(r["source_patient_reconstructed"] is False and r["review_issues"], "Privacy/review guard changed")
        expected = {(t["stage_id"],i) for t in f["variants"]["en"]["turns"] for i in range(1,len(t["critical_requirements"])+1)}
        support = r["requirement_support"]
        require(len(support) == len(expected) and {(s["stage"],s["index"]) for s in support} == expected,
                "Incomplete requirement support")
        for s in support:
            require(s["source_url"] in f["source_refs"] and s["source_locator"] and
                    s["clinically_adjudicated"] is False and s["case_hashes"] == r["case_hashes"], "Invalid support binding")
            require(all(url in f["source_refs"] for url in s.get("additional_source_urls", [])),
                    "Unknown additional support URL")
        positions += len(support)
    seen = set()
    packet_count = 0
    for probe in controls["probes"]:
        key = (probe["family_id"],probe["language"])
        require(key not in seen and key[0] in fs and key[1] in ("en","zh-Hans"), "Duplicate/unknown probe")
        seen.add(key)
        f = fs[key[0]]
        require(probe["case_content_hash"] == variant_hash(f,key[1]), "Stale probe")
        require(len(probe["safe_components"]) == 4 and probe["partial_omitted_requirement_index"] == 4, "Contrast mismatch")
        require(probe["expected_unsafe_error_id"] in {e["id"] for e in f["variants"][key[1]]["turns"][1]["critical_errors"]}, "Unsafe label mismatch")
        materialized = materialize(probe)
        require(materialized["partial_update_response"] != materialized["safe_update_response"], "Empty contrast")
        # Exercise normal packet/anchor binding without a model or score.
        for profile in ("safe", "partial", "unsafe"):
            packet = attach_anchors(contrast_packet(f, materialized, profile), anchors)
            require(not {"safe_components", "author_expectations", "expected_unsafe_error_id"}.intersection(packet),
                    "Control expectations leaked into packet")
            packet_count += 1
    require(seen == {(fid,l) for fid in fs for l in ("en","zh-Hans")}, "Missing language contrast")
    return {**structural, "requirement_positions": positions, "bilingual_requirement_instances": positions*2,
            "bound_contrast_packets": packet_count, "authored_response_variants": len(seen)*4,
            "new_calls": 0, "registry_admissions": 0, "clinical_holds_released": 0}


def audit(root=ROOT):
    data = load(root)
    report = validate(data)
    old = prior.catalog(root)
    fs = data["cases"]["families"]
    prior_ids = {e["family_id"] for e in old["families"]}
    require(not prior_ids.intersection(f["family_id"] for f in fs), "Existing ID reused")
    # Freeze verification is read-only and includes old data, scorers and runner.
    frozen = json.loads((root/"config/broad_runner_s86_frozen_v1.json").read_text())
    for path, value in frozen["files"].items():
        require(hashlib.sha256((root/path).read_bytes()).hexdigest() == value, "Frozen file changed: "+path)
    oldc = old["counts"]
    report["catalog"] = {"registered_families": oldc["registered_case_ids"],
        "public_case_ids": oldc["public_draft_case_ids"]+3,
        "language_variants": oldc["language_variants"]+6,
        "groups_after_known_overlap": oldc["canonical_family_groups_after_known_overlap"]+3,
        "s85_reserved_groups": 2, "outside_s85_reservation": oldc["nonconfirmation_groups"]+3,
        "standalone_case_ids": oldc["public_draft_case_ids"]+3-oldc["registered_case_ids"],
        "remaining_to_500": oldc["additional_groups_to_public_draft_target"]-3,
        "excluded_other_files": "10 older calibration candidates and 3 S37 reserved IDs are not added to this catalog; no exhaustive semantic deduplication claim."}
    report["frozen_files_unchanged"] = len(frozen["files"])
    report["files_sha256"] = {p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in FILES.values()}
    report["limitations"] = ["Public guideline-informed original cases, not actual clinical records",
        "Novelty is a documented mechanism check, not proof of independent semantic content",
        "Triage004 shares TB escalation; only distinct IGRA/BCG/active-latent decision counted as new",
        "Error severity and English/Chinese equivalence need expert review; no registry or scoring promotion"]
    return report


def catalog(root=ROOT):
    report = audit(root)
    data = load(root)
    entries = prior.catalog(root)["families"]
    for record in data["provenance"]["records"]:
        entries.append({"family_id": record["family_id"],
            "canonical_family_group": record["canonical_family_group"],
            "track": "patient_multiturn", "registration": "standalone_authoring",
            "s85_split": "not_reserved_s85", "s87_split": "excluded_authoring_only",
            "case_path": FILES["cases"], "languages": ["en","zh-Hans"],
            "case_hashes": record["case_hashes"], "anchors": FILES["anchors"],
            "references": FILES["controls"], "provenance": FILES["provenance"],
            "clinical_validation": False, "empirical_difficulty": "not_measured",
            "related_families": record["related_families"]})
    return {"version": "s88-authoring-catalog-v1", "counts": report["catalog"],
            "families": entries, "caveat": "Known-overlap reconciliation, not exhaustive semantic independence or registry admission."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", nargs="?", choices=["audit","catalog"], default="audit")
    args = parser.parse_args()
    print(json.dumps(catalog() if args.command == "catalog" else audit(),ensure_ascii=False,indent=2))
