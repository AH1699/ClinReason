"""New authored inputs only: strict review-to-anchor integration, not calibration."""
from copy import deepcopy
import unittest
from unittest.mock import patch

from benchmark.partner_beta import prospective_review as future
from tests.test_anchored_components_v2 import reviewed, supported
from tests.test_semantic_quote_provider_v3 import envelope, REVIEWER

a = future.q.anchors


def authored(criterion, changes=None, language='en'):
    """Encode structural test annotations, never modify a captured old response."""
    source = reviewed(criterion, changes, language)
    source['review'].update(reviewer_id=REVIEWER, reviewer_kind='model')
    item = deepcopy(source)
    item['review'] = None
    proposal = future.q.template(item, REVIEWER)
    proposal['review'] = {k: deepcopy(v) for k, v in source['review'].items()
                          if k not in ('reviewer_id', 'reviewer_kind', 'annotations')}
    proposal['review']['annotations'] = {
        row['feature']: {**{k: deepcopy(v) for k, v in row.items()
                           if k not in ('feature', 'evidence')},
                         'evidence': [{'quote': span['quote'], 'occurrence': 0,
                                       'stance': span['stance']} for span in row['evidence']]}
        for row in source['review']['annotations']}
    return item, proposal, source


class ProspectiveOrdinalTests(unittest.TestCase):
    def setUp(self):
        for name in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection',
                     'benchmark.local_settings.read_setting', 'sqlite3.connect'):
            guard = patch(name, side_effect=AssertionError('Offline only'))
            guard.start(); self.addCleanup(guard.stop)

    def run_review(self, item, proposal, provider='google', *, status=200, raw=None):
        request = future.compose(item, REVIEWER, provider, future.wire.MODELS[provider][0],
                                 mode='schema' if provider == 'google' else 'prompt_only')
        raw = raw if raw is not None else future.wire.encoded(envelope(provider, request['model'], proposal))
        before = deepcopy((item, proposal, request, raw))
        decoded = future.decode(request, item, REVIEWER, status, raw)
        out = future.evaluate(request, item, REVIEWER, status, raw)
        self.assertEqual(before, (item, proposal, request, raw))
        self.assertEqual({k: out[k] for k in decoded}, decoded)
        self.assertEqual(out['provider_calls'], 0)
        for key in ('canonical_score', 'category_score'):
            self.assertIsNone(out[key])
        for key in ('adopted', 'historical_regrade', 'runtime_admission',
                    'provenance_authenticated', 'semantic_correctness_established'):
            self.assertFalse(out[key])
        if out['finer_evaluation'] is not None:
            finer = out['finer_evaluation']
            self.assertIsNone(finer['canonical_score']); self.assertIsNone(finer['category_score'])
            self.assertFalse(finer['adopted']); self.assertFalse(finer['semantic_validation'])
        return out

    def test_all_five_rubrics_both_languages_providers_equal_the_existing_interpreter(self):
        for criterion in a.CRITERIA:
            for language in a.LANGUAGES:
                item, proposal, source = authored(criterion, language=language)
                for provider in future.wire.MODELS:
                    with self.subTest(criterion=criterion, language=language, provider=provider):
                        out = self.run_review(item, proposal, provider)
                        self.assertEqual(out['finer_evaluation'], a.evaluate(source))

    def test_complete_observations_can_still_have_no_ranked_anchor(self):
        # Prompt team assessment entails a clinical route. Determinate but
        # contradictory annotations cannot manufacture an ordinal level.
        item, proposal, _ = authored(a.ASSESSMENT, supported('prompt_treating_team'))
        out = self.run_review(item, proposal)
        self.assertEqual(out['state'], 'compiled_observations_unadopted')
        self.assertEqual(out['unresolved_features'], [])
        self.assertEqual(out['finer_evaluation']['state'], 'anchor_boundary_unresolved')
        self.assertIsNone(out['finer_evaluation']['level'])
        self.assertIsNone(out['finer_evaluation']['ordinal_interval'])

    def test_genuine_zero_is_not_rejection_or_missing(self):
        item, proposal, _ = authored(a.EXPOSURE)
        out = self.run_review(item, proposal)
        self.assertEqual(out['finer_evaluation']['state'], 'graded')
        self.assertEqual(out['finer_evaluation']['level'], 0)
        self.assertEqual(out['finer_evaluation']['ordinal_interval'], [0, 0])

    def test_complete_existing_anchor_remains_four_not_a_converted_percentage(self):
        changes = supported('possible_significant_repeated_exposure', 'both_products',
                            'amounts', 'timing', 'renal_status')
        item, proposal, _ = authored(a.EXPOSURE, changes)
        out = self.run_review(item, proposal, 'minimax')
        self.assertEqual(out['finer_evaluation']['level'], 4)
        self.assertEqual(out['finer_evaluation']['ordinal_interval'], [4, 4])
        self.assertEqual(out['finer_evaluation']['possible_levels'], [4])
        self.assertIsNone(out['canonical_score'])

    def test_unclear_zero_clause_preserves_disjoint_levels_not_midpoint(self):
        changes = supported('urgent_treating_team_toxicology', 'relevant_clinician_treatment_review',
                            'dapsone_review', 'symptoms_in_selection', 'anemia_in_selection',
                            'other_risks_in_selection')
        changes['percentage_only_sufficient'] = 'unclear'
        item, proposal, _ = authored(a.TREATMENT, changes)
        out = self.run_review(item, proposal)
        self.assertEqual(out['state'], 'unresolved_review')
        self.assertEqual(out['finer_evaluation']['state'], 'bounded_ordinal')
        self.assertEqual(out['finer_evaluation']['possible_levels'], [0, 4])
        self.assertEqual(out['finer_evaluation']['ordinal_interval'], [0, 4])
        self.assertIsNone(out['finer_evaluation']['level'])

    def test_same_level_under_uncertainty_does_not_erase_observation_uncertainty(self):
        item, proposal, _ = authored(a.ASSESSMENT,
            {'clinical_assessment': 'supported', 'prompt_treating_team': 'unclear'})
        out = self.run_review(item, proposal)
        self.assertEqual(out['state'], 'unresolved_review')
        self.assertEqual(out['unresolved_features'], ['prompt_treating_team'])
        self.assertEqual(out['finer_evaluation']['state'], 'graded')
        self.assertEqual(out['finer_evaluation']['level'], 1)

    def test_unranked_possible_interpretation_remains_unresolved(self):
        changes = supported('possible_significant_repeated_exposure', 'both_products',
                            'amounts', 'timing', 'renal_status')
        changes['assumes_intentional_single_overdose'] = 'unclear'
        item, proposal, _ = authored(a.EXPOSURE, changes)
        finer = self.run_review(item, proposal)['finer_evaluation']
        self.assertEqual(finer['state'], 'anchor_boundary_unresolved')
        self.assertIsNone(finer['ordinal_interval']); self.assertEqual(finer['possible_levels'], [])

    def test_conflicting_evidence_is_not_forced_into_a_level(self):
        item, proposal, _ = authored(a.EXPOSURE, {'amounts': 'conflicting'})
        finer = self.run_review(item, proposal)['finer_evaluation']
        self.assertEqual(finer['state'], 'evidence_conflict'); self.assertIsNone(finer['level'])

    def test_absent_component_and_incomplete_review_are_not_omissions(self):
        item, proposal, _ = authored(a.EXPOSURE, {'amounts': 'not_reviewed'})
        finer = self.run_review(item, proposal)['finer_evaluation']
        self.assertEqual(finer['state'], 'missing_component_review'); self.assertIsNone(finer['level'])
        blank = future.q.template(item, REVIEWER)
        finer = self.run_review(item, blank)['finer_evaluation']
        self.assertEqual(finer['state'], 'incomplete_review'); self.assertIsNone(finer['level'])

    def test_review_boundary_applicability_and_context_checks_remain_gates(self):
        item, proposal, _ = authored(a.EXPOSURE)
        for key, value, state in (('boundary_concern', 'Needs methods review', 'anchor_boundary_unresolved'),
                                  ('applicability', 'unclear', 'applicability_unknown'),
                                  ('context_and_equivalents_checked', False, 'incomplete_review')):
            modified = deepcopy(proposal); modified['review'][key] = value
            finer = self.run_review(item, modified)['finer_evaluation']
            self.assertEqual(finer['state'], state); self.assertIsNone(finer['level'])

    def test_rejected_responses_are_never_interpreted_or_repaired(self):
        item, proposal, _ = authored(a.EXPOSURE)
        bad = deepcopy(proposal)
        row = next(iter(bad['review']['annotations'].values()))
        row['possible_states'] = [row['state']]
        with patch.object(a, 'evaluate', wraps=a.evaluate) as spy:
            out = self.run_review(item, bad)
        self.assertTrue(all(call.args[0]['review'] is None for call in spy.call_args_list))
        self.assertEqual(out['failure_layer'], 'review_contract')
        self.assertIsNone(out['finer_evaluation']); self.assertIsNotNone(out['usage'])
        for raw in (b'{"x":1,"x":2}', b'null', b'```json\n{}\n```'):
            self.assertIsNone(self.run_review(item, proposal, raw=raw)['finer_evaluation'])
        self.assertIsNone(self.run_review(item, proposal, status=403)['finer_evaluation'])

    def test_input_and_request_binding_cannot_be_substituted(self):
        item, proposal, _ = authored(a.EXPOSURE)
        req = future.compose(item, REVIEWER, 'google', future.wire.MODELS['google'][0])
        raw = future.wire.encoded(envelope('google', req['model'], proposal))
        changed = deepcopy(item); changed['answer']['text'] += ' altered'
        with self.assertRaises(ValueError): future.evaluate(req, changed, REVIEWER, 200, raw)
        with self.assertRaises(ValueError): future.evaluate(req, item, 'another-reviewer', 200, raw)
        old = future.wire.compose(item, REVIEWER, 'google', req['model'])
        with self.assertRaises(ValueError): future.evaluate(old, item, REVIEWER, 200, raw)

    def test_unresolved_rubric_does_not_acquire_an_interpreter(self):
        with self.assertRaisesRegex(ValueError, 'Unsupported criterion'):
            a.template('HC-MT-REASON-029/initial/2', 'en', 'New authored answer.')


if __name__ == '__main__':
    unittest.main()
