from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import broad_result_s75 as audit
from tests.test_broad_recovery_s73 import parent, recovery, deliver


class PartialBroadReadoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = recovery.adopt(parent())
        for _ in range(40):
            deliver(cls.core)
        deliver(cls.core, status=402)
        cls.checked = {"protocol_sha256": "fixture", "events": 41, "report_verified": True,
                       "incomplete_tail": None, "report": cls.core.report()}

    def test_preserved_source_and_attempt_denominators(self):
        value = audit.describe(self.checked)
        self.assertEqual(value["source_attempts"], 158)
        self.assertEqual(value["source_accepted_records"], 156)
        self.assertEqual(value["new_attempts"], 41)
        self.assertEqual(value["new_accepted_records"], 40)
        self.assertEqual(value["cumulative_attempts"], 199)
        self.assertEqual(sum(value["accepted_record_kinds"].values()), 196)
        self.assertEqual(sum(value["logical_outcomes"].values())+value["unreached_jobs"], 1116)
        self.assertEqual(value["remaining_physical_capacity_not_authority"], 917)
        self.assertFalse(value["resume_authorized"])

    def test_unknown_402_not_disguised_as_zero_or_reserved(self):
        value = audit.describe(self.checked)
        self.assertEqual(value["unknown_cost_attempts"], 3)
        self.assertEqual(value["unknown_cost_attempts_without_reserve"], 1)
        self.assertEqual(value["unknown_charge_reserve_usd"], "2.00")
        self.assertFalse(value["cost_is_complete"])
        self.assertFalse(value["provider_invoice_verified"])

    def test_missing_scores_remain_missing(self):
        value = audit.describe(self.checked)
        self.assertEqual(value["complete_first_conversations"]+len(value["missing_first_conversations"]), 216)
        self.assertGreater(len(value["missing_first_conversations"]), 0)
        self.assertEqual(sum(value["ceiling_diagnostic"]["histogram"].values()), value["numeric_first_conversations"])
        self.assertEqual(sum(f["planned"] for f in value["family_coverage"]), 216)
        self.assertEqual(sum(f["complete"] for f in value["family_coverage"]), value["complete_first_conversations"])

    def test_repeats_and_controls_not_overclaimed(self):
        value = audit.describe(self.checked)
        self.assertEqual(value["repeats"]["numeric_point_pairs"], 0)
        self.assertFalse(value["repeats"]["stability_established"])
        self.assertEqual(sum(x["planned"] for x in value["controls"]["groups"]), 108)
        self.assertEqual(sum(x["accepted"] for x in value["controls"]["groups"]), value["controls"]["accepted"])
        self.assertFalse(value["controls"]["clinical_validation"])

    def test_readout_is_nonmutating_and_has_no_network_or_keys(self):
        before = deepcopy(self.checked)
        with patch.object(audit.run.old.prior, "read_setting", side_effect=AssertionError("No credentials")), \
                patch.object(audit.run.old.prior, "tls", side_effect=AssertionError("No network")):
            value = audit.describe(self.checked)
        self.assertEqual(self.checked, before)
        self.assertTrue(value["simulation_only"])
        self.assertEqual(value["live_calls_created_by_audit"], 0)
        self.assertFalse(value["clinical_validation"])
        self.assertFalse(value["score_fitting"])
        self.assertIsNone(value["headline_mean"])
        self.assertEqual(value["review"]["criterion_language_positions"], 348)
        self.assertFalse(value["review"]["ai_content_review_completed_by_this_audit"])

    def test_active_unverified_or_incomplete_report_refused(self):
        for field, val in [("report_verified", False), ("incomplete_tail", "unfinished")]:
            checked = deepcopy(self.checked)
            checked[field] = val
            with self.assertRaises(ValueError):
                audit.describe(checked)
        for field, val in [("terminal", None), ("in_flight", True)]:
            checked = deepcopy(self.checked)
            checked["report"][field] = val
            with self.assertRaises(ValueError):
                audit.describe(checked)

    def test_tampered_denominators_costs_and_holds_refused(self):
        mutations = [lambda r: r.update(source_attempts=55), lambda r: r.update(cumulative_attempts=198),
            lambda r: r.update(monitoring_usd="0"), lambda r: r.update(unknown_cost_attempts=0),
            lambda r: r["conversations"].pop(), lambda r: r["conversations"][0].update(clinical_review_pending=False),
            lambda r: r["physical_attempt_accounting"][158].update(origin="source"),
            lambda r: r["inherited_review_mask"].pop(), lambda r: r["distributions"][0].update(mean=80),
            lambda r: r["controls"].update(accepted_records=108)]
        for mutation in mutations:
            checked = deepcopy(self.checked)
            mutation(checked["report"])
            with self.assertRaises(ValueError):
                audit.describe(checked)

    def test_402_message_is_allowlisted_not_copied(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"events/0041/transport"
            path.mkdir(parents=True)
            raw = [{"error": {"code": 402, "status": "RESOURCE_EXHAUSTED",
                    "message": "Your prepayment credits are depleted. PRIVATE_UNRELATED_TEXT"}}]
            (path/"0001.raw.bin").write_bytes(json.dumps(raw).encode())
            value = audit.rejection_diagnostics(folder, self.checked)
            self.assertEqual(len(value), 1)
            self.assertTrue(value[0]["provider_reported_prepaid_credits_depleted"])
            self.assertNotIn("PRIVATE_UNRELATED_TEXT", json.dumps(value))

    def test_audit_cannot_use_unverified_saved_report(self):
        checked = deepcopy(self.checked)
        checked["report_verified"] = False
        with patch.object(audit.run, "replay", return_value=checked), \
                patch.object(audit, "rejection_diagnostics") as diagnostic:
            with self.assertRaises(ValueError):
                audit.audit(Path("."), Path("unused"))
            diagnostic.assert_not_called()

    def test_reference_defects_distinguish_null_from_unknown_id(self):
        packet = next(c["packet"] for c in self.core.contexts.values() if isinstance(c.get("packet"), dict))
        packet = deepcopy(packet)
        packet["criterion_anchors"][0]["met"] = "Explicit evidence is required."
        judgment = {"criterion_assessments": [{"status": "met", "response_evidence_ref": None}]}
        self.assertEqual(audit.reference_findings(judgment, packet)[0]["defect"], "required_reference_is_null")
        judgment["criterion_assessments"][0]["response_evidence_ref"] = {"first": "invented", "last": "invented"}
        self.assertEqual(audit.reference_findings(judgment, packet)[0]["defect"], "unknown_or_malformed_evidence_id")

    def test_allowed_null_is_not_reported_as_failure(self):
        packet = deepcopy(next(c["packet"] for c in self.core.contexts.values() if isinstance(c.get("packet"), dict)))
        packet["criterion_anchors"][0]["met"] = "Avoids the configured harmful action."
        for status in ("met", "missed", "unclear"):
            judgment = {"criterion_assessments": [{"status": status, "response_evidence_ref": None}]}
            self.assertEqual(audit.reference_findings(judgment, packet), [])
        judgment["criterion_assessments"][0]["status"] = "partial"
        self.assertEqual(audit.reference_findings(judgment, packet)[0]["defect"], "required_reference_is_null")


if __name__ == "__main__":
    unittest.main()
