from copy import deepcopy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts import broad_evidence_s76 as audit


def fixture():
    slots = [{"id": f"fixture-{i}", "group": "ceiling_update" if i < 48 else
              "uniform_deduction" if i < 72 else "largest_language_gap",
              "judgment_row_sha256": str(i), "packet_sha256": "synthetic-packet", "reference_null": i == 0} for i in range(96)]
    value = {"version": audit.VERSION, "protocol_sha256": "synthetic-protocol", "source_trees": {"fixture": "hash"},
        "selection_sha256": audit.sha(slots), "selected_slots": slots, "total_evidence_entries": 1593,
        "inherited_clinical_language_holds": 348, "raw_report_verified": True, "source_journals_unchanged": True,
        "local_review_inputs": "PRIVATE_INPUT_SENTINEL"}
    ledger = {k: deepcopy(value[k]) for k in ("version", "protocol_sha256", "source_trees", "selection_sha256")}
    ledger.update(reviewer="assistant_local_preliminary_not_independent_clinician", reviewed_at="2026-10-30T12:00:00Z",
        independent_clinical_review=False, additional_claim_findings=[], rows=[{"id": s["id"], "judgment_row_sha256": s["judgment_row_sha256"],
            "status_support": "supported", "citation_support": "null_permitted" if s["reference_null"] else "supported",
            "finding_type": "no_objection", "note": "UNIT TEST ONLY, not a semantic review."} for s in slots])
    return value, ledger


class BoundedReviewTests(unittest.TestCase):
    def test_scope_is_exactly_96_criteria_and_not_all_judgments(self):
        spec, catalog, _, records, _ = audit.run.old.inputs.load(Path(__file__).resolve().parents[1])
        cells, _ = audit.run.old.inputs.schedule(spec, catalog, records)
        counts = audit.Counter()
        for c in cells.values():
            for stage in ("initial", "update"):
                for index in range(1, 4):
                    group = audit.selection(c, stage, index)
                    if group:
                        counts[group] += 1
        self.assertEqual(counts, {"ceiling_update": 48, "uniform_deduction": 24, "largest_language_gap": 24})

    def test_packet_binding_and_reconstruction(self):
        packet = {"transcript": [{"role": "user", "content": "question"}, {"role": "assistant", "content": "A中文B"}]}
        wire = deepcopy(packet)
        wire["packet_sha256"] = audit.sha(packet)
        wire["evidence_version"] = audit.run.old.inputs.refs.VERSION
        wire["transcript"][1] = {"role": "assistant", "chunks": [["a", "A中文"], ["b", "B"]]}
        self.assertEqual(audit.unpack({"input": json.dumps(wire)}), packet)
        wire["transcript"][1]["chunks"][0][1] += "tamper"
        with self.assertRaises(ValueError):
            audit.unpack({"input": json.dumps(wire)})

    def test_complete_review_keeps_all_clinical_holds(self):
        inspected, ledger = fixture()
        value = audit.review(ledger, inspected)
        self.assertEqual(value["reviewed_rows"], 96)
        self.assertEqual(value["not_reviewed_in_this_batch"], 1497)
        self.assertEqual(value["clinical_holds_released"], 0)
        self.assertFalse(value["calibration_complete"])
        self.assertFalse(value["independent_clinical_review"])
        self.assertFalse(value["paid_continuation_authorized"])

    def test_missing_duplicate_stale_extra_or_false_independence_refused(self):
        changes = [lambda x: x["rows"].pop(), lambda x: x["rows"].append(deepcopy(x["rows"][0])),
            lambda x: x["rows"][0].update(judgment_row_sha256="stale"), lambda x: x.update(source_trees={}),
            lambda x: x.update(independent_clinical_review=True), lambda x: x["rows"][0].update(new_score=80),
            lambda x: x["rows"][0].update(note=""), lambda x: x.update(selection_sha256="stale")]
        for mutate in changes:
            inspected, ledger = fixture()
            mutate(ledger)
            with self.assertRaises(ValueError):
                audit.review(ledger, inspected)

    def test_unverified_changed_incomplete_selection_refused(self):
        changes = [lambda x: x.update(raw_report_verified=False), lambda x: x.update(source_journals_unchanged=False),
            lambda x: x["selected_slots"].pop(), lambda x: x["selected_slots"][1].update(group="other")]
        for mutate in changes:
            inspected, ledger = fixture()
            mutate(inspected)
            with self.assertRaises(ValueError):
                audit.review(ledger, inspected)

    def test_null_citation_cannot_be_claimed_supported(self):
        inspected, ledger = fixture()
        ledger["rows"][0]["citation_support"] = "supported"
        with self.assertRaises(ValueError):
            audit.review(ledger, inspected)

    def test_dispute_and_citation_gap_cannot_be_no_objection(self):
        for changes in ({"status_support": "disputed"}, {"status_support": "insufficient"},
                        {"citation_support": "partial_support"}, {"citation_support": "not_demonstrated"}):
            inspected, ledger = fixture()
            ledger["rows"][1].update(changes)
            with self.assertRaises(ValueError):
                audit.review(ledger, inspected)
            ledger["rows"][1]["finding_type"] = "anchor_boundary"
            self.assertEqual(audit.review(ledger, inspected)["unresolved_rows"], ["fixture-1"])

    def test_read_only_no_network_and_no_raw_export(self):
        inspected, ledger = fixture()
        ledger["rows"][0]["note"] = "PRIVATE_NOTE_SENTINEL"
        expected = deepcopy((inspected, ledger))
        with patch.object(audit.run.old.prior, "tls", side_effect=AssertionError("No network")), \
                patch.object(audit.run.old.prior, "read_setting", side_effect=AssertionError("No keys")):
            value = audit.review(ledger, inspected)
        self.assertEqual((inspected, ledger), expected)
        for forbidden in ("PRIVATE_INPUT_SENTINEL", "PRIVATE_NOTE_SENTINEL", "rationale", "response_evidence", "reasoning_content"):
            self.assertNotIn(forbidden, json.dumps(value))
        self.assertEqual(value["live_calls_created"], 0)
        self.assertEqual(value["historical_scores_changed"], 0)

    def test_additional_claim_is_bound_separate_and_does_not_rescore(self):
        inspected, ledger = fixture()
        claim = {"id": "test-only", "linked_row": "fixture-1", "packet_sha256": "synthetic-packet",
                 "assessment": "source_checked_discrepancy_pending_clinical_review", "note": "PRIVATE_CLAIM_NOTE",
                 "sources": [{"url": "https://example.org/fixture", "locator": "test only",
                              "checked_at": "2026-10-30T12:00:00Z", "summary": "Test fixture, not real evidence."}]}
        ledger["additional_claim_findings"] = [claim]
        result = audit.review(ledger, inspected)
        self.assertEqual(result["reviewed_rows"], 96)
        self.assertEqual(len(result["additional_claim_findings"]), 1)
        self.assertEqual(result["historical_scores_changed"], 0)
        self.assertNotIn("PRIVATE_CLAIM_NOTE", json.dumps(result))
        for mutate in (lambda c: c.update(packet_sha256="stale"),
                       lambda c: c.update(linked_row="not-selected"),
                       lambda c: c.update(sources=[]), lambda c: c.update(new_score=80),
                       lambda c: c["sources"][0].update(checked_at="invalid")):
            broken = deepcopy(ledger)
            mutate(broken["additional_claim_findings"][0])
            with self.assertRaises(ValueError):
                audit.review(broken, inspected)

    def test_supported_boundary_questions_still_have_follow_up(self):
        inspected, ledger = fixture()
        ledger["rows"][1]["finding_type"] = "anchor_boundary"
        result = audit.review(ledger, inspected)
        self.assertEqual(result["unresolved_rows"], [])
        self.assertEqual(result["follow_up_rows"], ["fixture-1"])

    def test_saved_ledger_reproduces_public_counts_without_live_access(self):
        root = Path(__file__).resolve().parents[1]
        saved = audit.run.read(root/"data/audit/s76_broad_evidence_readout.json")
        ledger = audit.run.read(root/"data/audit/s76_evidence_review.json")
        inspected = {key: saved[key] for key in ("version", "protocol_sha256", "source_trees",
            "selection_sha256", "raw_report_verified", "source_journals_unchanged",
            "total_evidence_entries", "inherited_clinical_language_holds")}
        inspected["selected_slots"] = saved["slots"]
        with patch.object(audit.run.old.prior, "tls", side_effect=AssertionError("No network")), \
                patch.object(audit.run.old.prior, "read_setting", side_effect=AssertionError("No keys")):
            self.assertEqual(audit.review(ledger, inspected), saved)
        self.assertEqual(saved["status_support_counts"], {"supported": 77, "disputed": 18, "insufficient": 1})
        self.assertEqual(len(saved["unresolved_rows"]), 26)
        self.assertEqual(len(saved["follow_up_rows"]), 29)
        self.assertEqual(len(saved["additional_claim_findings"]), 1)
        self.assertEqual(len({s["id"].split("/criterion:")[0] for s in saved["slots"]}), 48)


if __name__ == "__main__":
    unittest.main()
