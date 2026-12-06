"""Offline integrity, missingness, rejection and remaining-only census tests."""
from copy import deepcopy
from decimal import Decimal
import json
from pathlib import Path
import socket
import unittest
from unittest.mock import patch

from scripts import broad_partial_s89 as s

ROOT = Path(__file__).resolve().parents[1]


class PureReadoutTests(unittest.TestCase):
    def test_network_credentials_and_writer_denied(self):
        with s.offline_only():
            for fn, args in ((socket.socket, ()), (socket.create_connection, (("example.com", 443),)),
                    (s.run.prior.read_setting, ()), (s.run.prior.tls, ()), (s.run.Session, ())):
                with self.assertRaisesRegex(AssertionError, "offline only"): fn(*args)

    def test_missing_is_not_zero(self):
        p = s.profile([{"score": None}, {"score": {"point_score": 80}}, {"score": {"point_score": None}}])
        self.assertEqual((p["planned"], p["complete"], p["numeric"], p["missing"], p["interval_only"]), (3, 2, 1, 1, 1))
        self.assertEqual(p["minimum"], 80)
        self.assertIsNone(p["headline_mean"])

    def test_empty_profile_is_not_perfect(self):
        p = s.profile([{"score": None}])
        self.assertEqual(p["perfect"], 0)
        self.assertIsNone(p["maximum"])

    def test_invalid_score_rejected(self):
        for score in (-1, 101, True, float("nan")):
            with self.assertRaises(ValueError): s.profile([{"score": {"point_score": score}}])

    def test_remaining_only_skips_uncertain_rejected_and_transitive(self):
        bundle = s.run.package.load(ROOT)
        def row(rid, deps=()):
            return {"id": rid, "dependencies": list(deps), "kind": "candidate", "model": "gemini-3.5-flash-lite"}
        rows = [row("accepted"), row("rejected"), row("uncertain"), row("new", ["accepted"]),
                row("blocked_r", ["rejected"]), row("blocked_u", ["uncertain"]),
                row("blocked_child", ["blocked_r"]), row("independent")]
        outcomes = {"accepted": {"status": "accepted"}, "rejected": {"status": "rejected"}}
        old = deepcopy((rows, outcomes))
        p = s.remaining_plan(rows, outcomes, "uncertain", bundle, "20.040325")
        self.assertEqual(p["remaining_job_ids_in_original_order"], ["new", "independent"])
        self.assertEqual(len(p["dependency_skips"]), 3)
        self.assertEqual(p["monitored_headroom_usd"], "14.959675")
        self.assertEqual(old, (rows, outcomes))
        self.assertFalse(p["live_authorized"])

    def test_missing_or_already_settled_pending_refused(self):
        for pending in ("absent", "done"):
            with self.assertRaises(ValueError):
                s.remaining_plan([{"id": "done"}], {"done": {"status": "accepted"}}, pending, {}, "0")

    def test_forward_dependency_refused(self):
        with self.assertRaisesRegex(ValueError, "Forward"):
            s.remaining_plan([{"id": "p", "dependencies": ["later"]}, {"id": "later", "dependencies": []}], {}, "p", {}, "0")

    def test_changed_journal_fails_before_historical_work(self):
        with patch.object(s, "binding", return_value={"journal_tree_sha256": "changed"}), patch.object(s.history, "audit") as past:
            with self.assertRaisesRegex(ValueError, "journal changed"): s.audit(ROOT)
            past.assert_not_called()

    def test_complete_report_rejected_as_partial(self):
        with self.assertRaises(ValueError): s.describe(ROOT, {"report": {}, "report_verified": True}, None)


class SavedPartialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.value = s.audit(ROOT)

    def test_exact_settlement_and_preservation(self):
        v = self.value
        self.assertEqual(v["counts"]["reserved"], 470)
        self.assertEqual(v["counts"]["settled"], 469)
        self.assertEqual(v["counts"]["accepted"], 457)
        self.assertEqual(v["counts"]["rejected"], 12)
        self.assertFalse(v["report_verified"])
        self.assertEqual(v["verification"]["before_after_binding"]["journal_tree_sha256"], s.TREE)
        self.assertTrue(v["verification"]["journal_and_consent_unchanged"])
        self.assertEqual(v["verification"]["frozen_files_verified"], 421)

    def test_cost_and_uncertain_reserve(self):
        p = self.value["spending"]
        self.assertEqual(p["known_cumulative_estimated_usd"], "15.040325")
        self.assertEqual(p["known_new_estimated_usd"], "4.770412")
        self.assertEqual(p["settled_monitoring_usd"], "19.040325")
        self.assertEqual(p["conservative_monitoring_usd"], "20.040325")
        self.assertEqual(p["total_reserves_usd"], "5")
        self.assertFalse(p["provider_bill_verified"])

    def test_all_planned_cells_remain(self):
        self.assertEqual(len(self.value["candidate_cells"]), 160)
        self.assertEqual(self.value["counts"]["candidate_complete"], 70)
        self.assertEqual(self.value["counts"]["candidate_initial_only"], 10)
        self.assertEqual(self.value["counts"]["candidate_unreached"], 80)
        self.assertEqual(len(self.value["score_records"]), 400)

    def test_judges_separate_and_missing_retained(self):
        profiles = self.value["judge_profiles"]
        for judge, n in zip(s.JUDGES, (70, 59)):
            p = profiles[judge]["all_planned"]
            self.assertEqual((p["planned"], p["complete"], p["missing"]), (160, n, 160 - n))
            self.assertIsNone(p["headline_mean"])
        self.assertEqual(len(self.value["matched_judges"]), 59)

    def test_confirmations_repeats_and_B_unreached(self):
        for judge in s.JUDGES:
            self.assertEqual(self.value["judge_profiles"][judge]["splits"]["confirmation"]["complete"], 0)
            self.assertEqual(self.value["repeats"]["complete_per_judge"][judge], 0)
        self.assertEqual(self.value["sensitivity_B"]["accepted"], 0)

    def test_controls_not_claimed_complete(self):
        for judge in s.JUDGES:
            rows = [r for r in self.value["controls"] if r["judge"] == judge and r["kind"] == "control_first"]
            self.assertEqual(len(rows), 32)
            self.assertEqual(sum(r["status"] == "accepted" for r in rows), 10)
        self.assertFalse(self.value["control_hypotheses_clinically_adjudicated"])

    def test_rejection_causes_no_repair(self):
        v = self.value
        self.assertEqual(v["rejection_first_failure_counts"], {"required_evidence_missing_or_invalid": 1,
            "unknown_or_malformed_reference": 10, "criterion_identity_or_status": 1})
        for r in v["rejections"]:
            self.assertEqual(r["http_status"], 200)
            self.assertEqual(r["judge"], "MiniMax-M3")
            self.assertIsNone(r["numeric_score"])
            self.assertFalse(r["repair_or_rejudge"])
        one = next(r for r in v["rejections"] if r["event"] == 16)
        self.assertTrue(any(i["issue"] == "required_reference_null" for i in one["observed_structural_issues"]))
        other = next(r for r in v["rejections"] if r["event"] == 238)
        self.assertTrue(any(i["issue"] == "missing_requirement_index" for i in other["observed_structural_issues"]))

    def test_remaining_scope_is_762_not_a_retry(self):
        p = self.value["remaining_only_proposal"]
        self.assertEqual(p["maximum_new_requests"], 762)
        self.assertEqual(p["maximum_cumulative_requests"], 2348)
        self.assertEqual(len(p["dependency_skips"]), 4)
        self.assertEqual(p["by_kind"], {"candidate": 170, "judge_first": 340, "control_first": 44,
            "judge_repeat": 156, "control_repeat": 32, "sensitivity_B": 20})
        self.assertNotIn(self.value["pending_request"]["id"], p["remaining_job_ids_in_original_order"])
        self.assertTrue(all(r["job_id"] not in p["remaining_job_ids_in_original_order"] for r in self.value["rejections"]))

    def test_remaining_prices_rebased_not_budget_reset(self):
        p = self.value["remaining_only_proposal"]
        for v in p["scenarios_at_old_rates"].values():
            self.assertEqual(Decimal(v["cumulative_monitored_scenario_usd"]), Decimal("20.040325") + Decimal(v["incremental_estimated_usd"]))
        self.assertFalse(p["paid_writer_implemented"])
        self.assertFalse(p["live_authorized"])

    def test_no_new_authority_or_clinical_claim(self):
        v = self.value
        self.assertFalse(v["calibration_complete"])
        self.assertFalse(v["clinical_validation"])
        self.assertEqual(v["holds"]["released"], 0)
        self.assertEqual(v["holds"]["historical_instances"], 348)
        self.assertEqual(v["new_model_calls"], 0)

    def test_export_has_no_response_text_or_private_reasoning(self):
        forbidden = {"rationale", "response_evidence", "reasoning_content", "transcript", "payload", "authorization_evidence", "credential"}
        def walk(value):
            if isinstance(value, dict):
                self.assertFalse(forbidden & value.keys())
                for v in value.values(): walk(v)
            elif isinstance(value, (tuple, list)):
                for v in value: walk(v)
        walk(self.value)
        self.assertEqual(json.loads(json.dumps(self.value))["counts"], self.value["counts"])


if __name__ == "__main__": unittest.main()
