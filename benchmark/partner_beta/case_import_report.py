"""Attach validated case observations to saved evidence without changing scores.

Inputs are read once and copied byte-for-byte. Supplied identities/provenance are
declarations, not authenticated provider records. No runner, ledger or scorer.
"""
import hashlib
import json
from pathlib import Path

from . import category_workflow as cases


def render(report, language="en"):
    cases.require(language in ("en", "zh-Hans"), "Unsupported import-report language")
    zh = language == "zh-Hans"
    summary = report["summary"]
    answers = summary["answer_counts"].get("complete_answer", 0)
    reviews = summary["review_counts"].get("supplied_review", 0)
    origins = {
        "authored_fixture": ("自编示例，不是模型结果", "Authored fixture; not model results"),
        "empty_template": ("空模板，没有测量结果", "Empty template; no measurements"),
        "saved_observations": ("声明为保存的观察，尚未核实提供方凭据", "Declared saved observations; provider receipts not authenticated"),
    }
    label = origins[report["origin"]][0 if zh else 1]
    lines = ["# 导入病例：独立的描述性附录" if zh else "# Imported cases: separate descriptive appendix", "",
        label + ".", "",
        (f"完整回答 {answers}/24，提供的评审 {reviews}/48。所有六个病例族、十二个语言版本都保留在原计划内。" if zh else
         f"Complete answers {answers}/24; supplied reviews {reviews}/48. All six families and twelve language variants remain in the plan."), "",
        ("本附录没有改动 report.json 中的历史成绩，也没有增加主报告的真实模型覆盖数。总分和类别分仍为空；缺失、未评审和未决证据不计为零。" if zh else
         "This appendix does not change historical scores in report.json or increase the main report's measured model coverage. Overall/category scores stay null; missing, unreviewed and unresolved evidence are not zeros."), "",
        ("这里只核对病例版本、身份设置、回答哈希和逐字引用。模型身份和来源属于输入方声明；这不证明语义正确、临床有效或中英文等价。" if zh else
         "Checks cover case versions, identity/settings bindings, answer hashes and literal quotations. Identities and origin are supplied declarations; these checks do not establish semantic, clinical or bilingual validity."), "",
        "[完整观察 / Full observations](CASE_IMPORT_REPORT.json) · [输入回答 / Input answers](IMPORTED_ANSWERS.json) · [输入评审 / Input reviews](IMPORTED_REVIEWS.json)", "",
        "| 类别 | 语言 | 候选身份 | 评审身份 | 完整回答/计划 | 提供评审/计划 |" if zh else
        "| Category | Language | Candidate ID | Reviewer ID | Complete answers/planned | Supplied reviews/planned |",
        "|---|---|---|---|---:|---:|"]
    def cell(value):
        return str(value).replace("|", "\\|").replace("\r", " ").replace("\n", " ")
    for row in report["slices"]:
        values = [row[k] for k in ("category", "language", "candidate_id", "reviewer_id")]
        values += [f"{row['complete_answers']}/{row['planned_families']}",
                   f"{row['supplied_reviews']}/{row['planned_families']}"]
        lines.append("| " + " | ".join(cell(v) for v in values) + " |")
    lines += ["", ("按评审拆分的行会重复显示回答；不能把这些行相加当作独立回答数。" if zh else
                   "Reviewer slices repeat answer coverage; do not sum them as independent answers."), ""]
    return "\n".join(lines)


def prepare(answer_path, review_path):
    # Keep the exact validated bytes, including whitespace, for the export.
    raw = {"answers": Path(answer_path).read_bytes(), "reviews": Path(review_path).read_bytes()}
    parsed = {name: cases.parse_json(value) for name, value in raw.items()}
    report = cases.validate_documents(cases.load_package(), parsed["answers"], parsed["reviews"])
    hashes = {name + "_sha256": hashlib.sha256(value).hexdigest() for name, value in raw.items()}
    report["input_files"] = hashes
    report["historical_scores_changed"] = False
    report["canonical_coverage_changed"] = False
    metadata = {"format": "case-import-attachment-v1", "origin": report["origin"],
        "panel_sha256": report["panel_sha256"], "input_files": hashes, "summary": report["summary"],
        "provider_provenance_authenticated": False, "historical_scores_changed": False,
        "canonical_coverage_changed": False, "new_paid_calls": 0, "new_reservation_usd": "0.00"}
    files = {"IMPORTED_ANSWERS.json": raw["answers"], "IMPORTED_REVIEWS.json": raw["reviews"],
        "CASE_IMPORT_REPORT.json": (json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode(),
        "CASE_IMPORT_EN.md": render(report).encode(),
        "CASE_IMPORT_ZH.md": render(report, "zh-Hans").encode()}
    return files, metadata
