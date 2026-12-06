"""Read-only regression checks against the closed diagnostic; never resend."""
import base64
import json
import socket
import unittest
from unittest.mock import patch
from benchmark.partner_beta import finer_pilot_live_v1 as l
from benchmark.partner_beta import finer_pilot_v1 as p


class ClosedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(socket,'socket',side_effect=AssertionError('No network')):cls.r=l.replay()
    def test_exact_terminal_counts(self):
        s=self.r['budget'];self.assertTrue(s['unit']['closed']);self.assertEqual(s['dispatches'],1)
        self.assertEqual([x['state'] for x in s['requests']],['rejected'])
        self.assertEqual(s['unit']['stop_reason'],'first_failure_no_retry')
    def test_saved_response_reproduces_rejection(self):
        row=self.r['budget']['requests'][0];m=p.read(p.ROOT/l.MANIFEST)
        body=base64.b64decode(row['capture']['raw_base64']);value,bill,reason=l.decode(m,m['requests'][0],200,body)
        self.assertIsNone(value);self.assertEqual(reason,'format_or_provider');self.assertEqual(bill,row['billing'])
        raw=json.loads(body);self.assertEqual(raw['status'],'completed')
        text=''.join(c['text'] for st in raw['steps'] if st.get('type')=='model_output' for c in st.get('content',[]) if c.get('type')=='text')
        v=json.loads(text);self.assertEqual([a['boundary_concern'] for a in v['assessments'] if a['state']=='graded'],['none','none'])
    def test_no_silent_partial_scores(self):
        r=self.r['ordinal_inventory'];self.assertEqual(r['criterion_counts']['planned'],40)
        self.assertEqual(r['criterion_counts']['missing_judgments'],40)
        self.assertEqual(r['criterion_counts']['valid_point'],0);self.assertIsNone(r['overall'])
        self.assertFalse(self.r['repeat_readout']['repeat_rule_met'])
    def test_cost_and_holds(self):
        b=self.r['budget'];self.assertEqual(b['aggregate_estimated_reserved_usd'],'28.724209')
        self.assertEqual(b['remaining_usd'],'21.275791');self.assertEqual(b['historical_holds_usd'],'23.000000')
        self.assertEqual(b['new_token_estimate_usd'],'0.004080');self.assertFalse(b['invoice_verified'])
    def test_sources_and_ready_receipt_preserved(self):
        a=p.read(p.ROOT/l.AUTHORITY)
        for path,h in a['implementation_and_test_sha256'].items():self.assertEqual(p.digest(p.ROOT/path),h)
        for path,h in l.OLD_LEDGERS.items():self.assertEqual(p.digest(p.ROOT/path),h)


if __name__=='__main__':unittest.main()
