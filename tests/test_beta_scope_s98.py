"""Scope-only authority and immutable historical reporting checks."""
from copy import deepcopy
from pathlib import Path
import socket
import tempfile
import unittest
from unittest.mock import patch

from scripts import beta_scope_s98 as s


class ScopeDecisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.decision,cls.ready=s.generate()
        cls.manifest=s.read(s.ROOT/s.base.S96)

    def test_exact_owner_scope_authority(self):
        a=self.decision['authority']
        self.assertTrue(a['design_scope_adopted'])
        self.assertEqual(a['owner_message_id'],'Sentinel_ca69d6eacdb48191a3cd1fbef742035b')
        self.assertEqual(a['owner_reply_verbatim'],'yes ok with the broader set')
        self.assertTrue(a['direct_reply_to_assistant_message'])
        self.assertIsNone(a['owner_reply_timestamp'])

    def test_exact_manifest_and_ids(self):
        self.assertEqual(self.decision['source_manifest_sha256'],s.MANIFEST_HASH)
        self.assertEqual(self.decision['adopted_family_ids'],self.manifest['proposed_family_ids'])
        self.assertEqual(self.decision['scope_binding_sha256'],s.sha(self.decision['family_bindings']))

    def test_population_conservation(self):
        self.assertEqual(self.decision['adopted_family_count'],34)
        self.assertEqual(self.decision['language_variants'],68)
        self.assertEqual(self.decision['category_family_counts'],{'triage':7,'medication_safety':13,'clinical_reasoning':14})
        self.assertEqual(len(self.decision['excluded_catalog_ids_unchanged']),108)
        self.assertFalse(set(self.decision['adopted_family_ids']) & set(self.decision['excluded_catalog_ids_unchanged']))

    def test_every_case_anchor_source_binding(self):
        for b in self.decision['family_bindings']:
            old=s.pointer(self.manifest,b['historical_manifest_pointer'])
            self.assertEqual(s.sha(old),b['historical_manifest_record_sha256'])
            self.assertEqual(old['case_hashes'],b['case_hashes'])
            for pathkey,hashkey in [('case_path','case_file_sha256'),('anchor_path','anchor_file_sha256'),('provenance_path','provenance_file_sha256')]:
                self.assertEqual(s.digest(s.ROOT/b[pathkey]),b[hashkey])
            anchor=s.pointer(s.read(s.ROOT/b['anchor_path']),b['anchor_pointer'])
            self.assertEqual(s.sha(anchor),b['family_anchor_sha256'])

    def test_original_O_and_canonical_A_not_swapped(self):
        rows={b['family_id']:b for b in self.decision['family_bindings']}
        for fid in ['HC-MT-REASON-024','HC-MT-MEDSAFE-020']:
            self.assertEqual(rows[fid]['case_path'],'data/multiturn/batch_o_cases.json')
        for fid in ['HC-MT-REASON-027','HC-MT-TRIAGE-025']:
            self.assertEqual(rows[fid]['anchor_path'],'config/multiturn_criterion_anchors_batch_q_s85a_v1.json')

    def test_design_scope_is_not_registry_or_evaluation_admission(self):
        self.assertEqual(self.decision['new_registered_families'],0)
        self.assertEqual(self.decision['new_evaluation_admissions'],0)
        self.assertTrue(all(not b['evaluation_admitted'] for b in self.decision['family_bindings']))
        self.assertFalse(self.decision['clinical_validity'])

    def test_limitations_and_exposure_retained(self):
        for b in self.decision['family_bindings']:
            old=s.pointer(self.manifest,b['historical_manifest_pointer'])
            self.assertEqual(b['limitations'],{k:old[k] for k in b['limitations']})
        self.assertEqual(self.ready['holds_exposure_and_source_limits']['confirmation_exposure'],
                         s.read(s.ROOT/s.base.LIST)['confirmation_exposure'])

    def test_updated_overall_reasons_not_scope_unadopted(self):
        status=self.ready['current_34_family_overall']
        self.assertIsNone(status['value'])
        self.assertEqual(status['resolved_reason'],'Design scope is now adopted')
        self.assertEqual(len(status['remaining_reasons']),3)
        self.assertNotIn('population',str(status['remaining_reasons']).lower())

    def test_historical_results_not_relabelled_new_beta(self):
        value=self.ready['currently_feasible']
        self.assertEqual(value['historical_scope'],s.read(s.ROOT/s.base.LIST)['historical_scope'])
        self.assertEqual(value['historical_scope']['families'],16)
        self.assertFalse(value['new_beta_results_claimed'])
        self.assertTrue(value['category_results_unchanged'])

    def test_next_bundle_remains_proposal(self):
        bundle=self.ready['next_bundled_recommendation']
        self.assertEqual(bundle['proposal']['status'],'recommendation_only_not_adopted')
        self.assertTrue(bundle['no_runtime_adoption_from_reference'])
        self.assertFalse(bundle['proposal']['implementation_if_separately_approved']['now_authorized'])
        self.assertEqual(bundle['aggregation_rule_reference'],s.read(s.ROOT/s.base.proposal.SPEC)['aggregation_proposal'])

    def test_no_overall_calls_ranking_or_invented_reuse_counts(self):
        self.assertFalse(self.ready['model_overall_arithmetic'])
        self.assertIsNone(self.ready['rankings'])
        self.assertEqual(self.ready['paid_calls'],0)
        self.assertFalse(self.ready['next_implementation_authorized'])
        self.assertIsNone(self.ready['evidence_diagnostic_only']['future_reusable_score_count'])
        self.assertEqual(self.ready['spending_unchanged'],s.read(s.ROOT/s.base.LIST)['spending'])

    def test_reproduction(self):
        self.assertEqual((self.decision,self.ready),s.generate())

    def test_manifest_tamper_fails(self):
        real=s.digest
        with patch.object(s,'digest',side_effect=lambda p:'0'*64 if str(p).endswith('s96_beta_subset_manifest.json') else real(p)):
            with self.assertRaisesRegex(ValueError,'Historical artifact changed|manifest bytes changed'):s.generate()

    def test_expanded_authority_fails(self):
        a=deepcopy(self.decision['authority']);a['not_authorized'].remove('paid_calls')
        with self.assertRaisesRegex(ValueError,'Authority expanded'):s.validate_authority(a)

    def test_no_overwrite_even_partial_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);p=root/s.DECISION;p.parent.mkdir(parents=True);p.touch()
            with patch.object(s,'ROOT',root),patch.object(s,'outputs',return_value={s.DECISION:'x',s.READINESS:'y'}),patch('sys.argv',['scope','--save']):
                with self.assertRaisesRegex(ValueError,'overwrite'):s.main()
            self.assertEqual(p.read_bytes(),b'')
            self.assertFalse((root/s.READINESS).exists())

    def test_no_network_or_scoring(self):
        with s.base.reporting_only():
            with self.assertRaises(AssertionError):socket.create_connection(('example.com',443))
            with self.assertRaises(AssertionError):s.history.standalone.score.combine(None,None,None,None)

    def test_frozen_receipts_and_sources_unchanged(self):
        for p,h in self.ready['preservation']['historical_artifact_sha256'].items():
            self.assertEqual(s.digest(s.ROOT/p),h)
        for p,h in self.ready['source_sha256'].items():self.assertEqual(s.digest(s.ROOT/p),h)


if __name__=='__main__':unittest.main()
