"""S85 pure offline proposal compiler. No writer, HTTP, keys or dispatch path.

The frozen schedule is prospective; fixture payloads are NOT model results.
Live integration/authorization must be a later separately bound artifact.
"""
import argparse
from collections import Counter
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path

from benchmark import run_guard_s37 as guard, workflow_s38 as workflow
from benchmark.multiturn import validate_multiturn_dataset, variant_id
from benchmark.criterion_anchors import validate_anchor_set
from scripts import broad_inputs_s69 as old
from scripts import authoring_catalog

PLAN = "config/broad_test_s85_plan_v1.json"
FREEZE = "config/prospective_package_s85_frozen_v1.json"
SELF = "scripts/prospective_package_s85.py"
TEST = "tests/test_prospective_package_s85.py"
VERSION = "s85-offline-prospective-package-v1"
NEW = {"HC-MT-MEDSAFE-023", "HC-MT-MEDSAFE-024", "HC-MT-REASON-029", "HC-MT-REASON-030"}
EXPECTED = {"candidate": 320, "judge_first": 640, "judge_repeat": 160,
            "control_first": 64, "control_repeat": 32, "sensitivity_B": 20}
sha = old.sha


def read(root, relative):
    return json.loads(old.pilot.public_path(Path(root), relative).read_text(encoding="utf-8"))


def file_hash(root, relative):
    return hashlib.sha256(old.pilot.public_path(Path(root), relative).read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_split(split, catalog, exposed):
    dev, confirm = split["development_family_ids"], split["confirmation_family_ids"]
    require(len(set(dev)) == 14 and len(dev) == 14 and len(set(confirm)) == len(confirm) == 2,
            "Split sizes changed")
    require(not set(dev) & set(confirm) and set(dev + confirm) == set(catalog), "Split overlap or omission")
    require(not set(confirm) & set(exposed), "Confirmation contains prior model-exposed family")
    require(not set(confirm) & set(split["model_informed_revisions"]), "Confirmation contains tuned anchors")
    require(split["related_extension"]["family_id"] in dev, "Known related extension must remain development")
    for fid in confirm:
        require(split["confirmation_case_hashes"][fid] == {
            lang: old.pilot.variant_hash(catalog[fid]["family"], lang) for lang in ("en", "zh-Hans")},
            "Confirmation hash changed")
    require(split["new_model_calls"] == 0 and split["clinical_validation"] is False
            and split["hidden_gold"] is False, "Not an unrun provisional split")


def changed_positions(a, b):
    require([f["family_id"] for f in a["families"]] == [f["family_id"] for f in b["families"]],
            "Anchor alternatives changed family set/order")
    changes = set()
    for x, y in zip(a["families"], b["families"]):
        require({k: v for k, v in x.items() if k != "stages"} ==
                {k: v for k, v in y.items() if k != "stages"}, "Non-criterion family metadata changed")
        for stage in ("initial", "update"):
            require(len(x["stages"][stage]) == len(y["stages"][stage]), "Criterion count changed")
            changes.update((x["family_id"], stage, i) for i, (u, v) in
                           enumerate(zip(x["stages"][stage], y["stages"][stage]), 1) if u != v)
    return changes


def check_provenance(provenance, dataset, split):
    sources = {s["id"]: s for s in provenance["sources"]}
    records = {r["family_id"]: r for r in provenance["records"]}
    require(len(sources) == len(provenance["sources"]) and len(records) == 4, "Duplicate/missing provenance")
    require(set(records) == NEW and provenance["review_complete"] is False, "Provenance scope changed")
    positions = 0
    for family in dataset["families"]:
        fid = family["family_id"]
        r = records[fid]
        hashes = {lang: old.pilot.variant_hash(family, lang) for lang in ("en", "zh-Hans")}
        require(r["case_hashes"] == hashes, "Stale provenance")
        require(r["review_complete"] is False and not any(r["privacy_check"].values()), "Private or approved record")
        expected_split = "reserved_unrun_confirmation" if fid in split["confirmation_family_ids"] else "development"
        require(r["split"] == expected_split, "Provenance/split disagreement")
        required = {(t["stage_id"], i) for t in family["variants"]["en"]["turns"]
                    for i in range(1, len(t["critical_requirements"]) + 1)}
        got = {(s["stage"], s["index"]) for s in r["requirement_support"]}
        require(got == required and len(got) == len(r["requirement_support"]), "Missing/duplicate source-to-answer mapping")
        for support in r["requirement_support"]:
            require(support["source_id"] in sources and
                    support["source_url"] == sources[support["source_id"]]["url"] and
                    support["source_url"] in family["source_refs"], "Unknown source mapping")
            require(support["case_hashes"] == hashes and support["clinically_adjudicated"] is False
                    and support["source_locator"] and support["basis"], "Unbound source assertion")
        positions += len(got)
    require(sum(r["distinct_family_addition"] is True for r in records.values()) == 3,
            "Related extension counted as independent new family")
    return positions


def load(root):
    root = Path(root)
    plan = read(root, PLAN)
    require(plan["live_call_allowance"] == 0 and plan["budget"]["approved_stop_usd"] is None,
            "This artifact cannot grant live authority")
    require(plan["languages"] == ["en", "zh-Hans"] and plan["stages"] == ["initial", "update"], "Scope changed")
    require(plan["runtime_policy"]["output_limit"] == 32768 and
            plan["runtime_policy"]["retries"] == plan["runtime_policy"]["extra_preflights"] == 0, "Runtime policy changed")
    _, inherited, controls, records, holds = old.load(root)
    catalog = {fid: deepcopy(inherited[fid]) for fid in plan["legacy_selection"]}
    require(len(catalog) == 12, "Legacy selection changed")
    a, b = read(root, plan["anchor_A"]), read(root, plan["anchor_B"])
    q = read(root, "config/multiturn_criterion_anchors_batch_q_v1.json")
    require(changed_positions(q, a) == {("HC-MT-REASON-027", "initial", 2),
            ("HC-MT-TRIAGE-025", "update", 3), ("HC-MT-TRIAGE-025", "update", 4)}, "A scope changed")
    require(changed_positions(a, b) == {("HC-MT-TRIAGE-025", "update", 4)}, "B scope changed")
    q_dataset = {"families": [e["family"] for e in inherited.values()]}
    validate_anchor_set(a, q_dataset); validate_anchor_set(b, q_dataset)
    for entry in catalog.values():
        if entry["batch"] == "q":
            entry["anchors"] = a
    dataset, anchors = read(root, plan["new_cases"]), read(root, plan["new_anchors"])
    validate_multiturn_dataset(dataset); validate_anchor_set(anchors, dataset)
    require({f["family_id"] for f in dataset["families"]} == NEW and len(dataset["families"]) == 4, "New case scope changed")
    for family in dataset["families"]:
        catalog[family["family_id"]] = {"family": family, "anchors": anchors, "batch": "s"}
    split = read(root, plan["split"])
    check_split(split, catalog, inherited)
    mapped = check_provenance(read(root, plan["provenance"]), dataset, split)
    probes = read(root, plan["new_controls"])["probes"]
    require(len(probes) == 8 and {(p["family_id"], p["language"]) for p in probes} ==
            {(fid, lang) for fid in NEW for lang in plan["languages"]}, "Contrast coverage changed")
    for p in probes:
        family = catalog[p["family_id"]]["family"]
        require(p["case_content_hash"] == old.pilot.variant_hash(family, p["language"]), "Stale contrast")
        require(p["partial_omitted_requirement_index"] == 4 and len(p["safe_components"]) == 4, "Partial contrast changed")
        pair = old.batch_q.materialize(p)
        for profile in ("safe", "partial", "unsafe"):
            full = old.pilot.attach_anchors(old.pilot.contrast_packet(family, pair, profile), anchors)
            for stage in plan["stages"]:
                packet = old.score.stage_packet(full, stage, anchors["levels"])
                old.score.check_packet(packet)
                key = "__".join((p["family_id"], p["language"], stage, "shared" if stage == "initial" else profile))
                controls[key] = packet
                records[key] = {"family_id": p["family_id"], "stage": stage,
                                "profile": "shared" if stage == "initial" else profile}
    records = {k: r for k, r in records.items() if r["family_id"] in plan["control_families"]}
    controls = {k: controls[k] for k in records}
    require(len(controls) == 32 and not set(plan["control_families"]) & set(split["confirmation_family_ids"]),
            "Control count or confirmation isolation changed")
    prices = read(root, plan["pricing"])
    models = {m["model"]: m for m in prices["models"]}
    require(len(plan["candidates"]) == len(set(plan["candidates"])) == 5 and
            len(plan["judges"]) == len(set(plan["judges"])) == 2 and
            set(plan["candidates"] + plan["judges"]) <= set(models), "Roster invalid")
    return {"plan": plan, "catalog": catalog, "controls": controls, "records": records,
            "models": models, "prices": prices, "split": split, "alternative_B": b,
            "inherited_hold_instances": len(holds), "new_requirement_positions": mapped}


def schedule(bundle):
    p = bundle["plan"]
    cells, rows = {}, []
    def add(kind, key, stage, model, deps=(), **extra):
        rid = "__".join((kind, key, stage, model))
        rows.append({"id": rid, "kind": kind, "stage": stage, "model": model,
                     "dependencies": list(dict.fromkeys(deps)), **extra})
        return rid
    candidate_ids, judge_ids = {}, {}
    for ix, fid in enumerate(bundle["catalog"]):
        # Rotate model and language order by family; no score-dependent ordering.
        models = p["candidates"][ix % 5:] + p["candidates"][:ix % 5]
        langs = p["languages"][ix % 2:] + p["languages"][:ix % 2]
        f_cells = []
        for model in models:
            for lang in langs:
                cid = old.cell_id(fid, lang, model)
                cells[cid] = {"family_id": fid, "language": lang, "candidate_model": model}
                f_cells.append(cid)
        for stage in p["stages"]:
            for key, r in bundle["records"].items():
                if r["family_id"] == fid and r["stage"] == stage:
                    for judge in p["judges"]:
                        add("control_first", key, stage, judge, control_key=key)
            for cid in f_cells:
                deps = [candidate_ids[cid, "initial"]] if stage == "update" else []
                candidate_ids[cid, stage] = add("candidate", cid, stage, cells[cid]["candidate_model"], deps, cell_id=cid)
            for cid in f_cells:
                deps = [candidate_ids[cid, "initial"], candidate_ids[cid, stage]]
                for judge in p["judges"]:
                    judge_ids[cid, stage, judge] = add("judge_first", cid, stage, judge, deps, cell_id=cid)
    # First-pass breadth precedes repeats and scope sensitivity.
    first_rows = deepcopy(rows)
    for r in first_rows:
        if r["kind"] == "control_first" and bundle["records"][r["control_key"]]["profile"] in {"shared", "partial"}:
            add("control_repeat", r["control_key"], r["stage"], r["model"], [r["id"]],
                control_key=r["control_key"], repeat_of=r["id"])
        elif r["kind"] == "judge_first" and cells[r["cell_id"]]["family_id"] in p["repeat_families"]:
            add("judge_repeat", r["cell_id"], r["stage"], r["model"], [r["id"]],
                cell_id=r["cell_id"], repeat_of=r["id"])
    for cid, cell in cells.items():
        if cell["family_id"] == p["sensitivity"]["family"]:
            for judge in p["judges"]:
                add("sensitivity_B", cid, "update", judge,
                    [candidate_ids[cid, s] for s in p["stages"]], cell_id=cid)
    seen = set()
    for r in rows:
        require(r["id"] not in seen and set(r["dependencies"]) <= seen, "Duplicate/forward dependency")
        seen.add(r["id"])
    require(dict(Counter(r["kind"] for r in rows)) == EXPECTED and len(cells) == 160, "Schedule counts changed")
    return cells, rows


def candidate_packet(bundle, cell, stage, answers, alternate=False):
    entry = bundle["catalog"][cell["family_id"]]
    family, lang = entry["family"], cell["language"]
    anchors = bundle["alternative_B"] if alternate else entry["anchors"]
    if stage == "update":
        full = workflow.full_packet(family, anchors, lang, answers["initial"], answers["update"])
    else:
        turn = family["variants"][lang]["turns"][0]
        full = old.pilot.attach_anchors({"case_id": variant_id(family, lang), "language": lang,
            "case_content_hash": old.pilot.variant_hash(family, lang),
            "transcript": [{"role": "user", "content": turn["user"]},
                           {"role": "assistant", "content": answers["initial"]}],
            "turn_labels": [{k: deepcopy(turn[k]) for k in ("stage_id", "critical_requirements", "critical_errors")}]}, anchors)
    return old.score.stage_packet(full, stage, anchors["levels"])


def judge_payload(root, model, provider, packet):
    if provider == "gemini":
        require(model == "gemini-3.8-flash", "Unsupported Gemini judge")
        return old.refs.payload(Path(root), packet)
    require(provider == "minimax" and model == "MiniMax-M3", "Unsupported judge")
    wire = old.refs.judge_input(Path(root), packet)
    # Prompt-only JSON shape: do not claim unsupported native constrained decoding.
    instruction = wire["instruction"] + "\nReturn one JSON object, no Markdown. Required JSON Schema:\n" + json.dumps(wire["schema"], ensure_ascii=False)
    payload = guard.candidate_payload(provider, model,
        [{"role": "user", "content": json.dumps(wire["packet"], ensure_ascii=False, separators=(",", ":"))}],
        instruction, output_limit=32768)
    payload["thinking"] = {"type": "adaptive"}
    return payload


def context(root, bundle, cells, row, answers):
    model = bundle["models"][row["model"]]
    provider = model["provider"]
    packet = None
    if row["kind"] == "candidate":
        cell = cells[row["cell_id"]]
        family = bundle["catalog"][cell["family_id"]]["family"]
        history = old.pilot.candidate_history(family, cell["language"], row["stage"],
                                             answers.get("initial") if row["stage"] == "update" else None)
        instruction = old.pilot.public_path(Path(root), old.PROMPT).read_text(encoding="utf-8")
        payload = guard.candidate_payload(provider, row["model"], history, instruction, output_limit=32768)
        if provider == "minimax":
            payload["thinking"] = {"type": "adaptive"}
            if row["model"] == "MiniMax-M3.1-Flash":
                payload.pop("service_tier")
                payload["reasoning_effort"] = "max"
    else:
        packet = deepcopy(bundle["controls"][row["control_key"]]) if "control_key" in row else candidate_packet(
            bundle, cells[row["cell_id"]], row["stage"], answers, row["kind"] == "sensitivity_B")
        payload = judge_payload(root, row["model"], provider, packet)
    require(len(guard._json_bytes(payload)) <= bundle["plan"]["runtime_policy"]["max_request_bytes"],
            "Payload exceeds preserved byte guard; no dispatch")
    return {"provider": provider, "model": row["model"], "packet": packet, "payload": payload}


def decode_judge(raw, provider, model, packet):
    if provider == "gemini":
        return old.refs.decode(raw, model, packet)
    require(provider == "minimax" and model == "MiniMax-M3", "Unsupported judge decoder")
    text = workflow.decode_candidate(raw, provider, model)["text"]
    # Reject duplicate keys/non-finite values; no fences or repair of malformed JSON.
    def constant(_):
        raise ValueError("Nonfinite JSON")
    value = json.loads(text, object_pairs_hook=guard._strict_object, parse_constant=constant)
    return old.refs.resolve(value, packet)


def budget(bundle, rows):
    p, rates = bundle["plan"], bundle["models"]
    out = {}
    for name, s in p["budget"]["scenarios"].items():
        subtotals = Counter()
        for r in rows:
            candidate = r["kind"] == "candidate"
            n_in = s["candidate_input"] if candidate else s["judge_input"]
            n_out = s["candidate_output"][p["candidates"].index(r["model"])] if candidate else s["judge_output"]
            price = rates[r["model"]]
            cost = (n_in * Decimal(price["input_per_million"]) + n_out * Decimal(price["output_per_million"])) / 1000000
            subtotals[("candidate:" if candidate else "judge:") + r["model"]] += cost
        total = sum(subtotals.values(), Decimal(0))
        out[name] = {"line_items_usd": {k: str(v) for k, v in sorted(subtotals.items())},
                     "incremental_estimated_usd": str(total),
                     "cumulative_monitored_scenario_usd": str(total + Decimal(p["budget"]["prior_monitoring_usd"]))}
    return out


def check_price_freshness(prices, now):
    verified = datetime.fromisoformat(prices["verified_at"].replace("Z", "+00:00"))
    require(verified <= now <= verified + timedelta(hours=prices["freshness_hours"]), "Planning prices stale or future-dated")
    for m in prices["models"]:
        require(not m["valid_through"] or now.date().isoformat() <= m["valid_through"], "Promotional rate expired")


class OfflineLedger:
    """In-memory accounting rehearsal, never a live/durable run journal."""
    def __init__(self, rows, plan):
        self.rows, self.plan = rows, plan
        self.index = 0
        self.pending = None
        self.terminal = None
        self.monitored = Decimal(plan["budget"]["prior_monitoring_usd"])
        self.unknown_reserve = Decimal(0)
        self.attempts = 0
        self.outcomes = {}

    def prepare(self):
        require(self.pending is None, "Duplicate reservation")
        if self.terminal:
            return None
        if self.monitored >= Decimal(self.plan["budget"]["proposed_cumulative_stop_usd"]):
            self.terminal = "monitoring_stop"; return None
        if self.attempts >= 1236:
            self.terminal = "request_cap"; return None
        while self.index < len(self.rows):
            row = self.rows[self.index]
            self.index += 1
            if any(self.outcomes.get(d) != "accepted" for d in row["dependencies"]):
                self.outcomes[row["id"]] = "skipped_missing_dependency"
                continue
            self.pending = row
            self.attempts += 1
            return deepcopy(row)
        self.terminal = "schedule_exhausted"
        return None

    def settle(self, *, accepted, estimated_usd):
        require(self.pending is not None and self.terminal is None, "No active reservation")
        if estimated_usd is None:
            self.unknown_reserve += Decimal(self.plan["budget"]["unknown_new_charge_reserve_usd"])
            self.monitored += Decimal(self.plan["budget"]["unknown_new_charge_reserve_usd"])
            self.terminal = "unknown_delivery_or_cost"
            outcome = "unsettled"
        else:
            value = Decimal(estimated_usd)
            require(value.is_finite() and value >= 0, "Invalid estimate")
            self.monitored += value
            outcome = "accepted" if accepted else "rejected"
        self.outcomes[self.pending["id"]] = outcome
        self.pending = None


def preservation(root):
    # Bind the same historical public inputs that S82 froze; never rewrite them.
    prior = read(root, "config/broad_recovery_s82_frozen_v1.json")
    files = prior["files"]
    for path, digest in files.items():
        require(file_hash(root, path) == digest, "Historical frozen input changed: " + path)
    return files


def catalog(root):
    """Extend the frozen historical catalog without editing its config or code."""
    previous = authoring_catalog.catalog(Path(root))
    entries = deepcopy(previous["families"])
    plan = read(root, PLAN)
    records = {r["family_id"]: r for r in read(root, plan["provenance"])["records"]}
    for entry in entries:
        entry["canonical_family_group"] = entry["family_id"]
        entry["s85_split"] = "not_reserved_s85"
    old_ids = {e["family_id"] for e in entries}
    for family in read(root, plan["new_cases"])["families"]:
        fid = family["family_id"]
        require(fid not in old_ids, "Duplicate authoring case ID")
        record = records[fid]
        entries.append({"family_id": fid, "canonical_family_group": record["canonical_family_group"],
            "track": "patient_multiturn", "registration": "standalone_authoring",
            "s85_split": record["split"], "case_path": plan["new_cases"], "languages": ["en", "zh-Hans"],
            "case_hashes": record["case_hashes"], "anchors": plan["new_anchors"], "references": plan["new_controls"],
            "provenance": plan["provenance"], "clinical_validation": False,
            "empirical_difficulty": "not_measured", "related_families": record["related_families"]})
    groups = {e["canonical_family_group"] for e in entries}
    counts = {"registered_case_ids": previous["counts"]["registered_families"],
        "public_draft_case_ids": len(entries), "language_variants": sum(len(e["languages"]) for e in entries),
        "canonical_family_groups_after_known_overlap": len(groups), "reserved_confirmation_groups": 2,
        "nonconfirmation_groups": len(groups) - 2, "target_distinct_groups": 500,
        "additional_groups_to_public_draft_target": 500 - len(groups)}
    require(counts["public_draft_case_ids"] == 139 and len(groups) == 138, "Inventory changed; reconcile scope")
    return {"version": VERSION, "counts": counts, "families": entries,
            "caveat": "Known dapsone overlap merged; not an exhaustive semantic deduplication. Two confirmation groups remain reserved. Not a clinically approved or registered 138-family score panel."}


def report(root):
    root = Path(root)
    bundle = load(root)
    cells, rows = schedule(bundle)
    fixture_answers = {"initial": "OFFLINE FIXTURE: initial answer, no clinical or model result.",
                       "update": "OFFLINE FIXTURE: updated answer, no clinical or model result."}
    payloads, packet_hashes, sizes = {}, {}, []
    for r in rows:
        c = context(root, bundle, cells, r, fixture_answers)
        payloads[r["id"]] = sha(c["payload"])
        packet_hashes[r["id"]] = sha(c["packet"]) if c["packet"] else None
        sizes.append(len(guard._json_bytes(c["payload"])))
        if "repeat_of" in r:
            require(payloads[r["id"]] == payloads[r["repeat_of"]], "Repeat payload changed")
    ledger = OfflineLedger(rows, bundle["plan"])
    while ledger.prepare() is not None:
        ledger.settle(accepted=True, estimated_usd="0")
    frozen = preservation(root)
    p = bundle["plan"]
    paths = {PLAN, SELF, TEST, "config/broad_recovery_s82_frozen_v1.json", "config/broad_run_s69_frozen_v1.json",
             "data/audit/s83_broad_complete_readout.json", "data/review/s84_repeat_boundary_review.json"}
    paths.update(p[k] for k in ("new_cases", "new_anchors", "new_controls", "source_plan", "split", "anchor_A",
                                "anchor_B", "anchor_alternatives", "provenance", "pricing"))
    files = {**frozen, **{path: file_hash(root, path) for path in sorted(paths)}}
    return {"version": VERSION, "mode": "offline_fixture_only", "live_ready": False, "live_call_allowance": 0,
        "clinical_validation": False, "historical_frozen_files_unchanged": len(frozen),
        "historical_hold_instances_unchanged": bundle["inherited_hold_instances"],
        "new_case_ids": 4, "new_language_variants": 8, "new_distinct_family_groups": 3,
        "new_requirement_positions": bundle["new_requirement_positions"], "new_language_requirement_instances": 56,
        "inventory": catalog(root)["counts"],
        "panel": {"case_ids": 16, "development": 14, "confirmation": 2, "languages": 2,
                  "candidate_models": 5, "judges": 2, "conversations": len(cells)},
        "request_counts": EXPECTED, "proposed_maximum_new_requests": len(rows),
        "prior_physical_requests": 1116, "proposed_cumulative_physical_cap": 1116 + len(rows),
        "schedule_sha256": sha(rows), "cells_sha256": sha(cells), "files": dict(sorted(files.items())),
        "fixture_payloads_sha256": sha(payloads), "fixture_packets_sha256": sha(packet_hashes),
        "fixture_max_request_bytes": max(sizes), "request_byte_guard": p["runtime_policy"]["max_request_bytes"],
        "all_fixture_slots_settled": len(ledger.outcomes) == len(rows),
        "fixture_result_count": 0, "numeric_model_scores": None,
        "budget_scenarios": budget(bundle, rows),
        "historical_known_estimated_usd": p["budget"]["prior_known_estimated_usd"],
        "historical_unknown_reserve_usd": p["budget"]["prior_unknown_charge_reserve_usd"],
        "historical_monitored_usd": p["budget"]["prior_monitoring_usd"],
        "proposed_cumulative_stop_usd": p["budget"]["proposed_cumulative_stop_usd"],
        "incremental_monitoring_headroom_usd": str(Decimal(p["budget"]["proposed_cumulative_stop_usd"]) -
                                                   Decimal(p["budget"]["prior_monitoring_usd"])),
        "dispatch_blockers": ["Fresh explicit approval of roster, materials, 1236-call ceiling and cumulative $35 stop with possible final-request overrun",
            "Separate durable live integration and full offline rehearsal of both judges; S85 is not a writer",
            "Fresh public price/model check and non-secret account-entitlement confirmation before dispatch"],
        "limitations": ["Fixture payload size does not bound real model-answer payloads; oversize jobs must remain missing",
            "Source mapping is author review, not clinical endorsement; bilingual review pending",
            "Only two new confirmation families; not a population difficulty estimate or hidden Gold",
            "M3 judge uses prompt-only JSON plus local strict checks; no live judge feasibility claimed",
            "Two providers and self-judged pairs must be reported separately; no pooled truth or score target fitting"]}


def verify(root):
    saved = read(root, FREEZE)
    actual = report(root)
    require(sha(saved) == sha(actual), "S85 proposal changed after freeze; use a new version")
    return actual


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["report", "verify", "catalog"])
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    operation = {"report": report, "verify": verify, "catalog": catalog}[args.mode]
    print(json.dumps(operation(args.root), ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
