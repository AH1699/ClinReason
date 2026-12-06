"""Inert API-shaped software fixtures, not provider trials or clinical gold."""
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

from benchmark.partner_beta import semantic_quote_provider_v3 as codec
from tests.test_semantic_quote_contract_v2 import authored

REVIEWER = 'authored-software-fixture'


def envelope(provider, model, proposal):
    text = codec.encoded(proposal).decode()
    if provider == 'google':
        return {'model': model, 'status': 'completed',
                'steps': [{'type': 'thought', 'signature': 'inert'},
                          {'type': 'model_output', 'content': [{'type': 'text', 'text': text}]}],
                'usage': {'total_input_tokens': 10, 'total_output_tokens': 20,
                          'total_thought_tokens': 5, 'total_tokens': 35}}
    return {'model': model, 'object': 'chat.completion', 'base_resp': {'status_code': 0},
            'choices': [{'index': 0, 'finish_reason': 'stop', 'message': {
                'role': 'assistant', 'content': text, 'reasoning_content': 'INERT, never read as final JSON'}}],
            'usage': {'prompt_tokens': 10, 'completion_tokens': 25, 'total_tokens': 35}}


class ProviderQuoteTests(unittest.TestCase):
    def setUp(self):
        self.item, self.proposal = authored()
        for name in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection',
                     'benchmark.local_settings.read_setting', 'sqlite3.connect'):
            mock = patch(name, side_effect=AssertionError('Offline pure codec only'))
            mock.start(); self.addCleanup(mock.stop)

    def request(self, provider='google', model=None):
        return codec.compose(self.item, REVIEWER, provider, model or codec.MODELS[provider][0],
                             mode='schema' if provider == 'google' else 'prompt_only')

    def check(self, request, response, status=200):
        result = codec.decode(request, self.item, REVIEWER, status, codec.encoded(response))
        self.assertIsNone(result['canonical_score']); self.assertIsNone(result['category_score'])
        self.assertFalse(result['adopted']); self.assertFalse(result['runtime_admission'])
        self.assertFalse(result['semantic_correctness_established'])
        return result

    def test_composition_and_decoder_for_all_three_exact_models(self):
        for provider, models in codec.MODELS.items():
            for model in models:
                with self.subTest(provider=provider, model=model):
                    request = self.request(provider, model)
                    roundtrip = json.loads(codec.encoded(request))
                    response = envelope(provider, model, self.proposal)
                    out = self.check(roundtrip, response)
                    self.assertEqual(out['state'], 'compiled_observations_unadopted')
                    self.assertTrue(out['machine_checkable']); self.assertTrue(out['usage_model_attributable'])
                    self.assertEqual(out['compiled_review'], codec.q.compile_proposal(self.item, REVIEWER, codec.encoded(self.proposal))['compiled_review'])
                    field = request['body']['input'] if provider == 'google' else request['body']['messages'][1]['content']
                    self.assertEqual(json.loads(field)['item'], self.item)
                    self.assertEqual(json.loads(field)['review_template'], codec.q.template(self.item, REVIEWER))
                    self.assertFalse(request['dispatch_authorized'])

    def test_google_exact_interface_and_schema_projection(self):
        request = self.request(); body = request['body']
        self.assertEqual(request['endpoint'], 'https://generativelanguage.googleapis.com/v1beta/interactions')
        self.assertEqual(request['headers_without_auth']['Api-Revision'], '2026-05-20')
        self.assertFalse(body['store']); self.assertFalse(body['stream'])
        self.assertEqual(body['generation_config'], {'thinking_level': 'low', 'max_output_tokens': 8192})
        wire = body['response_format']; self.assertEqual(wire['mime_type'], 'application/json')
        self.assertEqual(wire['type'], 'text')
        schema = wire['schema']; self.assertEqual(schema['properties']['contract']['enum'], [codec.q.VERSION])
        features = schema['properties']['review']['properties']['annotations']
        self.assertEqual(set(features['required']), set(self.item['definition']['features']))
        self.assertFalse(features['additionalProperties'])
        serialized = json.dumps(schema)
        for key in ('const', '$schema', '$comment', 'minLength', 'uniqueItems'):
            self.assertNotIn('"'+key+'":', serialized)
        with self.assertRaises(ValueError): codec.google_schema({'type': 'string', 'pattern': '.*'})

    def test_minimax_cannot_silently_use_schema_or_fallback(self):
        for model in codec.MODELS['minimax']:
            with self.assertRaisesRegex(ValueError, 'enforcement'):
                codec.compose(self.item, REVIEWER, 'minimax', model)
            request = self.request('minimax', model)
            self.assertEqual(request['endpoint'], 'https://api.minimax.io/v1/chat/completions')
            self.assertFalse(request['schema_enforcement_documented'])
            self.assertTrue(request['body']['reasoning_split'])
            self.assertEqual(request['body']['max_completion_tokens'], 8192)
            for name in ('response_format', 'tools', 'max_tokens', 'temperature', 'top_p', 'service_tier'):
                self.assertNotIn(name, request['body'])

    def test_unknown_models_modes_and_token_limits_refused_before_payload(self):
        for provider, model, mode, limit in [('google', 'gemini-unknown', 'schema', 100),
            ('google', 'gemini-3.8-flash', 'prompt_only', 100), ('other', 'x', 'schema', 100),
            ('google', 'gemini-3.8-flash', 'schema', 65537), ('google', 'gemini-3.8-flash', 'schema', True),
            ('minimax', 'MiniMax-M3', 'prompt_only', 524289), ('minimax', 'MiniMax-M3', 'prompt_only', 0)]:
            with self.subTest(provider=provider, limit=limit), self.assertRaises(ValueError):
                codec.compose(self.item, REVIEWER, provider, model, mode=mode, max_output_tokens=limit)

    def test_request_tampering_and_changed_item_or_reviewer_refused(self):
        request = self.request(); raw = codec.encoded(envelope('google', request['model'], self.proposal))
        for field, value in [('endpoint', 'https://example.invalid'), ('body_sha256', 'wrong'),
                             ('dispatch_authorized', True), ('body', {})]:
            changed = deepcopy(request); changed[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                codec.decode(changed, self.item, REVIEWER, 200, raw)
        with self.assertRaises(ValueError): codec.decode(request, self.item, 'different', 200, raw)
        changed = deepcopy(request); changed['body']['generation_config']['max_output_tokens'] = 8192.0
        with self.assertRaises(ValueError): codec.decode(changed, self.item, REVIEWER, 200, raw)
        changed = deepcopy(self.item); changed['answer']['text'] += 'x'
        with self.assertRaises(ValueError): codec.decode(request, changed, REVIEWER, 200, raw)

    def test_malformed_outer_json_stays_unknown_not_zero(self):
        request = self.request()
        for raw in (b'```json\n{}\n```', b'{"x":1,"x":2}', b'{"x":NaN}', b'\xff', b'null', b'[]', b' '*(codec.q.LIMIT+1)):
            with self.subTest(raw=raw[:20]):
                out = codec.decode(request, self.item, REVIEWER, 200, raw)
                self.assertEqual(out['state'], 'rejected_response'); self.assertIsNone(out['usage'])
                self.assertIsNone(out['canonical_score'])

    def test_bad_inner_contract_rejected_while_usage_retained(self):
        for provider in codec.MODELS:
            request = self.request(provider)
            for text in ('```json\n{}\n```', '<think>x</think>{}', '{"x":1,"x":2}', '{}'):
                response = envelope(provider, request['model'], self.proposal)
                if provider == 'google': response['steps'][-1]['content'][0]['text'] = text
                else: response['choices'][0]['message']['content'] = text
                out = self.check(request, response)
                self.assertEqual(out['state'], 'rejected_response')
                self.assertTrue(out['usage_model_attributable']); self.assertIsNotNone(out['usage'])

    def test_usage_missing_boolean_negative_or_inconsistent_is_unknown(self):
        request = self.request(); response = envelope('google', request['model'], self.proposal)
        for usage in (None, {}, {'total_input_tokens': True, 'total_output_tokens': 20, 'total_thought_tokens': 5, 'total_tokens': 26},
                      {'total_input_tokens': -1, 'total_output_tokens': 20, 'total_thought_tokens': 5, 'total_tokens': 24},
                      {'total_input_tokens': 10, 'total_output_tokens': 20, 'total_thought_tokens': 5, 'total_tokens': 99}):
            changed = deepcopy(response); changed['usage'] = usage
            out = self.check(request, changed); self.assertEqual(out['usage_state'], 'unknown')
            self.assertIsNone(out['compiled_review']); self.assertFalse(out['usage_model_attributable'])

    def test_non_success_or_wrong_model_not_attributed(self):
        request = self.request(); response = envelope('google', request['model'], self.proposal)
        out = self.check(request, response, 403); self.assertFalse(out['usage_model_attributable'])
        response['model'] = 'different'
        out = self.check(request, response); self.assertFalse(out['usage_model_attributable'])
        self.assertIsNotNone(out['usage']); self.assertIsNone(out['compiled_review'])

    def test_google_incomplete_refusal_tools_or_multiple_outputs_not_merged(self):
        request = self.request(); response = envelope('google', request['model'], self.proposal)
        for status, steps in [('in_progress', response['steps']), ('completed', []),
            ('completed', response['steps']*2), ('completed', [{'type': 'function_call'}]),
            ('completed', [{'type': 'model_output', 'content': [{'type': 'refusal'}]}]),
            ('completed', [{'type': 'model_output', 'content': [{'type': 'text', 'text': '{}'}]*2}]),
            ('completed', [None])]:
            changed = deepcopy(response); changed.update(status=status, steps=steps)
            self.assertEqual(self.check(request, changed)['state'], 'rejected_response')

    def test_minimax_length_tools_filter_reasoning_only_and_errors_refused(self):
        request = self.request('minimax'); response = envelope('minimax', request['model'], self.proposal)
        changes = []
        for reason in ('length', 'content_filter', 'tool_calls', None):
            r = deepcopy(response); r['choices'][0]['finish_reason'] = reason; changes.append(r)
        for key, val in [('content', ''), ('tool_calls', [{}]), ('refusal', 'no'), ('role', 'tool')]:
            r = deepcopy(response); r['choices'][0]['message'][key] = val; changes.append(r)
        for key, val in [('base_resp', {'status_code': 2013}), ('choices', []),
                         ('choices', response['choices']*2), ('object', 'chat.completion.chunk'), ('output_sensitive', True)]:
            r = deepcopy(response); r[key] = val; changes.append(r)
        for r in changes:
            out = self.check(request, r); self.assertEqual(out['state'], 'rejected_response')
            self.assertIsNotNone(out['usage'])

    def test_exact_quote_occurrence_stance_and_binding_remain_mandatory(self):
        request = self.request(); changes = []
        for key, val in [('quote', 'not in answer'), ('occurrence', 2), ('occurrence', True), ('stance', 'oppose')]:
            p = deepcopy(self.proposal); p['review']['annotations']['prompt_treating_team']['evidence'][0][key] = val; changes.append(p)
        for key in self.proposal['binding']:
            p = deepcopy(self.proposal); p['binding'][key] = 'wrong'; changes.append(p)
        p = deepcopy(self.proposal); p['review']['annotations'].pop('renal_monitoring'); changes.append(p)
        for p in changes:
            out = self.check(request, envelope('google', request['model'], p))
            self.assertEqual(out['state'], 'rejected_response'); self.assertIsNone(out['compiled_review'])

    def test_unreviewed_partial_boundary_and_uncertainty_are_not_absence(self):
        request = self.request(); blank = codec.q.template(self.item, REVIEWER)
        out = self.check(request, envelope('google', request['model'], blank))
        self.assertEqual(out['state'], 'unresolved_review')
        self.assertEqual(set(out['observation_states'].values()), {'not_reviewed'})
        for key, val in [('context_and_equivalents_checked', False), ('boundary_concern', 'Unresolved'), ('applicability', 'unclear')]:
            p = deepcopy(self.proposal); p['review'][key] = val
            self.assertEqual(self.check(request, envelope('google', request['model'], p))['state'], 'unresolved_review')
        p = deepcopy(self.proposal); p['review']['annotations']['renal_monitoring'].update(
            state='unclear', possible_states=['supported', 'not_observed'], evidence=[{
                'quote': 'Please contact the treating team promptly.', 'occurrence': 0, 'stance': 'unclear'}])
        out = self.check(request, envelope('google', request['model'], p))
        self.assertEqual(out['unresolved_features'], ['renal_monitoring'])
        p['review']['annotations']['renal_monitoring']['possible_states'] = ['supported', 'supported']
        self.assertEqual(self.check(request, envelope('google', request['model'], p))['state'], 'rejected_response')


if __name__ == '__main__': unittest.main()
