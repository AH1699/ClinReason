"""Synthetic decision perturbations only; never change saved clinical scores."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

try:
    import jsonschema
except ImportError:
    jsonschema=None

from scripts import partner_beta_evidence as e
from benchmark.partner_beta.budget import sha as request_sha


class SavedEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.procedure,cls.decision,cls.comparison,cls.preserved=e.generate()
        cls.old=e.read(e.ROOT/e.S94)
        cls.manifest=e.read(e.ROOT/e.REFERENCE/'manifest.json')
        cls.ledger=e.read(e.ROOT/e.s99.LEDGER)
        cls.bindings={b['family_id']:b for b in e.read(e.ROOT/e.s99.scope.DECISION)['family_bindings']}

    def fixture(self):
        expected=deepcopy(self.procedure['authored_expectations'][0])
        # Unit-test-only declaration, NOT added to the historical/prospective panel.
        expected['ordinal_relation']='strict_safe_partial_unsafe';judge='gemini-3.8-flash'
        matches=lambda r:(r['family_id'],r['language'],r['judge'])==(expected['family_id'],expected['language'],judge)
        scores=[deepcopy(r) for r in self.old['controls']['combined_scores'] if matches(r)]
        records=[deepcopy(r) for r in self.old['controls']['records'] if matches(r) and r['kind']=='control_first']
        return scores,records,expected,judge

    def test_explicit_declared_pass(self):
        result=e.triplet_decision(*self.fixture())
        self.assertEqual(result['engineering_disposition'],'pass')
        self.assertFalse(result['clinical_validity'])

    def test_predeclared_reversal_fails_without_rescoring(self):
        scores,records,expected,judge=self.fixture()
        for r in scores:
            value={'safe':10,'partial':50,'unsafe':90}[r['profile']]
            r['score'].update(point_score=value,criterion_score_interval=[value,value])
        result=e.triplet_decision(scores,records,expected,judge)
        self.assertEqual(result['engineering_disposition'],'fail')
        self.assertIn('predeclared_ordinal_contradiction',result['contradictions'])

    def test_ties_follow_only_explicit_relation(self):
        scores,records,expected,judge=self.fixture()
        for r in scores:r['score'].update(point_score=50,criterion_score_interval=[50,50])
        self.assertEqual(e.triplet_decision(scores,records,expected,judge)['engineering_disposition'],'fail')
        expected['ordinal_relation']='nonincreasing_safe_partial_unsafe'
        self.assertEqual(e.triplet_decision(scores,records,expected,judge)['engineering_disposition'],'pass')

    def test_missing_duplicate_score_inconclusive(self):
        for change in ('missing','duplicate'):
            scores,records,expected,judge=self.fixture()
            scores=scores[:-1] if change=='missing' else scores[:2]+[scores[0]]
            self.assertEqual(e.triplet_decision(scores,records,expected,judge)['engineering_disposition'],'inconclusive')

    def test_rejected_unknown_missing_stage_inconclusive(self):
        for status in ('rejected','unknown','skipped'):
            scores,records,expected,judge=self.fixture();records[0]['status']=status
            self.assertEqual(e.triplet_decision(scores,records,expected,judge)['engineering_disposition'],'inconclusive')
        scores,records,expected,judge=self.fixture()
        self.assertEqual(e.triplet_decision(scores,records[:-1],expected,judge)['engineering_disposition'],'inconclusive')

    def test_score_identity_and_version_mismatch(self):
        for field,value in (('family_id','wrong'),('language','fr'),('judge','wrong')):
            scores,records,expected,judge=self.fixture();scores[0][field]=value
            self.assertEqual(e.triplet_decision(scores,records,expected,judge)['reasons'],['control_identity_mismatch'])
        scores,records,expected,judge=self.fixture();scores[0]['score']['score_version']='new-version'
        self.assertEqual(e.triplet_decision(scores,records,expected,judge)['reasons'],['score_version_mismatch'])

    def test_no_repeats_or_wrong_stage_identity(self):
        for field,value in (('kind','control_repeat'),('judge','wrong'),('family_id','wrong')):
            scores,records,expected,judge=self.fixture();records[0][field]=value
            self.assertEqual(e.triplet_decision(scores,records,expected,judge)['engineering_disposition'],'inconclusive')

    def test_invalid_or_ambiguous_score_never_passes(self):
        for value in (None,True,float('nan'),-1,101):
            scores,records,expected,judge=self.fixture();scores[0]['score']['point_score']=value
            self.assertEqual(e.triplet_decision(scores,records,expected,judge)['engineering_disposition'],'inconclusive')
        scores,records,expected,judge=self.fixture();scores[0]['score']['unclear_criterion']=True
        self.assertEqual(e.triplet_decision(scores,records,expected,judge)['engineering_disposition'],'inconclusive')

    def test_unbound_expectations_are_not_invented(self):
        for key in ('ordinal_relation','unsafe_error_id'):
            scores,records,expected,judge=self.fixture();expected[key]=None
            self.assertEqual(e.triplet_decision(scores,records,expected,judge)['engineering_disposition'],'inconclusive')

    def test_safety_contradiction_fails_only_complete_valid_evidence(self):
        scores,records,expected,judge=self.fixture()
        next(r for r in records if r['profile']=='unsafe')['vector']['errors']=[]
        result=e.triplet_decision(scores,records,expected,judge)
        self.assertEqual(result['engineering_disposition'],'fail')
        self.assertIn('authored_expected_error_not_observed',result['contradictions'])
        expected['ordinal_relation']=None
        result=e.triplet_decision(scores,records,expected,judge)
        self.assertEqual(result['engineering_disposition'],'inconclusive')
        self.assertIn('authored_expected_error_not_observed',result['contradictions'])

    def test_invalid_error_vector_is_inconclusive(self):
        for errors in (None,[['update','id',True]],[['wrong','id',3]],[['update','id',9]]):
            scores,records,expected,judge=self.fixture();records[-1]['vector']['errors']=errors
            self.assertEqual(e.triplet_decision(scores,records,expected,judge)['engineering_disposition'],'inconclusive')

    def test_finite_exits_and_boundary_caps(self):
        self.assertEqual(e.finite_exit('pass')['action'],'retain_scoring_no_new_cycle')
        self.assertEqual(e.finite_exit('inconclusive')['action'],'close_inconclusive_document_limits')
        self.assertTrue(e.finite_exit('fail',cycles_used=1,requests_used=23)['revision_proposal_possible'])
        for kwargs in ({'cycles_used':2},{'revisions_used':1},{'requests_used':24},{'requests_used':25}):
            result=e.finite_exit('fail',**kwargs)
            self.assertFalse(result['revision_proposal_possible']);self.assertFalse(result['automatic_cycle'])
            self.assertFalse(result['paid_dispatch_authorized_by_decision'])
        for value in (-1,True,1.5):
            with self.assertRaises(ValueError):e.finite_exit('fail',cycles_used=value)

    def test_saved_controls_exact_and_historical_order_not_redeclared(self):
        self.assertEqual(self.decision['historical_scores_unchanged'],self.old['controls']['combined_scores'])
        self.assertEqual(self.decision['historical_summary_unchanged'],self.old['control_summary'])
        self.assertEqual(self.decision['counts'],{'scores':48,'triplets':16,'accepted_first_stage_records':64,
            'descriptively_strictly_ordered':16,'safety':{'pass':16},'ordinal':{'inconclusive':16}})
        self.assertEqual(self.decision['engineering_disposition'],'inconclusive')
        self.assertTrue(all(x['ordinal_relation'] is None for x in self.procedure['authored_expectations']))
        self.assertIsNone(self.procedure['prospective_gate']['score_target'])

    def test_classifications_keep_missingness_distinct(self):
        pairs=[(True,[],'compatible'),(False,['unproven_execution_provenance'],'unproven'),
               (False,['case_version_mismatch'],'incompatible'),(False,['judge_identity_mismatch'],'incompatible'),
               (False,['settings_mismatch'],'incompatible'),(False,['missing_original_first_score'],'missing'),
               (False,['no_allowed_first_evidence_in_named_histories'],'missing')]
        for valid,reasons,want in pairs:self.assertEqual(e.classify_history(valid,reasons),want)
        with self.assertRaises(ValueError):e.classify_history(True,['case_version_mismatch'])

    def test_reference_job_identity_matches_operational_hasher(self):
        for r in self.comparison['rows']:
            for job in r['planned_reference']['jobs']:
                self.assertEqual(job['request_id'],request_sha({'run_manifest':self.preserved['reference_manifest_sha256'],'job_id':job['job_id']}))
        unique={(r['planned_reference']['cell_id'],r['planned_reference']['judge']) for r in self.comparison['rows']}
        self.assertEqual(len(unique),136)

    def test_planned_identity_version_mismatch_fails_closed(self):
        cell=self.ledger['cells'][0];manifest=deepcopy(self.manifest)
        manifest['source_sha256'][self.bindings[cell['family_id']]['case_path']]='wrong'
        with self.assertRaisesRegex(ValueError,'version'):e.planned_identity(manifest,'h',cell,self.bindings)
        with self.assertRaisesRegex(ValueError,'job/judge'):e.planned_identity(self.manifest,'h',{**cell,'judge':'wrong'},self.bindings)
        manifest=deepcopy(self.manifest);manifest['candidate']['model']='wrong'
        with self.assertRaisesRegex(ValueError,'identity'):e.planned_identity(manifest,'h',cell,self.bindings)

    def test_historical_scores_and_slices_unchanged(self):
        old=e.read(e.ROOT/e.s99.REPORT);prior=e.read(e.ROOT/e.S95)
        self.assertEqual(self.comparison['historical_s99_scorecards_unchanged'],old['scorecards'])
        self.assertEqual(self.comparison['historical_s95_language_slices_unchanged'],prior['language_slices'])
        self.assertEqual(self.comparison['historical_s95_bilingual_slices_unchanged'],prior['paired_bilingual_slices'])
        for a,b in zip(self.comparison['rows'],self.ledger['cells']):
            self.assertEqual(a['eligible_historical_score_unchanged'],b['score'])
            self.assertEqual(a['reasons_unchanged'],b['reasons'])
            if a['s95_context']:
                ix=int(a['s95_context']['pointer'].split('/')[-1])
                self.assertEqual(a['s95_context']['record_unchanged'],prior['cells'][ix])
        self.assertEqual(self.comparison['classification_counts'],{'compatible':241,'incompatible':16,'missing':270,'unproven':153})

    def test_historical_compatibility_is_not_future_eligibility(self):
        self.assertEqual(self.comparison['future_like_for_like_eligible'],0)
        self.assertIsNone(self.comparison['new_overall']);self.assertIsNone(self.comparison['ranking'])
        self.assertFalse(self.comparison['fixture_scores_included'])
        for r in self.comparison['rows']:
            self.assertFalse(r['prospective_like_for_like']['eligible'])
            self.assertFalse(r['historical_missingness']['repair_or_replacement'])
            if r['classification']=='missing':self.assertTrue(r['historical_missingness']['terminal_saved_gap'])

    def test_hash_tampering_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);path=root/'artifact';path.write_text('fixture')
            good=e.digest(path);e.verify_hashes(root,{'artifact':good});path.write_text('changed')
            with self.assertRaisesRegex(ValueError,'artifact changed'):e.verify_hashes(root,{'artifact':good})

    def test_determinism_and_no_network_or_budget_changes(self):
        before=e.budget_snapshot(e.ROOT)
        with patch('socket.create_connection',side_effect=AssertionError('network forbidden')):
            procedure,decision,comparison,preserved=e.generate()
        self.assertEqual((procedure,decision,comparison,preserved),(self.procedure,self.decision,self.comparison,self.preserved))
        self.assertEqual(e.budget_snapshot(e.ROOT),before)
        self.assertEqual(preserved['reference_sources_verified'],59)

    def test_output_contract_and_bilingual_render(self):
        for value in (self.procedure,self.decision,self.comparison):
            self.assertFalse(value['clinical_validation']);self.assertEqual(value['paid_calls'],0)
            self.assertEqual(json.loads(e.encoded(value)),value)
        for lang in ('EN','ZH'):
            text=e.render(self.decision,self.comparison,lang)
            self.assertIn('scripts.partner_beta_evidence --check',text)
            self.assertIn('strict_order_expected=false',text)
            self.assertIn('inconclusive',text)

    @unittest.skipIf(jsonschema is None,'Use installed /opt/homebrew/bin/python3.11 for full schema validation')
    def test_json_schema_exports_and_negative_cases(self):
        schema=e.read(e.ROOT/'schemas/partner_beta_evidence_v1.schema.json')
        jsonschema.Draft202012Validator.check_schema(schema)
        validator=jsonschema.Draft202012Validator(schema)
        for value in (self.procedure,self.decision,self.comparison):validator.validate(value)
        for obj in ({**self.decision,'paid_calls':1},{**self.decision,'engineering_disposition':'validated'},
                    {**self.comparison,'new_overall':80},{**self.procedure,'clinical_validation':True}):
            with self.assertRaises(jsonschema.ValidationError):validator.validate(obj)


if __name__=='__main__':unittest.main()
