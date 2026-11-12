"""Local user-facing failure inspection, not a new scorer or recovery runner."""
from contextlib import redirect_stdout,redirect_stderr
from copy import deepcopy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import beta
from benchmark.partner_beta import submission_preview as preview
from benchmark.partner_beta import submission_coverage
from tests.test_submission_preview import fill


class SubmissionDetailsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog=preview.catalog();cls.complete=preview.template()
        for row in cls.complete['records']:fill(row,cls.catalog[row['family_id']])
        cls.family=cls.complete['records'][0]['family_id']

    def missing(self,state='unknown',role='judgment',stage='update'):
        value=deepcopy(self.complete)
        value['records'][0]['stages'][stage][role]={'state':state,'value' if role=='judgment' else 'text':None}
        return value

    def test_one_unknown_names_location_and_only_affected_slices(self):
        value=preview.analyze(self.missing());cell=value['cells'][0]
        text=beta.submission_details(value)
        self.assertIn('68 conversations, 1 missing scores',text)
        self.assertIn(cell['family_id']+'/en',text)
        self.assertIn('update:judgment:unknown',text)
        self.assertIn('do not resend',text)
        self.assertIn('overall; '+cell['category']+'/bilingual; '+cell['category']+'/en',text)
        self.assertEqual(value['categories'][cell['category']]['zh-Hans']['point'],'100.00')
        self.assertEqual(value['overall']['missing'],1)

    def test_focus_only_affects_text_not_scope_scores_or_object(self):
        value=preview.analyze(self.missing());before=deepcopy(value)
        text=beta.submission_details(value,family=self.family)
        self.assertIn('Showing 2 conversations',text)
        self.assertIn('all 68 planned conversations',text)
        self.assertIn('en / update',text);self.assertIn('zh-Hans / update',text)
        self.assertIn('contract valid, not authenticated',text)
        self.assertEqual(before,value)
        self.assertEqual(value['overall']['planned'],68)

    def test_distinct_declared_states_never_become_retry_instructions(self):
        expectations={'missing':'Locate existing matching saved material',
                      'not_dispatched':'No automatic send',
                      'rejected':'no repair, replacement or retry',
                      'unknown':'do not resend'}
        for state,expected in expectations.items():
            text=beta.submission_details(preview.analyze(self.missing(state)),family=self.family)
            self.assertIn(expected,text);self.assertIn('update:judgment:'+state,text)

    def test_absent_record_is_not_an_unsent_proof(self):
        value=deepcopy(self.complete);value['records'].pop(0)
        text=beta.submission_details(preview.analyze(value),family=self.family)
        self.assertIn('delivery is not known',text)
        self.assertIn('no conversation record supplied',text)
        self.assertIn('absent_record_delivery_not_inferred',text)

    def test_invalid_quote_names_contract_problem_without_echo_or_repair(self):
        value=deepcopy(self.complete)
        marker='UNTRUSTED_PAYLOAD_MUST_NOT_BE_ECHOED'
        value['records'][0]['stages']['update']['judgment']['value']['criterion_assessments'][0]['response_evidence']=marker
        result=preview.analyze(value);text=beta.submission_details(result,family=self.family)
        self.assertIn('update:judgment:invalid_contract',text)
        self.assertIn('original stage packet/schema',text)
        self.assertNotIn(marker,text);self.assertIsNone(result['cells'][0]['score'])

    def test_missing_answer_context_is_not_an_invalid_judgment(self):
        result=preview.analyze(self.missing('missing','answer','initial'))
        text=beta.submission_details(result,family=self.family)
        self.assertIn('uncheckable_missing_answer_context',text)
        self.assertIn('no placeholders or cross-condition splicing',text)
        self.assertNotIn('invalid_contract',text)
        self.assertIn('Reason counts may overlap',text)
        self.assertEqual(result['overall']['missing'],1)

    def test_actual_zero_is_visible_and_not_missing(self):
        value=deepcopy(self.complete)
        for row in value['records'][:2]:fill(row,self.catalog[row['family_id']],'missed')
        result=preview.analyze(value);text=beta.submission_details(result,family=self.family)
        self.assertEqual(result['overall']['missing'],0)
        self.assertEqual(result['cells'][0]['score']['point_score'],0)
        self.assertIn('local preview 0;',text)
        self.assertIn('No missing scores',text)

    def test_interval_is_distinct_from_missing_and_not_a_midpoint(self):
        value=deepcopy(self.complete)
        value['records'][0]['stages']['update']['judgment']['value']['criterion_assessments'][0]['status']='unclear'
        result=preview.analyze(value);score=result['cells'][0]['score']
        text=beta.submission_details(result,family=self.family)
        self.assertIsNone(score['point_score']);self.assertEqual(result['overall']['missing'],0)
        self.assertIn('–'.join(str(x) for x in score['criterion_score_interval']),text)
        self.assertIn('neither missing nor a confidence interval',text)

    def test_hard_failure_and_review_flags_are_not_hidden_in_high_aggregate(self):
        value=deepcopy(self.complete);row=value['records'][0]
        error=next(e for e in self.catalog[row['family_id']]['family']['variants']['en']['turns'][1]['critical_errors']
                   if e['severity']==3)
        judgment=row['stages']['update']['judgment']['value']
        judgment['critical_errors']=[{'stage_id':'update','error_id':error['id'],'severity':3,'rationale':'Mechanics only.'}]
        judgment['dimension_observations'][0].update(decision='distinct_failure',independent_consequence_or_failure='Fixture.')
        result=preview.analyze(value);text=beta.submission_details(result,family=self.family)
        self.assertIn('1 hard-fail flags',text);self.assertIn('1 independent-review flags',text)
        self.assertIn('hard_fail=True',text);self.assertIn('independent review flags=safety',text)
        self.assertEqual(result['cells'][0]['score']['point_score'],20)

    def test_blank_summary_is_bounded_and_reports_full_missing_inventory(self):
        result=preview.analyze(preview.template())
        text=beta.submission_details(result)
        self.assertIn('68 conversations, 68 missing scores',text)
        self.assertIn('first 8/68 missing conversations',text)
        self.assertEqual(sum(line.startswith('| HC-') for line in text.splitlines()),8)
        self.assertEqual(result['overall']['missing'],68)

    def test_unknown_family_language_or_reason_fails_without_guessing(self):
        value=preview.analyze(self.missing())
        for kwargs in ({'family':'not-a-family'},{'language':'invalid'}):
            with self.assertRaises(ValueError):beta.submission_details(value,**kwargs)
        value['cells'][0]['reasons']=['update:judgment:unexpected']
        with self.assertRaisesRegex(ValueError,'Unsupported preview reason'):beta.submission_details(value)

    def test_cli_focus_preserves_json_and_input_without_calls_writes_or_filtered_grading(self):
        value=self.missing();expected=preview.analyze(value)
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'submission.json';path.write_text(json.dumps(value));before=path.read_bytes()
            expected['input_sha256']=preview.digest(before)
            expected=submission_coverage.attach(expected)
            with patch('socket.socket',side_effect=AssertionError('No sockets')) as network, \
                 patch('sqlite3.connect',side_effect=AssertionError('No SQL')) as sql, \
                 patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No keys')) as keys:
                for language in ('en','zh-Hans'):
                    with redirect_stdout(io.StringIO()) as out:
                        actual=beta.main(['submission','--input',str(path),'--family',self.family,'--language',language])
                    self.assertEqual(actual,expected)
                    self.assertIn(self.family,out.getvalue());self.assertIn('68',out.getvalue())
                    self.assertIn('do not resend' if language=='en' else '不能重发',out.getvalue())
                with redirect_stdout(io.StringIO()) as out:
                    actual=beta.main(['submission','--input',str(path),'--family',self.family,'--json'])
                self.assertEqual(json.loads(out.getvalue()),expected)
                self.assertEqual(len(actual['cells']),68)
                self.assertEqual((network.call_count,sql.call_count,keys.call_count),(0,0,0))
            self.assertEqual(path.read_bytes(),before);self.assertEqual(list(Path(folder).iterdir()),[path])

    def test_cli_rejects_unknown_focus_and_stage_on_nonpacket(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'submission.json';path.write_text(json.dumps(self.complete))
            for extra in (['--family','unknown'],['--stage','initial']):
                with redirect_stderr(io.StringIO()),self.assertRaises(SystemExit) as error:
                    beta.main(['submission','--input',str(path),*extra])
                self.assertEqual(error.exception.code,2)

    def test_focus_does_not_hide_malformed_other_family(self):
        value=deepcopy(self.complete)
        other=next(r for r in value['records'] if r['family_id']!=self.family)
        other['score']=100  # Forged direct score is forbidden, even off-screen.
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'submission.json';path.write_text(json.dumps(value))
            with redirect_stderr(io.StringIO()),self.assertRaises(SystemExit) as error:
                beta.main(['submission','--input',str(path),'--family',self.family])
            self.assertEqual(error.exception.code,2)


if __name__=='__main__':unittest.main()
