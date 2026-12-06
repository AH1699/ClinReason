"""Additive case-category report over unchanged, verified S94 A first scores.

No scorer invocation, model call, dimension mapping or overall-model score.
JSON and readable EN/ZH exports are deterministic; saving never overwrites.
"""
import argparse
from collections import Counter
from contextlib import contextmanager
from copy import deepcopy
from decimal import Decimal, ROUND_HALF_UP
import hashlib
from itertools import product
import json
from pathlib import Path
from unittest.mock import patch

from benchmark.provenance import sha256_json as sha
from scripts.broad_partial_s89 import offline_only
from scripts.audit_standalone_s63 import tree_hash
from benchmark import scoring_s36, scoring_s26

VERSION = "s95-case-category-report-v1"
SOURCE = "data/audit/s94_window9_closed_readout.json"
SOURCE_SHA256 = "5e4e7ed24c3f206df04397e6856c9926a517e0ec3449a875f953a983ffe22ab9"
RECEIPT = "data/audit/s94_window9_readout_verification.json"
FREEZE = "config/broad_envelope_s94r5_frozen_v1.json"
PROTOCOL = "bbf2124a056f0dab9aa3a7c411cb34baf5915b6c0ac0b430ed07e8e1bd285155"
PLAN = "config/broad_test_s85_plan_v1.json"
SCOPE = "data/audit/s95_case_category_scope.json"
OUTPUT = "data/audit/s95_case_category_report.json"
DOCS = {lang: f"docs/S95_CASE_CATEGORY_REPORT_{lang}.md" for lang in ("EN", "ZH")}
CATEGORIES = ("triage", "medication_safety", "clinical_reasoning")
LABELS = {"EN": ("Triage", "Medication safety", "Clinical reasoning"),
          "ZH": ("分诊", "用药安全", "临床推理")}
POLICY = {"version": "s95-equal-family-available-case-v1", "arm": "canonical_A", "judgment": "first_only",
    "unit": "one family per candidate/judge/category/language slice", "equal_family_weights": True,
    "numeric_mean": "sum of original usable point scores / usable families; not planned denominator",
    "bilingual_mean": "mean of exact EN/ZH family averages, only when both points are usable",
    "display_rounding": "2 decimals, decimal ROUND_HALF_UP; no intermediate rounding",
    "empty_point_sum": "0 is an empty sum, never an assigned score; empty mean is null",
    "missing_and_interval_only": "retained separately; excluded from point means, never imputed",
    "model_overall_aggregation": None, "cross_category_total": None, "ranking": None,
    "dimension_mapping": None, "clinical_validation": False}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


@contextmanager
def reporting_only():
    with offline_only(), patch.object(scoring_s36, "combine", side_effect=AssertionError("No rescoring")), \
            patch.object(scoring_s26, "score", side_effect=AssertionError("No rescoring")):
        yield


def availability(record):
    score = record["score"]
    if score is None:
        return "missing"
    if score["point_score"] is None:
        return "interval_only"
    value = score["point_score"]
    require(type(value) in (int, float) and Decimal(str(value)).is_finite() and 0 <= value <= 100,
            "Invalid stored point score")
    return "usable_point"


def metric(points):
    values = [Decimal(str(x)) for x in points]
    numerator = sum(values, Decimal(0))
    return {"point_sum": format(numerator, "f"), "usable_denominator": len(values),
        "available_case_mean_display": format((numerator/len(values)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), "f") if values else None,
        "is_full_benchmark_mean": False}


def language_slice(cells):
    identities = [x["canonical"]["family_id"] for x in cells]
    require(len(identities) == len(set(identities)), "Duplicate family would overweight slice")
    counts = Counter(x["availability"] for x in cells)
    usable = [x for x in cells if x["availability"] == "usable_point"]
    split_counts = {}
    for split in ("development", "confirmation"):
        subset = [x for x in cells if x["canonical"]["split"] == split]
        split_counts[split] = {"planned": len(subset), **dict(Counter(x["availability"] for x in subset))}
    return {"planned_families": len(cells), "complete_scores": len(cells)-counts["missing"],
        "missing_scores": counts["missing"], "interval_only_scores": counts["interval_only"],
        **metric([x["canonical"]["score"]["point_score"] for x in usable]),
        "planned_family_ids": sorted(identities), "usable_family_ids": sorted(x["canonical"]["family_id"] for x in usable),
        "unavailable": [{"family_id": x["canonical"]["family_id"], "availability": x["availability"],
            "source_pointer": x["source_pointer"], "reasons": x["missing_reasons"]} for x in cells if x["availability"] != "usable_point"],
        "split_coverage": split_counts,
        "stored_flag_counts": {"provisional_pass_true": sum(x["canonical"]["score"]["provisional_pass"] is True for x in cells if x["canonical"]["score"] is not None),
            "hard_fail_true": sum(x["canonical"]["score"]["hard_fail"] is True for x in cells if x["canonical"]["score"] is not None)}}


def bilingual_slice(cells, languages):
    grouped = {}
    for cell in cells:
        row = cell["canonical"]
        entries = grouped.setdefault(row["family_id"], {})
        require(row["language"] not in entries, "Duplicate family language")
        entries[row["language"]] = cell
    paired, omitted = [], []
    for fid, rows in sorted(grouped.items()):
        require(set(rows) == set(languages), "Missing planned language row")
        unavailable = {lang: {"availability": x["availability"], "reasons": x["missing_reasons"]}
                       for lang, x in rows.items() if x["availability"] != "usable_point"}
        if unavailable:
            omitted.append({"family_id": fid, "unavailable_languages": unavailable,
                "usable_unpaired_languages": [lang for lang in languages if lang not in unavailable]})
            continue
        points = {lang: rows[lang]["canonical"]["score"]["point_score"] for lang in languages}
        average = sum((Decimal(str(x)) for x in points.values()), Decimal(0))/len(languages)
        paired.append({"family_id": fid, "language_points": points, "exact_family_average": format(average, "f"),
                       "source_pointers": {lang: rows[lang]["source_pointer"] for lang in languages}})
    return {"planned_families": len(grouped), "paired_usable_families": len(paired),
        "omitted_families_count": len(omitted), "omitted_families": omitted, "paired_families": paired,
        **metric([x["exact_family_average"] for x in paired]), "no_single_language_reweighting": True}


def catalog(root, plan, freeze):
    legacy = set(plan["legacy_selection"])
    parent = read(root/plan["source_plan"])
    sources = [(g["cases"], legacy & set(g["families"])) for g in parent["batches"] if legacy & set(g["families"])]
    sources.append((plan["new_cases"], None))
    result = {}
    for path, selected in sources:
        require(path in freeze["files"], "Unfrozen category source")
        for index, family in enumerate(read(root/path)["families"]):
            fid = family["family_id"]
            if selected is not None and fid not in selected:
                continue
            require(fid not in result and family["category"] in CATEGORIES, "Duplicate family or unsupported existing category")
            result[fid] = {"category": family["category"], "source_path": path,
                "source_pointer": f"/families/{index}", "source_file_sha256": digest(root/path), "family_sha256": sha(family)}
    require(len(result) == 16 and legacy <= result.keys(), "Fixed family selection changed")
    return result


def build(source, families, plan, split):
    """Pure grouping of copied canonical records; never invoke a scorer."""
    originals = source["first_score_records"]
    expected = set(product(families, plan["candidates"], plan["judges"], plan["languages"]))
    actual = [(x["family_id"], x["candidate_model"], x["judge"], x["language"]) for x in originals]
    require(len(actual) == len(set(actual)) and set(actual) == expected, "Canonical first-score grid changed")
    rejection = {x["job_id"]: i for i, x in enumerate(source["all_rejections"])}
    excluded = {x["job_id"]: i for i, x in enumerate(source["excluded_unknown"])}
    cells = []
    for i, record in enumerate(originals):
        row = deepcopy(record)
        fid = row["family_id"]
        expected_split = "confirmation" if fid in split["confirmation_family_ids"] else "development"
        require(row["split"] == expected_split, "Split identity changed")
        require(set(row["stage_status"]) == {"initial", "update"}, "Stage denominator changed")
        status = availability(row)
        reasons = []
        for stage, stage_status in row["stage_status"].items():
            if stage_status == "accepted":
                continue
            job = "__".join(("judge_first", row["cell_id"], stage, row["judge"]))
            require(stage_status in {"rejected", "excluded"}, "Unexpected terminal first-score status")
            lookup, field = (rejection, "all_rejections") if stage_status == "rejected" else (excluded, "excluded_unknown")
            require(job in lookup, "Missing reason has no saved source")
            reasons.append({"stage": stage, "status": stage_status, "job_id": job,
                            "source_pointer": f"/{field}/{lookup[job]}"})
        require((status == "missing") == bool(reasons), "Score availability contradicts stages")
        if status == "interval_only":
            reasons.append({"reason": "valid_interval_without_point; no midpoint imputation"})
        if row["score"] is not None:
            require(row["score"]["score_version"] == "s36-v1-variable-criteria-provisional", "Canonical scorer version changed")
        cells.append({"canonical": row, "canonical_sha256": sha(row), "category": families[fid]["category"],
            "source_pointer": f"/first_score_records/{i}", "availability": status, "missing_reasons": reasons})
    slices, bilingual = [], []
    for category, model, judge in product(CATEGORIES, plan["candidates"], plan["judges"]):
        selected = [x for x in cells if x["category"] == category and x["canonical"]["candidate_model"] == model and x["canonical"]["judge"] == judge]
        meta = {"category": category, "candidate_model": model, "judge": judge}
        for language in plan["languages"]:
            slices.append({**meta, "language": language, **language_slice([x for x in selected if x["canonical"]["language"] == language])})
        bilingual.append({**meta, **bilingual_slice(selected, plan["languages"])})
    require(sha([x["canonical"] for x in cells]) == sha(originals), "Canonical outputs mutated")
    return {"cells": cells, "language_slices": slices, "paired_bilingual_slices": bilingual,
        "coverage_totals": {"planned_score_cells": len(cells), **dict(Counter(x["availability"] for x in cells))},
        "canonical_first_records_sha256": sha(originals), "canonical_output_identity_verified": True}


def snapshot(root, source, freeze):
    for path, expected in freeze["files"].items():
        require(digest(root/path) == expected, "Frozen input changed: "+path)
    require(digest(root/SOURCE) == SOURCE_SHA256, "Closed readout changed")
    journal_trees = {}
    for entry in source["verification"]["nine_journal_chain"]:
        path = Path(entry["directory"])
        path = path if path.is_absolute() else root/path
        require(path.is_relative_to(root/"work/s94-runs"), "Unexpected journal path")
        actual = tree_hash(root, path)
        require(actual == entry["tree_sha256"], "S94 journal changed")
        journal_trees[entry["run_id"]] = actual
    counts = {name: len(list((root/"work"/name).iterdir())) for name in source["verification"]["live_path_counts_after"]}
    require(counts == source["verification"]["live_path_counts_after"], "New live work present; recheck scope")
    return {"frozen_files": len(freeze["files"]), "journal_trees": journal_trees, "live_path_counts": counts}


def generate(root):
    root = Path(root).resolve()
    with reporting_only():
        source, freeze, receipt, plan = [read(root/p) for p in (SOURCE, FREEZE, RECEIPT, PLAN)]
        require(sha(freeze) == PROTOCOL and len(freeze["files"]) == 522, "Unexpected terminal freeze")
        require(receipt["artifact_sha256"][SOURCE] == SOURCE_SHA256 and source["finite_execution_closed"]
                and source["replay"]["report_verified"], "Verified terminal source required")
        for path, value in receipt["artifact_sha256"].items():
            require(digest(root/path) == value, "Closed reporting artifact changed")
        before = snapshot(root, source, freeze)
        families = catalog(root, plan, freeze)
        split = read(root/plan["split"])
        result = build(source, families, plan, split)
        require(result["coverage_totals"] == {"planned_score_cells": 320, "usable_point": 293, "missing": 27}, "Final source coverage differs")
        result.update(version=VERSION, status="provisional_clinically_unvalidated_internal_report", policy=deepcopy(POLICY), policy_sha256=sha(POLICY),
            family_catalog=families, source={"path": SOURCE, "sha256": SOURCE_SHA256, "version": source["version"],
                "verified_at": source["verified_at"], "protocol_sha256": PROTOCOL, "scoring_version": "s36-v1-variable-criteria-provisional",
                "plan_version": plan["version"], "plan_sha256": digest(root/PLAN), "split_sha256": digest(root/plan["split"]),
                "verification_receipt_sha256": digest(root/RECEIPT), "scope_record_sha256": digest(root/SCOPE)},
            preserved={key: {"source_pointer": "/"+key, "sha256": sha(source[key])} for key in
                ("sensitivity_B", "repeat_score_records", "controls", "all_rejections", "all_dependency_skips", "excluded_unknown", "holds", "confirmation_exposure")},
            holds=deepcopy(source["holds"]), confirmation_exposure=deepcopy(source["confirmation_exposure"]),
            B_arm_included=False, controls_or_repeats_included=False, dimensions_added=False, model_overall_score=None,
            ranking=None, new_paid_calls=0, regraded_answers=0, canonical_scores_changed=0, clinical_validation=False,
            verification={"snapshot_before": before, "network_credentials_transport_and_scorers_blocked": True,
                "script_sha256": digest(root/"scripts/case_category_report_s95.py")})
        after = snapshot(root, source, freeze)
        require(before == after, "Reporting changed source state")
        result["verification"]["snapshot_after"] = after
        return result


def render(value, language):
    """Readable deterministic export; every mean is paired with its denominator."""
    zh = language == "ZH"
    title = "S95病例类别报表：仅整理原A版成绩" if zh else "S95 case-category report — unchanged canonical A scores"
    lines = ["# "+title, "", "仅供内部开发参考，未经临床验证。类别来自原病例的category字段，不是七维评分。没有新评审或调分。" if zh else
             "Internal, provisional and clinically unvalidated. Categories come from existing family.category tags, not rubric dimensions. No new grading or score changes.", "",
        "每格格式：可用部分均值（原分数之和 ÷ 可用族数；可用数/计划数）。缺分不算零；不同缺失集合下的均值不能直接当排名。" if zh else
        "Each cell: available-case mean (original score sum ÷ usable families; usable/planned). Missing is not zero; unequal available sets are not a ranking.", "",
        "分母固定为分诊5族、用药安全5族、临床推理6族。中英文分别统计，初始/更新轮权重、安全规则及临时通过状态不变。" if zh else
        "Fixed denominators: five triage, five medication-safety and six reasoning families. Languages stay separate; stage weights, safety rules and provisional pass flags remain unchanged.", ""]
    def cell(x):
        mean = x["available_case_mean_display"] if x["available_case_mean_display"] is not None else ("无分数" if zh else "unavailable")
        return f'{mean} ({x["point_sum"]} ÷ {x["usable_denominator"]}; {x["usable_denominator"]}/{x["planned_families"]})'
    for category, label in zip(CATEGORIES, LABELS[language]):
        lines += ["## "+label, "", "| 候选模型 | 评审 | 英文 | 中文 |" if zh else "| Candidate | Judge | English | Chinese |", "|---|---|---|---|"]
        rows = [x for x in value["language_slices"] if x["category"] == category]
        for x in rows:
            if x["language"] != "en":
                continue
            y = next(y for y in rows if y["candidate_model"] == x["candidate_model"] and y["judge"] == x["judge"] and y["language"] == "zh-Hans")
            lines.append(f'| {x["candidate_model"]} | {x["judge"]} | {cell(x)} | {cell(y)} |')
        lines.append("")
    lines += ["## 双语配对汇总" if zh else "## Paired bilingual summaries", "",
        "只纳入两种语言都有数值分数的病例族：先在族内平均两种语言，再对完整族等权平均。此表分子是完整族的双语平均分之和，不是所有单语分数之和。不得用单语补足权重。" if zh else
        "Only families with both numeric language scores enter: average within family, then weight complete families equally. Here the numerator sums paired-family averages, not all single-language scores. A single language never substitutes for a missing counterpart.", "",
        "| 候选模型 | 评审 | 分诊 | 用药安全 | 临床推理 |" if zh else "| Candidate | Judge | Triage | Medication safety | Reasoning |", "|---|---|---|---|---|"]
    rows = value["paired_bilingual_slices"]
    for x in rows:
        if x["category"] != CATEGORIES[0]:
            continue
        matches = [next(y for y in rows if y["candidate_model"] == x["candidate_model"] and y["judge"] == x["judge"] and y["category"] == cat) for cat in CATEGORIES]
        lines.append(f'| {x["candidate_model"]} | {x["judge"]} | '+" | ".join(cell(y) for y in matches)+" |")
    lines += ["", "## 缺分与未配对清单" if zh else "## Missing and unpaired family ledger", "",
        "每行列出未进入双语汇总的病例族，以及缺失的语言与阶段状态；其他可用单语仍在上表中保留，不补进双语均值。" if zh else
        "Each row names a family omitted from the bilingual mean, with unavailable languages and stage status. Its usable single-language result remains in the tables above, not in the bilingual mean.", "",
        "| 类别 | 候选模型 | 评审 | 病例族 | 缺失语言：原因 |" if zh else "| Category | Candidate | Judge | Family | Unavailable language: reason |", "|---|---|---|---|---|"]
    for group in rows:
        for omitted in group["omitted_families"]:
            parts = []
            for lang, detail in sorted(omitted["unavailable_languages"].items()):
                why = ", ".join(f'{r.get("stage", "interval")}: {r.get("status", r.get("reason"))}' for r in detail["reasons"])
                parts.append(lang+": "+why)
            lines.append(f'| {group["category"]} | {group["candidate_model"]} | {group["judge"]} | {omitted["family_id"]} | '+"; ".join(parts)+" |")
    lines += ["", "## 使用限制和复现" if zh else "## Limits and reproduction", "",
        "这只是固定16族的可用结果摘要，不是全题库能力分数。开发/确认构成、各单元原分数与区间、通过和安全标志、缺失原因及来源位置均保存在JSON。确认材料已曝光；临床与双语待审未解除。B版、对照及复评不参与类别汇总。未新增模型总分、维度映射、排名、仪表盘或付费权限。" if zh else
        "These are available-result summaries of the fixed 16-family panel, not whole-benchmark ability scores. JSON retains development/confirmation coverage, exact original scores and intervals, pass/safety flags, missing reasons and source pointers. Confirmation remains exposed; clinical/language holds remain. B, controls and repeats are excluded. No model-level overall score, dimension mapping, ranking, dashboard or paid authority was added.", "",
        "[完整JSON / JSON export](../data/audit/s95_case_category_report.json) · [核验 / Verification](../data/audit/s95_case_category_verification.json)", "",
        "```sh", "PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.case_category_report_s95", "PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.case_category_report_s95 --check", "```", "",
        "首条只读输出JSON；--check核对现有JSON及中英文报表。--save只创建尚不存在的三个输出文件，已有文件会拒绝覆盖。" if zh else
        "The first command prints JSON read-only; --check verifies the saved JSON and EN/ZH reports. --save creates the three outputs only if none exists; it refuses overwrite.", "",
        f'Policy: `{POLICY["version"]}` · Source SHA-256: `{SOURCE_SHA256}`', ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--save", action="store_true")
    action.add_argument("--check", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    paths = [OUTPUT, *DOCS.values()]
    if args.save:
        require(all(not (root/p).exists() for p in paths), "Refusing to overwrite report/export")
    value = generate(root)
    exports = {OUTPUT: json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True)+"\n",
               **{DOCS[lang]: render(value, lang) for lang in DOCS}}
    if args.check:
        require(all((root/p).read_text(encoding="utf-8") == text for p, text in exports.items()), "Saved export differs")
        print(json.dumps({"deterministic_exports_match": True, "coverage": value["coverage_totals"]}))
    elif args.save:
        for path, text in exports.items():
            with (root/path).open("x", encoding="utf-8") as stream:
                stream.write(text)
        print(json.dumps({"saved": paths, "coverage": value["coverage_totals"]}))
    else:
        print(exports[OUTPUT], end="")


if __name__ == "__main__":
    main()
