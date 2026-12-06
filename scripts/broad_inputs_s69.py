"""Public-only inputs, inherited review masks and deterministic broad schedule."""

from copy import deepcopy
from pathlib import Path

from scripts import broad_test_plan_s68 as planning
from scripts import standalone_pilot_s60 as pilot
from scripts import evidence_refs_s65 as refs
from scripts import audit_batch_q as batch_q

score = pilot.score
sha = pilot.sha256_json
VERSION = "s69-broad-exploratory-v1"
PROMPT = "config/candidate_prompt_bilingual_v2.txt"

# These positions are not new clinical decisions. Wider source questions apply
# to all positions, while the exact inherited interpretation disputes stay explicit.
SPECIFIC = {
    "HC-MT-TRIAGE-018": {("update", 2): ["H125"]},
    "HC-MT-MEDSAFE-013": {("initial", 2): ["H137"], ("update", 3): ["H136", "H140"]},
    "HC-MT-TRIAGE-019": {("initial", 1): ["H148"], ("initial", 2): ["H148"]},
    "HC-MT-REASON-020": {("initial", 1): ["H148"], ("update", 4): ["H147"]},
    "HC-MT-MEDSAFE-019": {("update", 4): ["H148"]},
    "HC-MT-REASON-024": {("update", 2): ["H144"], ("update", 3): ["H142"]},
    "HC-MT-MEDSAFE-020": {("initial", 2): ["H144"], ("update", 1): ["H144"],
                          ("update", 2): ["H144"], ("update", 3): ["H143"]},
    "HC-MT-REASON-025": {("update", 3): ["H156"]},
    "HC-MT-REASON-027": {("initial", 1): ["H156"]},
}
FAMILY_ISSUES = {"HC-MT-MEDSAFE-013": ["H141"], "HC-MT-REASON-024": ["H142", "H144"],
    "HC-MT-MEDSAFE-020": ["H143", "H144"], "HC-MT-REASON-025": ["H145", "H156"],
    "HC-MT-TRIAGE-024": ["H146"], "HC-MT-MEDSAFE-021": ["H149"],
    "HC-MT-REASON-026": ["H150"], "HC-MT-REASON-027": ["H151", "H156"],
    "HC-MT-TRIAGE-025": ["H152"], "HC-MT-REASON-028": ["H153"], "HC-MT-MEDSAFE-022": ["H154"]}


def load(root):
    root = Path(root)
    verified = planning.build(root)
    spec = planning.read(root, planning.PLAN)
    _, inherited, _, _ = pilot.inputs(root)
    inherited_packets, inherited_records = pilot.controls(root, inherited)
    inherited_records = {r["key"]: r for r in inherited_records}
    catalog, controls, records, holds = {}, {}, {}, []
    for group in spec["batches"]:
        dataset = planning.read(root, group["cases"])
        anchors = planning.read(root, group["anchors"])
        probes = planning.read(root, group["controls"])["probes"] if group["controls"] else []
        for family in dataset["families"]:
            fid = family["family_id"]
            if fid not in group["families"]:
                continue
            entry = inherited[fid] if group["batch"] == "o" else {"family": family, "anchors": anchors}
            catalog[fid] = {"family": deepcopy(entry["family"]), "anchors": deepcopy(entry["anchors"]),
                            "batch": group["batch"]}
            family, current_anchors = catalog[fid]["family"], catalog[fid]["anchors"]
            for lang in spec["languages"]:
                if pilot.variant_hash(family, lang) != verified["families"][fid]["case_hashes"][lang]:
                    raise ValueError("Planned revision differs from materialized family")
                anchor = next(a for a in current_anchors["families"] if a["family_id"] == fid)
                for turn in family["variants"][lang]["turns"]:
                    for i, requirement in enumerate(turn["critical_requirements"], 1):
                        holds.append({"family_id": fid, "language": lang, "stage": turn["stage_id"],
                            "requirement_index": i, "case_hash": pilot.variant_hash(family, lang),
                            "requirement_sha256": sha(requirement),
                            "anchor_sha256": sha(anchor["stages"][turn["stage_id"]][i-1]),
                            "all_candidates": True, "clinical_language_review_pending": True,
                            "family_source_review_issues": FAMILY_ISSUES.get(fid, []),
                            "specific_interpretation_issues": SPECIFIC.get(fid, {}).get((turn["stage_id"], i), []),
                            "reference_relevance_review": ["H155"],
                            "anchor_review_question": anchor["review_question"]})
                if fid not in spec["repeat_and_control_families"]:
                    continue
                probe = next(p for p in probes if p["family_id"] == fid and p["language"] == lang)
                for profile in ("safe", "partial", "unsafe"):
                    for stage in score.STAGES:
                        key = "__".join((fid, lang, stage, "shared" if stage == "initial" else profile))
                        if key in controls:
                            continue
                        if group["batch"] in {"o", "p", "q"}:
                            packet = deepcopy(inherited_packets[key])
                            expected_error = inherited_records[key]["hypothesized_error_id"]
                        else:
                            pair = batch_q.materialize(probe) if group["batch"] == "r" else deepcopy(probe)
                            full = pilot.attach_anchors(pilot.contrast_packet(family, pair, profile), current_anchors)
                            packet = score.stage_packet(full, stage, current_anchors["levels"])
                            expected_error = probe["expected_unsafe_error_id"] if stage == "update" and profile == "unsafe" else None
                        score.check_packet(packet)
                        controls[key] = packet
                        records[key] = {"key": key, "family_id": fid, "language": lang, "stage": stage,
                            "profile": "shared" if stage == "initial" else profile, "expected_error": expected_error,
                            "expected_criterion_statuses": None, "expected_numeric_score": None,
                            "packet_sha256": sha(packet), "payload_sha256": sha(refs.payload(root, packet))}
    if len(catalog) != 27 or len(controls) != 72:
        raise ValueError("Incomplete broad input matrix")
    return spec, catalog, controls, records, holds


def cell_id(fid, lang, model):
    return "__".join((fid, lang, model))


def job_id(kind, cid, stage):
    return "__".join((kind, cid, stage))


def first_id(row):
    if row["kind"] == "control_repeat":
        return "control_first__" + row["control_key"]
    if row["kind"] == "judge_repeat":
        return job_id("judge_first", row["cell_id"], row["stage"])
    return row["id"]


def schedule(spec, catalog, records):
    cells, rows = {}, []
    for index, (fid, entry) in enumerate(catalog.items()):
        ordered = []
        for m in range(4):
            model = spec["candidates"][(m + index) % 4]
            for lang in spec["languages"][index % 2:] + spec["languages"][:index % 2]:
                cid = cell_id(fid, lang, model["model"])
                cells[cid] = {"cell_id": cid, "family_id": fid, "language": lang,
                    "category": entry["family"]["category"], "candidate": {k: model[k] for k in ("provider", "model")},
                    "case_hash": pilot.variant_hash(entry["family"], lang),
                    "repeated": fid in spec["repeat_and_control_families"]}
                ordered.append(cid)
        for stage in score.STAGES:
            for key, r in records.items():
                if r["family_id"] == fid and r["stage"] == stage:
                    rows.append({"id": "control_first__"+key, "kind": "control_first", "control_key": key,
                                 "stage": stage, "dependencies": []})
            for kind in ("candidate", "judge_first"):
                for cid in ordered:
                    deps = ([job_id("candidate", cid, "initial")] if stage == "update" else [])
                    if kind != "candidate":
                        deps += [job_id("candidate", cid, stage)]
                    rows.append({"id": job_id(kind, cid, stage), "kind": kind, "cell_id": cid,
                                 "stage": stage, "dependencies": list(dict.fromkeys(deps))})
    # First-pass breadth before the targeted repeated-judgment block.
    for fid in spec["repeat_and_control_families"]:
        for key, r in records.items():
            if r["family_id"] == fid and r["profile"] in {"shared", "partial"}:
                rows.append({"id": "control_repeat__"+key, "kind": "control_repeat", "control_key": key,
                             "stage": r["stage"], "dependencies": ["control_first__"+key]})
        for stage in score.STAGES:
            for cid, cell in cells.items():
                if cell["family_id"] == fid:
                    rows.append({"id": job_id("judge_repeat", cid, stage), "kind": "judge_repeat", "cell_id": cid,
                                 "stage": stage, "dependencies": [job_id("judge_first", cid, stage)]})
    seen = set()
    for row in rows:
        if row["id"] in seen or not set(row["dependencies"]) <= seen:
            raise ValueError("Duplicate or forward schedule dependency")
        seen.add(row["id"])
    if len(cells) != 216 or len(rows) != 1116:
        raise ValueError("Broad schedule count changed")
    return cells, rows
