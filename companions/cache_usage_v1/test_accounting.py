import base64
import json
import unittest
from copy import deepcopy
from pathlib import Path
from . import accounting as a

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / 'work/corrected-original-batch-4/run'


class AccountingTests(unittest.TestCase):
    def setUp(self):
        self.request = json.loads((RUN/'request-40.json').read_text())
        self.capture = json.loads((RUN/'capture-40.json').read_text())['capture']
        self.data = json.loads(base64.b64decode(self.capture['raw_base64']))
        self.row = {'judge':'google', 'model':self.request['model'], 'quote':self.request['quote']}

    def test_saved_failure_fixed_prospectively_without_input_mutation(self):
        before = deepcopy(self.data)
        with self.assertRaisesRegex(ValueError, 'unhandled_usage_fields'):
            a.original.account(self.row, self.data)
        out = a.account(self.row, self.data)
        self.assertEqual(out['state'], 'consistent_conservative_estimate')
        self.assertEqual(out['input_tokens'], 5674)
        self.assertEqual(out['billed_output_tokens'], 507)
        self.assertEqual(out['token_estimate_usd'], '0.016418')
        self.assertFalse(out['cached_discount_applied'])
        self.assertEqual(out['raw_usage'], self.data['usage'])
        self.assertEqual(self.data, before)

    def test_malformed_breakdowns_fail(self):
        for bad in ([], None, {}, [{'modality':'image','tokens':1752}],
                    [{'modality':'text','tokens':1751}], [{'modality':'text','tokens':True}],
                    [{'modality':'text','tokens':-1}], [{'modality':'text','tokens':1752,'extra':0}],
                    [{'modality':'text','tokens':1752}]*2):
            with self.subTest(bad=bad):
                d=deepcopy(self.data);d['usage']['cached_tokens_by_modality']=bad
                with self.assertRaises(ValueError):a.account(self.row,d)

    def test_counters_and_unrelated_guards_still_fail(self):
        for key,value in [('total_cached_tokens',True),('total_cached_tokens',-1),
                          ('total_cached_tokens',6000),('total_tokens',1),
                          ('total_tool_use_tokens',1),('new_unknown_field',0)]:
            d=deepcopy(self.data);d['usage'][key]=value
            with self.subTest(key=key,value=value),self.assertRaises(ValueError):a.account(self.row,d)
        d=deepcopy(self.data);d['fees_uncertain']=True
        with self.assertRaises(ValueError):a.account(self.row,d)

    def test_zero_cache_and_absent_breakdown(self):
        d=deepcopy(self.data);d['usage']['total_cached_tokens']=0
        d['usage']['cached_tokens_by_modality'][0]['tokens']=0
        self.assertEqual(a.account(self.row,d)['input_tokens'],5674)
        del d['usage']['cached_tokens_by_modality']
        self.assertEqual(a.account(self.row,d),a.original.account(self.row,d))

    def test_all_prior_known_envelopes_and_reviews_unchanged(self):
        from companions.corrected_original_batch_4_unsent_v1 import collection
        for pos in range(41):
            req=json.loads((RUN/f'request-{pos:02d}.json').read_text())
            cap=json.loads((RUN/f'capture-{pos:02d}.json').read_text())['capture']
            raw=base64.b64decode(cap['raw_base64'])
            new=collection.capture(req,cap['http_status'],raw,cap['complete'])
            self.assertEqual(new['raw_sha256'],cap['raw_sha256'])
            self.assertEqual(new['raw_base64'],cap['raw_base64'])
            self.assertEqual(new['evaluation']['review_receipt'],cap['evaluation']['review_receipt'])
            self.assertEqual(new['evaluation']['answer'],cap['evaluation']['answer'])
            if pos<40:self.assertEqual(new['evaluation'],cap['evaluation'])
            else:self.assertTrue(new['evaluation']['can_continue'])
        # This test never writes a receipt or adopts the unknown historical grade.


if __name__=='__main__':unittest.main()
