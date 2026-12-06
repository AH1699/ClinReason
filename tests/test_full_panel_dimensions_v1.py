import unittest
from copy import deepcopy
from fractions import Fraction
from unittest.mock import patch

from benchmark.partner_beta import full_panel_dimensions_v1 as d
from scripts import full_panel_dimensions_v1 as report


class FullPanelDimensionsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mapping=d.build_mapping()
        cls.saved=report.saved_inputs()

    def view(self,records=None,mapping=None):
        return d.diagnostic(self.mapping if mapping is None else mapping,
                            self.saved['records'] if records is None else records,fixture_only=True)

    def test_exact_scope_and_independent_mapping(self):
        m=self.mapping
        self.assertEqual((m['families'],m['criterion_count'],m['planned_bilingual_instances']),(34,223,446))
        self.assertEqual(report.CounterSafe(m['criteria']),{'primary':172,'mixed':51,'unmapped':0})
        self.assertFalse(m['finer_pilot_mapping_reused']);self.assertFalse(m['mapping_adopted'])
        d.validate_mapping(m)

    def test_every_identity_text_anchor_pointer_and_saved_note_bound(self):
        for row in self.mapping['criteria']:
            self.assertEqual(d.runner.sha(row['requirements']),row['requirements_sha256'])
            self.assertEqual(d.runner.sha(row['anchor']),row['anchor_sha256'])
            self.assertTrue(row['rationale']);self.assertTrue(row['anchor_pointer'].endswith('/'+str(row['requirement_index']-1)))
            for note in row['source_support']:self.assertEqual(d.runner.sha(note['saved_note']),note['sha256'])
            self.assertEqual(set(row['requirement_pointers']),set(d.LANGUAGES))
        self.assertEqual(sum(bool(r['source_support']) for r in self.mapping['criteria']),175)

    def test_actual_saved_coverage_and_unchanged_canonical(self):
        v=self.view();self.assertEqual(v['coverage']['valid'],446);self.assertEqual(v['coverage']['missing_judgments'],0)
        self.assertEqual(v['coverage']['primary'],344);self.assertEqual(v['coverage']['mixed'],102)
        self.assertEqual(str(self.saved['canonical_scorecard']['headline']['point_display']),'96.65')
        self.assertEqual(len(self.saved['stage_safety']),136)
        self.assertEqual(sum(x['complete_judgments'] for x in v['conversation_coverage']),68)

    def test_observed_credit_not_weighted_canonical_subscore(self):
        v=self.view()['dimensions'];self.assertEqual(v['safety']['credit_numerator']['lower'],{'numerator':152,'denominator':1})
        self.assertEqual(v['reasoning']['observed_credit_ratio']['lower'],{'numerator':331,'denominator':348})
        self.assertTrue(all(x['dimension_score'] is None for x in v.values()))

    def test_communication_unmeasured_and_narrow_coverage_not_eligibility(self):
        v=self.view();dims=v['dimensions']
        self.assertIsNone(dims['communication']['observed_credit_ratio'])
        self.assertEqual(dims['communication']['status'],'unmeasured_no_primary_criteria')
        self.assertEqual(dims['uncertainty']['valid_denominator'],2)
        self.assertEqual(dims['correctness']['valid_denominator'],12)
        self.assertIsNone(v['minimum_coverage_policy']);self.assertIsNone(v['overall_quality_score'])

    def test_all_missing_is_not_zero(self):
        v=self.view([]);self.assertEqual(v['coverage']['missing_judgments'],446)
        self.assertTrue(all(x['observed_credit_ratio'] is None for x in v['dimensions'].values()))
        self.assertEqual(v['coverage']['planned'],446)

    def test_missing_one_language_does_not_shrink_denominators(self):
        records=[r for r in self.saved['records'] if r['language']=='en']
        v=self.view(records)
        self.assertEqual(v['coverage']['planned'],446);self.assertEqual(v['coverage']['missing_judgments'],223)
        self.assertEqual(v['by_language_stage']['zh-Hans/all']['coverage']['valid'],0)
        self.assertEqual(v['by_language_stage']['zh-Hans/all']['coverage']['planned'],223)

    def test_missing_update_cannot_create_complete_conversation(self):
        records=[r for r in self.saved['records'] if '/initial/' in r['criterion_id']]
        v=self.view(records)
        self.assertEqual(sum(x['complete_judgments'] for x in v['conversation_coverage']),0)
        self.assertGreater(v['coverage']['valid'],0)

    def test_distinct_missing_reasons_preserved(self):
        records=deepcopy(self.saved['records'])
        for i,state in enumerate(('rejected','unknown','not_dispatched','dependency_blocked')):
            records[i].update(state=state,status=None)
        v=self.view(records)
        self.assertEqual(v['coverage']['missing_reasons'],{k:1 for k in ('rejected','unknown','not_dispatched','dependency_blocked')})
        self.assertEqual(v['coverage']['valid'],442)

    def test_unclear_preserves_interval_without_midpoint(self):
        records=deepcopy(self.saved['records']);records[0]['status']='unclear'
        v=self.view(records);self.assertEqual(v['coverage']['interval_only'],1)
        s=v['dimensions']['safety']['credit_numerator']
        val=lambda z:Fraction(z['numerator'],z['denominator'])
        self.assertEqual(val(s['upper'])-val(s['lower']),1)

    def test_mixed_grade_does_not_credit_each_component(self):
        ids={r['criterion_id'] for r in self.mapping['criteria'] if r['mapping_state']=='mixed'}
        records=[r for r in self.saved['records'] if r['criterion_id'] in ids]
        v=self.view(records)
        self.assertEqual(v['coverage']['valid'],102)
        self.assertTrue(all(x['valid_denominator']==0 for x in v['dimensions'].values()))
        self.assertEqual(v['secondary_credit'],0)

    def test_fixture_unmapped_and_nonapplicable_are_not_missing_or_zero(self):
        m=deepcopy(self.mapping);m['criteria'][0].update(mapping_state='unmapped',primary_dimension=None,descriptive_components=[])
        m['criteria'][1].update(applicability='nonapplicable',applicability_basis='Fixture-only predeclared inapplicability evidence')
        m['criteria'][2].update(applicability='unknown',applicability_basis='Fixture-only unresolved applicability')
        v=self.view([],m);self.assertEqual(v['coverage']['unmapped'],2)
        self.assertEqual(v['coverage']['nonapplicable'],2);self.assertEqual(v['coverage']['unknown_applicability'],2)
        self.assertEqual(v['coverage']['applicable'],442);self.assertEqual(v['coverage']['planned'],446)
        self.assertTrue(v['fixture_only'])
        with self.assertRaises(ValueError):d.diagnostic(m,[])

    def test_unjustified_nonapplicable_fails(self):
        m=deepcopy(self.mapping);m['criteria'][0]['applicability']='nonapplicable'
        with self.assertRaises(ValueError):self.view([],m)

    def test_duplicate_and_unknown_observations_fail(self):
        with self.assertRaises(ValueError):self.view(self.saved['records']+[self.saved['records'][0]])
        with self.assertRaises(ValueError):self.view([dict(self.saved['records'][0],language='fr')])

    def test_rejected_cannot_supply_grade(self):
        with self.assertRaises(ValueError):self.view([dict(self.saved['records'][0],state='rejected')])

    def test_source_text_or_assignment_tamper_fails(self):
        for field,value in [('primary_dimension','communication'),('rationale','changed'),('requirements_sha256','0'*64)]:
            m=deepcopy(self.mapping);m['criteria'][0][field]=value
            with self.assertRaises(ValueError):d.validate_mapping(m)

    def test_slices_reconcile(self):
        v=self.view()
        self.assertEqual(sum(v['by_language_stage'][l+'/'+s]['coverage']['planned'] for l in d.LANGUAGES for s in d.STAGES),446)
        self.assertEqual(sum(x['coverage']['planned'] for x in v['by_topic'].values()),446)

    def test_bilingual_render_and_no_network(self):
        from scripts.partner_beta_handoff_summary_v1 import load
        value={'mapping':self.mapping,'diagnostic':self.view(),'canonical':self.saved,'budget':load()['budget']}
        with patch('socket.create_connection',side_effect=AssertionError('Network forbidden')):
            en=report.render(value,'en');zh=report.render(value,'zh')
        self.assertIn('96.65',en);self.assertIn('不是维度总分',zh)
        self.assertIn('21.176742',en);self.assertIn('23',zh)


if __name__=='__main__':unittest.main()
