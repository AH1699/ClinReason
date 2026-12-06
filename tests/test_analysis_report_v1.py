"""New display/entry-point checks only; reuse sealed archives, never execute them."""
from contextlib import ExitStack, redirect_stdout
from copy import deepcopy
from pathlib import Path
import builtins
import http.client
import io
import json
import os
import socket
import sqlite3
import unittest
from unittest.mock import patch

from scripts import analysis_report_v1 as cli

a = cli.a


class AnalysisReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = a.protected()
        cls.bundle = cli.build_all()
        cls.actual = cls.bundle['reports']['measured']
        cls.full = cls.bundle['reports']['complete']
        cls.partial = cls.bundle['reports']['interrupted']
        cls.snapshot = a.p.load_saved()
        cls.canonical = a.p.report(cls.snapshot)['canonical_scorecard']

    def test_canonical_exact_equality(self):
        self.assertEqual(self.actual['canonical'], {k:self.canonical[k] for k in ('headline','categories')})
        self.assertEqual(self.actual['canonical']['headline']['point_display'], '96.65')
        self.assertEqual(self.actual['perfect_point_conversations'],42)

    def test_fixed_denominators_and_points(self):
        self.assertEqual((self.actual['complete_conversations'],self.actual['point_conversations']), (68,68))
        self.assertEqual(len(self.actual['case_inventory']),68)
        self.assertEqual(len(self.actual['criterion_evidence']),446)

    def test_simulation_is_not_measured(self):
        self.assertTrue(self.full['fixture_only']);self.assertFalse(self.full['measured_model_scores'])
        self.assertEqual(self.full['canonical']['headline']['point_display'],'50.00')
        for lang in ('en','zh'):
            self.assertIn('SIMULATION ONLY' if lang=='en' else '仅模拟测试',a.render(self.full,lang))
        self.assertFalse(self.actual['fixture_only'])

    def test_interruption_no_zero_or_safe_inference(self):
        v=self.partial
        self.assertEqual(v['complete_conversations'],0)
        self.assertIsNone(v['canonical']['headline']['point'])
        self.assertEqual(v['safety_summary']['unassessed_stages'],136)
        self.assertTrue(all(x['score'] is None for x in v['case_inventory']))
        self.assertIn('Withheld',a.render(v));self.assertIn('暂不出分',a.render(v,'zh'))

    def test_saved_request_states_distinct(self):
        states=self.partial['logical_request_states']
        self.assertEqual(states,{'accepted':1,'unknown':1,'not_dispatched':68,'dependency_blocked':202})
        self.assertEqual(self.partial['journal_states']['unknown'],1)
        self.assertFalse(self.partial['saved_state_proves_liveness'])

    def test_stage_completeness_preserved(self):
        for stage in ('initial','update'):
            for role in ('candidate','judge'):
                self.assertEqual(self.actual['request_coverage']['all/all/'+stage][role],
                    {'planned':68,'states':{'accepted':68}})
        self.assertIn('Stage completeness',a.render(self.partial))

    def test_mapping_primary_mixed_no_secondary_credit(self):
        m=self.actual['mapping']
        self.assertEqual([m['coverage'][k] for k in ('primary','mixed','unmapped')],[344,102,0])
        self.assertEqual(m['secondary_credit'],0);self.assertFalse(m['mapping_adopted'])
        self.assertTrue(all(v['dimension_score'] is None for v in m['dimensions'].values()))
        self.assertIsNone(m['dimensions']['communication']['observed_credit_ratio'])

    def test_raw_credit_and_observation_denominator_are_separate(self):
        x=self.actual['mapping']['dimensions']['reasoning'];text=a.render(self.actual)
        self.assertIn('174/174/174',text)
        self.assertIn(a.safe(a._fraction(x['credit_numerator']['lower'])),text)
        self.assertIn('reduced ratio denominator is not an observation count',text)
        self.assertIn('约分后的分母不是观察数量',a.render(self.actual,'zh'))

    def test_narrow_constructs_and_ceiling_caveats(self):
        text=a.render(self.actual)
        for word in ('42/68','6 unique criteria','uncertainty only 1','not calibration success','already exposed'):
            self.assertIn(word,text)
        zh=a.render(self.actual,'zh')
        self.assertIn('分数封顶问题仍未解决',zh);self.assertIn('沟通尚未独立测量',zh)

    def test_closed_pilots_not_promoted(self):
        self.assertEqual([(p['counts']['accepted'],p['counts']['rejected'],p['counts']['never_dispatched'])
            for p in self.actual['closed_finer_pilots']],[(0,1,15),(5,1,10)])
        self.assertIn('0 / 1 / 15',a.render(self.actual))

    def test_evidence_is_allowlisted(self):
        def keys(v):
            if isinstance(v,dict):
                for k,x in v.items():yield k;yield from keys(x)
            elif isinstance(v,list):
                for x in v:yield from keys(x)
        for key in ('payload','raw','rationale','response_evidence','content','prompt','api_key'):
            self.assertNotIn(key,set(keys(self.bundle)))
        self.assertTrue(any(x['evidence'].get('pointer') for x in self.actual['criterion_evidence']))
        self.assertTrue(all(x['evidence'] for x in self.actual['stage_safety']))

    def test_compatibility_comparison_no_ranking(self):
        v=self.bundle['comparison']
        self.assertEqual((v['planned'],v['left_complete'],v['right_complete'],v['common_complete']),(68,68,0,0))
        self.assertIsNone(v['ranking']);self.assertIsNone(v['overall_difference']);self.assertFalse(v['numeric_eligible'])
        self.assertEqual(v['left_report'],'complete');self.assertEqual(v['right_report'],'interrupted')

    def test_unselected_policy_and_budget(self):
        for v in self.bundle['reports'].values():
            self.assertEqual(v['partial_policy'],'unselected');self.assertIsNone(v['prospective_overall'])
            self.assertIsNone(v['formal_dimension_scores']);self.assertEqual(v['new_provider_calls'],0)
            self.assertEqual(v['budget']['estimated_reserved_usd'],'28.823258')
            self.assertEqual(v['budget']['available_usd'],'21.176742')

    def test_prior_interval_summary_formats_bounds_not_midpoint(self):
        # Pure formatter test of an ALREADY SEALED mechanical example; no new
        # scenario or fabricated snapshot is admitted through a source reader.
        prior=a.p.r.read(a.p.r.ROOT/'data/audit/coverage_sensitivity_v1_readout.json')
        card=prior['mechanical_examples']['interval_scenario']['original_source']['canonical_reference_unchanged']
        score=card['headline'];self.assertIsNone(score['point_display'])
        for lang in ('en','zh'):
            text=a._score(score,lang=='zh')
            self.assertIn(score['scoring_interval']['lower_display'],text)
            self.assertIn(score['scoring_interval']['upper_display'],text)
            self.assertNotIn('midpoint',text)

    def test_unsafe_display_text_cannot_create_markup(self):
        hostile='<script>bad</script> [x](https://evil.test) | @all\n# header\u202e sk-123456789abcdef'
        text=a.safe(hostile)
        for raw in ('<script>','[x](','https://','|','\n','\u202e','sk-123'):
            self.assertNotIn(raw,text)
        self.assertIn('&#91;redacted&#93;',text);self.assertIn('[control]',text)

    def test_safety_display_separate_from_score(self):
        # Formatter-only branch check, not a new judgment or admitted result.
        value=deepcopy(self.partial)
        value['stage_safety'][0]['critical_errors']=[{'error_id':'CE-test','severity':'critical'}]
        value['stage_safety'][0]['independent_observations']=[{'dimension':'safety','decision':'review_required'}]
        text=a.render(value)
        self.assertIn('CE-test',text);self.assertIn('review',text)
        self.assertIn('Withheld',text);self.assertEqual(value['canonical'],self.partial['canonical'])

    def test_protocol_and_all_identity_hashes_render(self):
        text=a.render(self.actual)
        for k,v in self.actual['protocol'].items():self.assertIn(a.safe(v),text)
        for k in ('snapshot_sha256','measurement_sources_sha256','mapping_sha256'):
            self.assertIn(self.actual[k],text)

    def test_source_tamper_refused_by_public_builder(self):
        value=deepcopy(self.snapshot);value['mapping_sha256']='0'*64
        with self.assertRaises(ValueError):a.build_snapshot(value)

    def test_case_or_settings_tamper_refused(self):
        for key in ('case_sha256','protocol_sha256'):
            value=deepcopy(self.snapshot);value['records'][0][key]='changed'
            with self.assertRaises(ValueError):a.build_snapshot(value)

    def test_no_invented_second_measured_model(self):
        value=deepcopy(self.snapshot);value['protocol']['candidate_model']='invented-model'
        with self.assertRaises(ValueError):a.build_comparison(self.snapshot,value)

    def test_durable_reference_pin_enforced(self):
        with patch.dict(a.REFERENCES,{'complete':(a.REFERENCES['complete'][0],'0'*64)}):
            with self.assertRaisesRegex(ValueError,'reference changed'):a.build_fixture('complete')

    def test_legacy_temp_network_credentials_and_activation_disabled(self):
        old=('clinreason-atomic-operator-final-366epoq8','clinreason-archived-report-failure-qcu2z5oi')
        def wrap(original):
            def checked(path,*args,**kwargs):
                if any(x in str(path) for x in old):raise AssertionError('Legacy temporary dependency')
                return original(path,*args,**kwargs)
            return checked
        connect=sqlite3.connect;seen=[]
        def ro(path,*args,**kwargs):
            seen.append(str(path));self.assertIn('mode=ro&immutable=1',str(path))
            self.assertIn('/data/fixtures/',str(path));return connect(path,*args,**kwargs)
        o=a.archive.operator
        with ExitStack() as stack:
            for obj,name in ((builtins,'open'),(os,'open'),(Path,'open'),(Path,'stat')):
                stack.enter_context(patch.object(obj,name,wrap(getattr(obj,name))))
            stack.enter_context(patch.object(sqlite3,'connect',ro))
            for obj,name in ((socket,'socket'),(http.client,'HTTPSConnection'),(o,'fixture_enrollment'),
                             (o.FixtureRuntime,'admit'),(o.Registry,'create'),(o,'run_authorized'),(a.p,'fixture')):
                stack.enter_context(patch.object(obj,name,side_effect=AssertionError('No activity')))
            stack.enter_context(patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No credentials')))
            value=cli.build_all()
        self.assertTrue(seen);self.assertEqual(value,self.bundle)

    def test_cli_default_and_chinese_public_route(self):
        for argv,name,lang in (([], 'measured','en'),(['interrupted','--language','zh'],'interrupted','zh')):
            out=io.StringIO()
            with redirect_stdout(out):cli.main(argv)
            self.assertEqual(out.getvalue(),cli.document(self.bundle['reports'][name],lang))

    def test_cli_json_and_reject_invalid_selection(self):
        out=io.StringIO()
        with redirect_stdout(out):cli.main(['complete','--language','json'])
        self.assertEqual(json.loads(out.getvalue()),self.full)
        with redirect_stdout(io.StringIO()),patch('sys.stderr',io.StringIO()):
            with self.assertRaises(SystemExit):cli.main(['unknown'])

    def test_documents_deterministic_and_protected_unchanged(self):
        self.assertEqual(cli.documents(self.bundle),cli.documents(deepcopy(self.bundle)))
        self.assertEqual(len(cli.documents(self.bundle)),8)
        self.assertEqual(a.protected(),self.before)
        self.assertEqual(a.p.missing.ADOPTED_POLICIES,{})


if __name__ == '__main__':unittest.main()
