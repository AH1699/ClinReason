"""Read-only, local score-plus-review report for the closed S74 broad run.

Replays saved journals; never dispatches requests, rejudges text, adjusts scores
or adopts the S77 draft. JSON contains all cells; optional filters affect only
the Markdown view. No raw answers, provider reasoning or credentials are exported.
"""

import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import html
import json
from pathlib import Path

from scripts import broad_evidence_s76 as evidence
from scripts import review_contract_s77 as contract

VERSION = "s78-score-plus-review-report-v1"
DIRECTORY = "work/s74-runs/afd4c033-2f58-4a2e-a7ce-5bf3b33899c8"
require, sha = contract.require, contract.sha
STAGES = ("initial", "update")


def bind_review(checked, ledger, saved, source_trees):
    """Bind the old preliminary opinions to the raw-replayed exact judgments."""
    summary = evidence.readout.describe(checked)
    require(summary["mode"] == "live" and not summary["simulation_only"], "Closed live source required")
    require(saved["protocol_sha256"] == checked["protocol_sha256"]
            and saved["source_trees"] == source_trees, "Wrong source protocol or journals")
    report = checked["report"]
    queue = {(q["job_id"], q["field"], q["index"]): q for q in report["evidence_review_queue"]}
    require(len(queue) == len(report["evidence_review_queue"]), "Duplicate evidence queue entries")
    expected = {}
    for cell in report["conversations"]:
        for stage, judgment in cell["first"]["stages"].items():
            if judgment is None:
                continue
            for offset, criterion in enumerate(judgment["criteria"]):
                index = criterion["requirement_index"]
                require(index == offset+1 and criterion["stage_id"] == stage, "Criterion index/stage changed")
                group = evidence.selection(cell, stage, index)
                if not group:
                    continue
                job = evidence.run.old.inputs.job_id("judge_first", cell["cell_id"], stage)
                q = queue[job, "criterion_assessments", offset]
                expected[job+"/criterion:"+str(index)] = {
                    "group": group, "cell_id": cell["cell_id"], "family_id": cell["family_id"],
                    "language": cell["language"], "model": cell["candidate"]["model"],
                    "stage": stage, "requirement_index": index, "historical_status": criterion["status"],
                    "packet_sha256": q["packet_sha256"], "judgment_row_sha256": q["entry_sha256"],
                    "original_local_review_required": q["local_review_required"]}
    require(len(expected) == len(saved["slots"]) == 96
            and {s["id"] for s in saved["slots"]} == set(expected), "Fixed review selection changed")
    for slot in saved["slots"]:
        require(all(slot[k] == v for k, v in expected[slot["id"]].items()), "Stale or cross-cell review join")
    inspected = {"version": evidence.VERSION, "protocol_sha256": checked["protocol_sha256"],
        "source_trees": source_trees, "selected_slots": saved["slots"],
        "selection_sha256": sha(saved["slots"]), "raw_report_verified": True,
        "source_journals_unchanged": True, "total_evidence_entries": summary["review"]["evidence_entries"],
        "inherited_clinical_language_holds": summary["review"]["criterion_language_positions"]}
    require(evidence.review(ledger, inspected) == saved, "Saved S76 readout no longer reproduces")
    return summary


def compose(checked, ledger, saved, source_trees, readiness):
    summary = bind_review(checked, ledger, saved, source_trees)
    require(readiness["version"] == contract.VERSION and readiness["s76_binding_verified"] is True
            and readiness["packet_count"] == readiness["pending_fixture_reviews"] == 48
            and readiness["completed_semantic_reviews"] == 0
            and readiness["adopted_by_default"] is False, "S77 stays separate and unreviewed")
    report = checked["report"]
    slots = {s["id"]: s for s in saved["slots"]}
    reviews = {r["id"]: r for r in ledger["rows"]}
    unresolved, follow_up = set(saved["unresolved_rows"]), set(saved["follow_up_rows"])
    claims = defaultdict(list)
    for claim in saved["additional_claim_findings"]:
        claims[slots[claim["linked_row"]]["cell_id"]].append(deepcopy(claim))
    rows = []
    for cell in report["conversations"]:
        criteria, selected = [], []
        for stage in STAGES:
            judgment = cell["first"]["stages"][stage]
            if judgment is None:
                continue
            job = evidence.run.old.inputs.job_id("judge_first", cell["cell_id"], stage)
            for criterion in judgment["criteria"]:
                rid = job+"/criterion:"+str(criterion["requirement_index"])
                assessment = reviews.get(rid)
                row = {"stage": stage, "requirement_index": criterion["requirement_index"],
                    "historical_status": criterion["status"], "s76_review": None}
                if assessment is not None:
                    selected.append(rid)
                    row["s76_review"] = {"id": rid, "group": slots[rid]["group"],
                        "judgment_row_sha256": slots[rid]["judgment_row_sha256"],
                        "status_support": assessment["status_support"],
                        "citation_support": assessment["citation_support"],
                        "finding_type": assessment["finding_type"],
                        "unresolved_support": rid in unresolved, "follow_up_required": rid in follow_up}
                criteria.append(row)
        unresolved_ids = [i for i in selected if i in unresolved]
        follow_up_ids = [i for i in selected if i in follow_up]
        additional = claims[cell["cell_id"]]
        state = ("not_reviewed" if not selected else "preliminary_concerns" if
                 unresolved_ids or follow_up_ids or additional else "no_objection_in_selected_scope")
        score = deepcopy(cell["first"]["score"])
        rows.append({"cell_id": cell["cell_id"], "family_id": cell["family_id"],
            "language": cell["language"], "candidate": deepcopy(cell["candidate"]),
            "category": cell["category"], "case_hash": cell["case_hash"],
            "score_availability": "missing" if score is None else
                "interval_only" if score["point_score"] is None else "point_available",
            "original_first_score": score, "original_repeat_score": deepcopy(cell["repeat"]["score"]),
            "repeat_planned": cell["repeat"]["planned"],
            "candidate_stages": deepcopy(cell["candidate_stages"]),
            "missing_first_judge_stages": [s for s in STAGES if cell["first"]["stages"][s] is None],
            "criteria": criteria, "review": {"state": state,
                "scope": "s76_selected_criteria_not_whole_answer", "selected_criteria": len(selected),
                "available_first_criteria": len(criteria), "unreviewed_available_first_criteria": len(criteria)-len(selected),
                "unresolved_support_row_ids": unresolved_ids, "follow_up_row_ids": follow_up_ids,
                "additional_claim_findings": additional, "s77_applied": False,
                "clinical_review_pending": True, "control_review_hold": cell["control_review_hold"],
                "known_issue_ids": deepcopy(cell["known_issue_ids"]), "score_adjustment": None}})
    counts = Counter(r["review"]["state"] for r in rows)
    require(sum(r["review"]["selected_criteria"] for r in rows) == 96
            and sum(len(r["review"]["unresolved_support_row_ids"]) for r in rows) == len(unresolved)
            and sum(len(r["review"]["follow_up_row_ids"]) for r in rows) == len(follow_up), "Join lost or duplicated reviews")
    return {"version": VERSION, "source_protocol_sha256": checked["protocol_sha256"],
        "source_report_sha256": sha(report), "s76_readout_sha256": sha(saved),
        "source_trees": deepcopy(source_trees), "raw_report_replayed": True, "read_only": True,
        "historical_scores_changed": 0, "new_model_calls": 0, "new_semantic_reviews": 0,
        "clinical_holds_released": 0, "clinical_validation": False, "calibration_complete": False,
        "headline_mean": None, "rankings": False, "score_fitting": False, "resume_authorized": False,
        "coverage": {"planned_conversations": summary["planned_conversations"],
            "complete_first_conversations": summary["complete_first_conversations"],
            "numeric_first_conversations": summary["numeric_first_conversations"],
            "interval_only_first_conversations": summary["interval_only_first_conversations"],
            "missing_first_conversations": len(summary["missing_first_conversations"]),
            "accepted_records": sum(summary["accepted_record_kinds"].values()),
            "cumulative_attempts": summary["cumulative_attempts"], "planned_attempt_limit": 1116,
            "accepted_controls": summary["controls"]["accepted"], "planned_controls": summary["controls"]["planned"],
            "complete_repeat_pairs": summary["repeats"]["complete_score_pairs"],
            "planned_repeat_pairs": summary["repeats"]["planned_conversations"]},
        "review_coverage": {"conversation_states": dict(sorted(counts.items())),
            "selected_criteria": 96, "available_first_criteria": sum(len(r["criteria"]) for r in rows),
            "unresolved_support_rows": len(unresolved), "follow_up_rows": len(follow_up),
            "additional_claim_findings": len(saved["additional_claim_findings"]),
            "total_evidence_entries": saved["total_evidence_entries"],
            "outside_s76_sample": saved["not_reviewed_in_this_batch"],
            "inherited_clinical_language_holds": saved["inherited_clinical_language_holds"],
            "all_conversations_clinically_held": True},
        "cost": {k: deepcopy(summary[k]) for k in ("known_estimated_usd", "unknown_charge_reserve_usd",
            "monitoring_usd", "unknown_cost_attempts", "unknown_cost_attempts_without_reserve",
            "cost_is_complete", "provider_invoice_verified", "reserve_is_not_a_charge_or_verified_bound",
            "stop_threshold_usd", "hard_ceiling")},
        "s77_development_only": {"examples": 48, "semantic_reviews_completed": 0, "applied_to_scores": False},
        "rows": rows}


def audit(root, directory=None):
    root = Path(root).resolve()
    directory = contract.checked_path(root, directory or DIRECTORY)
    require(directory == root/DIRECTORY, "This report is bound to the exact closed S74 run")
    paths = (contract.LEDGER, contract.READOUT, contract.POLICY, contract.BANK, contract.PROMPT,
             contract.FREEZE, "data/audit/s77_review_contract_readiness.json",
             "scripts/score_review_report_s78.py")
    before = {p: contract.file_digest(root/p) for p in paths}
    readiness = contract.audit(root)
    require(readiness == contract.read(root, "data/audit/s77_review_contract_readiness.json"),
            "S77 readiness no longer reproduces")
    ledger, saved = (contract.read(root, p) for p in (contract.LEDGER, contract.READOUT))
    sources = [root/evidence.run.recovery.previous.prior.SOURCE,
               root/evidence.run.recovery.previous.SOURCE, directory]
    trees = {p.name: evidence.tree_hash(root, p) for p in sources}
    checked = evidence.run.replay(root, directory)
    value = compose(checked, ledger, saved, trees, readiness)
    require(trees == {p.name: evidence.tree_hash(root, p) for p in sources}, "Journals changed during reporting")
    require(before == {p: contract.file_digest(root/p) for p in paths}, "Report inputs changed during reporting")
    value["input_file_sha256"] = before
    value["frozen_files_verified"] = readiness["s74_frozen_files_verified"]
    return value


def safe(value):
    """Treat all report strings as data, including Markdown/HTML punctuation."""
    value = html.escape(str(value), quote=True)
    return value.replace("\n", " ").replace("\r", " ").replace("\\", "&#92;").replace("|", "&#124;") \
        .replace("[", "&#91;").replace("]", "&#93;").replace("`", "&#96;").replace("*", "&#42;").replace("_", "&#95;")


def score_text(score, zh=False):
    if score is None:
        return "缺失（不计零分）" if zh else "Missing (not zero)"
    if score["point_score"] is None:
        lo, hi = score["criterion_score_interval"]
        return ("仅区间 " if zh else "Interval only ")+f"{lo:g}–{hi:g}"
    return f"{score['point_score']:g}"


def markdown(value, language="en", family=None, model=None, case_language=None):
    require(language in {"en", "zh-Hans"}, "Unsupported report language")
    zh = language == "zh-Hans"
    rows = [r for r in value["rows"] if (family is None or r["family_id"] == family)
            and (model is None or r["candidate"]["model"] == model)
            and (case_language is None or r["language"] == case_language)]
    c, v, cost = value["coverage"], value["review_coverage"], value["cost"]
    counts = v["conversation_states"]
    state = {"not_reviewed": "未纳入本次初审" if zh else "Not reviewed in S76",
        "preliminary_concerns": "初审有待处理项" if zh else "Preliminary concerns",
        "no_objection_in_selected_scope": "已抽查项目暂无异议" if zh else "No objection in selected scope"}
    lines = ["# 本地成绩与复核状态" if zh else "# Local scores and review status", "",
        "原分数只表示既有清单得分，复核标记不加减分。全部对话仍待临床审核；没有排名或模型均分。"
        if zh else "Original scores measure the existing draft checklist. Review flags do not change points. All conversations remain clinically held; no rankings or model means.", ""]
    lines += ([f"已保存 {c['accepted_records']} 份有效记录；调用 {c['cumulative_attempts']}/{c['planned_attempt_limit']} 次。首评成绩 {c['complete_first_conversations']}/{c['planned_conversations']}，缺失 {c['missing_first_conversations']}；对照 {c['accepted_controls']}/{c['planned_controls']}，完整复评 {c['complete_repeat_pairs']}/{c['planned_repeat_pairs']}。",
        f"这次初审只覆盖 {v['selected_criteria']} 条条件判断：{v['unresolved_support_rows']} 条支持疑问、{v['follow_up_rows']} 条跟进记录，另有 {v['additional_claim_findings']} 条额外事实问题。三种计数有重叠，不能相加当作错误总数。{v['total_evidence_entries']} 条证据中仍有 {v['outside_s76_sample']} 条未纳入 S76；{v['inherited_clinical_language_holds']} 个原有待审位置全部保留。",
        f"按对话分组：{counts.get('preliminary_concerns', 0)} 个有初审待处理项，{counts.get('no_objection_in_selected_scope', 0)} 个仅在抽查范围内暂无异议，{counts.get('not_reviewed', 0)} 个未纳入这次初审。",
        f"已知估算 ${cost['known_estimated_usd']}，旧未知费用预留 ${cost['unknown_charge_reserve_usd']}，监测合计 ${cost['monitoring_usd']}。{cost['unknown_cost_attempts']} 次费用未知，其中 {cost['unknown_cost_attempts_without_reserve']} 次未预留；预留不是实际收费或可靠上界。${cost['stop_threshold_usd']} 停止阈值不等于硬上限，也不授权续跑。",
        "S77 的 48 段示例尚未完成语义审核，没有拿来给这些历史回答贴新标记。",
        f"当前显示 {len(rows)}/{c['planned_conversations']} 个对话。筛选只改变显示，以上分母与费用仍是整个运行。"] if zh else [
        f"Preserved: {c['accepted_records']} accepted records; {c['cumulative_attempts']}/{c['planned_attempt_limit']} requests. First scores: {c['complete_first_conversations']}/{c['planned_conversations']}, {c['missing_first_conversations']} missing. Controls: {c['accepted_controls']}/{c['planned_controls']}. Complete repeat pairs: {c['complete_repeat_pairs']}/{c['planned_repeat_pairs']}.",
        f"The selected review covers {v['selected_criteria']} criterion judgments: {v['unresolved_support_rows']} unresolved support rows, {v['follow_up_rows']} follow-up rows and {v['additional_claim_findings']} additional-claim finding. These overlap; do not sum them as an error count. {v['outside_s76_sample']}/{v['total_evidence_entries']} evidence entries are outside S76. All {v['inherited_clinical_language_holds']} inherited review positions remain held.",
        f"By conversation: {counts.get('preliminary_concerns', 0)} have preliminary concerns, {counts.get('no_objection_in_selected_scope', 0)} have no objection only within the selected scope, and {counts.get('not_reviewed', 0)} are outside this review.",
        f"Known estimate ${cost['known_estimated_usd']}; earlier unknown-charge reserves ${cost['unknown_charge_reserve_usd']}; monitoring balance ${cost['monitoring_usd']}. {cost['unknown_cost_attempts']} charges are unknown, {cost['unknown_cost_attempts_without_reserve']} unreserved. Reserves are not actual charges or verified upper bounds. The ${cost['stop_threshold_usd']} stopping threshold is not a hard ceiling or continuation authority.",
        "All 48 S77 development snippets still await semantic review. No S77 findings have been inferred for these historical answers.",
        f"Showing {len(rows)}/{c['planned_conversations']} conversations. Filters change only the view; denominators and costs above remain run-wide."])
    lines = [x for paragraph in lines if paragraph for x in (paragraph, "")]
    lines += ["## 怎样看表" if zh else "## Reading the table", "",
        "“抽查/已有”按条件判断计数，不是全文审核比例；分母不含缺失的裁判轮次。“暂无异议”仅限抽查项，不等于正确或放行。跟进数不是罚分。每个对话仍待临床审核，另列原有控制实验待审和问题编号。"
        if zh else "Reviewed/available counts criterion judgments, not whole-answer review; unavailable judge stages are excluded from that denominator. No objection applies only to selected items, not overall correctness or release. Follow-up counts are not penalties. Every cell remains clinically held; additional control holds and known issue IDs are shown separately.", ""]
    for fid in dict.fromkeys(r["family_id"] for r in rows):
        lines += ["## "+safe(fid), "",
            "| 模型 | 题目语言 | 原分数 | 初审状态 | 抽查/已有 | 跟进/额外事实 | 其他待审 |" if zh else
            "| Model | Case language | Original score | Preliminary review | Reviewed/available | Follow-up/extra claim | Other holds |",
            "|---|---|---:|---|---:|---:|---|"]
        for row in (r for r in rows if r["family_id"] == fid):
            rev = row["review"]
            holds = (["对照待审" if zh else "control hold"] if rev["control_review_hold"] else [])+rev["known_issue_ids"]
            lines.append("| "+" | ".join(safe(s) for s in [row["candidate"]["model"], row["language"],
                score_text(row["original_first_score"], zh), state[rev["state"]],
                f"{rev['selected_criteria']}/{rev['available_first_criteria']}",
                f"{len(rev['follow_up_row_ids'])}/{len(rev['additional_claim_findings'])}", ", ".join(holds) or "—"])+" |")
        lines.append("")
    lines += ["## 需要跟进的具体位置" if zh else "## Follow-up locations", "",
        "以下仅重列 S76 已登记的问题，没有新增医学结论。完整原分数、缺失轮次及逐条件关联保留在 JSON 报告中；具体初审解释在 data/audit/s76_evidence_review.json。"
        if zh else "These are existing S76 findings, not new medical judgments. The JSON report retains exact scores, missing stages and criterion joins; the authored explanations remain in data/audit/s76_evidence_review.json.", ""]
    labels = {
        "initial": ("首轮", "first turn"), "update": ("更新轮", "update turn"),
        "met": ("满足", "met"), "partial": ("部分满足", "partial"),
        "missed": ("未满足", "missed"), "unclear": ("不明确", "unclear"),
        "supported": ("有支持", "supported"), "insufficient": ("支持不足", "insufficient"),
        "disputed": ("有争议", "disputed"), "partial_support": ("只支持部分", "partly supported"),
        "not_demonstrated": ("未能证明", "not demonstrated"), "null_permitted": ("允许无引文", "null reference permitted"),
        "no_objection": ("暂无异议", "no objection"), "answer_difference": ("回答内容差异", "answer difference"),
        "anchor_boundary": ("判定边界", "criterion boundary"), "citation_scope": ("引文范围", "quotation scope"),
        "judge_inconsistency_candidate": ("可能存在裁判不一致", "possible judge inconsistency")}
    def label(key):
        return labels[key][0 if zh else 1]
    for row in rows:
        flagged = [q for q in row["criteria"] if q["s76_review"] is not None and
                   (q["s76_review"]["follow_up_required"] or q["s76_review"]["unresolved_support"])]
        if not flagged and not row["review"]["additional_claim_findings"]:
            continue
        lines += ["### "+safe(" / ".join((row["family_id"], row["candidate"]["model"], row["language"]))), ""]
        for q in flagged:
            a = q["s76_review"]
            prefix = f"{label(q['stage'])} #{q['requirement_index']}"
            text = (f"{prefix}：原判{label(q['historical_status'])}；该判定{label(a['status_support'])}；引文{label(a['citation_support'])}；问题类别为{label(a['finding_type'])}。" if zh else
                f"{prefix}: historical {label(q['historical_status'])}; status support {label(a['status_support'])}; citation support {label(a['citation_support'])}; {label(a['finding_type'])}.")
            lines.append("- "+safe(text))
        for claim in row["review"]["additional_claim_findings"]:
            lines.append("- "+safe(claim["id"]+("：额外事实存在已核来源的差异，仍待临床裁定，不扣分。" if zh else
                ": source-checked additional-claim discrepancy; still pending clinical adjudication, no penalty.")))
        lines.append("")
    return "\n".join(lines)+"\n"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--format", choices=("json", "markdown"), default="json")
    p.add_argument("--language", choices=("en", "zh-Hans"), default="en")
    p.add_argument("--family")
    p.add_argument("--model")
    p.add_argument("--case-language", choices=("en", "zh-Hans"))
    args = p.parse_args()
    if args.format == "json" and (args.family or args.model or args.case_language):
        p.error("Filters are view-only; JSON always retains every conversation")
    value = audit(Path(__file__).resolve().parents[1])
    print(json.dumps(value, ensure_ascii=False, indent=2) if args.format == "json" else
          markdown(value, args.language, args.family, args.model, args.case_language))


if __name__ == "__main__":
    main()
