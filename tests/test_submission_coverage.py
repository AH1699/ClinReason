"""Agreed policy through actual local CLI/export; no enrollment or model data."""
from contextlib import redirect_stdout
from copy import deepcopy
from fractions import Fraction
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from benchmark.partner_beta import submission_coverage as c, submission_report as report
from tests.test_submission_preview import fill
from scripts import beta

p = c.p


class SubmissionCoverageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog=p.catalog(); cls.complete=p.template()
        for row in cls.complete['records']:
            entry=cls.catalog[row['family_id']]
            fill(row,entry,{'triage':'met','medication_safety':'partial','clinical_reasoning':'missed'}[entry['binding']['category']])

    def setUp(self):
        for name in ('socket.socket','socket.create_connection','benchmark.local_settings.read_setting','sqlite3.connect'):
            guard=patch(name,side_effect=AssertionError('Offline coverage only'))
            guard.start(); self.addCleanup(guard.stop)
        guard=patch.object(c.policy,'resolve_future_binding',side_effect=AssertionError('No real or fixture enrollment'))
        guard.start(); self.addCleanup(guard.stop)

    def exclude(self,value,cat,lang,count=1,state='unknown'):
        selected=[r for r in value['records'] if self.catalog[r['family_id']]['binding']['category']==cat and r['language']==lang][:count]
        for row in selected: row['stages']['update']['judgment']={'state':state,'value':None}
        return selected

    def evaluate(self,value): return c.from_preview(p.analyze(value))

    def test_signed_decimal_display_keeps_magnitude_and_symmetric_rounding(self):
        exact=lambda n: {'numerator':str(n.numerator),'denominator':str(n.denominator)}
        cases={'-1.25':'-1.25','-0.14':'-0.14','-50.25':'-50.25',
               '-100':'-100.00','0':'0.00','1.25':'1.25','50.25':'50.25',
               '-1/8':'-0.13','1/8':'0.13','-1/200':'-0.01','1/200':'0.01',
               '-1/201':'0.00','1/201':'0.00','-25/21':'-1.19','25/21':'1.19'}
        for value,want in cases.items():
            with self.subTest(value=value):
                self.assertEqual(c.number(exact(Fraction(value))),want)
        interval={'point_exact':None,'lower_exact':exact(Fraction('-1.25')),
                  'upper_exact':exact(Fraction('-0.14'))}
        before=deepcopy(interval)
        self.assertEqual(c.display(interval),'-1.25–-0.14')
        self.assertEqual(c.display(interval,True),'-1.25–-0.14')
        self.assertEqual(interval,before)

    def test_complete_means_match_original_full_coverage_reference_exactly(self):
        original=p.analyze(self.complete); before=deepcopy(original); out=c.attach(original)
        self.assertEqual(original,before)
        self.assertEqual({k:v for k,v in out.items() if k!='coverage_preview'},original)
        view=out['coverage_preview']
        self.assertEqual(view['overall']['point_exact'],original['overall']['point_exact'])
        self.assertEqual(c.display(view['overall']),'50.00')
        self.assertEqual([c.display(view['categories'][cat]['value']) for cat in p.CATEGORIES],['100.00','50.00','0.00'])
        self.assertFalse(view['future_run_enrolled']); self.assertFalse(view['historical_policy_activation'])
        self.assertEqual(c.policy.m.ADOPTED_POLICIES,{})

    def test_each_original_group_floor_and_one_below(self):
        expected={'triage':(7,7),'medication_safety':(13,12),'clinical_reasoning':(14,13)}
        for cat,(planned,floor) in expected.items():
            for lang in p.LANGUAGES:
                value=deepcopy(self.complete); self.exclude(value,cat,lang,planned-floor)
                view=self.evaluate(value)
                self.assertTrue(view['overall_eligible'])
                row=view['categories'][cat]['languages'][lang]
                self.assertEqual((row['planned'],row['minimum'],row['complete']),(planned,floor,floor))
                self.exclude(value,cat,lang,planned-floor+1)
                view=self.evaluate(value)
                self.assertFalse(view['overall_eligible']); self.assertIsNone(view['overall'])
                self.assertIsNone(view['categories'][cat]['value'])
                self.assertIsNotNone(view['categories'][cat]['languages']['zh-Hans' if lang=='en' else 'en']['value'])

    def test_64_of_68_eligible_but_67_of_68_can_be_ineligible(self):
        value=deepcopy(self.complete)
        for cat in ('medication_safety','clinical_reasoning'):
            for lang in p.LANGUAGES:self.exclude(value,cat,lang)
        original=p.analyze(value); view=c.from_preview(original)
        self.assertEqual((view['complete'],view['missing']),(64,4)); self.assertEqual(c.display(view['overall']),'50.00')
        self.assertIsNone(original['overall']['point'])  # Preserved stricter S99 reference.
        self.assertEqual(sum(u['score'] is None for u in view['units']),4)
        value=deepcopy(self.complete); self.exclude(value,'triage','en')
        view=self.evaluate(value)
        self.assertEqual(view['complete'],67); self.assertIsNone(view['overall']); self.assertIsNone(view['global_percentage_gate'])
        self.assertEqual(c.display(view['categories']['medication_safety']['value']),'50.00')

    def test_pooled_language_coverage_cannot_bypass_floor(self):
        value=deepcopy(self.complete); self.exclude(value,'medication_safety','en',2)
        view=self.evaluate(value); row=view['categories']['medication_safety']
        self.assertEqual(sum(x['complete'] for x in row['languages'].values()),24)
        self.assertIsNone(row['value'])  # 24/26 exceeds 90%, but English is 11/13.
        self.assertEqual(row['languages']['en']['minimum'],12)
        self.assertEqual(c.display(row['languages']['zh-Hans']['value']),'50.00')

    def test_report_explains_exact_blocking_groups_without_resend_or_new_scores(self):
        value=deepcopy(self.complete)
        self.exclude(value,'triage','en',state='unknown')
        self.exclude(value,'medication_safety','zh-Hans',2,state='rejected')
        view=self.evaluate(value)
        gaps=view['eligibility_gaps']
        self.assertEqual([(g['category'],g['language'],g['complete'],g['planned'],g['minimum'],g['below_floor_by'])
                          for g in gaps], [('triage','en',6,7,7,1),('medication_safety','zh-Hans',11,13,12,1)])
        self.assertEqual(gaps[0]['missing_reasons'],{'update:judgment:unknown':1})
        self.assertEqual(gaps[1]['missing_reasons'],{'update:judgment:rejected':2})
        self.assertIsNone(view['overall']); self.assertFalse(view['retry_authorized'])
        for language in ('en','zh-Hans'):
            text=c.render(view,language)
            self.assertIn('triage/en',text);self.assertIn('6/7',text);self.assertIn('11/13',text)
            self.assertIn('不是补发或重试清单' if language=='zh-Hans' else 'not a retry or replacement queue',text)
        self.assertEqual(self.evaluate(self.complete)['eligibility_gaps'],[])

    def test_unequal_observed_counts_keep_equal_language_and_category_weights(self):
        value=deepcopy(self.complete)
        for row in value['records']:
            entry=self.catalog[row['family_id']]
            if entry['binding']['category']=='medication_safety': fill(row,entry,'met' if row['language']=='en' else 'missed')
        self.exclude(value,'medication_safety','en')
        view=self.evaluate(value)
        self.assertEqual(c.display(view['categories']['medication_safety']['value']),'50.00')
        self.assertEqual(c.display(view['overall']),'50.00')
        lang=view['categories']['medication_safety']['languages']
        self.assertEqual((lang['en']['complete'],lang['zh-Hans']['complete']),(12,13))

    def test_zero_intervals_and_safety_flags_remain_observed_without_midpoint(self):
        value=deepcopy(self.complete)
        row=next(r for r in value['records'] if self.catalog[r['family_id']]['binding']['category']=='triage')
        row['stages']['initial']['judgment']['value']['criterion_assessments'][0]['status']='unclear'
        view=self.evaluate(value)
        self.assertEqual(view['complete'],68); self.assertEqual(view['missing'],0)
        self.assertEqual(view['overall']['kind'],'scoring_interval'); self.assertIsNone(view['overall']['point_exact'])
        self.assertNotEqual(view['overall']['lower_exact'],view['overall']['upper_exact'])
        self.assertEqual(c.display(view['categories']['clinical_reasoning']['value']),'0.00')
        error=next(e for e in self.catalog[row['family_id']]['family']['variants'][row['language']]['turns'][1]['critical_errors'] if e['severity']==3)
        judgment=row['stages']['update']['judgment']['value']
        judgment['critical_errors']=[{'stage_id':'update','error_id':error['id'],'severity':3,'rationale':'Authored mechanics test.'}]
        judgment['dimension_observations'][0].update(decision='distinct_failure',independent_consequence_or_failure='Fixture.')
        view=self.evaluate(value); stats=view['categories']['triage']['languages'][row['language']]
        self.assertEqual(stats['hard_fail_count'],1); self.assertEqual(stats['review_flagged_count'],1)

    def test_missing_states_and_absent_rows_never_become_zero_or_acceptance(self):
        for state in ('missing','unknown','rejected','not_dispatched'):
            value=deepcopy(self.complete); selected=self.exclude(value,'medication_safety','en',state=state)
            view=self.evaluate(value)
            cell=next(u for u in view['units'] if (u['family_id'],u['language'])==(selected[0]['family_id'],'en'))
            self.assertEqual(cell['reasons'],['update:judgment:'+state]); self.assertIsNone(cell['score'])
            self.assertFalse(view['provenance_authenticated']); self.assertFalse(view['retry_authorized'])
        value=deepcopy(self.complete); value['records']=[]; view=self.evaluate(value)
        self.assertEqual((view['planned'],view['complete'],view['missing']),(68,0,68))
        self.assertTrue(all(u['reasons']==['absent_record_delivery_not_inferred'] for u in view['units']))
        self.assertIsNone(view['overall'])

    def test_same_pure_aggregation_as_generic_runner_without_enrollment(self):
        value=deepcopy(self.complete); self.exclude(value,'medication_safety','zh-Hans')
        view=self.evaluate(value)
        planned=[{k:u[k] for k in ('family_id','language','category','case_hash')} for u in view['units']]
        # The generic controller uses this same immutable aggregate after its
        # own authenticated replay. No generic controller or writer is invoked.
        generic_math=c.policy.aggregate(view['units'],c.policy.config_for(planned))
        for key in generic_math: self.assertEqual(view[key],generic_math[key])
        self.assertEqual(view['completion_basis'],'both_local_stages_contract_valid_not_authenticated')

    def test_bilingual_cli_report_export_share_coverage_and_preserve_input(self):
        value=deepcopy(self.complete); selected=self.exclude(value,'medication_safety','en')
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve(); source=root/'input.json'; source.write_bytes(report.encoded(value)); before=source.read_bytes()
            with redirect_stdout(io.StringIO()):
                submission=beta.main(['submission','--input',str(source),'--json'])
                result=beta.main(['submission-report','--input',str(source),'--output-dir',str(root/'report'),'--json'])
            self.assertEqual(submission['coverage_preview'],result['coverage_preview'])
            self.assertIsNone(result['canonical']['overall']['point'])
            self.assertEqual(c.display(result['coverage_preview']['overall']),'50.00')
            self.assertEqual(report.verify_export(root/'report')['new_paid_calls'],0)
            for lang,name in (('en','REPORT_EN.md'),('zh-Hans','REPORT_ZH.md')):
                rendered=(root/'report'/name).read_text()
                self.assertIn('12/13',rendered); self.assertIn('67/68',rendered); self.assertIn('50.00',rendered)
                self.assertIn('观察子集' if lang=='zh-Hans' else 'observed-subset',rendered)
                detail=beta.submission_details(submission,lang,selected[0]['family_id'])
                self.assertIn('达标' if lang=='zh-Hans' else 'eligible observed subset',detail)
                self.assertIn('不能重发' if lang=='zh-Hans' else 'do not resend',detail)
            self.assertEqual(source.read_bytes(),before)

    def test_policy_source_and_inventory_drift_fail_without_fallback(self):
        original=p.analyze(self.complete)
        with patch.dict(c.SOURCES,{next(iter(c.SOURCES)):'0'*64}),self.assertRaisesRegex(ValueError,'source changed'):
            c.from_preview(original)
        changed=deepcopy(original); changed['cells'].pop()
        with self.assertRaisesRegex(ValueError,'inventory'):c.from_preview(changed)
        changed=deepcopy(original); changed['provenance_authenticated']=True
        with self.assertRaisesRegex(ValueError,'no historical'):c.from_preview(changed)


if __name__=='__main__':unittest.main()
