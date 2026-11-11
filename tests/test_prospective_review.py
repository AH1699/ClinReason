"""Repeatable future-code tests with authored data only; no live/historical redo."""
from copy import deepcopy
import hashlib
from itertools import combinations, product
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from benchmark.partner_beta import prospective_review as future
from tests.test_semantic_quote_contract_v2 import authored
from tests.test_semantic_quote_provider_v3 import envelope, REVIEWER


class ProspectiveReviewTests(unittest.TestCase):
    def setUp(self):
        self.item, self.proposal = authored()
        for name in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection',
                     'benchmark.local_settings.read_setting', 'sqlite3.connect'):
            guard = patch(name, side_effect=AssertionError('No transport, keys or financial records'))
            guard.start(); self.addCleanup(guard.stop)

    def request(self, provider='google', model=None, item=None):
        return future.compose(item or self.item, REVIEWER, provider,
            model or future.wire.MODELS[provider][0],
            mode='schema' if provider == 'google' else 'prompt_only')

    def check(self, request, proposal=None, status=200):
        response = envelope(request['provider'], request['model'],
                            self.proposal if proposal is None else proposal)
        raw = future.wire.encoded(response)
        before = deepcopy((request, self.item, response))
        out = future.decode(request, self.item, REVIEWER, status, raw)
        self.assertEqual(before, (request, self.item, response))
        self.assertEqual(out['raw_sha256'], hashlib.sha256(raw).hexdigest())
        self.assertEqual(out['request_body_sha256'], request['body_sha256'])
        self.assertIsNone(out['canonical_score']); self.assertIsNone(out['category_score'])
        self.assertFalse(out['runtime_admission']); self.assertFalse(out['adopted'])
        self.assertFalse(out['historical_regrade']); self.assertFalse(out['semantic_correctness_established'])
        self.assertEqual(out['provider_calls'], 0)
        return out

    def test_only_guidance_changes_not_clinical_contract_wire_settings_or_identity_policy(self):
        for provider, models in future.wire.MODELS.items():
            for model in models:
                old = future.wire.compose(self.item, REVIEWER, provider, model,
                    mode='schema' if provider == 'google' else 'prompt_only')
                new = self.request(provider, model)
                self.assertNotEqual(new['body_sha256'], old['body_sha256'])
                actual = deepcopy(new['body'])
                if provider == 'google':
                    self.assertTrue(actual['system_instruction'].endswith(future.GUIDANCE))
                    actual['system_instruction'] = old['body']['system_instruction']
                else:
                    self.assertTrue(actual['messages'][0]['content'].endswith(future.GUIDANCE))
                    actual['messages'][0]['content'] = old['body']['messages'][0]['content']
                self.assertEqual(actual, old['body'])
                for key in ('endpoint', 'headers_without_auth', 'binding', 'mode', 'max_output_tokens'):
                    self.assertEqual(new[key], old[key])
                self.assertFalse(new['transport_identity_is_semantic_novelty'])
                self.assertFalse(new['dispatch_authorized']); self.assertFalse(new['live_runner_installed'])
                self.assertFalse(new['cross_field_rules_provider_enforced'])
                self.assertFalse(new['live_compatibility_verified'])

    def test_accepted_fixture_compiles_identically_for_all_inherited_models(self):
        compiled = future.q.compile_proposal(self.item, REVIEWER,
            future.wire.encoded(self.proposal))['compiled_review']
        for provider, models in future.wire.MODELS.items():
            for model in models:
                out = self.check(self.request(provider, model))
                self.assertEqual(out['state'], 'compiled_observations_unadopted')
                self.assertEqual(out['compiled_review'], compiled)
                self.assertIsNone(out['failure_layer']); self.assertTrue(out['usage_model_attributable'])

    def test_rules_match_unchanged_compiler_across_state_alternative_stance_completeness_matrix(self):
        # Mechanically exhaustive over the chosen formatting partitions, not
        # clinical correctness, independent model judgments or study evidence.
        item = future.q.anchors.template('HC-MT-MEDSAFE-019/initial/3', 'en',
                                         'Support. Oppose. Unclear. 🙂 未评审。')
        blank = future.q.template(item, REVIEWER)
        feature = next(iter(blank['review']['annotations']))
        quotes = {'support': 'Support.', 'oppose': 'Oppose.', 'unclear': 'Unclear.'}
        stance_sets = [list(s) for n in range(4) for s in combinations(quotes, n)]
        alternatives = [[], ['supported'], ['supported', 'opposed'], ['supported', 'supported'],
            ['supported', 'opposed', 'not_observed', 'conflicting'], ['supported', 'unclear'],
            ['supported', 'opposed', 'not_observed', 'conflicting', 'not_reviewed'], ['conflicting']]
        rules = future.state_rules(); cases = 0
        for state, options, stances, complete, rationale in product(rules, alternatives, stance_sets,
                                                                    (False, True), ('', 'Authored.')):
            proposal = deepcopy(blank); proposal['review']['whole_answer_reviewed'] = complete
            proposal['review']['annotations'][feature].update(state=state, possible_states=options,
                evidence=[{'quote': quotes[s], 'occurrence': 0, 'stance': s} for s in stances], rationale=rationale)
            rule = rules[state]; alt = rule['possible_states']
            alt_valid = (options == alt['exact'] if 'exact' in alt else
                alt['minimum'] <= len(options) <= alt['maximum'] and len(set(options)) == len(options)
                and set(options) <= set(alt['allowed']))
            expected = (alt_valid and set(stances) == set(rule['exact_evidence_stance_set'])
                and (not rule['nonblank_rationale_required'] or bool(rationale))
                and (not rule['whole_answer_review_required'] or complete))
            try:
                future.q.compile_proposal(item, REVIEWER, future.wire.encoded(proposal))
                actual = True
            except ValueError:
                actual = False
            self.assertEqual(actual, expected, (state, options, stances, complete, rationale)); cases += 1
        self.assertEqual(cases, 1536)

    def test_singleton_alternatives_failure_is_still_rejected_without_repair(self):
        for provider in future.wire.MODELS:
            proposal = deepcopy(self.proposal)
            for row in proposal['review']['annotations'].values():
                row['possible_states'] = [row['state']]
            out = self.check(self.request(provider), proposal)
            self.assertEqual(out['state'], 'rejected_response')
            self.assertEqual(out['failure_layer'], 'review_contract')
            self.assertIsNone(out['compiled_review']); self.assertEqual(out['observation_states'], {})
            self.assertIsNotNone(out['usage']); self.assertTrue(out['usage_model_attributable'])

    def test_missing_review_remains_missing_and_never_becomes_omission_or_zero(self):
        out = self.check(self.request(), future.q.template(self.item, REVIEWER))
        self.assertEqual(out['state'], 'unresolved_review')
        self.assertEqual(set(out['observation_states'].values()), {'not_reviewed'})
        self.assertEqual(len(out['unresolved_features']), len(self.item['definition']['features']))

    def test_uncertainty_conflict_and_boundary_remain_explicit(self):
        for state in ('unclear', 'conflicting'):
            proposal = deepcopy(self.proposal)
            row = proposal['review']['annotations']['renal_monitoring']
            row.update(state=state, possible_states=['supported', 'not_observed'] if state == 'unclear' else [],
                evidence=[{'quote': 'Please contact the treating team promptly.', 'occurrence': 0, 'stance': s}
                    for s in (['unclear'] if state == 'unclear' else ['support', 'oppose'])])
            out = self.check(self.request(), proposal)
            self.assertEqual(out['state'], 'unresolved_review')
            self.assertEqual(out['observation_states']['renal_monitoring'], state)
            self.assertEqual(out['unresolved_features'], ['renal_monitoring'])
        for key, value in (('boundary_concern', 'Unresolved methods question'),
                           ('context_and_equivalents_checked', False), ('applicability', 'unclear')):
            proposal = deepcopy(self.proposal); proposal['review'][key] = value
            self.assertEqual(self.check(self.request(), proposal)['state'], 'unresolved_review')

    def test_wrong_binding_quote_occurrence_and_stance_are_not_salvaged(self):
        for key, value in (('quote', 'Invented'), ('occurrence', 30), ('occurrence', True), ('stance', 'oppose')):
            proposal = deepcopy(self.proposal)
            proposal['review']['annotations']['prompt_treating_team']['evidence'][0][key] = value
            out = self.check(self.request(), proposal)
            self.assertEqual(out['failure_layer'], 'review_contract'); self.assertIsNone(out['compiled_review'])
        proposal = deepcopy(self.proposal); proposal['binding']['answer_sha256'] = 'changed'
        self.assertEqual(self.check(self.request(), proposal)['failure_layer'], 'review_contract')

    def test_bilingual_source_definitions_and_feature_sets_stay_identical(self):
        for criterion in future.q.anchors.CRITERIA:
            for language in future.q.anchors.LANGUAGES:
                item = future.q.anchors.template(criterion, language, '软件测试。 Software test only.')
                before = deepcopy(item); request = self.request(item=item)
                payload = json.loads(request['body']['input'])
                self.assertEqual(item, before); self.assertEqual(payload['item'], item)
                self.assertEqual(payload['output_contract'], future.q.schema(item, REVIEWER))
                self.assertEqual(payload['review_template'], future.q.template(item, REVIEWER))

    def test_request_drift_old_wire_and_wrong_reviewer_are_not_accepted(self):
        request = self.request(); raw = future.wire.encoded(envelope('google', request['model'], self.proposal))
        for key, value in (('body_sha256', 'wrong'), ('state_rules', {}), ('dispatch_authorized', True),
                           ('endpoint', 'https://example.invalid'), ('live_runner_installed', True)):
            changed = deepcopy(request); changed[key] = value
            with self.assertRaises(ValueError): future.decode(changed, self.item, REVIEWER, 200, raw)
        old = future.wire.compose(self.item, REVIEWER, 'google', request['model'])
        with self.assertRaises(ValueError): future.decode(old, self.item, REVIEWER, 200, raw)
        with self.assertRaises(ValueError): future.decode(request, self.item, 'wrong-reviewer', 200, raw)

    def test_bad_response_json_is_missing_usage_not_zero(self):
        request = self.request()
        for raw in (b'{"x":1,"x":2}', b'{"x":NaN}', b'{"x":1e999}', b'[]', b'null',
                    b'```json\n{}\n```', b'\xff', b' ' * (future.q.LIMIT + 1)):
            out = future.decode(request, self.item, REVIEWER, 200, raw)
            self.assertEqual(out['failure_layer'], 'response_json')
            self.assertEqual(out['usage_state'], 'unknown'); self.assertIsNone(out['canonical_score'])

    def test_invalid_review_json_is_not_stripped_and_preserves_usage(self):
        request = self.request('minimax')
        for text in ('```json\n{}\n```', '<think>anything</think>{}', '{}', '{"x":1e999}'):
            response = envelope('minimax', request['model'], self.proposal)
            response['choices'][0]['message']['content'] = text
            out = future.decode(request, self.item, REVIEWER, 200, future.wire.encoded(response))
            self.assertEqual(out['failure_layer'], 'review_contract')
            self.assertIsNotNone(out['usage']); self.assertIsNone(out['compiled_review'])

    def test_usage_failure_and_provider_failure_are_distinct(self):
        request = self.request('minimax'); response = envelope('minimax', request['model'], self.proposal)
        changed = deepcopy(response); changed['usage']['total_tokens'] += 1
        out = future.decode(request, self.item, REVIEWER, 200, future.wire.encoded(changed))
        self.assertEqual(out['failure_layer'], 'token_usage'); self.assertIsNone(out['usage'])
        for status, field, value in ((403, 'model', request['model']), (200, 'model', 'wrong'),
                                    (200, 'choices', []), (200, 'output_sensitive', True)):
            changed = deepcopy(response); changed[field] = value
            out = future.decode(request, self.item, REVIEWER, status, future.wire.encoded(changed))
            self.assertEqual(out['failure_layer'], 'provider_envelope')
            self.assertIsNotNone(out['usage']); self.assertIsNone(out['compiled_review'])

    def test_output_limits_modes_and_source_drift_fail_before_transport(self):
        for limit in (True, 0, 65537):
            with self.assertRaises(ValueError):
                future.compose(self.item, REVIEWER, 'google', 'gemini-3.8-flash', max_output_tokens=limit)
        with self.assertRaises(ValueError): future.compose(self.item, REVIEWER, 'minimax', 'MiniMax-M3')
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            for path in future.SOURCES:
                target = root / path; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(b'changed')
            with patch.object(future, 'ROOT', root), self.assertRaisesRegex(ValueError, 'implementation changed'):
                self.request()


if __name__ == '__main__':
    unittest.main()
