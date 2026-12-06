"""Finite offline report tests; mutations are private copies, never saved grades."""
from copy import deepcopy
import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from benchmark.partner_beta import saved_extension_report_v2 as v2
from tests.test_transport_timing_v1 import preservation

e=v2.e


class ReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before=preservation()
        cls.plan=e.p.read(e.p.ROOT/e.PLAN)
        cls.terminal=e.p.read(e.p.ROOT/'data/audit/saved_extension_v1_terminal.json')
        cls.old=e.p.read(e.p.ROOT/'data/audit/saved_judge_live_v3_ready.json')['record']['plan']
        cls.former=e.p.read(e.p.ROOT/'data/audit/saved_judge_live_v3_terminal.json')
        cls.baseline=e.old.saved.partial.report(e.old.saved.partial.load_saved())
        cls.original=e.p.read(e.p.ROOT/'data/audit/saved_extension_v1_readout.json')
        cls.value=v2.analyze(cls.plan,cls.terminal,cls.baseline,cls.old,cls.former)

    @classmethod
    def tearDownClass(cls):assert preservation()==cls.before

    def test_actual_results_equal_except_report_metadata(self):
        rows=self.terminal['snapshot']['requests'];accepted=[x for x in rows if x['state']=='accepted']
        self.assertEqual(len(accepted),23);self.assertTrue(all(x['failure'] is None for x in accepted))
        got=deepcopy(self.value);got.pop('category_order');got['version']=v2.prior.VERSION
        old=deepcopy(self.original)
        for key in ('registration_sha256','terminal_sha256'):old.pop(key)
        self.assertEqual(got,old)

    def test_any_nonnull_failure_rejected_in_both_units_before_analysis(self):
        for which in ('extension','previous'):
            for failure in ('failure','',False,0,{}):
                with self.subTest(which=which,failure=failure):
                    current,former=deepcopy(self.terminal),deepcopy(self.former)
                    target=current if which=='extension' else former
                    target['snapshot']['requests'][0]['failure']=failure
                    with patch.object(v2.prior,'analyze',side_effect=AssertionError('Must reject first')) as old:
                        with self.assertRaises(ValueError):v2.analyze(self.plan,current,self.baseline,self.old,former)
                        old.assert_not_called()

    def test_missing_failure_and_direct_extraction_fail_closed(self):
        current=deepcopy(self.terminal);current['snapshot']['requests'][0].pop('failure')
        with self.assertRaises(ValueError):v2.accepted_outcomes(self.plan,current)
        current['snapshot']['requests'][0]['failure']='contradiction'
        with self.assertRaises(ValueError):v2.accepted_outcomes(self.plan,current)

    def test_missing_scores_and_historical_rejection_unchanged(self):
        v=self.value
        self.assertEqual(v['execution_counts']['rejected'],1)
        self.assertEqual(v['cumulative']['complete_conversations'],17)
        self.assertEqual(v['coverage']['cumulative_valid_criterion_language_units'],105)
        self.assertIsNone(v['cumulative']['overall']['gemini']['point'])
        self.assertIsNone(v['cumulative']['categories']['triage']['gemini']['point'])
        self.assertIsNone(v['full_panel']['headline']['point'])
        self.assertFalse(v['missing_is_zero']);self.assertFalse(v['coverage_policy_adopted'])
        row=self.terminal['snapshot']['requests'][23]
        self.assertEqual(row['state'],'rejected');self.assertIn('post_response_time_overrun',row['failure'])

    def test_persisted_roundtrip_and_reordered_json_en_zh(self):
        source=deepcopy(self.value)
        with tempfile.TemporaryDirectory(prefix='clinreason-report-v2-') as directory:
            path=Path(directory)/'report.json';path.write_text(v2.dumps(source))
            actual=json.loads(path.read_text())
            self.assertEqual(actual,source)
            for scope in ('extension','cumulative','full_panel'):
                self.assertEqual(list(actual[scope]['categories']),list(v2.CATEGORY_ORDER))
            # Canonical stores may alphabetize objects. The explicit array and
            # render-time normalization still preserve the catalog sequence.
            path.write_text(json.dumps(source,sort_keys=True));sorted_copy=json.loads(path.read_text())
            self.assertEqual(sorted_copy['category_order'],list(v2.CATEGORY_ORDER))
            for lang in ('en','zh'):
                expected=v2.render(source,lang);self.assertEqual(v2.render(sorted_copy,lang),expected)
                positions=[expected.index('| '+v2.prior.display.TOPICS[c][int(lang=='zh')]+' |') for c in v2.CATEGORY_ORDER]
                self.assertEqual(positions,sorted(positions))
        self.assertEqual(self.value,source)

    def test_changed_catalog_order_or_category_set_rejected(self):
        for fault in ('order','missing','extra'):
            value=deepcopy(self.value)
            if fault=='order':value['category_order'].reverse()
            elif fault=='missing':value['extension']['categories'].pop('triage')
            else:value['full_panel']['categories']['invented']={}
            with self.subTest(fault=fault),self.assertRaises(ValueError):v2.dumps(value)

    def test_original_closed_identity_capture_guards_preserved(self):
        for fault in ('active','grade','identity','duplicate'):
            current=deepcopy(self.terminal)
            if fault=='active':current['snapshot']['unit']['closed']=False
            elif fault=='grade':current['snapshot']['requests'][0]['value']={}
            elif fault=='identity':current['snapshot']['requests'][0]['id']='wrong'
            else:current['snapshot']['requests'].append(current['snapshot']['requests'][0])
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                v2.analyze(self.plan,current,self.baseline,self.old,self.former)

    def test_live_readonly_wrapper_rejects_contradiction_before_replay(self):
        from benchmark.partner_beta import saved_extension_live_v1 as live
        current=deepcopy(self.terminal);current['snapshot']['requests'][0]['failure']='contradiction'
        with patch.object(e.p,'read',return_value=current),patch.object(live,'replay',side_effect=AssertionError('Must reject first')) as old:
            with self.assertRaises(ValueError):v2.replay()
            old.assert_not_called()


if __name__=='__main__':unittest.main()
