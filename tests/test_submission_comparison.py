"""Local input compatibility and unchanged arithmetic; no provider observations."""
from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
from fractions import Fraction
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from benchmark.partner_beta import submission_comparison as c
from scripts import beta
from tests.test_submission_preview import fill

p = c.p


class SubmissionComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = p.catalog(); cls.left = p.template(); cls.right = p.template()
        for name, value, state in [('fixture-left', cls.left, 'met'), ('fixture-right', cls.right, 'partial')]:
            value['declared'].update(candidate_model=name, judge_model='fixture-judge',
                candidate_settings={'temperature':0, 'tools':[]}, judge_settings={'temperature':0})
            for row in value['records']: fill(row, cls.catalog[row['family_id']], state)

    def setUp(self):
        for name in ('socket.socket', 'socket.create_connection', 'sqlite3.connect', 'benchmark.local_settings.read_setting'):
            guard = patch(name, side_effect=AssertionError('Offline only'))
            guard.start(); self.addCleanup(guard.stop)
        for name in ('resolve_future_binding', 'compare'):
            guard = patch.object(c.coverage.policy, name, side_effect=AssertionError('No native enrollment or comparison'))
            guard.start(); self.addCleanup(guard.stop)

    def rows(self, value, category='medication_safety', language='en'):
        return [r for r in value['records'] if self.catalog[r['family_id']]['binding']['category']==category and r['language']==language]

    def missing(self, row, state='unknown'):
        row['stages']['update']['judgment']={'state':state,'value':None}

    def test_complete_comparison_reuses_original_values_and_pure_difference(self):
        left, right = deepcopy(self.left), deepcopy(self.right); before = deepcopy((left,right))
        v = c.analyze(left,right)
        self.assertEqual((left,right),before); self.assertEqual(len(v['cells']),68); self.assertEqual(len(v['rows']),10)
        self.assertEqual(v['left'],c.coverage.attach(p.analyze(left)))
        self.assertEqual(v['right'],c.coverage.attach(p.analyze(right)))
        self.assertTrue(v['eligibility']['declarations_match'])
        for row in v['rows']:
            self.assertFalse(row['withholding_reasons'])
            self.assertEqual(row['difference'],c.coverage.policy.difference(row['left']['value'],row['right']['value']))
            self.assertEqual(c.coverage.display(row['difference']),'50.00')
        self.assertFalse(v['provider_authenticated_results']); self.assertFalse(v['clinical_validation'])
        self.assertFalse(v['finer_observations_included']); self.assertIsNone(v['ranking'])

    def test_fractional_negative_differences_in_bilingual_cli_and_swapped_inputs(self):
        left,right=deepcopy(self.left),deepcopy(self.left)
        right['declared']['candidate_model']='fixture-right'
        row=self.rows(left,'triage','en')[0]
        fill(row,self.catalog[row['family_id']],'partial')
        # Exactly one 50-point reduction: English triage -50/7,
        # bilingual triage -25/7, overall -25/21 under unchanged weights.
        expected={(None,None):('25','21','1.19'),
                  ('triage',None):('25','7','3.57'),
                  ('triage','en'):('50','7','7.14')}
        with tempfile.TemporaryDirectory() as folder:
            a,b=Path(folder)/'left.json',Path(folder)/'right.json'
            a.write_bytes(c.reports.encoded(left));b.write_bytes(c.reports.encoded(right))
            before=a.read_bytes(),b.read_bytes()
            for reverse in (False,True):
                for language in p.LANGUAGES:
                    with redirect_stdout(io.StringIO()) as out:
                        value=beta.main(['submission-compare','--input',str(b if reverse else a),
                                        '--against',str(a if reverse else b),'--language',language])
                    for result in value['rows']:
                        key=result['category'],result['language']
                        if key not in expected:continue
                        numerator,denominator,magnitude=expected[key]
                        sign='' if reverse else '-'
                        self.assertEqual(result['difference']['point_exact'],
                                         {'numerator':sign+numerator,'denominator':denominator})
                        self.assertEqual(result['difference'],c.coverage.policy.difference(
                            result['left']['value'],result['right']['value']))
                        self.assertEqual(c.coverage.display(result['difference']),sign+magnitude)
                        scope=(key[0] or ('总体' if language=='zh-Hans' else 'overall'))
                        if key[0]:scope+='/'+(key[1] or 'bilingual')
                        line=next(line for line in out.getvalue().splitlines() if line.startswith('| '+scope+' |'))
                        self.assertIn('| '+sign+magnitude+' |',line)
                    self.assertEqual((value['rows'][0]['common_complete'],value['rows'][0]['both_missing']),(68,0))
                    self.assertFalse(value['historical_results_changed'])
                    self.assertEqual(value['new_paid_calls'],0)
            self.assertEqual((a.read_bytes(),b.read_bytes()),before)

    def test_equal_missing_subset_preserves_floor_but_different_subset_withholds(self):
        left, right = deepcopy(self.left), deepcopy(self.right)
        for value in (left,right):
            for cat in ('medication_safety','clinical_reasoning'):
                for lang in p.LANGUAGES:self.missing(self.rows(value,cat,lang)[0])
        v=c.analyze(left,right)
        self.assertEqual(v['rows'][0]['common_complete'],64)
        self.assertEqual(c.coverage.display(v['rows'][0]['difference']),'50.00')
        self.assertIsNone(v['left']['overall']['point'])  # Unchanged S99 full-coverage reference.
        a,b=self.rows(right)[:2];fill(a,self.catalog[a['family_id']],'partial');self.missing(b)
        v=c.analyze(left,right);row=v['rows'][0]
        self.assertEqual((row['left']['complete'],row['right']['complete']),(64,64))
        self.assertIsNotNone(row['left']['value']);self.assertIsNotNone(row['right']['value'])
        self.assertEqual(row['withholding_reasons'],['observed_case_sets_differ'])
        self.assertIsNone(row['difference']);self.assertEqual(row['common_complete'],63)
        self.assertFalse(v['common_subset_reaggregation'])
        self.assertIsNotNone(next(r for r in v['rows'] if r['category']=='triage' and r['language']=='en')['difference'])
        # 67/68 is insufficient when the missing cell is triage English.
        left,right=deepcopy(self.left),deepcopy(self.right)
        for value in (left,right):self.missing(self.rows(value,'triage','en')[0])
        v=c.analyze(left,right)
        self.assertEqual(v['rows'][0]['common_complete'],67);self.assertIsNone(v['rows'][0]['difference'])
        self.assertIn('left:coverage_below_floor',v['rows'][0]['withholding_reasons'])

    def test_settings_and_judge_mismatch_or_unspecified_never_get_difference(self):
        changes=[('candidate_settings',{}),('judge_settings',{}),('candidate_model','not_specified'),
                 ('candidate_settings',{'temperature':None}),('judge_settings',{'thinking':'unknown'}),
                 ('judge_model','another-judge'),('judge_settings',{'temperature':1}),
                 ('candidate_settings',{'temperature':False,'tools':[]})]
        for key,value in changes:
            right=deepcopy(self.right);right['declared'][key]=value
            result=c.analyze(self.left,right)
            self.assertFalse(result['eligibility']['declarations_match'])
            self.assertTrue(all(r['difference'] is None and r['withholding_reasons'] for r in result['rows']))
            self.assertEqual(c.coverage.display(result['right']['coverage_preview']['overall']),'50.00')
        blank=p.template();result=c.analyze(blank,blank)
        self.assertFalse(result['eligibility']['declarations_match'])
        self.assertEqual(result['rows'][0]['both_missing'],68)
        a,b=deepcopy(self.left),deepcopy(self.right)
        for v in (a,b):v['declared']['judge_settings']={'temperature':None}
        self.assertFalse(c.analyze(a,b)['eligibility']['declarations_match'])

    def test_zero_intervals_direction_and_safety_flags_are_retained(self):
        left,right=deepcopy(self.left),deepcopy(self.right)
        for row in right['records']:fill(row,self.catalog[row['family_id']],'missed')
        v=c.analyze(left,right)
        self.assertEqual(c.coverage.display(v['rows'][0]['right']['value']),'0.00')
        self.assertEqual(v['rows'][0]['right']['complete'],68)
        row=left['records'][0]
        row['stages']['initial']['judgment']['value']['criterion_assessments'][0]['status']='unclear'
        v=c.analyze(left,right);reverse=c.analyze(right,left)
        a,b=v['rows'][0]['difference'],reverse['rows'][0]['difference']
        self.assertEqual(a['kind'],'scoring_interval');self.assertIsNone(a['point_exact'])
        exact=lambda v:Fraction(int(v['numerator']),int(v['denominator']))
        self.assertEqual(exact(a['lower_exact']),-exact(b['upper_exact']))
        self.assertEqual(exact(a['upper_exact']),-exact(b['lower_exact']))
        row=self.rows(left,'triage','en')[0]
        error=next(e for e in self.catalog[row['family_id']]['family']['variants']['en']['turns'][1]['critical_errors'] if e['severity']==3)
        judgment=row['stages']['update']['judgment']['value']
        judgment['critical_errors']=[{'stage_id':'update','error_id':error['id'],'severity':3,'rationale':'Mechanical fixture.'}]
        judgment['dimension_observations'][0].update(decision='distinct_failure',independent_consequence_or_failure='Fixture.')
        v=c.analyze(left,right)
        self.assertEqual(v['rows'][0]['left']['hard_fail_count'],1)
        self.assertEqual(v['rows'][0]['left']['review_flagged_count'],1)

    def test_scope_case_prompt_and_extra_stage_refused_bad_evidence_stays_missing(self):
        for mutate in [lambda v:v.update(scope_sha256='0'*64),
                       lambda v:v['records'][0].update(case_hash='0'*64),
                       lambda v:v['records'][0].update(user_turns=['changed']),
                       lambda v:v['records'][0]['stages'].update(extra={})]:
            right=deepcopy(self.right);mutate(right)
            with self.assertRaises(ValueError):c.analyze(self.left,right)
        for stage in p.STAGES:
            right=deepcopy(self.right);right['records'][0]['stages'][stage]['answer']['text']='Different answer.'
            result=c.analyze(self.left,right);cell=result['cells'][0]
            self.assertIsNone(cell['right']['score'])
            self.assertIn(stage+':judgment:invalid_contract',cell['right']['reasons'])
            self.assertIsNone(result['rows'][0]['difference'])
        right=deepcopy(self.right);right['records'][0]['stages']['initial']['answer']={'state':'missing','text':None}
        cell=c.analyze(self.left,right)['cells'][0]
        self.assertIn('update:judgment:uncheckable_missing_answer_context',cell['right']['reasons'])

    def test_every_missing_state_absent_records_and_order_preserved(self):
        for state in ('missing','unknown','rejected','not_dispatched'):
            right=deepcopy(self.right);self.missing(right['records'][0],state)
            result=c.analyze(self.left,right);cell=result['cells'][0]
            self.assertIsNone(cell['right']['score']);self.assertEqual(cell['right']['reasons'],['update:judgment:'+state])
        right=deepcopy(self.right);right['records']=[]
        result=c.analyze(self.left,right)
        self.assertEqual((result['rows'][0]['right']['planned'],result['rows'][0]['right']['missing']),(68,68))
        self.assertEqual(result['cells'][0]['right']['reasons'],['absent_record_delivery_not_inferred'])
        right=deepcopy(self.right);right['records'].reverse()
        self.assertEqual(c.analyze(self.left,right)['rows'],c.analyze(self.left,self.right)['rows'])

    def test_bilingual_cli_reads_exact_inputs_and_rejects_wrong_options(self):
        with tempfile.TemporaryDirectory() as folder:
            a,b=Path(folder)/'left.json',Path(folder)/'right.json'
            a.write_bytes(c.reports.encoded(self.left));b.write_bytes(c.reports.encoded(self.right))
            before=a.read_bytes(),b.read_bytes()
            for language in p.LANGUAGES:
                with redirect_stdout(io.StringIO()) as out:
                    v=beta.main(['submission-compare','--input',str(a),'--against',str(b),'--language',language])
                self.assertIn('68/68',out.getvalue());self.assertIn('50.00',out.getvalue())
                self.assertIn('未认证' if language=='zh-Hans' else 'unverified',out.getvalue())
                self.assertEqual(v['inputs']['left_file_sha256'],hashlib.sha256(before[0]).hexdigest())
            with redirect_stdout(io.StringIO()) as out:
                v=beta.main(['submission-compare','--input',str(a),'--against',str(b),'--json'])
            self.assertEqual(json.loads(out.getvalue()),v);self.assertEqual((a.read_bytes(),b.read_bytes()),before)
            for args in [['submission-compare','--input',str(a)],['scores','--against',str(b)],
                         ['submission-compare','--input',str(a),'--against',str(b),'--finer-input',str(a)]]:
                with redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):beta.main(args)

    def test_source_drift_credentials_and_nonfinite_settings_fail(self):
        with patch.dict(c.coverage.SOURCES,{next(iter(c.coverage.SOURCES)):'0'*64}):
            with self.assertRaisesRegex(ValueError,'source changed'):c.analyze(self.left,self.right)
        for settings in [{'api_key':'never-a-real-key'},{'temperature':float('nan')}]:
            right=deepcopy(self.right);right['declared']['candidate_settings']=settings
            with self.assertRaises(ValueError):c.analyze(self.left,right)


if __name__=='__main__':unittest.main()
