"""Fixtures are synthetic test data; saved pilot observations stay versioned."""
from contextlib import ExitStack
from copy import deepcopy
import http.client
import socket
import unittest
from unittest.mock import patch

from benchmark.partner_beta import prospective_reporting_v1 as r
from benchmark.partner_beta import atomic_operator_v1 as o
from tests.test_atomic_admission_v1 import saved_fixture_evidence
from tests.test_partner_liability_binding_v1 import MemoryEvidence,NOW


class ReportingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data,inventory=saved_fixture_evidence();reader=MemoryEvidence(data,inventory)
        cfg=o.p.shared.runner.read(o.p.ROOT/o.shared.EXAMPLE);cfg['unit_max_calls']=4
        with ExitStack() as stack:
            for obj,name in ((socket,'socket'),(http.client,'HTTPSConnection')):
                stack.enter_context(patch.object(obj,name,side_effect=AssertionError('No network')))
            stack.enter_context(patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No credentials')))
            resolver,rt=stack.enter_context(o.fixture_enrollment(reader,lambda:NOW,cfg))
            cls.report=o.run_authorized(rt.digest,'reporting-fixture',resolver=resolver)
            cls.manifest=deepcopy(rt.manifest)
        cls.bundle=o.p.shared.runner.panel()

    def test_actual_operator_to_missingness_path_default_unselected(self):
        value=r.report_operator(self.report,self.manifest,self.bundle)
        self.assertEqual(value['policy_status'],'unselected')
        self.assertIsNone(value['prospective']['overall']);self.assertFalse(value['prospective']['numeric_enabled'])
        self.assertEqual(value['prospective']['planned'],68);self.assertEqual(value['prospective']['missing'],67)
        self.assertTrue(value['prospective']['missing_is_not_zero'])
        self.assertEqual(value['canonical_complete_input']['headline']['point_cells'],1)
        for cat in value['prospective']['categories'].values():
            for lang in cat['languages'].values():self.assertIsNone(lang['value'])

    def test_explicit_preview_does_not_adopt_or_relax_complete_baseline(self):
        cfg=r.unselected_policy()
        cfg.update(arithmetic='observed_mean_within_language_equal_languages_categories',intervals='preserve_bounds_no_midpoint')
        cfg['minimum_each_language']={c:{l:1 for l in r.missing.LANGUAGES} for c in r.missing.CATEGORIES}
        value=r.report_operator(self.report,self.manifest,self.bundle,cfg,fixture_preview=True)
        self.assertEqual(value['policy_status'],'fixture_preview_not_adopted')
        self.assertFalse(value['partial_policy_adopted']);self.assertFalse(value['ninety_percent_policy_selected'])
        self.assertIsNone(value['prospective']['overall'])
        self.assertEqual(value['category_weights'],{c:'1/3' for c in r.missing.CATEGORIES})
        self.assertEqual(r.missing.ADOPTED_POLICIES,{})

    def test_missing_stage_score_and_fabricated_canonical_score_rejected(self):
        changed=deepcopy(self.report)
        changed['scorecards'][0]['fixture_scorecard']['case_cells'][0]['score']['point_score']=0
        with self.assertRaises(ValueError):r.report_operator(changed,self.manifest,self.bundle)

    def test_duplicate_accepted_stage_rejected(self):
        changed=deepcopy(self.report);changed['budget']['requests'].append(deepcopy(changed['budget']['requests'][0]))
        with self.assertRaises(ValueError):r.report_operator(changed,self.manifest,self.bundle)

    def test_incomplete_or_changed_population_refused(self):
        changed=deepcopy(self.manifest);changed['rows'].pop()
        with self.assertRaises(ValueError):r.report_operator(self.report,changed,self.bundle)
        changed=deepcopy(self.report);changed['final_closed_replay']=False
        with self.assertRaises(ValueError):r.report_operator(changed,self.manifest,self.bundle)

    def test_common_case_comparison_is_protocol_matched_and_not_ranking(self):
        value=r.compare_operators(self.report,self.manifest,self.report,self.manifest,self.bundle)
        self.assertTrue(value['protocol_compatible']);self.assertEqual(value['matched_complete'],1)
        self.assertIsNone(value['ranking']);self.assertFalse(value['comparison_numeric_eligible'])
        self.assertEqual(value['planned'],68)

    def test_operator_quality_mapping_absence_is_visible(self):
        value=r.report_operator(self.report,self.manifest,self.bundle)['quality_dimensions']
        self.assertEqual(value['status'],'unmeasured_no_adopted_mapping')
        self.assertIsNone(value['mapping_version']);self.assertIsNone(value['declared_dimensions'])
        self.assertIsNone(value['numeric_dimension_total']);self.assertFalse(value['finer_pilot_mapping_applied'])
        self.assertEqual(value['mapping_scope']['families'],34)
        self.assertFalse(value['secondary_tags_add_numeric_credit'])

    def test_full_topic_completeness_does_not_create_quality_dimensions(self):
        planned,records,protocol,_=r.operator_inputs(self.report,self.manifest,self.bundle)
        # Counterfactual metadata fixture only: no grades, scores or stage records
        # are fabricated; test that completeness alone cannot enable dimensions.
        units=[{'complete':True} for _ in planned]
        value=r.quality_status(planned,units,protocol)
        self.assertEqual(value['coverage']['topic_complete_units'],68)
        self.assertEqual(value['status'],'unmeasured_no_adopted_mapping')
        self.assertIsNone(value['dimension_values']);self.assertIsNone(value['numeric_dimension_total'])
        self.assertIsNone(value['coverage']['quality_mapped_criterion_instances'])


class FinerDiagnosticsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prepared=r.finer.build();cls.old=r.finer.v1.read(r.finer.v1.ROOT/r.finer.TEMPLATE)

    def fixtures(self):
        bank={p['packet_id']:p for p in self.prepared['payloads']};records={}
        for i,job in enumerate(self.old['requests']):
            p=bank[job['packet_id']]
            records[i]={'state':'accepted','payload_sha256':p['payload_sha256'],
                        'value':r.finer.fixture(p['packet'],p['supplements'])}
        return records

    def test_default_no_evidence_is_unmeasured_not_zero(self):
        x=r.finer_diagnostics({});self.assertEqual(x['request_state_counts'],{'not_observed':16})
        self.assertEqual(x['accepted_primary_ordinal_points'],0);self.assertIsNone(x['conditional_top_anchor_fraction'])
        self.assertEqual(x['evidence_status'],'insufficient_for_calibration_claim')
        self.assertIsNone(x['criterion_coverage']['overall'])

    def test_fixture_coverage_histogram_and_preplanned_repeat_readout(self):
        x=r.finer_diagnostics(self.fixtures(),fixture_only=True)
        self.assertEqual(x['request_state_counts'],{'accepted':16})
        self.assertEqual(x['accepted_primary_ordinal_points'],10)
        self.assertEqual(x['criterion_coverage']['criterion_counts']['planned'],40)
        self.assertEqual(x['criterion_coverage']['criterion_counts']['unmeasured_anchor'],30)
        self.assertEqual(sum(x['ordinal_distribution'].values()),10)
        self.assertEqual(len(x['repeatability']['pairs']),4)
        self.assertTrue(all(p['status']=='complete_ordinal_pair' for p in x['repeatability']['pairs']))
        self.assertFalse(x['scoring_adopted']);self.assertTrue(x['fixture_only'])

    def test_mapping_allocates_once_and_keeps_mixed_unsupported_unmeasured(self):
        x=r.finer_diagnostics(self.fixtures(),fixture_only=True);c=x['criterion_coverage']
        self.assertEqual(c['criterion_counts']['mapped']+c['criterion_counts']['mixed_unallocated'],40)
        self.assertEqual(sum(v['planned'] for v in c['dimensions'].values()),26)
        self.assertTrue(all(v['score'] is None for v in c['dimensions'].values()))
        self.assertEqual(c['dimensions']['communication']['status'],'unmeasured')
        self.assertIsNone(x['mapping']['numeric_dimension_totals']);self.assertFalse(x['mapping']['adopted'])

    def test_rejected_raw_grades_cannot_contribute(self):
        records=self.fixtures();records[0]['state']='rejected'
        x=r.finer_diagnostics(records,fixture_only=True)
        self.assertEqual(x['request_state_counts']['rejected'],1)
        self.assertLess(x['accepted_primary_ordinal_points'],10)
        self.assertEqual(x['repeatability']['pairs'][0]['status'],'missing_not_zero')

    def test_old_protocol_not_promoted(self):
        records=self.fixtures();records[0]['value']['protocol']=r.finer.v2.VERSION
        x=r.finer_diagnostics(records,fixture_only=True)
        self.assertEqual(x['request_state_counts']['unsupported_protocol'],1)
        self.assertEqual(x['historical_results_promoted'],0)

    def test_invalid_ordinal_or_payload_binding_rejected(self):
        records=self.fixtures();records[0]['payload_sha256']='0'*64
        records[1]['value']['assessments'][0]['ordinal_interval']=[0,1,2]
        x=r.finer_diagnostics(records,fixture_only=True)
        self.assertEqual(x['request_state_counts']['rejected_binding'],1)
        self.assertEqual(x['request_state_counts']['rejected_contract'],1)

    def test_fixed_population_rejects_extra_or_boolean_position(self):
        for records in ({16:{}},{True:{}}):
            with self.assertRaises(ValueError):r.finer_diagnostics(records)

    def test_closed_v2_keeps_five_accepted_one_rejected_no_repeat_claim(self):
        saved=r.finer.v1.read(r.finer.v1.ROOT/'work/finer-representation-v2/terminal.json')
        records={x['position']:{k:x[k] for k in ('state','value','payload_sha256')} for x in saved['requests']}
        x=r.finer_diagnostics(records,protocol=r.finer.v2.VERSION)
        self.assertEqual(x['request_state_counts'],{'accepted':5,'rejected':1,'not_observed':10})
        self.assertEqual(x['accepted_primary_ordinal_points'],6)
        self.assertEqual(x['criterion_coverage']['criterion_counts']['valid_point'],6)
        self.assertFalse(x['repeatability']['repeat_rule_met']);self.assertEqual(x['historical_results_promoted'],0)

    def test_saved_closed_tail_is_never_dispatched_not_unknown_delivery(self):
        from scripts.prospective_beta_report_v1 import historical
        value=historical();v1,v2=[x['diagnostic'] for x in value['closed_diagnostics_by_original_protocol']]
        self.assertEqual(v1['request_state_counts'],{'rejected':1,'not_dispatched':15})
        self.assertEqual(v2['request_state_counts'],{'accepted':5,'rejected':1,'not_dispatched':10})
        for run in (v1,v2):
            self.assertTrue(all(x['repeat_state']=='not_dispatched' for x in run['repeat_operational_states']))
            self.assertNotIn('unknown',run['request_state_counts'])
        self.assertEqual(value['aligned_v3_readiness']['request_state_counts'],{'not_observed':16})


if __name__=='__main__':unittest.main()
