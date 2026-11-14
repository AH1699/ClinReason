"""Regression for native canonical serialization, using all 14 frozen payloads."""
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

from benchmark.partner_beta import saved_assessment_live as b
from benchmark.partner_beta import saved_assessment_context as binding
from tests.test_semantic_quote_provider_v3 import envelope


class SavedContextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = b.build(b.c._utc())

    def setUp(self):
        for name in ('socket.socket', 'socket.create_connection', 'benchmark.local_settings.read_setting'):
            guard=patch(name,side_effect=AssertionError('Offline serialization regression only'))
            guard.start();self.addCleanup(guard.stop)

    def response(self, ctx):
        value=envelope(ctx['provider'],ctx['model'],b.proposal.review.q.template(ctx['item'],ctx['reviewer_id']))
        if ctx['provider']=='google':
            value['usage'].update(initial_input_tokens=10,total_cached_tokens=0,total_tool_use_tokens=0,
                input_tokens_by_modality=[{'modality':'text','tokens':10}])
        else:
            value['usage'].update(total_characters=0,prompt_tokens_details={'cached_tokens':2},
                completion_tokens_details={'reasoning_tokens':5})
            value['service_tier']='standard'
        return {'http_status':200,'raw':b.proposal.review.wire.encoded(value)}

    def test_all_fourteen_roundtrips_keep_frozen_wire_and_strict_outcome(self):
        for row in b.rows():
            with self.subTest(slot=row['original_slot']):
                original=b.context(self.plan,row); saved=json.loads(b.p.encoded(original)); before=deepcopy(saved)
                response=self.response(original)
                # Preserve the old strict failure: this is not decoder leniency.
                with self.assertRaisesRegex(ValueError,'Request/input/guidance drift'):
                    b.accounting.evaluate(self.plan['manifest'],row,saved,response)
                restored=binding.restore(saved,original)
                self.assertEqual(saved,before)
                self.assertEqual(b.p.encoded(restored['payload']),b.p.encoded(saved['payload']))
                self.assertEqual(list(restored['item']['definition']['features']),
                                 list(original['item']['definition']['features']))
                expected=b.accounting.evaluate(self.plan['manifest'],row,original,response)
                self.assertEqual(b.accounting.evaluate(self.plan['manifest'],row,restored,response),expected)
                self.assertIsNotNone(expected[0]);self.assertIsNotNone(expected[1]);self.assertFalse(expected[1]['unexpected'])
                self.assertIsNone(expected[0]['component_result']['level'])

    def test_changed_value_type_payload_review_or_array_cannot_be_restored(self):
        original=b.context(self.plan,b.rows()[0]); saved=json.loads(b.p.encoded(original))
        for kind in ('answer','boolean_type','reviewer','wire','schema_order','extra'):
            changed=deepcopy(saved)
            if kind=='answer':changed['item']['answer']['text']+=' changed'
            if kind=='boolean_type':changed['item']['answer']['complete']=1
            if kind=='reviewer':changed['reviewer_id']='other'
            if kind=='wire':changed['payload']['input']+=' '
            if kind=='schema_order':changed['quote_request']['body']['response_format']['schema']['required'].reverse()
            if kind=='extra':changed['unbound_field']=None
            with self.subTest(kind=kind), self.assertRaises(ValueError):binding.restore(changed,original)

    def test_restored_value_is_separate_and_no_historical_input_is_rewritten(self):
        original=b.context(self.plan,b.rows()[0]); saved=json.loads(b.p.encoded(original)); before=deepcopy(original)
        restored=binding.restore(saved,original);restored['item']['answer']['text']='local mutation'
        self.assertEqual(original,before)
        self.assertNotEqual(saved['item']['answer']['text'],restored['item']['answer']['text'])

    def test_installed_native_evaluator_rebinds_all_fourteen_and_pins_helper(self):
        self.assertIn(binding.SELF,self.plan['sources_sha256'])
        for row in b.rows():
            with self.subTest(slot=row['original_slot']):
                original=b.context(self.plan,row); saved=json.loads(b.p.encoded(original))
                response=self.response(original)
                expected=b.accounting.evaluate(self.plan['manifest'],row,original,response)
                self.assertEqual(b.evaluate(self.plan['manifest'],row,saved,response),expected)
                changed=deepcopy(saved);changed['item']['answer']['complete']=1
                with self.assertRaises(ValueError):b.evaluate(self.plan['manifest'],row,changed,response)


if __name__=='__main__':unittest.main()
