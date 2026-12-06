"""Offline continuation scope/budget proposal. No writer, approval or run mode.

Preserves all 715 accepted jobs and five terminal rejected judge jobs. A narrowly
proposed resubmission of the completed credit-depleted 402 is not an execution
decision. Dependency skips are not physical requests or zero clinical scores.
"""

import argparse
from collections import Counter, defaultdict
from copy import deepcopy
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path

from scripts import score_review_report_s78 as previous

contract, evidence = previous.contract, previous.evidence
inputs = evidence.run.old.inputs
require, sha = contract.require, contract.sha
VERSION = "s79-broad-continuation-scope-budget-proposal-v1"
PRICES = "config/broad_pricing_s79_2026-10-31.json"
FAILED_JOB = "candidate__HC-MT-MEDSAFE-021__zh-Hans__gemini-3.8-flash__initial"
TICKS = Decimal(1000000)


def amount(value):
    return str(Decimal(value).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP))


def price_check(prices, spec):
    require(prices["version"] == "s79-continuation-planning-prices-v1"
            and prices["status"] == "public_price_check_for_planning_not_dispatch_approval"
            and prices["models"] == spec["candidates"]
            and prices["m3_default_echo_monitoring_rates"] == spec["budget"]["m3_default_echo_monitoring_rates"]
            and prices["sources"] == spec["budget"]["sources"]
            and prices["currency"] == "USD" and prices["cache_discount_used"] is False
            and prices["output_includes_thinking"] is True
            and prices["account_entitlement_verified"] is False
            and prices["google_funding_restored_verified"] is False, "Rates or planning-only scope changed")
    evidence.run.old.stamp(prices["verified_at"])


def partition(report, cells, schedule, *, resubmit_402):
    """Optimistic dependency projection only, not a runnable continuation core."""
    require(type(resubmit_402) is bool, "Explicit 402 proposal choice required")
    require(len(schedule) == 1116 and len(cells) == 216, "Broad denominators changed")
    seen = set()
    for row in schedule:
        require(row["id"] not in seen and set(row["dependencies"]) <= seen,
                "Duplicate or forward dependency")
        seen.add(row["id"])
    physical = report["physical_attempt_accounting"]
    require(len(physical) == report["cumulative_attempts"] == 722
            and report["logical_outcomes"] == {"accepted": 715, "rejected": 6}
            and report["unreached_jobs"] == 395 and report["retry_pending_jobs"] == 0
            and not report["in_flight"] and report["terminal"] == "unknown_delivery_or_cost"
            and not report["closed_lanes"] and not report["closed_providers"], "Exact closed S74 prefix required")
    last = {}
    for sequence, attempt in enumerate(physical, 1):
        require(attempt["sequence"] == sequence and attempt["job_id"] in seen, "Attempt sequence or ID changed")
        require(attempt["job_id"] not in last or not last[attempt["job_id"]]["accepted"],
                "Previously accepted job was requested again")
        last[attempt["job_id"]] = attempt
    accepted = {key for key, a in last.items() if a["accepted"]}
    rejected = {key for key, a in last.items() if not a["accepted"]}
    require(len(accepted) == 715 and len(rejected) == 6 and len(last) == 721
            and physical[-1]["job_id"] == FAILED_JOB and physical[-1]["http_status"] == 402
            and physical[-1]["accounting"]["status"] == "unknown", "Unexpected acceptance or stop disposition")
    failed_judges = rejected-{FAILED_JOB}
    require(len(failed_judges) == 5 and all(key.startswith("judge_first__") for key in failed_judges)
            and Counter((last[key]["category"], last[key]["http_status"]) for key in failed_judges) ==
            {("http_status", 400): 1, ("response_validation", 200): 4}, "Keep the five historical judge rejections")
    require(Counter(last[key]["job_id"].split("__")[0] for key in accepted) ==
            {"candidate": 336, "judge_first": 331, "control_first": 48}, "Preserved bank changed")
    indexed = {r["id"]: (i, r) for i, r in enumerate(schedule)}
    assumed_accepted, planned, skipped = set(accepted), [], []

    def add(row, reason):
        require(row["id"] not in accepted and all(d in assumed_accepted for d in row["dependencies"]),
                "Never repeat a successful job or bypass a dependency")
        model = cells[row["cell_id"]]["candidate"] if row["kind"] == "candidate" else {
            "provider": "gemini", "model": "gemini-3.8-flash"}
        planned.append({**deepcopy(row), "source_schedule_index": indexed[row["id"]][0],
                        **model, "reason": reason})
        assumed_accepted.add(row["id"])

    if resubmit_402:
        add(indexed[FAILED_JOB][1], "proposed_single_credit_402_resubmission_after_funding_confirmation")
    for row in schedule:
        if row["id"] in last:
            continue
        missing = [d for d in row["dependencies"] if d not in assumed_accepted]
        if missing:
            skipped.append({"job_id": row["id"], "missing_dependencies": missing,
                            "reason": "dependency_missing_no_dispatch_no_score"})
        else:
            add(row, "previously_unreached")
    first = [cid for cid in cells if all(inputs.job_id("judge_first", cid, s) in assumed_accepted for s in previous.STAGES)]
    repeat = [cid for cid, c in cells.items() if c["repeated"] and all(inputs.job_id(k, cid, s) in assumed_accepted
               for k in ("judge_first", "judge_repeat") for s in previous.STAGES)]
    require(len(planned)+len(skipped) == 395+int(resubmit_402), "Physical/logical reconciliation failed")
    return {"resubmit_credit_failed_request": resubmit_402,
        "preserved_accepted_jobs": sorted(accepted), "historical_rejected_jobs_not_resubmitted": sorted(rejected-({FAILED_JOB} if resubmit_402 else set())),
        "planned_requests": planned, "dependency_skips": skipped,
        "new_requests_if_no_new_failure": len(planned), "new_requests_by_kind": dict(sorted(Counter(r["kind"] for r in planned).items())),
        "cumulative_requests_if_no_new_failure": 722+len(planned),
        "unused_slots_after_no_new_failure": 1116-722-len(planned),
        "optimistic_coverage_not_guaranteed": {"complete_first_scores": len(first), "planned_first_scores": 216,
            "complete_repeat_pairs": len(repeat), "planned_repeat_pairs": 72,
            "accepted_controls": sum(k.startswith("control_") for k in assumed_accepted), "planned_controls": 108,
            "missing_first_cells": [cid for cid in cells if cid not in first]},
        "projection_assumes_all_planned_calls_accepted": True, "scores_computed": 0}


def budgets(report, jobs, spec, prices):
    price_check(prices, spec)
    rates = {m["model"]: m for m in prices["models"]}
    counts = Counter(("candidate" if r["kind"] == "candidate" else "control" if r["kind"].startswith("control")
                      else "judge", r["model"]) for r in jobs)
    historical = defaultdict(list)
    for attempt in report["physical_attempt_accounting"]:
        if not attempt["accepted"]:
            continue
        kind = attempt["job_id"].split("__")[0]
        group = "candidate" if kind == "candidate" else "control" if kind.startswith("control") else "judge"
        require(attempt["accounting"]["status"] == "token_estimate_only"
                and type(attempt["accounting"]["undiscounted_token_estimate_microusd"]) is int
                and attempt["accounting"]["undiscounted_token_estimate_microusd"] >= 0, "Unknown accepted charge cannot be averaged as zero")
        historical[group, attempt["model"]].append(attempt["accounting"]["undiscounted_token_estimate_microusd"])
    observed = []
    for (kind, model), count in sorted(counts.items()):
        sample = historical[kind, model]
        require(bool(sample), "No matched historical usage sample")
        cost = Decimal(sum(sample))/len(sample)/TICKS*count
        observed.append({"kind": kind, "model": model, "remaining_requests": count,
            "historical_accepted_sample": len(sample), "incremental_estimate_usd": amount(cost),
            "repeat_usage_is_extrapolated_from_first_pass": kind != "candidate"})
    scenarios = {}
    for name, scenario in spec["budget"]["scenarios"].items():
        lines, conservative = {}, Decimal(0)
        for (kind, model), count in sorted(counts.items()):
            rate = rates[model]
            if kind == "candidate":
                input_tokens = scenario["candidate_input"]
                index = next(i for i, m in enumerate(spec["candidates"]) if m["model"] == model)
                output_tokens = scenario["candidate_output"][index]
            else:
                input_tokens, output_tokens = scenario["judge_input"], scenario["judge_output"]
            def price(r):
                return Decimal(count)*(Decimal(input_tokens)*Decimal(r["input_per_million"])
                    + Decimal(output_tokens)*Decimal(r["output_per_million"]))/TICKS
            lines[kind+":"+model] = price(rate)
            conservative += price(prices["m3_default_echo_monitoring_rates"] if model == "MiniMax-M3" else rate)
        scenarios[name] = {"incremental_standard_usd": amount(sum(lines.values())),
            "incremental_m3_priority_monitoring_usd": amount(conservative),
            "line_items_standard_usd": {k: amount(v) for k, v in lines.items()},
            "token_assumptions": deepcopy(scenario)}
    known, existing_reserve = Decimal(report["known_estimated_usd"]), Decimal(report["unknown_charge_reserve_usd"])
    require(known == Decimal("6.112859") and existing_reserve == 2
            and Decimal(report["monitoring_usd"]) == known+existing_reserve
            and report["unknown_cost_attempts"] == 3, "Source costs changed")
    reserve = Decimal("1.00")
    starting = known+existing_reserve+reserve
    for row in scenarios.values():
        row["projected_cumulative_monitoring_usd"] = amount(starting+Decimal(row["incremental_m3_priority_monitoring_usd"]))
        row["would_exceed_35_before_completing_envelope"] = Decimal(row["projected_cumulative_monitoring_usd"]) > 35
    return {"currency": "USD", "source_known_estimate_usd": str(known),
        "source_unknown_charge_reserve_usd": amount(existing_reserve), "source_monitoring_usd": amount(known+existing_reserve),
        "proposed_additional_reserve_for_historical_402_usd": amount(reserve),
        "proposed_starting_monitoring_usd": amount(starting), "proposed_monitored_headroom_usd": amount(35-starting),
        "stop_threshold_usd": "35.00", "threshold_is_cumulative_not_incremental": True,
        "source_unknown_cost_attempts": 3, "unknown_charges_resolved": False,
        "reserve_is_not_actual_charge_or_verified_bound": True,
        "observed_mean_projection": {"line_items": observed,
            "incremental_estimate_usd": amount(sum(Decimal(r["incremental_estimate_usd"]) for r in observed)),
            "not_a_confidence_interval_or_completion_guarantee": True},
        "scenario_projections": scenarios, "retry_costs_excluded": True,
        "hard_ceiling": False, "possible_last_request_overrun": True, "provider_invoice_verified": False}


def build(report, cells, rows, spec, prices):
    options = {"leave_402_missing": partition(report, cells, rows, resubmit_402=False),
               "single_402_resubmission": partition(report, cells, rows, resubmit_402=True)}
    recommended = options["single_402_resubmission"]
    require(recommended["new_requests_if_no_new_failure"] == 394
            and len(recommended["dependency_skips"]) == 2
            and recommended["optimistic_coverage_not_guaranteed"]["complete_first_scores"] == 211
            and recommended["optimistic_coverage_not_guaranteed"]["complete_repeat_pairs"] == 70,
            "Continuation scope changed; reassess explicitly")
    return {"version": VERSION, "status": "offline_proposal_not_executable_or_approved",
        "recommended_option": "single_402_resubmission", "options": options,
        "budget": budgets(report, recommended["planned_requests"], spec, prices),
        "original_request_limit": 1116, "proposed_request_limit": 1116,
        "proposed_maximum_new_requests": 394, "retry_buffer_requests": 0,
        "existing_503_retry_policy_subject_to_remaining_total_slots": True,
        "automatic_402_retries_proposed": False, "one_explicit_402_resubmission_proposed": True,
        "repeat_400_or_validation_rejections_proposed": False,
        "inherit_503_400_unknown_counters_and_invalid_lane_counters": True,
        "new_402_or_other_unknown_cost_or_delivery": "stop_not_automatic_retry",
        "existing_single_in_flight_and_lane_circuit_breakers_preserved": True,
        "fresh_google_funding_confirmation_required": True, "fresh_price_and_scope_check_required": True,
        "fresh_paid_approval_required": True, "runner_implemented": False,
        "model_calls_created": 0, "paid_continuation_authorized": False,
        "historical_scores_changed": 0, "clinical_holds_released": 0,
        "inherited_clinical_language_holds": 348, "s77_adopted": False,
        "new_case_families": 0, "calibration_complete": False, "score_fitting": False}


def audit(root):
    root = Path(root).resolve()
    files = (PRICES, "scripts/broad_continuation_plan_s79.py", "tests/test_broad_continuation_plan_s79.py")
    before = {p: contract.file_digest(root/p) for p in files}
    source = previous.audit(root)
    saved = contract.read(root, "data/audit/s78_score_review_report_readiness.json")
    require(saved["full_report_sha256"] == sha(source), "S78 closed source changed")
    directory = root/previous.DIRECTORY
    report = contract.read(directory, "report.json")
    require(sha(report) == source["source_report_sha256"], "Report changed after raw replay")
    spec, catalog, _, records, _ = inputs.load(root)
    cells, rows = inputs.schedule(spec, catalog, records)
    prices = contract.read(root, PRICES)
    proposal = build(report, cells, rows, spec, prices)
    event = directory/"events/0564"
    metadata = contract.read(event, "transport/0001.capture.json")
    require(all(metadata[k] == v for k, v in {"status": 402, "body_eof": True,
        "delivery": "response_received", "category": "http_status", "bytes_saved": 289}.items()),
        "Only the complete historical credit 402 is eligible for this proposal")
    raw = contract.read(event, "transport/0001.raw.bin")
    require(isinstance(raw, list) and len(raw) == 1 and raw[0]["error"]["code"] == 402
            and raw[0]["error"]["status"] == "RESOURCE_EXHAUSTED"
            and "prepayment credits are depleted" in raw[0]["error"]["message"], "Credit failure not confirmed")
    engine = evidence.run.old.engine.Engine(root)
    row = next(r for r in rows if r["id"] == FAILED_JOB)
    payload = engine.context(row)["payload"]
    require(payload == contract.read(event, "payload.json") == contract.read(event, "transport/0001.payload.json"),
            "Proposed credit-failed request differs from its frozen payload")
    source_paths = [root/evidence.run.recovery.previous.prior.SOURCE,
                    root/evidence.run.recovery.previous.SOURCE, directory]
    require(source["source_trees"] == {p.name: evidence.tree_hash(root, p) for p in source_paths},
            "Source changed during planning")
    require(before == {p: contract.file_digest(root/p) for p in files}, "Planning inputs changed")
    proposal.update(source_protocol_sha256=source["source_protocol_sha256"],
        source_report_sha256=source["source_report_sha256"], source_trees=source["source_trees"],
        raw_report_replayed=True, frozen_files_verified=source["frozen_files_verified"],
        source_journals_unchanged=True, input_file_sha256=before, price_evidence=prices,
        credit_failed_payload_sha256=sha(payload), credit_failure_response_complete=True,
        historical_402_charge_still_unknown=True)
    return proposal


def summary(value):
    value = deepcopy(value)
    for option in value["options"].values():
        option["planned_requests_sha256"] = sha(option.pop("planned_requests"))
        option["preserved_accepted_count"] = len(option["preserved_accepted_jobs"])
        option["preserved_accepted_jobs_sha256"] = sha(option.pop("preserved_accepted_jobs"))
    return value


def manifest(value):
    option = value["options"][value["recommended_option"]]
    return {"version": VERSION, "status": value["status"],
        "source_protocol_sha256": value["source_protocol_sha256"],
        "source_report_sha256": value["source_report_sha256"],
        "recommended_option": value["recommended_option"],
        "ordered_proposed_job_ids": [r["id"] for r in option["planned_requests"]],
        "planned_requests_sha256": sha(option["planned_requests"]),
        "preserved_accepted_jobs_sha256": sha(option["preserved_accepted_jobs"]),
        "preserved_accepted_jobs": len(option["preserved_accepted_jobs"]),
        "dependency_skips": deepcopy(option["dependency_skips"]),
        "historical_rejected_jobs_not_resubmitted": option["historical_rejected_jobs_not_resubmitted"],
        "new_request_limit_proposed": 394, "cumulative_request_limit_proposed": 1116,
        "paid_continuation_authorized": False, "runner_implemented": False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--summary", action="store_true")
    args = p.parse_args()
    value = audit(Path(__file__).resolve().parents[1])
    print(json.dumps(summary(value) if args.summary else value, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
