"""Saved-evidence ledger and copied S95 model list. No grading or overall math."""
import argparse
from collections import Counter
from copy import deepcopy
from itertools import product
import json
from pathlib import Path

from benchmark.multiturn import variant_hash
from benchmark.provenance import sha256_json as sha
from scripts import beta_proposal_s96 as proposal
from scripts import prospective_package_s85 as historical
from scripts import broad_inputs_s69 as older
from scripts import standalone_pilot_s60 as standalone
from scripts.case_category_report_s95 import digest, read, require, reporting_only
from scripts.audit_standalone_s63 import tree_hash

ROOT = Path(__file__).resolve().parents[1]
SCOPE = "data/audit/s97_coverage_scope.json"
S95 = "data/audit/s95_case_category_report.json"
S94 = "data/audit/s94_window9_closed_readout.json"
S96 = "data/audit/s96_beta_subset_manifest.json"
S83 = "data/audit/s83_broad_complete_readout.json"
S63 = "data/audit/s63_standalone_pilot_run.json"
OLD_REPORT = "work/s82-runs/cb21d290-84c3-4606-9ac1-01e5b12d4297/report.json"
STANDALONE_RUN = "work/s62-runs/8c46c9b8-69fb-4008-9fd5-682e557b8483"
FINAL = "work/s94-runs/98b9f45e-8e0d-4af5-9170-8c02b78a491a"
EARLIER = [
    ("work/s86-runs/3f9f69d2-c2fb-4801-900d-daf7a670306e", "58a2d8d8535a55f0068449678816170123f57eb42270c9ba713514a24fdf02a2"),
    ("work/s91-runs/7d597a0d-33a1-431f-a150-bd4229b785aa", "dd1f255ab4e272e4776c7693efe7a91b36b15e28b8e324194f05678648e9841c"),
    ("work/s92-runs/d7bbafe5-ebd8-44b8-8d7f-2d174029a05a", "286b5a0d8a610a4566a692b93355de39ad8a789f29cf2e9d4b35854a35f1ecfa"),
    ("work/s93-runs/80d5d98f-86bd-4af9-b781-f107a1c1a304", "066fbe1beaf2b4a1db5e32d67c8768beb74d8a3ce57ae12df495b414a1a222ef")]
LEDGER = "data/audit/s97_compatibility_ledger.json"
LIST = "data/audit/s97_tested_models.json"
DOCS = {l: f"docs/S97_TESTED_MODELS_{l}.md" for l in ("EN", "ZH")}
CATS = ("triage", "medication_safety", "clinical_reasoning")
STAGES = ("initial", "update")


def finding(state, reason, **evidence):
    require(state in ("compatible", "incompatible", "unaudited", "missing"), "Invalid state")
    return {"state": state, "reason": reason, **evidence}


def compare(actual, expected, reason):
    return finding("compatible" if actual == expected else "incompatible", reason, actual=actual, expected=expected)


def classify(checks, present):
    if not present: return "missing"
    if any(x["state"] == "incompatible" for x in checks.values()): return "incompatible"
    if any(x["state"] in ("unaudited", "missing") for x in checks.values()): return "unaudited"
    return "compatible"


def anchor_record(anchors, fid):
    return next(a for a in anchors["families"] if a["family_id"] == fid)


def source_component(target, freeze):
    path = target["provenance_path"]
    if path not in freeze["files"]:
        return finding("unaudited", "Provenance file not bound in this historical freeze", path=path, expected_sha256=target["source_hash"])
    return compare(freeze["files"][path], target["source_hash"], "Frozen provenance bytes; not clinical or licensing validation")


def settings_profile(payload):
    return {k: deepcopy(v) for k, v in payload.items()
            if k not in ("input", "messages", "system_instruction", "response_format")}


def scan_s94_events(root, directories):
    events, answers = {}, {}
    for directory in directories:
        for event in sorted((root / directory / "events").iterdir()):
            reservation = read(event / "reservation.json")
            row = reservation["row"]
            if row["kind"] not in ("candidate", "judge_first"): continue
            require(row["id"] not in events, "Duplicate first event; no replacement")
            payload = read(event / "payload.json")
            # S86 reserved the serialized bytes; its continuations reserved
            # canonical JSON. Preserve both meanings rather than equating them.
            file_hash = digest(event / "payload.json")
            reservation_basis = "file_bytes" if directory.startswith("work/s86-runs/") else "canonical_json"
            reserved_hash = file_hash if reservation_basis == "file_bytes" else sha(payload)
            require(reserved_hash == reservation["payload_sha256"], "Reserved payload changed")
            result = read(event / "result.json") if (event / "result.json").exists() else None
            parsed, parsed_path = None, event / "transport/0001.accepted.json"
            if parsed_path.exists():
                accepted = read(parsed_path)
                require(digest(event / "transport/0001.raw.bin") == accepted["raw_sha256"], "Raw source changed")
                require(result is not None and result["outcome"]["status"] == "accepted", "Missing settlement")
                for name, value in result["capture_hashes"].items():
                    require(digest(event / "transport" / name) == value, "Capture changed")
                parsed = accepted["result"]
            events[row["id"]] = {"row": row, "payload": payload, "parsed": parsed,
                "directory": str(event.relative_to(root)), "payload_file_sha256": file_hash,
                "reservation_payload_sha256": reserved_hash, "reservation_hash_basis": reservation_basis,
                "reserved_at": reservation["reserved_at"],
                "result_file_sha256": digest(event / "result.json") if result is not None else None,
                "accepted_file_sha256": digest(parsed_path) if parsed is not None else None,
                "outcome": result["outcome"] if result is not None else {"status": "excluded_unknown", "reason": "original470"}}
            if row["kind"] == "candidate" and parsed is not None:
                answers.setdefault(row["cell_id"], {})[row["stage"]] = parsed["text"]
    require(len(answers) == 160 and all(set(x) == set(STAGES) for x in answers.values()), "Candidate history coverage changed")
    return events, answers


def event_reference(event):
    return {k: deepcopy(event[k]) for k in ("directory", "reserved_at", "payload_file_sha256", "reservation_payload_sha256", "reservation_hash_basis", "result_file_sha256", "accepted_file_sha256", "outcome")}


def s94_evidence(root, source, target, bundle, events, answers, frozen, final_pairs):
    record = source["canonical"]
    cid, fid, judge, lang = (record[k] for k in ("cell_id", "family_id", "judge", "language"))
    cell = {"family_id": fid, "language": lang}
    observed, candidates, stage_checks = {}, {}, []
    for stage in STAGES:
        rid = f"candidate__{cid}__{stage}__{record['candidate_model']}"
        event = events[rid]
        expected = historical.context(root, bundle, {cid: cell}, event["row"], answers[cid])
        require(event["payload"] == expected["payload"], "Candidate/history binding differs")
        candidates[stage] = {**event_reference(event), "answer_sha256": sha(answers[cid][stage]),
                             "settings": settings_profile(event["payload"])}
        rid = f"judge_first__{cid}__{stage}__{judge}"
        event = events[rid]
        expected = historical.context(root, bundle, {cid: cell}, event["row"], answers[cid])
        require(event["payload"] == expected["payload"], "Judge packet/history/anchor differs")
        observed[stage] = {**event_reference(event), "packet_sha256": sha(expected["packet"]),
                           "settings": settings_profile(event["payload"])}
        state, expected_state = event["outcome"]["status"], record["stage_status"][stage]
        require(state == expected_state or state == "excluded_unknown" and expected_state in ("excluded", "excluded_unknown", "unknown"), "Stage status mismatch")
        stage_checks.append(event["parsed"] is not None)
    pair = final_pairs[cid, judge]
    require((pair["score"][1] if pair["score"] is not None else None) == record["score"], "Saved canonical score/flags changed")
    require((record["score"] is not None) == all(stage_checks), "Missing-score mismatch")
    checks = {
        "case": finding("compatible", "Both request stages match exact proposed case bytes", case_hash=target["case_hashes"][lang]),
        "source": source_component(target, frozen),
        "anchor": finding("compatible", "Canonical A first packets match proposed family anchors", path=target["anchors_path"], family_anchor_sha256=sha(anchor_record(bundle["catalog"][fid]["anchors"],fid))),
        "scorer": compare(frozen["files"]["benchmark/scoring_s36.py"], bundle["target_scorer_hash"], "Frozen S36 bytes versus proposed scorer"),
        "answer_history": finding("compatible", "Saved answers reproduce candidate and first-judge histories; no regeneration", answer_hashes={s:sha(answers[cid][s]) for s in STAGES}),
        "judge": finding("compatible", "Named saved judge payload matches; immutable provider snapshot unavailable", model=judge),
        "settings": finding("unaudited", "Historical S85 payload settings verified; S96 future settings comparator is not adopted/frozen"),
        "first_judgment": finding("compatible" if all(stage_checks) else "missing", "Original first judgments only; no repeat/B/control substitution"),
        "target_contract": finding("unaudited", "S96 population, weights, conditions and headline rule remain proposals")}
    return {"source":"S94","source_path":S94,"source_pointer":source["source_pointer"],
        "canonical_sha256":source["canonical_sha256"],"historical_score_available":record["score"] is not None,
        "historical_stage_status":deepcopy(record["stage_status"]),"historical_missing_reasons":deepcopy(source["missing_reasons"]),
        "checks":checks,"state":classify(checks,record["score"] is not None),"historical_request_integrity":"compatible",
        "candidate_history":candidates,"first_judge_requests":observed,"certified_for_future_beta":False}


def older_evidence(root, name, index, cell, target, catalog, freeze, scorer_hash):
    fid, lang = cell["family_id"], cell["language"]
    entry = catalog[fid]
    actual = cell["case_hash"] if name == "S83" else cell["case_content_hash"]
    require(actual == variant_hash(entry["family"],lang), "Older case hash differs from materialized revision")
    planned_anchor = anchor_record(read(root / target["anchors_path"]),fid)
    old_anchor = anchor_record(entry["anchors"],fid)
    changed_positions = [{"stage":s,"requirement_index":i+1,
                          "historical_sha256":sha(a),"proposed_sha256":sha(b)}
                         for s in STAGES for i,(a,b) in enumerate(zip(old_anchor["stages"][s],planned_anchor["stages"][s])) if a!=b]
    score = cell["first"]["score"]
    checks = {
        "case":compare(actual,target["case_hashes"][lang],"Exact case hash; original Batch O and S52 revision are not interchangeable"),
        "source":source_component(target,freeze),
        "anchor":compare(sha(old_anchor),sha(planned_anchor),"Exact family-anchor record; earlier materialized O/Q anchors versus proposed originals/S85 A"),
        "scorer":(compare(freeze["files"]["benchmark/scoring_s36.py"],scorer_hash,"Older S36 bytes; no rescoring")
                  if "benchmark/scoring_s36.py" in freeze["files"] else
                  finding("unaudited","Saved score names S36, but exact scorer bytes are not bound in the inspected S62/S61 file maps; version name is not byte proof",
                          saved_score_version=score.get("score_version") if score else None)),
        "answer_history":finding("unaudited","Older raw candidate/first-judge histories not reconstructed in this bounded audit"),
        "judge":finding("compatible","Historical protocol specifies Gemini 3.8 Flash, not MiniMax; immutable snapshot unavailable",model="gemini-3.8-flash"),
        "settings":finding("unaudited","Older declared settings retained; per-request history and future S96 comparator not fully audited"),
        "first_judgment":finding("compatible" if score is not None else "missing","Saved report first branch, not repeat/control; no fresh raw replay"),
        "target_contract":finding("unaudited","S96 contract unadopted; historical conditions not approved for pooling")}
    return {"source":name,"source_path":OLD_REPORT if name=="S83" else S63,"source_pointer":f"/conversations/{index}",
        "saved_record_sha256":sha(cell),"historical_first_score_sha256":sha(score),"historical_score_available":score is not None,
        "checks":checks,"state":classify(checks,score is not None),
        "anchor_changed_positions":changed_positions,
        "known_binding_differences":[k for k,v in checks.items() if v["state"]=="incompatible"],"certified_for_future_beta":False}


def summarize_evidence(rows):
    result={}
    for name in ("S94","S83","S63"):
        items=[e for r in rows for e in r["evidence"] if e["source"]==name]
        result[name]={"records":len(items),"historical_scores_available":sum(e["historical_score_available"] for e in items),
            "states":dict(Counter(e["state"] for e in items)),
            "components":{c:dict(Counter(e["checks"][c]["state"] for e in items)) for c in items[0]["checks"]}}
    return result


def generate(root=ROOT):
    root=Path(root)
    with reporting_only():
        preservation=proposal.preserve(root)
        for path,expected in read(root/"data/audit/s96_beta_verification.json")["artifact_sha256"].items():
            require(digest(root/path)==expected,"S96 artifact changed")
        manifest,s95,s94=(read(root/p) for p in (S96,S95,S94))
        require(sha(s94["first_score_records"])==s95["canonical_first_records_sha256"],"Canonical hash changed")
        targets={e["family_id"]:deepcopy(e) for e in manifest["family_ledger"] if e["selected_proposal_only"]}
        models=read(root/proposal.SPEC)["scorecard_contract"]
        candidates,judges=models["candidate_roster_reference_only"],models["judge_roster_reference_only"]
        bundle={"catalog":{},"models":{m:{"provider":"minimax" if m.startswith("MiniMax") else "gemini"} for m in set(candidates+judges)},
                "plan":{"runtime_policy":{"max_request_bytes":65536}},"target_scorer_hash":manifest["source_sha256"]["benchmark/scoring_s36.py"]}
        for fid,target in targets.items():
            target["source_hash"]=manifest["source_sha256"][target["provenance_path"]]
            bundle["catalog"][fid]={"family":next(f for f in read(root/target["case_path"])["families"] if f["family_id"]==fid),
                                   "anchors":read(root/target["anchors_path"])}
        trees=dict(EARLIER)
        trees.update({"work/s94-runs/"+rid:v for rid,v in preservation["journal_trees"].items()})
        for path,expected in trees.items():
            require(tree_hash(root,root/path)==expected,"Historical journal changed: "+path)
        events,answers=scan_s94_events(root,list(trees))
        final=read(root/FINAL/"report.json")
        pairs={(r["cell_id"],r["judge"]):r for r in final["pairs"] if r["kind"]=="judge_first"}
        frozen=read(root/"config/broad_runner_s86_frozen_v1.json")
        by_cell,copied={},[]
        for source in s95["cells"]:
            r=source["canonical"];key=(r["family_id"],r["language"],r["candidate_model"],r["judge"])
            require(source["canonical_sha256"]==sha(r) and r==s94["first_score_records"][int(source["source_pointer"].split('/')[-1])],"Canonical record differs")
            copied.append(deepcopy(source))
            by_cell.setdefault(key,[]).append(s94_evidence(root,source,targets[key[0]],bundle,events,answers,frozen,pairs))
        old_report,old_readout=read(root/OLD_REPORT),read(root/S83)
        require(sha(old_report)==old_readout["source_report_sha256"],"S83 report differs")
        require(tree_hash(root,root/Path(OLD_REPORT).parent)==old_readout["source_binding"]["current"],"S82 journal changed")
        _,old_catalog,_,_,_=older.load(root)
        _,standalone_catalog,_,_=standalone.inputs(root)
        f69=read(root/"config/broad_run_s69_frozen_v1.json")
        f62=read(root/"config/standalone_live_s62_frozen_v1.json")
        # S62 nests its inherited S61 bindings; these are not absent sources.
        nested = f62["s61"]["files"]
        require(all(f62["files"][p] == h for p,h in nested.items() if p in f62["files"]), "Conflicting nested freeze")
        f62["files"] = {**nested, **f62["files"]}
        s60=read(root/"data/audit/s60_standalone_pilot_manifest.json")
        require(sha(s60)==f62["s61"]["s60_manifest_sha256"],"Inherited S60 manifest changed")
        require(all(f62["files"][p]==h for p,h in s60["files"].items() if p in f62["files"]), "Conflicting S60 bindings")
        f62["files"]={**s60["files"],**f62["files"]}
        for f in s60["families"]:
            e=standalone_catalog[f["family_id"]]
            require(sha(e["anchors"])==f["anchor_set_sha256"] and sha(e["family"])==f["family_sha256"],"S63 family/anchor manifest mismatch")
        require(all(sha(e)==f69["family_case_anchor_sha256"][fid] for fid,e in old_catalog.items()),"Older catalog changed")
        report63=read(root/S63)
        require(tree_hash(root,root/STANDALONE_RUN)==report63["source_journal_sha256"],"S63 saved journal changed")
        # Existing pure report projection, not replay/scoring/decoding.
        from scripts.audit_standalone_s63 import conversation
        families={f["family_id"]:f for f in s60["families"]}
        raw63=read(root/STANDALONE_RUN/"report.json")
        require([conversation(c,families) for c in raw63["conversations"]]==report63["conversations"],"S63 canonical saved records differ")
        for path,expected in f62["files"].items():
            require(digest(root/path)==expected,"S62 frozen source changed: "+path)
        for name,report,cat,freeze in (("S83",old_report,old_catalog,f69),("S63",report63,standalone_catalog,f62)):
            for i,r in enumerate(report["conversations"]):
                key=(r["family_id"],r["language"],r["candidate"]["model"],"gemini-3.8-flash")
                require(key[0] in targets,"Older family absent from proposal")
                by_cell.setdefault(key,[]).append(older_evidence(root,name,i,r,targets[key[0]],cat,freeze,bundle["target_scorer_hash"]))
        rows=[]
        for fid,lang,model,judge in product(sorted(targets),("en","zh-Hans"),candidates,judges):
            evidence=by_cell.get((fid,lang,model,judge),[])
            available=[e for e in evidence if e["historical_score_available"]]
            state=("missing" if not available else "unaudited" if any(e["state"]=="unaudited" for e in available) else "incompatible")
            rows.append({"family_id":fid,"language":lang,"candidate_model":model,"judge":judge,"category":targets[fid]["category"],
                "target_is_proposed_not_adopted":True,"target_case_hash":targets[fid]["case_hashes"][lang],
                "target_source_pointer":S96+"#/family_ledger/"+str(next(i for i,e in enumerate(manifest["family_ledger"]) if e["family_id"]==fid)),
                "frame_state":state,"evidence":evidence,"certified_future_beta_score":None,
                "no_evidence_scope":"No usable first score in the three named audited histories" if not available else None,
                "other_histories":"unaudited_not_asserted_absent","exposure":targets[fid]["exposure"]})
        paths=[SCOPE,S95,S94,S96,proposal.SPEC,S83,S63,OLD_REPORT,FINAL+"/report.json",STANDALONE_RUN+"/report.json","data/audit/s60_standalone_pilot_manifest.json",
            "data/audit/s95_case_category_verification.json","data/audit/s96_beta_verification.json",
            "config/broad_runner_s86_frozen_v1.json","config/broad_run_s69_frozen_v1.json",
            "config/standalone_live_s62_frozen_v1.json","config/broad_test_s68_plan_v1.json",
            "config/broad_test_s85_plan_v1.json","config/standalone_pilot_s60_v1.json"]
        ledger={"version":"s97-cell-compatibility-ledger-v1","status":"saved_evidence_only_no_S96_adoption",
            "scope":read(root/SCOPE),"proposed_frame_cells":len(rows),"frame_state_counts":dict(Counter(r["frame_state"] for r in rows)),
            "source_summary":summarize_evidence(rows),"certified_future_beta_scores":0,
            "canonical_S94_historical_first_counts":deepcopy(s95["coverage_totals"]),"cells":rows,
            "historical_settings_notes":{
                "S94":"Saved candidate/judge payloads reconstructed under S85; actual settings per stage are not imposed on S96",
                "S83":"One Gemini judge/four candidates, S65 compact evidence; older candidate policy did not add S85 adaptive thinking/M3.1 max effort. Older raw histories remain unaudited here.",
                "S63":{"declared_policy":deepcopy(f62["s61"]["policy"]),
                       "limitation":"Older direct exact-quote judging, not S65 compact references; no assumption of interchangeable histories/settings"}},
            "source_sha256":{p:digest(root/p) for p in paths},"verified_journal_trees":trees,
            "older_verified_journal_trees":{str(Path(OLD_REPORT).parent):old_readout["source_binding"]["current"],STANDALONE_RUN:report63["source_journal_sha256"]},
            "original_canonical_records_unchanged":len(copied),"overall_arithmetic":False,"rankings":False,"paid_calls":0}
        results={"version":"s97-local-tested-model-results-v1","status":"provisional_clinically_unvalidated_internal",
            "historical_scope":{"families":16,"languages":["en","zh-Hans"],"planned_first_score_cells":320,"usable_points":293,"missing":27,
                                "category_family_counts":{"triage":5,"medication_safety":5,"clinical_reasoning":6},
                                "first_request_reserved_at":min(e["reserved_at"] for e in events.values()),
                                "last_first_pass_request_reserved_at":max(e["reserved_at"] for e in events.values()),
                                "source_metadata":deepcopy(s95["source"]),"category_policy":deepcopy(s95["policy"])},
            "proposed_scope":{"families":34,"adopted":False,"overall":None,
                "reasons":["S96 population/aggregation contract unadopted","Future settings and answer-reuse conditions unspecified",
                           "Historical scores not certified future-beta coverage","Missing, incompatible and unaudited evidence retained"],
                "completeness_is_not_a_delivery_or_spending_requirement":True},
            "models":[],"canonical_cells":copied,"preserved":deepcopy(s95["preserved"]),
            "source_limits_and_holds":deepcopy(s95["holds"]),"confirmation_exposure":deepcopy(s95["confirmation_exposure"]),
            "spending":deepcopy(s94["spending"]),"cost_note":"Historical fixed-study monitoring only, not invoices, total-project billing, future budget or authority",
            "source_sha256":{S95:digest(root/S95),S94:digest(root/S94),S96:digest(root/S96)},
            "new_overall_scores":False,"rankings":None,"rubric_dimension_grades":None,"paid_calls":0}
        for model in candidates:
            group={"candidate_model":model,"immutable_snapshot":"not_available_in_saved_records","rank":None,"judges":[]}
            for judge in judges:
                group["judges"].append({"judge":judge,"judge_immutable_snapshot":"not_available_in_saved_records","same_model":model==judge,
                    "same_provider":model.startswith("MiniMax")==judge.startswith("MiniMax"),
                    "historical_language_categories":[deepcopy(s) for s in s95["language_slices"] if s["candidate_model"]==model and s["judge"]==judge],
                    "historical_paired_bilingual_categories":[deepcopy(s) for s in s95["paired_bilingual_slices"] if s["candidate_model"]==model and s["judge"]==judge],
                    "historical_cell_counts":{l:{"planned":16,"usable":sum(c["availability"]=="usable_point" for c in copied if c["canonical"]["candidate_model"]==model and c["canonical"]["judge"]==judge and c["canonical"]["language"]==l)} for l in ("en","zh-Hans")},
                    "proposed_34_family_overall":None,"overall_status":"unavailable_unadopted_and_not_certified"})
            results["models"].append(group)
        require(proposal.preserve(root)==preservation,"Historical sources changed during export")
        return ledger,results


def render(results,language):
    zh=language=="ZH"
    lines=["# S97 已测模型结果表（内部暂定版）" if zh else "# S97 tested-model results list — internal provisional","",
        "这里展示历史16族S94/S95类别结果，不是34族新beta成绩。复制原类别均值；缺失不计零，不新增总分或排名。" if zh else
        "Historical 16-family S94/S95 category results, not a completed 34-family beta. Means are copied unchanged; no missing-as-zero, new overall or ranking.","",
        "**拟议34族总分：不可用。** 子集和规则未采用，未来条件未冻结。完整覆盖不是展示现有证据的前提，也不是补测或花费要求。" if zh else
        "**Proposed 34-family overall: unavailable.** Population/rules are unadopted and future settings unspecified. Completeness is not required to display existing evidence and is not an instruction to retest/spend.","",
        "格式：原类别均值（可用／计划题族）。EN与ZH分列；病例类别不是七个评分维度。" if zh else
        "Format: original category mean (usable/planned families). EN and ZH remain separate; categories are not seven rubric dimensions.","",
        "| 模型 | 评审 | 语言 | 分诊 | 用药安全 | 临床推理 |" if zh else "| Candidate | Judge | Language | Triage | Medication safety | Clinical reasoning |",
        "|---|---|---|---|---|---|"]
    for m in results["models"]:
        for j in m["judges"]:
            for lang in ("en","zh-Hans"):
                rows={s["category"]:s for s in j["historical_language_categories"] if s["language"]==lang}
                cols=[f"{rows[c]['available_case_mean_display'] or '—'} ({rows[c]['usable_denominator']}/{rows[c]['planned_families']})" for c in CATS]
                lines.append("| "+" | ".join([m["candidate_model"],j["judge"],lang]+cols)+" |")
    lines+=["",
        "60个语言类别块、30个双语配对块、320个原始位置及缺失原因保存在[JSON导出](../data/audit/s97_tested_models.json)。配对结果沿用S95原名单和分母，不替换缺失语言。" if zh else
        "All 60 language-category slices, 30 paired-bilingual slices, 320 original cells and missing reasons are in the [JSON export](../data/audit/s97_tested_models.json). Pairing retains S95's original sets and denominators, without language substitution.","",
        "95分若只来自1/5题族，不能当作完整类别的95分。不同模型缺失不同，不能据此直接排名。同厂商／同模型标记、暂定通过和硬失败计数保留在JSON中；没有发现硬失败不等于已证明安全。" if zh else
        "A mean of 95 from only 1/5 families is not a complete-category score. Uneven missingness prevents simple ranking. Same-provider/model flags, provisional-pass and hard-fail counts remain in JSON; absence of hard fails does not prove safety.","",
        "临床与双语审核继续后置，全部待审保留。A/B敏感性、对照与复评单列。无新调用、重新评分、总分、七维分数或发布许可。" if zh else
        "Clinical/bilingual review remains later with all holds intact. A/B sensitivity, controls and repeats stay separate. No new calls, grading, overall, dimension grades or publication authority.","",
        "[兼容性台账](../data/audit/s97_compatibility_ledger.json) · [交付与下一决策](S97_COVERAGE_HANDOFF_ZH.md)" if zh else
        "[Compatibility ledger](../data/audit/s97_compatibility_ledger.json) · [Handoff and next decision](S97_COVERAGE_HANDOFF_EN.md)"]
    return "\n".join(lines)+"\n"


def outputs(root=ROOT):
    ledger,results=generate(root)
    return {LEDGER:proposal.encoded(ledger),LIST:proposal.encoded(results),
            **{p:render(results,l) for l,p in DOCS.items()}}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group();g.add_argument("--save",action="store_true");g.add_argument("--check",action="store_true")
    args=p.parse_args();data=outputs()
    if args.save:
        require(all(not (ROOT/path).exists() for path in data),"Refusing to overwrite exports")
        for path,text in data.items():
            with (ROOT/path).open("x",encoding="utf-8") as stream:stream.write(text)
    if args.check:
        require(all((ROOT/path).read_text(encoding="utf-8")==text for path,text in data.items()),"Exports differ")
    ledger=json.loads(data[LEDGER])
    print(json.dumps({"frame_states":ledger["frame_state_counts"],"source_summary":ledger["source_summary"],
                      "future_beta_certified":0,"paid_calls":0,"exports_match":args.check},indent=2))


if __name__=="__main__":main()
