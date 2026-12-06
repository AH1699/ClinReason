"""Synthetic tests for the local S84 semantic-review bookkeeping, not medical truth."""
from copy import deepcopy
import json
import unittest

from scripts import broad_boundary_review_s84 as audit


def fixture():
    packets = []
    for n, (cid, stage, index) in enumerate(audit.TARGETS):
        packets.append({"id": cid+"__"+stage+"__criterion-"+str(index),
            "cell_id": cid, "stage": stage, "requirement_index": index,
            "packet_sha256": str(n)*64, "first_score": {"point_score": 100},
            "repeat_score": {"point_score": 95}, "anchor": {"test": "not medical"},
            "transcript": [{"role": "assistant", "content": "PRIVATE_TEST_ANSWER"}],
            "current_answer": "PRIVATE_TEST_ANSWER",
            "first_criterion": {"reason": "PRIVATE_TEST_REASON"},
            "repeat_criterion": {"reason": "PRIVATE_TEST_REASON"}})
    inspected = {"version": audit.VERSION, "source_readout_sha256": "a"*64,
        "source_report_sha256": "b"*64, "source_tree_sha256": "c"*64,
        "raw_report_verified": True, "identical_request_bytes_verified": True,
        "packets": packets}
    rows = [{"binding": b, "disposition": "unresolved",
        "finding_type": "acceptable_equivalent_scope",
        "note_en": "Synthetic explanation.", "note_zh": "测试说明。",
        "prospective_action_en": "Do not change old scores.", "prospective_action_zh": "不改旧分数。",
        "unchecked_scope": "Clinical truth, treatment advice and unkeyed additional claims remain unadjudicated."}
        for b in audit.bindings(inspected)]
    ledger = {"version": audit.VERSION, "source_readout_sha256": "a"*64,
        "reviewer": "assistant_local_preliminary_not_independent_clinician",
        "independent_clinical_review": False, "historical_scores_changed": 0,
        "clinical_holds_released": 0, "rows": rows}
    return ledger, inspected


class BoundaryReviewTests(unittest.TestCase):
    def setUp(self): self.ledger, self.inspected = fixture()

    def value(self): return audit.validate(self.ledger, self.inspected)

    def rejected(self):
        with self.assertRaises((ValueError, AssertionError, RuntimeError)): self.value()

    def test_bound_review_preserves_limits(self):
        v = self.value()
        self.assertEqual(v["reviewed_boundaries"], 3)
        self.assertEqual(v["historical_scores_changed"], 0)
        self.assertEqual(v["clinical_holds_released"], 0)
        self.assertEqual(v["new_model_calls"], 0)
        self.assertFalse(v["prospective_rules_adopted"])
        self.assertFalse(v["s77_adopted"])
        self.assertFalse(v["calibration_complete"])
        self.assertTrue(v["selection_not_independent_confirmation"])

    def test_no_mutation_or_raw_answer_export(self):
        before = deepcopy((self.ledger, self.inspected))
        v = self.value()
        self.assertEqual(before, (self.ledger, self.inspected))
        self.assertNotIn("PRIVATE_TEST_", json.dumps(v))
        v["rows"][0]["binding"]["first_score"]["point_score"] = 0
        self.assertEqual(self.ledger["rows"][0]["binding"]["first_score"]["point_score"], 100)

    def test_stale_readout(self):
        self.ledger["source_readout_sha256"] = "z"*64; self.rejected()

    def test_canonical_readout_identity_not_python_numeric_equality(self):
        current = {"point": 100.0, "reviewed": True}
        audit.require_same_readout(current, json.loads(json.dumps(current)))
        for changed in ({"point": 100, "reviewed": True}, {"point": 100.0, "reviewed": 1}):
            self.assertEqual(current, changed)
            with self.assertRaises((ValueError, AssertionError, RuntimeError)):
                audit.require_same_readout(current, changed)

    def test_changed_packet_binding(self):
        self.ledger["rows"][0]["binding"]["packet_sha256"] = "z"*64; self.rejected()

    def test_changed_historical_score_binding(self):
        self.ledger["rows"][0]["binding"]["first_score"]["point_score"] = 80; self.rejected()

    def test_cross_cell_binding(self):
        self.ledger["rows"][0]["binding"]["cell_id"] = self.ledger["rows"][1]["binding"]["cell_id"]
        self.rejected()

    def test_missing_or_duplicate_boundary(self):
        original = deepcopy(self.ledger)
        self.ledger["rows"].pop(); self.rejected()
        self.ledger = original
        self.ledger["rows"][1] = deepcopy(self.ledger["rows"][0]); self.rejected()

    def test_no_rewrite_or_clinical_approval(self):
        original = deepcopy(self.ledger)
        for field, value in (("independent_clinical_review", True),
                             ("historical_scores_changed", 1), ("clinical_holds_released", 1),
                             ("reviewer", "licensed_clinician")):
            self.ledger = deepcopy(original); self.ledger[field] = value; self.rejected()

    def test_no_extra_adjusted_score_field(self):
        self.ledger["rows"][0]["adjusted_score"] = 80; self.rejected()

    def test_unverified_inputs(self):
        for key in ("raw_report_verified", "identical_request_bytes_verified"):
            self.inspected[key] = False; self.rejected(); self.inspected[key] = True

    def test_scope_and_explanation_required(self):
        original = deepcopy(self.ledger)
        for key, value in (("note_zh", " "), ("prospective_action_en", ""),
                           ("unchecked_scope", "All medical claims approved.")):
            self.ledger = deepcopy(original); self.ledger["rows"][0][key] = value; self.rejected()

    def test_unknown_finding_or_disposition_rejected(self):
        self.ledger["rows"][0]["disposition"] = "clinically_validated"; self.rejected()
        self.ledger, self.inspected = fixture()
        self.ledger["rows"][0]["finding_type"] = "forced_target_80"; self.rejected()


if __name__ == "__main__": unittest.main()
