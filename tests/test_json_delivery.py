"""Explicit saved-wire software checks, not model or semantic validation.

Uses installed jsonschema only in this local engineering lane; no installation,
new model output, schema repair, provider invocation or native writer.
"""
import base64
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from jsonschema import Draft202012Validator,ValidationError
from benchmark.partner_beta import json_delivery as delivery
from benchmark.partner_beta import calibration_transport as codec

ROOT=Path(__file__).resolve().parents[1]
FOLDER=ROOT/'data/fixtures/shared_operator_v1/fresh-interpretation-calibration-v1-corrected-entry'
WIRE_SHA='66fd0e0e9ef91af1cd89d0eff0f19134a49cad3b13aee7bb870b83745d84c510'


class JsonDeliveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        closed=json.loads((ROOT/'data/provenance/shared_operator_v1'/FOLDER.name/'closed.json').read_bytes())
        events=FOLDER/'exchange-events.jsonl';raw=events.read_bytes()
        assert hashlib.sha256(raw).hexdigest()==closed['artifact_sha256'][events.name]
        bodies=[json.loads(line)['body'] for line in raw.splitlines()]
        wire=next(e for e in bodies if e['action']=='wire_entered' and e['value']['body_sha256']==WIRE_SHA)
        payload=base64.b64decode(wire['value']['body_base64']);assert hashlib.sha256(payload).hexdigest()==WIRE_SHA
        cls.payload=json.loads(payload);cls.headers=wire['value']['calibration_headers']
        capture=next(e['value'] for e in bodies if e['action']=='capture' and e['request_id']==wire['request_id'])
        cls.response=base64.b64decode(capture['body_base64'])
        assert hashlib.sha256(cls.response).hexdigest()==capture['body_sha256']
        cls.blank=json.loads(cls.payload['input'])['review_template']

    def test_actual_saved_wire_gets_only_documented_top_level_format_offline(self):
        original=deepcopy(self.payload)
        with patch('socket.socket',side_effect=AssertionError('No network')), \
             patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No credentials')):
            proposed=delivery.prospective_google_review(original,api_revision=self.headers['Api-Revision'])
        self.assertNotIn('response_format',original)
        self.assertEqual({k:v for k,v in proposed.items() if k!='response_format'},self.payload)
        self.assertEqual(original,self.payload)
        self.assertEqual(proposed['response_format']['type'],'text')
        self.assertEqual(proposed['response_format']['mime_type'],'application/json')
        self.assertNotIn('response_format',proposed['generation_config'])
        Draft202012Validator.check_schema(proposed['response_format']['schema'])
        proposed['generation_config']['max_output_tokens']=1
        self.assertEqual(original,self.payload)

    def test_original_fenced_response_still_fails_without_unwrapping_or_regrading(self):
        text=codec.wire._text('google',json.loads(self.response))
        self.assertTrue(text.startswith('```json\n') and text.endswith('\n```'))
        with self.assertRaisesRegex(ValueError,'Invalid submission JSON'):codec.local.inputs.decode(text.encode())

    def test_schema_preserves_unreviewed_unclear_and_null_without_creating_scores(self):
        schema=delivery.google_review_format(self.blank)['schema'];validator=Draft202012Validator(schema)
        validator.validate(self.blank)
        uncertain=deepcopy(self.blank);row=uncertain['annotations'][0]
        row.update(state='unclear',possible_states=['supported','opposed'],rationale='Software fixture only.')
        validator.validate(uncertain)
        self.assertFalse(uncertain['whole_answer_reviewed']);self.assertIsNone(uncertain['boundary_concern'])
        for broken in (dict(self.blank,score=100),dict(self.blank,reviewer_id='other'),dict(self.blank,whole_answer_reviewed=1)):
            with self.assertRaises(ValidationError):validator.validate(broken)

    def test_schema_does_not_replace_evidence_or_unique_feature_validation(self):
        schema=delivery.google_review_format(self.blank)['schema'];validator=Draft202012Validator(schema)
        duplicate=deepcopy(self.blank);duplicate['annotations'][1]=deepcopy(duplicate['annotations'][0])
        validator.validate(duplicate)  # Provider schema cannot establish a unique complete feature set.
        with self.assertRaisesRegex(ValueError,'duplicate feature'):
            delivery.evidence._annotations(duplicate,{'text':'x'},[r['feature'] for r in self.blank['annotations']])
        bad_quote=deepcopy(self.blank);bad_quote['annotations'][0].update(state='supported',rationale='Software fixture only.',
            evidence=[{'start':0,'end':1,'quote':'y','stance':'support'}])
        validator.validate(bad_quote)
        with self.assertRaisesRegex(ValueError,'Citation does not match'):
            delivery.evidence._annotations(bad_quote,{'text':'x'},[r['feature'] for r in self.blank['annotations']])

    def test_unsupported_transport_or_nonblank_input_cannot_be_silently_rewritten(self):
        with self.assertRaises(ValueError):delivery.prospective_google_review(self.payload,api_revision='legacy')
        with self.assertRaises(ValueError):delivery.prospective_google_review(dict(self.payload,response_format={}),api_revision='2026-05-20')
        with self.assertRaises(ValueError):delivery.prospective_google_review(dict(self.payload,model='MiniMax-M3'),api_revision='2026-05-20')
        bad_input=dict(self.payload,input='{"review_template":{},"review_template":{}}')
        with self.assertRaises(ValueError):delivery.prospective_google_review(bad_input,api_revision='2026-05-20')
        changed=deepcopy(self.blank);changed['annotations'][0]['rationale']='Existing reviewed material'
        with self.assertRaises(ValueError):delivery.google_review_format(changed)


if __name__=='__main__':unittest.main()
