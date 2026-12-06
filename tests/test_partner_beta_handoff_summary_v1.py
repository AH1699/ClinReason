from contextlib import ExitStack,redirect_stdout
from copy import deepcopy
from io import StringIO
import http.client
import socket
import sqlite3
import unittest
from unittest.mock import patch

from scripts import partner_beta_handoff_summary_v1 as s


class HandoffSummaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.view=s.load()

    def test_saved_route_is_read_only_without_network_or_credentials(self):
        receipt_before=s.digest(s.ROOT/s.RECEIPT)
        with ExitStack() as stack:
            for obj,name in ((socket,'socket'),(http.client,'HTTPSConnection'),(sqlite3,'connect')):
                stack.enter_context(patch.object(obj,name,side_effect=AssertionError('No provider or ledger I/O')))
            stack.enter_context(patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No credentials')))
            view=s.load();s.render(view,'en');s.render(view,'zh')
        self.assertEqual(view,self.view);self.assertEqual(receipt_before,s.digest(s.ROOT/s.RECEIPT))

    def test_sealed_artifact_drift_is_refused(self):
        with patch.object(s,'digest',return_value='0'*64):
            with self.assertRaises(ValueError):s.load()

    def test_bilingual_reference_scores_and_denominators_preserved(self):
        for lang in ('en','zh'):
            text=s.render(self.view,lang)
            for value in ('96.65','98.21','96.96','94.79','68/68','14/14','26/26','28/28'):
                self.assertIn(value,text)
            self.assertIn('MiniMax-M3.1-Flash',text);self.assertIn('gemini-3.8-flash',text)

    def test_measured_mock_and_experimental_provenance_separate(self):
        text=s.render(self.view)
        for label in ('Saved measured reference','Software acceptance, not model performance','Calibration evidence and limitations'):
            self.assertIn(label,text)
        self.assertNotIn('Mechanical overall:',text)
        self.assertIn('not clinical validation',text)
        self.assertIn('second same-protocol measured model is not yet available',text)

    def test_policy_unselected_and_dimension_unmeasured_despite_full_topics(self):
        text=s.render(self.view)
        self.assertIn('Partial-data policy: unselected',text)
        self.assertIn('Quality dimensions: unmeasured',text)
        self.assertIn('No mapping is adopted for the 34-family scope',text)
        self.assertIn('No numerical mean/distribution target is adopted',text)
        self.assertIsNone(self.view['numeric_distribution_target'])

    def test_known_unrun_repeats_not_unknown_delivery(self):
        text=s.render(self.view)
        self.assertIn('proven never dispatched 15',text);self.assertIn('proven never dispatched 10',text)
        self.assertEqual(text.count('All four repeats were unrun'),2)
        self.assertIn('v3 contract has no live observations',text)
        self.assertIn('30 lack usable five-level anchors',text)

    def test_cost_holds_and_no_new_spending_visible(self):
        for lang in ('en','zh'):
            text=s.render(self.view,lang)
            for value in ('28.823258','21.176742','23.000000'):self.assertIn(value,text)
        self.assertIn('New cost and reservations: USD0',s.render(self.view))
        self.assertIn('Estimates are not invoices',s.render(self.view))

    def test_interval_not_midpoint_and_missing_reason_not_zero(self):
        view=deepcopy(self.view)
        view['canonical']['saved_headline'].update(point_display=None,status='complete_interval',
            scoring_interval={'lower_display':'72.25','upper_display':'89.75'})
        view['operator_reporting']['prospective']['missing']=1
        view['operator_reporting']['missing_reasons']={'update:judge:unknown':1,'absent_stored_score':1}
        text=s.render(view)
        self.assertIn('72.25–89.75',text);self.assertNotIn('81.00',text)
        self.assertIn('update:judge:unknown | 1',text);self.assertIn('absent_stored_score | 1',text)
        self.assertIn('Occurrences (may overlap)',text)

    def test_changed_policy_is_refused_not_silently_relabelled(self):
        for field,value in [('numeric_dimension_total',50),('mapping_adopted',True),('declared_dimensions',['invented'])]:
            view=deepcopy(self.view);view['operator_reporting']['quality_dimensions'][field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):s.render(view)
        view=deepcopy(self.view);view['operator_reporting']['prospective']['overall']={'point':80}
        with self.assertRaises(ValueError):s.render(view)

    def test_text_is_escaped_not_active_markup(self):
        view=deepcopy(self.view);view['canonical']['candidate']='<img src=x>|extra\nrow'
        text=s.render(view)
        self.assertNotIn('<img',text);self.assertIn('&lt;img src=x&gt;\\|extra row',text)

    def test_cli_uses_same_read_only_builder_and_renderer(self):
        out=StringIO()
        with redirect_stdout(out):s.main(['--language','zh'])
        self.assertEqual(out.getvalue().rstrip(),s.render(self.view,'zh').rstrip())

    def test_invalid_language_and_input_mutation_guard(self):
        before=deepcopy(self.view)
        with self.assertRaises(ValueError):s.render(self.view,'unsupported')
        s.render(self.view,'en');s.render(self.view,'zh');self.assertEqual(before,self.view)


if __name__=='__main__':unittest.main()
