from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts import broad_continuation_plan_s79 as plan

ROOT = Path(__file__).resolve().parents[1]


def fixture():
    """Public schedule and failure IDs, fabricated token costs; not a live replay."""
    spec, cat, _, records, _ = plan.inputs.load(ROOT)
    cells, rows = plan.inputs.schedule(spec, cat, records)
    prior = plan.contract.read(ROOT, "data/audit/s75_broad_partial_readout.json")
    bad = {a["job_id"]: a for a in prior["rejected_attempts"] if a["http_status"] != 503}
    transient = next(a for a in prior["rejected_attempts"] if a["http_status"] == 503)
    physical = []
    for row in rows:
        candidate = cells[row["cell_id"]]["candidate"] if row["kind"] == "candidate" else spec["judge"]
        accounting = {"status": "token_estimate_only", "undiscounted_token_estimate_microusd": 10000}
        entry = {"sequence": len(physical)+1, "job_id": row["id"], "accepted": row["id"] not in bad,
            "category": "accepted", "http_status": 200, "accounting": accounting,
            "provider": candidate["provider"], "model": candidate["model"]}
        if row["id"] == transient["job_id"]:
            physical.append({**deepcopy(entry), "accepted": False, "category": "http_status", "http_status": 503,
                             "accounting": {"status": "unknown", "undiscounted_token_estimate_microusd": None}})
            entry["sequence"] += 1
        if row["id"] in bad:
            entry.update(category=bad[row["id"]]["category"], http_status=bad[row["id"]]["http_status"])
            if entry["http_status"] in {400, 402}:
                entry["accounting"] = {"status": "unknown", "undiscounted_token_estimate_microusd": None}
        physical.append(entry)
        if row["id"] == plan.FAILED_JOB:
            break
    report = {"physical_attempt_accounting": physical, "cumulative_attempts": 722,
        "logical_outcomes": {"accepted": 715, "rejected": 6}, "unreached_jobs": 395,
        "retry_pending_jobs": 0, "in_flight": False, "terminal": "unknown_delivery_or_cost",
        "closed_lanes": [], "closed_providers": [], "known_estimated_usd": "6.112859",
        "unknown_charge_reserve_usd": "2.00", "monitoring_usd": "8.112859", "unknown_cost_attempts": 3}
    return report, cells, rows, spec, plan.contract.read(ROOT, plan.PRICES)


class ContinuationPlanningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.base = fixture()

    def setUp(self): self.report, self.cells, self.rows, self.spec, self.prices = deepcopy(self.base)

    def build(self): return plan.build(self.report, self.cells, self.rows, self.spec, self.prices)

    def test_logical_jobs_are_not_identical_to_new_physical_calls(self):
        value = self.build()["options"]["single_402_resubmission"]
        self.assertEqual(value["new_requests_if_no_new_failure"], 395-2+1)
        self.assertEqual(value["cumulative_requests_if_no_new_failure"], 1116)
        self.assertEqual(value["unused_slots_after_no_new_failure"], 0)
        self.assertEqual(value["new_requests_by_kind"], {"candidate": 96, "judge_first": 96,
            "judge_repeat": 142, "control_first": 24, "control_repeat": 36})

    def test_all_successes_reused_and_never_re_requested(self):
        value = self.build()["options"]["single_402_resubmission"]
        self.assertEqual(len(value["preserved_accepted_jobs"]), 715)
        self.assertFalse(set(value["preserved_accepted_jobs"]) & {r["id"] for r in value["planned_requests"]})
        self.assertEqual(value["planned_requests"][0]["id"], plan.FAILED_JOB)
        self.assertEqual(len({r["id"] for r in value["planned_requests"]}), 394)

    def test_only_two_unavailable_repeats_skip_and_five_judges_stay_missing(self):
        value = self.build()["options"]["single_402_resubmission"]
        self.assertEqual(len(value["historical_rejected_jobs_not_resubmitted"]), 5)
        self.assertEqual(len(value["dependency_skips"]), 2)
        self.assertTrue(all("HC-MT-REASON-020" in r["job_id"] and r["job_id"].startswith("judge_repeat__")
                            for r in value["dependency_skips"]))
        self.assertEqual(value["optimistic_coverage_not_guaranteed"]["complete_first_scores"], 211)
        self.assertEqual(value["optimistic_coverage_not_guaranteed"]["complete_repeat_pairs"], 70)
        self.assertEqual(value["optimistic_coverage_not_guaranteed"]["accepted_controls"], 108)

    def test_remainder_keeps_original_order_and_dependency_chain(self):
        v = self.build()["options"]["single_402_resubmission"]
        available = set(v["preserved_accepted_jobs"])
        positions = []
        for row in v["planned_requests"]:
            self.assertTrue(set(row["dependencies"]) <= available)
            available.add(row["id"])
            positions.append(row["source_schedule_index"])
        self.assertEqual(positions, sorted(positions))

    def test_four_models_remain_balanced_and_no_grok_calls(self):
        jobs = self.build()["options"]["single_402_resubmission"]["planned_requests"]
        self.assertEqual(Counter(r["model"] for r in jobs if r["kind"] == "candidate"),
                         {m["model"]: 24 for m in self.spec["candidates"]})
        self.assertTrue(all(r["model"] == "gemini-3.8-flash" for r in jobs if r["kind"] != "candidate"))
        self.assertNotIn("grok", {r["provider"] for r in jobs})

    def test_leave_credit_failed_cell_missing_alternative(self):
        v = self.build()["options"]["leave_402_missing"]
        self.assertEqual(v["new_requests_if_no_new_failure"], 390)
        self.assertEqual(v["unused_slots_after_no_new_failure"], 4)
        self.assertEqual(len(v["dependency_skips"]), 5)
        self.assertEqual(v["optimistic_coverage_not_guaranteed"]["complete_first_scores"], 210)

    def test_unknown_402_is_reserved_not_assumed_free(self):
        budget = self.build()["budget"]
        self.assertEqual(budget["source_monitoring_usd"], "8.112859")
        self.assertEqual(budget["proposed_additional_reserve_for_historical_402_usd"], "1.000000")
        self.assertEqual(budget["proposed_starting_monitoring_usd"], "9.112859")
        self.assertEqual(budget["proposed_monitored_headroom_usd"], "25.887141")
        self.assertFalse(budget["unknown_charges_resolved"])
        self.assertFalse(budget["hard_ceiling"])

    def test_cost_scenarios_include_thinking_and_m3_monitoring_uplift(self):
        b = self.build()["budget"]
        self.assertEqual(b["observed_mean_projection"]["incremental_estimate_usd"], "3.940000")
        self.assertEqual(b["scenario_projections"]["central"]["incremental_m3_priority_monitoring_usd"], "5.298750")
        self.assertEqual(b["scenario_projections"]["high_usage"]["incremental_m3_priority_monitoring_usd"], "11.152800")
        self.assertTrue(b["scenario_projections"]["conditional_full_token_envelope"]["would_exceed_35_before_completing_envelope"])
        self.assertTrue(b["retry_costs_excluded"])

    def test_rate_change_funding_claim_or_free_discount_refused(self):
        mutations = [lambda p: p["models"][0].update(input_per_million="0"),
            lambda p: p.update(google_funding_restored_verified=True), lambda p: p.update(cache_discount_used=True),
            lambda p: p.update(output_includes_thinking=False)]
        for mutate in mutations:
            self.prices = deepcopy(self.base[4]); mutate(self.prices)
            with self.assertRaises(ValueError): self.build()

    def test_unknown_accepted_cost_cannot_enter_mean_as_zero(self):
        self.report["physical_attempt_accounting"][0]["accounting"]["status"] = "unknown"
        with self.assertRaises(ValueError): self.build()

    def test_changed_prefix_or_in_flight_is_not_a_plan_source(self):
        for key, val in (("in_flight", True), ("terminal", None), ("unreached_jobs", 394),
                         ("cumulative_attempts", 721), ("closed_lanes", ["judge"])):
            self.report = deepcopy(self.base[0]); self.report[key] = val
            with self.assertRaises(ValueError): self.build()

    def test_wrong_failure_cannot_be_the_special_resubmission(self):
        self.report["physical_attempt_accounting"][-1]["http_status"] = 403
        with self.assertRaises(ValueError): self.build()

    def test_duplicate_job_forward_dependency_and_successful_retry_refused(self):
        self.rows[1] = deepcopy(self.rows[0])
        with self.assertRaises(ValueError): self.build()
        self.rows = deepcopy(self.base[2]); self.rows[0]["dependencies"] = [self.rows[-1]["id"]]
        with self.assertRaises(ValueError): self.build()
        self.rows = deepcopy(self.base[2])
        self.report["physical_attempt_accounting"][1]["job_id"] = self.report["physical_attempt_accounting"][0]["job_id"]
        with self.assertRaises(ValueError): self.build()

    def test_plan_is_nonmutating_and_cannot_authorize_or_claim_completion(self):
        before = deepcopy((self.report, self.cells, self.rows, self.spec, self.prices))
        value = self.build()
        self.assertEqual((self.report, self.cells, self.rows, self.spec, self.prices), before)
        self.assertEqual(value["model_calls_created"], 0)
        self.assertFalse(value["runner_implemented"])
        self.assertFalse(value["paid_continuation_authorized"])
        self.assertFalse(value["calibration_complete"])
        self.assertEqual(value["proposed_request_limit"], value["original_request_limit"])
        self.assertEqual(value["clinical_holds_released"], 0)
        self.assertTrue(value["inherit_503_400_unknown_counters_and_invalid_lane_counters"])

    def test_summary_keeps_denominators_and_bound_manifest(self):
        value = self.build()
        condensed = plan.summary(value)
        v = value["options"]["single_402_resubmission"]
        s = condensed["options"]["single_402_resubmission"]
        self.assertEqual(s["planned_requests_sha256"], plan.sha(v["planned_requests"]))
        self.assertEqual(s["preserved_accepted_count"], 715)
        self.assertNotIn("planned_requests", s)
        self.assertEqual(s["new_requests_if_no_new_failure"], 394)


class LocalPlanningReplayTests(unittest.TestCase):
    @unittest.skipUnless((ROOT/plan.previous.DIRECTORY/"report.json").exists(), "Private local source not distributed")
    def test_raw_replay_and_saved_proposal_with_network_keys_writers_blocked(self):
        with patch.object(plan.evidence.run.old.prior, "tls", side_effect=AssertionError("No network")), \
                patch.object(plan.evidence.run.old.prior, "read_setting", side_effect=AssertionError("No credentials")), \
                patch.object(plan.evidence.run, "Session", side_effect=AssertionError("No writer")), \
                patch("socket.socket", side_effect=AssertionError("No sockets")):
            value = plan.audit(ROOT)
        self.assertTrue(value["raw_report_replayed"])
        self.assertTrue(value["credit_failure_response_complete"])
        self.assertEqual(value["frozen_files_verified"], 366)
        self.assertEqual(value["budget"]["observed_mean_projection"]["incremental_estimate_usd"], "4.173899")
        saved = plan.contract.read(ROOT, "data/audit/s79_broad_continuation_plan.json")
        self.assertEqual(plan.summary(value), saved)
        manifest = plan.contract.read(ROOT, "work/s79-plan/continuation_manifest.json")
        self.assertEqual(manifest, plan.manifest(value))


if __name__ == "__main__":
    unittest.main()
