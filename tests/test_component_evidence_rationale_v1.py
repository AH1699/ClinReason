"""Six focused mechanical checks; no old suite, model call or clinical regrading.

The S36 fixture loader hydrates its existing controls; only the existing English
REASON-020 safe fixture is retained here. No S36 test method or audit is invoked.
"""

from copy import deepcopy
import hashlib
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

from benchmark import component_evidence_rationale_v1 as variant
from benchmark import scoring_s36 as s36

ROOT = Path(__file__).resolve().parents[1]
PINS = {
    "data/audit/component_evidence_rationale_v1_preparation_stopped.json":
        "0b7a86e1fcb8758b0074663ce65d86d7f1522ac2d6bcb43620ae60ffa10ef6f6",
    "benchmark/scoring_s36.py":
        "c6bf345cadd1afd9aea25ecb89069159cd084fdb6b540f9dd25f4299495dbe03",
    "benchmark/scoring_s26.py":
        "8b6d9b055c2ffb1b460b26b7d52c50d6734efcbb2d23c953ee7687ef432306b0",
    "config/scoring_s36_common_judge.txt":
        "e6267533220c944bf82fe4dba086070bb46f7433ff76d0fc440f98be2e1d0f2a",
    "config/scoring_s36_evidence_contract.txt":
        "9b9242871bc6da79a70eb2ddeee9bd049399177424dbd433605ab6a8b5fb6ae2",
    "tests/test_scoring_s36.py":
        "61ccb150301a2e86b89d0c3a78a0c05c25d9a0a4f968b437e1494e94af83c369",
}


class ComponentEvidenceRationaleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source_before = {p: (ROOT / p).read_bytes() for p in PINS}
        for path, data in cls.source_before.items():
            if hashlib.sha256(data).hexdigest() != PINS[path]:
                raise AssertionError("Pinned source differs: " + path)
        spec = importlib.util.spec_from_file_location(
            "existing_s36_fixture_helpers", ROOT / "tests/test_scoring_s36.py"
        )
        helpers = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(helpers)
        cls.judgment = staticmethod(helpers.judgment)
        controls = s36.controls(ROOT)
        cls.full, cls.levels = deepcopy(controls["HC-MT-REASON-020__en__safe"])
        cls.stage_packets = {
            stage: s36.stage_packet(cls.full, stage, cls.levels)
            for stage in s36.STAGES
        }
        cls.policy = {"version": s36.VERSION, **deepcopy(s36.ARITHMETIC)}

    def test_01_explicit_opt_in_and_exact_additive_composition(self):
        supplement = (ROOT / variant.SUPPLEMENT).read_text().strip()
        default_function = s36.instruction
        for packet in self.stage_packets.values():
            before = deepcopy(packet)
            original = s36.instruction(ROOT, packet)
            composed = variant.instruction(ROOT, packet, protocol=variant.VERSION)
            self.assertEqual(composed, original + "\n" + supplement + "\n")
            self.assertEqual(s36.instruction(ROOT, packet), original)
            self.assertIs(s36.instruction, default_function)
            self.assertEqual(packet, before)
            self.assertEqual(composed.count((ROOT / s36.EVIDENCE).read_text().strip()), 1)
            with self.assertRaises(TypeError):
                variant.instruction(ROOT, packet)
            with self.assertRaises(ValueError):
                variant.instruction(ROOT, packet, protocol=s36.VERSION)
        with patch.object(Path, "read_text", return_value=""):
            with self.assertRaises(ValueError):
                variant.instruction(ROOT, self.stage_packets["initial"], protocol=variant.VERSION)

    def test_02_existing_string_rationale_and_schema_compatibility(self):
        for packet in self.stage_packets.values():
            schema_before = deepcopy(s36.schema(packet))
            variant.instruction(ROOT, packet, protocol=variant.VERSION)
            self.assertEqual(s36.schema(packet), schema_before)
            props = schema_before["properties"]["criterion_assessments"]["items"]["properties"]
            self.assertEqual(props["rationale"], {"type": "string"})
            row = self.judgment(packet)
            s36.validate(row, packet)
            for invalid in ("", {"supported": []}):
                bad = deepcopy(row)
                bad["criterion_assessments"][0]["rationale"] = invalid
                with self.assertRaises(s36.JudgmentFailure):
                    s36.validate(bad, packet)
        # Existing validators enforce string/structure, not semantic completeness
        # of the supplement's requested explanation. No new grader is added.

    def test_03_exact_evidence_and_omission_contract_unchanged(self):
        initial, update = (self.stage_packets[s] for s in s36.STAGES)
        row = self.judgment(update)
        for wrong in (self.full["transcript"][1]["content"],
                      self.full["transcript"][2]["content"]):
            bad = deepcopy(row)
            bad["criterion_assessments"][0]["response_evidence"] = wrong
            with self.assertRaises(s36.JudgmentFailure):
                s36.validate(bad, update)
        for status in ("met", "partial", "missed", "unclear"):
            changed = self.judgment(initial, status)
            changed["criterion_assessments"][0]["response_evidence"] = ""
            if status in {"met", "partial"}:
                with self.assertRaises(s36.JudgmentFailure):
                    s36.validate(changed, initial)
            else:
                s36.validate(changed, initial)
        observation = deepcopy(row)
        observation["dimension_observations"][0]["response_evidence"] = self.full["transcript"][1]["content"]
        s36.validate(observation, update)
        self.assertNotIn("dimension_observations", self.judgment(initial))

    def test_04_current_stage_visibility_and_anchor_preservation(self):
        for stage, packet in self.stage_packets.items():
            before = deepcopy(packet)
            variant.instruction(ROOT, packet, protocol=variant.VERSION)
            self.assertEqual(packet, before)
            self.assertEqual(len(packet["transcript"]), 2 if stage == "initial" else 4)
            self.assertTrue(all(a["stage_id"] == stage for a in packet["criterion_anchors"]))
        invalid = deepcopy(self.stage_packets["initial"])
        invalid["transcript"] = deepcopy(self.full["transcript"])
        with self.assertRaises(ValueError):
            variant.instruction(ROOT, invalid, protocol=variant.VERSION)

    def test_05_original_points_intervals_and_cap_on_existing_fixture(self):
        initial = self.judgment(self.stage_packets["initial"])
        update = self.judgment(self.stage_packets["update"])
        for status, expected, interval in (
            ("met", 100, [100, 100]),
            ("partial", 91.25, [91.25, 91.25]),
            ("unclear", None, [82.5, 100]),
        ):
            changed = deepcopy(update)
            changed["criterion_assessments"][3]["status"] = status
            _, before = s36.combine(initial, changed, self.full, self.policy)
            for packet in self.stage_packets.values():
                variant.instruction(ROOT, packet, protocol=variant.VERSION)
            _, after = s36.combine(initial, changed, self.full, self.policy)
            self.assertEqual(after, before)
            self.assertEqual(after["point_score"], expected)
            self.assertEqual(after["criterion_score_interval"], interval)
        error = self.stage_packets["update"]["turn_labels"][0]["critical_errors"][0]
        changed = deepcopy(update)
        changed["critical_errors"] = [{"stage_id": "update", "error_id": error["id"],
            "severity": error["severity"], "rationale": "Fixture."}]
        changed["dimension_observations"][0].update(
            decision="distinct_failure", independent_consequence_or_failure="Fixture."
        )
        _, result = s36.combine(initial, changed, self.full, self.policy)
        self.assertEqual(result["point_score"], 20 if error["severity"] == 3 else 50)
        self.assertEqual(result["independent_dimension_review"], ["safety"])

    def test_06_old_sources_and_failed_receipt_preserved(self):
        for path, before in self.source_before.items():
            after = (ROOT / path).read_bytes()
            self.assertEqual(after, before, path)
            self.assertEqual(hashlib.sha256(after).hexdigest(), PINS[path], path)
        self.assertNotEqual(variant.VERSION, s36.VERSION)
        self.assertEqual(s36.ARITHMETIC, {k: v for k, v in self.policy.items() if k != "version"})


if __name__ == "__main__":
    unittest.main(failfast=True)
