"""Metadata/specification tests only: no new overall-score implementation."""
import copy
from fractions import Fraction
import json
from pathlib import Path
import socket
import tempfile
import unittest
from unittest.mock import patch

from scripts import beta_proposal_s96 as p
from scripts.case_category_report_s95 import reporting_only


class BetaProposalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = p.read(p.ROOT / p.SPEC)
        cls.manifest = p.generate()

    def test_inventory_conservation(self):
        m = self.manifest
        self.assertEqual(m['counts']['catalog_ids'], 142)
        self.assertEqual(len(m['proposed_family_ids']), 34)
        self.assertEqual(len(m['excluded_family_ids']), 108)
        self.assertFalse(set(m['proposed_family_ids']) & set(m['excluded_family_ids']))

    def test_category_and_language_counts(self):
        self.assertEqual(self.manifest['counts']['categories'], {'triage': 7, 'medication_safety': 13, 'clinical_reasoning': 14})
        selected = [e for e in self.manifest['family_ledger'] if e['selected_proposal_only']]
        self.assertTrue(all(e['languages'] == ['en', 'zh-Hans'] for e in selected))
        self.assertEqual(len({e['canonical_family_group'] for e in selected}), 34)

    def test_tracks_and_nonadmission(self):
        selected = [e for e in self.manifest['family_ledger'] if e['selected_proposal_only']]
        self.assertTrue(all(e['track'] == 'patient_multiturn' and not e['new_evaluation_admission'] for e in selected))
        self.assertEqual(self.manifest['counts']['proposed_by_registration'], {'registered_development': 17, 'standalone_authoring': 17})
        self.assertFalse(self.manifest['future_implementation_or_paid_authority'])

    def test_exact_case_source_anchor_bindings(self):
        for e in self.manifest['family_ledger']:
            if not e['selected_proposal_only']: continue
            for key in ['case_path', 'anchors_path', 'provenance_path']:
                self.assertIn(e[key], self.manifest['source_sha256'])
            self.assertEqual(set(e['case_hashes']), {'en', 'zh-Hans'})
            self.assertTrue(e['source_refs'] and e['author_reasoning_failure_mode'])

    def test_confirmation_is_exposed_not_fresh(self):
        rows = {e['family_id']: e for e in self.manifest['family_ledger']}
        for fid in ('HC-MT-MEDSAFE-024', 'HC-MT-REASON-030'):
            self.assertIn('confirmation_now_exposed', rows[fid]['exposure'])
        self.assertEqual(self.manifest['counts']['S94_evaluated_families'], 16)
        self.assertEqual(self.manifest['counts']['outside_S94_not_implied_unexposed'], 18)

    def test_O_original_and_Q_A(self):
        rows = {e['family_id']: e for e in self.manifest['family_ledger']}
        self.assertEqual(rows['HC-MT-REASON-024']['case_path'], 'data/multiturn/batch_o_cases.json')
        self.assertEqual(rows['HC-MT-TRIAGE-025']['anchors_path'], 'config/multiturn_criterion_anchors_batch_q_s85a_v1.json')

    def test_proposed_weights_no_scores(self):
        denominators = self.manifest['category_planned_denominators']
        self.assertEqual(sum(v['bilingual_cells'] for v in denominators.values()), 68)
        self.assertEqual(sum(Fraction(v['per_family_language_weight']) * v['bilingual_cells'] for v in denominators.values()), 1)
        self.assertFalse(self.manifest['overall_scores_calculated'])
        self.assertFalse(self.manifest['selection_uses_model_scores'])
        for e in self.manifest['family_ledger']:
            self.assertNotIn('score', e)

    def test_spec_rejects_new_authority(self):
        s = copy.deepcopy(self.spec); s['authority']['paid_requests'] = 1
        with self.assertRaises(ValueError): p.validate_spec(s)

    def test_spec_rejects_weight_or_target_change(self):
        for field, value in [('target_mean', 80), ('S87_tolerances_adopted', True), ('model_pass_threshold', 70)]:
            s = copy.deepcopy(self.spec); s['aggregation_proposal'][field] = value
            with self.assertRaises(ValueError): p.validate_spec(s)
        s = copy.deepcopy(self.spec); s['aggregation_proposal']['category_weights']['triage'] = '1/2'
        with self.assertRaises(ValueError): p.validate_spec(s)

    def test_missing_interval_and_no_new_rubric_contract(self):
        a = self.spec['aggregation_proposal']
        self.assertIn('both null', a['missing_policy'])
        self.assertIn('not confidence intervals', a['interval_requirement'])
        self.assertIsNone(a['rubric_dimension_mapping'])
        self.assertIsNone(a['model_pass_threshold'])

    def test_schema_structure_and_withholding_states(self):
        s = p.read(p.ROOT / self.spec['scorecard_contract']['schema'])
        self.assertEqual(set(s['required']), set(s['properties']))
        self.assertEqual(s['properties']['headline']['allOf'][1]['properties']['planned_cells']['const'], 68)
        rules = s['$defs']['metric']['allOf']
        self.assertEqual(rules[-1]['then']['properties']['point'], {'type': 'null'})
        self.assertEqual(rules[-1]['then']['properties']['scoring_interval'], {'type': 'null'})
        self.assertEqual(s['properties']['rank'], {'type': 'null'})

    def test_network_and_scorer_tripwires(self):
        from benchmark import scoring_s36
        with reporting_only():
            with self.assertRaises(AssertionError): socket.create_connection(('example.invalid', 443))
            with self.assertRaises(AssertionError): scoring_s36.combine(None, None)

    def test_inventory_does_not_parse_score_reports(self):
        original = p.read
        def restricted(path):
            if Path(path).name in ('s94_window9_closed_readout.json', 's95_case_category_report.json'):
                raise AssertionError('Selection must not parse score outputs')
            return original(path)
        with patch.object(p, 'read', side_effect=restricted):
            self.assertEqual(p.generate()['proposed_family_ids'], self.manifest['proposed_family_ids'])

    def test_deterministic_manifest(self):
        self.assertEqual(p.encoded(p.generate()), p.encoded(self.manifest))

    def test_excluded_patient_metadata_is_explicit(self):
        rows = [e for e in self.manifest['family_ledger'] if e['track'] == 'patient_multiturn' and not e['selected_proposal_only']]
        self.assertEqual(len(rows), 34)
        self.assertTrue(all(e['missing_metadata'] for e in rows))
        self.assertTrue(all(not (e['matching_existing_anchor_files'] and e['family_provenance_files']) for e in rows))

    def test_original_source_cases_not_modified(self):
        for path, expected in self.manifest['source_sha256'].items():
            self.assertEqual(p.digest(p.ROOT / path), expected, path)

    def test_save_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / p.OUTPUT).parent.mkdir(parents=True)
            (root / p.OUTPUT).write_text('preserve', encoding='utf-8')
            with patch.object(p, 'ROOT', root), patch.object(p, 'generate', return_value=self.manifest), patch('sys.argv', ['proposal', '--save']):
                with self.assertRaises(FileExistsError): p.main()
            self.assertEqual((root / p.OUTPUT).read_text(), 'preserve')


if __name__ == '__main__': unittest.main()
