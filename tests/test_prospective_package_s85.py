"""Offline-only S85 checks. No credentials, model requests or clinical claims."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts import prospective_package_s85 as s
from tests.test_evidence_refs_s65 import fixture

ROOT = Path(__file__).resolve().parents[1]


class ProspectivePackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = s.load(ROOT)
        cls.cells, cls.rows = s.schedule(cls.b)
        cls.answers = {"initial": "OFFLINE initial fixture.", "update": "OFFLINE updated fixture."}

    def test_exact_request_matrix_and_dependencies(self):
        self.assertEqual(len(self.cells), 160)
        self.assertEqual(len(self.rows), 1236)
        self.assertEqual(dict(s.Counter(r["kind"] for r in self.rows)), s.EXPECTED)
        seen = set()
        for r in self.rows:
            self.assertNotIn(r["id"], seen)
            self.assertLessEqual(set(r["dependencies"]), seen)
            seen.add(r["id"])

    def test_equal_model_and_judge_counts(self):
        candidates = s.Counter(r["model"] for r in self.rows if r["kind"] == "candidate")
        judges = s.Counter(r["model"] for r in self.rows if r["kind"] != "candidate")
        self.assertEqual(set(candidates.values()), {64})
        self.assertEqual(set(judges.values()), {458})

    def test_split_rejects_old_exposed_case(self):
        split = deepcopy(self.b["split"])
        split["confirmation_family_ids"][0], split["development_family_ids"][0] = (
            split["development_family_ids"][0], split["confirmation_family_ids"][0])
        with self.assertRaisesRegex(ValueError, "exposed"):
            s.check_split(split, self.b["catalog"], self.b["plan"]["legacy_selection"])

    def test_split_rejects_stale_hash(self):
        split = deepcopy(self.b["split"])
        split["confirmation_case_hashes"]["HC-MT-MEDSAFE-024"]["en"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "hash"):
            s.check_split(split, self.b["catalog"], self.b["plan"]["legacy_selection"])

    def test_confirmation_controls_excluded(self):
        for r in self.b["records"].values():
            self.assertNotIn(r["family_id"], self.b["split"]["confirmation_family_ids"])
        self.assertEqual(self.b["split"]["related_extension"]["count_as_new_distinct_family"], False)

    def test_provenance_complete_but_not_clinical_validation(self):
        self.assertEqual(self.b["new_requirement_positions"], 28)
        data = s.read(ROOT, self.b["plan"]["provenance"])
        data["records"][0]["requirement_support"].pop()
        with self.assertRaisesRegex(ValueError, "mapping"):
            s.check_provenance(data, s.read(ROOT, self.b["plan"]["new_cases"]), self.b["split"])

    def test_private_record_flag_rejected(self):
        data = s.read(ROOT, self.b["plan"]["provenance"])
        data["records"][0]["privacy_check"]["private_records_used"] = True
        with self.assertRaisesRegex(ValueError, "Private"):
            s.check_provenance(data, s.read(ROOT, self.b["plan"]["new_cases"]), self.b["split"])

    def test_a_b_only_one_scope_difference(self):
        a = s.read(ROOT, self.b["plan"]["anchor_A"])
        self.assertEqual(s.changed_positions(a, self.b["alternative_B"]), {("HC-MT-TRIAGE-025", "update", 4)})

    def test_candidate_has_no_future_or_answer_labels(self):
        for row in (r for r in self.rows if r["kind"] == "candidate"):
            c = s.context(ROOT, self.b, self.cells, row, self.answers)
            text = json.dumps(c["payload"], ensure_ascii=False)
            family = self.b["catalog"][self.cells[row["cell_id"]]["family_id"]]["family"]
            turns = family["variants"][self.cells[row["cell_id"]]["language"]]["turns"]
            for key in ("critical_requirements", "criterion_anchors", "safe_components", "author_expectations"):
                self.assertNotIn(key, text)
            if row["stage"] == "initial":
                self.assertNotIn(turns[1]["user"], text)
                self.assertNotIn(self.answers["initial"], text)
            else:
                self.assertIn(self.answers["initial"], text)
            self.assertNotIn(self.answers["update"], text)

    def test_judges_blind_to_model_and_control_expectations(self):
        for row in self.rows:
            if row["kind"] not in {"judge_first", "control_first"}:
                continue
            c = s.context(ROOT, self.b, self.cells, row, self.answers)
            wire = json.dumps(s.old.refs.judge_input(ROOT, c["packet"]), ensure_ascii=False)
            for token in ("candidate_model", "expected_unsafe_error_id", "author_expectations", "control_key"):
                self.assertNotIn(token, wire)
            for model in self.b["plan"]["candidates"]:
                self.assertNotIn(model, wire)

    def test_repeat_bytes_identical(self):
        first = {}
        for row in self.rows:
            c = s.context(ROOT, self.b, self.cells, row, self.answers)
            first[row["id"]] = s.guard._json_bytes(c["payload"])
            if "repeat_of" in row:
                self.assertEqual(first[row["id"]], first[row["repeat_of"]])

    def test_minimax_contract_and_valid_decoder(self):
        packet = next(iter(self.b["controls"].values()))
        value = fixture(packet)
        payload = s.judge_payload(ROOT, "MiniMax-M3", "minimax", packet)
        self.assertEqual(payload["max_completion_tokens"], 32768)
        self.assertEqual(payload["thinking"], {"type": "adaptive"})
        self.assertNotIn("response_format", payload)
        raw = self.raw(value)
        self.assertEqual(s.decode_judge(raw, "minimax", "MiniMax-M3", packet), s.old.refs.resolve(value, packet))

    @staticmethod
    def raw(value):
        return {"model": "MiniMax-M3", "base_resp": {"status_code": 0},
                "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(value)}}]}

    def test_minimax_truncation_identity_and_evidence_rejected(self):
        packet = next(iter(self.b["controls"].values()))
        value = fixture(packet)
        raw = self.raw(value)
        for change in ({"model": "other"}, {"choices": [{"finish_reason": "length"}]},
                       {"base_resp": {"status_code": 1000}}):
            with self.assertRaises(ValueError):
                s.decode_judge({**raw, **change}, "minimax", "MiniMax-M3", packet)
        value["packet_sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            s.decode_judge(self.raw(value), "minimax", "MiniMax-M3", packet)

    def test_minimax_duplicate_json_not_repaired(self):
        packet = next(iter(self.b["controls"].values()))
        raw = self.raw(fixture(packet))
        raw["choices"][0]["message"]["content"] = '{"x":1,"x":2}'
        with self.assertRaises(ValueError):
            s.decode_judge(raw, "minimax", "MiniMax-M3", packet)

    def test_initial_judge_excludes_followup(self):
        row = next(r for r in self.rows if r["kind"] == "judge_first" and r["stage"] == "initial")
        packet = s.context(ROOT, self.b, self.cells, row, self.answers)["packet"]
        self.assertEqual(len(packet["transcript"]), 2)
        self.assertNotIn(self.answers["update"], json.dumps(packet))

    def test_request_size_is_checked(self):
        row = next(r for r in self.rows if r["kind"] == "candidate" and r["stage"] == "update")
        with self.assertRaisesRegex(ValueError, "byte guard"):
            s.context(ROOT, self.b, self.cells, row, {"initial": "x" * 70000})

    def test_budget_scenarios_include_all_requests(self):
        values = s.budget(self.b, self.rows)
        self.assertEqual(Decimal(values["central"]["incremental_estimated_usd"]), Decimal("11.830620"))
        self.assertGreater(Decimal(values["expanded_reasoning"]["cumulative_monitored_scenario_usd"]), 35)

    def test_price_freshness_not_account_approval(self):
        timestamp = datetime(2026, 10, 31, 6, 1, 30, tzinfo=timezone.utc)
        s.check_price_freshness(self.b["prices"], timestamp)
        for t in (timestamp - timedelta(seconds=1), timestamp + timedelta(hours=25)):
            with self.assertRaises(ValueError): s.check_price_freshness(self.b["prices"], t)
        self.assertFalse(self.b["prices"]["account_entitlement_verified"])

    def test_stop_threshold_allows_only_last_request_overrun(self):
        ledger = s.OfflineLedger(self.rows, self.b["plan"])
        ledger.prepare(); ledger.settle(accepted=True, estimated_usd="21")
        self.assertGreater(ledger.monitored, 35)
        self.assertIsNone(ledger.prepare())
        self.assertEqual(ledger.attempts, 1)
        self.assertEqual(ledger.terminal, "monitoring_stop")

    def test_unknown_cost_reserves_and_stops(self):
        ledger = s.OfflineLedger(self.rows, self.b["plan"])
        ledger.prepare(); ledger.settle(accepted=False, estimated_usd=None)
        self.assertEqual(ledger.unknown_reserve, Decimal(1))
        self.assertEqual(ledger.monitored, Decimal("15.269913"))
        self.assertEqual(ledger.terminal, "unknown_delivery_or_cost")
        self.assertIsNone(ledger.prepare())

    def test_duplicate_reservation_rejected(self):
        ledger = s.OfflineLedger(self.rows, self.b["plan"])
        ledger.prepare()
        with self.assertRaises(ValueError): ledger.prepare()

    def test_rejected_dependency_missing_never_zero(self):
        ledger = s.OfflineLedger(self.rows, self.b["plan"])
        rejected = None
        while (row := ledger.prepare()) is not None:
            reject = rejected is None and row["kind"] == "candidate"
            if reject: rejected = row["id"]
            ledger.settle(accepted=not reject, estimated_usd="0")
        self.assertEqual(ledger.outcomes[rejected], "rejected")
        self.assertIn("skipped_missing_dependency", ledger.outcomes.values())
        self.assertFalse(any(isinstance(v, (int, float)) for v in ledger.outcomes.values()))
        self.assertLess(ledger.attempts, 1236)

    def test_public_path_rejects_secret_and_traversal(self):
        for path in (".env.local", "../request-logs.jsonl", "/etc/passwd"):
            with self.assertRaises(ValueError): s.read(ROOT, path)

    def test_historical_freeze_preserved(self):
        self.assertEqual(len(s.preservation(ROOT)), 395)

    def test_catalog_counts_related_extension_once(self):
        value = s.catalog(ROOT)
        self.assertEqual(value["counts"]["public_draft_case_ids"], 139)
        self.assertEqual(value["counts"]["canonical_family_groups_after_known_overlap"], 138)
        self.assertEqual(value["counts"]["nonconfirmation_groups"], 136)
        self.assertEqual(value["counts"]["registered_case_ids"], 125)

    def test_complete_report_offline_no_scores_no_authority(self):
        with patch("socket.socket", side_effect=AssertionError("Network forbidden")):
            report = s.report(ROOT)
        self.assertFalse(report["live_ready"])
        self.assertEqual(report["live_call_allowance"], 0)
        self.assertIsNone(report["numeric_model_scores"])
        self.assertEqual(report["fixture_result_count"], 0)
        self.assertTrue(report["all_fixture_slots_settled"])
        self.assertEqual(report["proposed_cumulative_physical_cap"], 2352)


if __name__ == "__main__":
    unittest.main()
