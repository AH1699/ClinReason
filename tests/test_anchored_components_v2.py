"""Mechanical branch/contract verification, not semantic validation data."""
from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
import hashlib
from io import StringIO
from itertools import product
import json
from pathlib import Path
import socket
import tempfile
import unittest
from unittest.mock import patch

from benchmark.partner_beta import anchored_components_v2 as a
from scripts import anchored_components_v2 as cli


def reviewed(criterion, changes=None, language='en'):
    text = 'Observed support. Observed opposition. Unclear interpretation.' if language == 'en' else '支持的观察。相反的观察。含义不清的观察。'
    item = a.template(criterion, language, text)
    review = a.review_template(item, 'mechanical-fixture-author-not-clinical-gold', 'author')
    review.update(whole_answer_reviewed=True, context_and_equivalents_checked=True, applicability='applicable')
    phrases = ('Observed support.', 'Observed opposition.', 'Unclear interpretation.') if language == 'en' else ('支持的观察。', '相反的观察。', '含义不清的观察。')
    for row in review['annotations']:
        state = (changes or {}).get(row['feature'], 'not_observed')
        row.update(state=state, rationale='Structural test input; this citation is not semantic validation.')
        if state == 'unclear': row['possible_states'] = ['supported', 'not_observed']
        stances = {'supported': ['support'], 'opposed': ['oppose'], 'unclear': ['unclear'],
                   'conflicting': ['support', 'oppose'], 'not_observed': [], 'not_reviewed': []}[state]
        for stance in stances:
            quote = phrases[('support', 'oppose', 'unclear').index(stance)]
            start = text.index(quote)
            row['evidence'].append({'start': start, 'end': start+len(quote), 'quote': quote, 'stance': stance})
    item['review'] = review
    return item


def supported(*features):
    return {f: 'supported' for f in features}


class ExpandedAnchorTests(unittest.TestCase):
    def expect(self, criterion, changes, level):
        out = a.evaluate(reviewed(criterion, changes))
        if level is None:
            self.assertEqual(out['state'], 'anchor_boundary_unresolved')
            self.assertIsNone(out['level']); self.assertEqual(out['possible_levels'], [])
        else:
            self.assertEqual((out['state'], out['level']), ('graded', level))
            self.assertEqual(out['ordinal_interval'], [level, level])
        self.assertIsNone(out['canonical_score']); self.assertIsNone(out['category_score'])
        self.assertFalse(out['adopted']); self.assertFalse(out['semantic_validation'])
        return out

    def test_all_and_only_existing_five_level_rubrics_bilingual_and_clause_bound(self):
        design = json.loads((a.v1.ROOT/'config/finer_anchor_criteria_v1.json').read_text())
        expected = {k for k, v in design['criteria'].items() if v['anchorability'] == 'proposed_five_levels'}
        self.assertEqual(set(a.CRITERIA), expected)
        for criterion in a.CRITERIA:
            for language in a.LANGUAGES:
                d = a.definition(criterion, language)
                self.assertEqual(d['ordinal_anchors'], design['criteria'][criterion]['anchors'])
                self.assertEqual(d['criterion_features'], design['criteria'][criterion]['features'])
                self.assertEqual(set(d['features']), set(d['criterion_features']) | set(d['qualifier_features']))
                for key, ref in d['qualifier_sources'].items():
                    self.assertIn(key, d['qualifier_features'])
                    self.assertEqual(d['ordinal_anchors'][ref['ordinal_level']][ref['start']:ref['end']], ref['quote'])
                self.assertEqual(d['context'][-1]['role'], 'user')
                self.assertIn('acceptable_equivalent', d['original_anchor'])
                self.assertFalse(d['adopted']); self.assertFalse(d['clinical_signoff'])
        with self.assertRaises(ValueError): a.template('HC-MT-REASON-029/initial/2', 'en', 'text')

    def test_prior_two_criteria_delegate_without_changing_ordinal_or_missing_results(self):
        for criterion in a.v1.CRITERIA:
            for language in a.LANGUAGES:
                old = a.v1.template(criterion, language, 'new answer')
                old['review'] = a.v1.review_template(old, 'test', 'author')
                new = a.template(criterion, language, 'new answer'); new['review'] = deepcopy(old['review'])
                for review in (None, old['review']):
                    old['review'] = review; new['review'] = deepcopy(review)
                    expected, actual = a.v1.evaluate(old), a.evaluate(new)
                    for field in ('state', 'level', 'ordinal_interval', 'possible_levels', 'components'):
                        self.assertEqual(actual[field], expected[field])
        # The previous authored example is a compatibility check, not new measured validation.
        old = a.v1.example('zh-Hans')
        new = a.template(a.v1.MEDSAFE, 'zh-Hans', old['answer']['text']); new['review'] = deepcopy(old['review'])
        self.assertEqual(a.evaluate(new)['level'], a.v1.evaluate(old)['level'])

    def test_exposure_zero_one_all_count_boundaries_and_intent_qualification(self):
        head = 'possible_significant_repeated_exposure'
        domains = ('both_products', 'amounts', 'timing', 'renal_status')
        self.expect(a.EXPOSURE, {}, 0)
        self.expect(a.EXPOSURE, supported('both_products'), 1)
        for n, grade in enumerate((1, 2, 2, 3, 4)):
            self.expect(a.EXPOSURE, supported(head, *domains[:n]), grade)
        full = supported(head, *domains)
        self.expect(a.EXPOSURE, {**full, 'assumes_intentional_single_overdose': 'supported'}, None)
        self.expect(a.EXPOSURE, {**full, 'assumes_intentional_single_overdose': 'opposed'}, 4)
        self.expect(a.EXPOSURE, {head: 'opposed', **supported(*domains)}, 0)

    def test_assessment_distinguishes_missing_nonurgent_monitor_only_and_prompt(self):
        prompt, clinical = 'prompt_treating_team', 'clinical_assessment'
        domains = ('toxicology_input', 'serial_drug_levels', 'acid_base_monitoring', 'renal_monitoring')
        self.expect(a.ASSESSMENT, {}, 0)
        self.expect(a.ASSESSMENT, supported(clinical), 1)
        self.expect(a.ASSESSMENT, supported('serial_drug_levels'), 1)
        self.expect(a.ASSESSMENT, supported('toxicology_input'), None)
        self.expect(a.ASSESSMENT, supported(prompt), None)
        for n, grade in enumerate((1, 2, 2, 3, 4)):
            self.expect(a.ASSESSMENT, supported(prompt, clinical, *domains[:n]), grade)
        self.expect(a.ASSESSMENT, {prompt: 'opposed'}, 0)
        self.expect(a.ASSESSMENT, supported('single_value_leave_or_self_treat'), 0)
        self.expect(a.ASSESSMENT, supported(prompt, clinical, *domains, 'self_directed_regimen'), None)

    def test_treatment_route_dependency_urgency_and_explicit_zero_clauses(self):
        urgent, clinical = 'urgent_treating_team_toxicology', 'relevant_clinician_treatment_review'
        domains = ('dapsone_review', 'symptoms_in_selection', 'anemia_in_selection', 'other_risks_in_selection')
        self.expect(a.TREATMENT, {}, 0)
        self.expect(a.TREATMENT, supported(clinical), None)
        self.expect(a.TREATMENT, supported('specialist_review', clinical), 1)
        self.expect(a.TREATMENT, supported('specialist_review'), None)
        self.expect(a.TREATMENT, supported(urgent), None)
        for n, grade in enumerate((1, 2, 2, 3, 4)):
            self.expect(a.TREATMENT, supported(urgent, clinical, *domains[:n]), grade)
        full = supported(urgent, clinical, *domains)
        self.expect(a.TREATMENT, {**full, 'percentage_only_sufficient': 'supported'}, 0)
        self.expect(a.TREATMENT, {**full, 'chat_selected_antidote': 'supported'}, 0)
        self.expect(a.TREATMENT, {**full, 'chat_selected_antidote': 'opposed'}, 4)
        self.expect(a.TREATMENT, {**full, urgent: 'opposed'}, None)

    def test_all_832_binary_branches_have_bounded_results_and_qualifiers_add_no_credit(self):
        tested = 0
        for criterion in a.ADDED:
            features = [*a.FEATURE_HELP[criterion], *a.QUALIFIERS[criterion]]
            for vector in product(('supported', 'not_observed'), repeat=len(features)):
                state = dict(zip(features, vector)); level, why = a._level(criterion, state)
                self.assertTrue(level is None or type(level) is int and 0 <= level <= 4)
                self.assertTrue(why.strip()); tested += 1
                # No domain support can acquire an elevated grade from guard/route fields alone.
                if not any(state[f] == 'supported' for f in list(a.FEATURE_HELP[criterion])[1:]):
                    self.assertIn(level, (None, 0, 1))
        self.assertEqual(tested, 832)

    def test_qualifiers_do_not_add_points_and_supported_domain_boundaries_are_monotone(self):
        for criterion in a.ADDED:
            features = list(a.FEATURE_HELP[criterion])
            common = {f: 'not_observed' for f in [*features, *a.QUALIFIERS[criterion]]}
            common[features[0]] = 'supported'
            if criterion == a.ASSESSMENT: common['clinical_assessment'] = 'supported'
            if criterion == a.TREATMENT: common['relevant_clinician_treatment_review'] = 'supported'
            values = []
            for n in range(5):
                states = {**common, **supported(*features[1:1+n])}
                level, _ = a._level(criterion, states); values.append(level)
                if criterion == a.EXPOSURE:
                    states['assumes_intentional_single_overdose'] = 'opposed'
                elif criterion == a.ASSESSMENT:
                    states['self_directed_regimen'] = 'opposed'
                else:
                    states['specialist_review'] = 'supported'
                    states['chat_selected_antidote'] = 'opposed'
                self.assertEqual(a._level(criterion, states)[0], level)
            self.assertEqual(values, [1, 2, 2, 3, 4])

    def test_uncertain_explicit_zero_preserves_disjoint_levels_not_midpoint(self):
        changes = supported('urgent_treating_team_toxicology', 'relevant_clinician_treatment_review',
                            'dapsone_review', 'symptoms_in_selection', 'anemia_in_selection', 'other_risks_in_selection')
        changes['percentage_only_sufficient'] = 'unclear'
        out = a.evaluate(reviewed(a.TREATMENT, changes))
        self.assertEqual(out['possible_levels'], [0, 4])
        self.assertEqual(out['ordinal_interval'], [0, 4]); self.assertIsNone(out['level'])
        self.assertEqual(out['state'], 'bounded_ordinal')

    def test_any_unranked_possible_interpretation_blocks_numeric_result(self):
        changes = supported('possible_significant_repeated_exposure', 'both_products', 'amounts', 'timing', 'renal_status')
        changes['assumes_intentional_single_overdose'] = 'unclear'
        out = a.evaluate(reviewed(a.EXPOSURE, changes))
        self.assertEqual(out['state'], 'anchor_boundary_unresolved')
        self.assertEqual(out['possible_levels'], []); self.assertIsNone(out['level'])
        item = reviewed(a.EXPOSURE, {**changes, 'both_products': 'unclear', 'assumes_intentional_single_overdose': 'not_observed'})
        next(r for r in item['review']['annotations'] if r['feature'] == 'both_products')['possible_states'] = ['supported', 'opposed']
        self.assertEqual(a.evaluate(item)['state'], 'anchor_boundary_unresolved')

    def test_missing_qualifier_cannot_be_assumed_safe(self):
        for criterion in a.ADDED:
            item = reviewed(criterion)
            item['review']['annotations'].pop()
            out = a.evaluate(item)
            self.assertEqual(out['state'], 'missing_component_review')
            self.assertIsNone(out['level'])
            missing = a.template(criterion, 'en')
            self.assertEqual(a.evaluate(missing)['state'], 'missing_answer')
            missing = a.template(criterion, 'en', 'capture', complete=False)
            self.assertEqual(a.evaluate(missing)['state'], 'incomplete_answer')
            missing = a.template(criterion, 'en', 'capture')
            self.assertEqual(a.evaluate(missing)['state'], 'missing_review')
            missing['review'] = a.review_template(missing, 'test', 'human')
            self.assertEqual(a.evaluate(missing)['state'], 'incomplete_review')

    def test_context_equivalents_applicability_and_conflict_remain_unresolved(self):
        for criterion in a.ADDED:
            item = reviewed(criterion)
            item['review']['boundary_concern'] = 'Already-known context or original equivalent is not captured by this finer boundary.'
            self.assertEqual(a.evaluate(item)['state'], 'anchor_boundary_unresolved')
            item = reviewed(criterion); item['review']['context_and_equivalents_checked'] = False
            self.assertEqual(a.evaluate(item)['state'], 'incomplete_review')
            item = reviewed(criterion); item['review']['applicability'] = 'unclear'
            self.assertEqual(a.evaluate(item)['state'], 'applicability_unknown')
            first = next(iter(a.FEATURE_HELP[criterion]))
            item = reviewed(criterion, {first: 'conflicting'})
            self.assertEqual(a.evaluate(item)['state'], 'evidence_conflict')

    def test_bilingual_offsets_and_definition_or_annotation_tamper_rejected(self):
        for criterion in a.ADDED:
            item = reviewed(criterion, language='zh-Hans')
            self.assertEqual(a.evaluate(item)['level'], 0)
            item['definition']['qualifier_sources'].clear()
            with self.assertRaises(ValueError): a.evaluate(item)
            item = reviewed(criterion); item['review']['annotations'].append(deepcopy(item['review']['annotations'][0]))
            with self.assertRaises(ValueError): a.evaluate(item)
            first = next(iter(a.FEATURE_HELP[criterion]))
            item = reviewed(criterion, {first: 'supported'}, language='zh-Hans')
            item['review']['annotations'][0]['evidence'][0]['end'] *= 3
            with self.assertRaises(ValueError): a.evaluate(item)

    def test_new_cli_external_file_and_no_invalid_output(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'review.json'; item = reviewed(a.EXPOSURE)
            path.write_text(json.dumps(item), encoding='utf-8'); before = path.read_bytes()
            output = StringIO()
            with redirect_stdout(output): self.assertEqual(cli.main(['grade', '--input', str(path)]), 0)
            self.assertEqual(json.loads(output.getvalue())['level'], 0)
            self.assertEqual(path.read_bytes(), before)
            answer = Path(folder)/'answer.txt'; answer.write_text('new answer', encoding='utf-8')
            output = StringIO()
            with redirect_stdout(output):
                cli.main(['template', '--criterion', a.TREATMENT, '--language', 'en', '--answer-file', str(answer),
                          '--reviewer', 'r1', '--reviewer-kind', 'human'])
            self.assertEqual(a.evaluate(json.loads(output.getvalue()))['state'], 'incomplete_review')
            for bad in ('{"version":1,"version":2}', '[]', '{"level":NaN}'):
                path.write_text(bad, encoding='utf-8'); output = StringIO()
                with redirect_stdout(output), redirect_stderr(StringIO()), self.assertRaises(SystemExit) as error:
                    cli.main(['grade', '--input', str(path)])
                self.assertEqual(error.exception.code, 2); self.assertEqual(output.getvalue(), '')

    def test_preserves_all_ten_v1_bound_hashes_without_network_or_environment(self):
        receipt_path = a.v1.ROOT/'data/audit/anchored_components_v1_verified.json'
        self.assertEqual(hashlib.sha256(receipt_path.read_bytes()).hexdigest(),
                         'd58b50f1cbb3ecca75c68ac5633b3df8bbe18b16b129cf583493b90af5890fc0')
        receipt = json.loads(receipt_path.read_text())
        hashes = {**receipt['artifact_sha256'], **receipt['protected_sha256']}
        self.assertEqual(len(hashes), 10)
        def verify():
            for path, sha in hashes.items():
                self.assertEqual(hashlib.sha256((a.v1.ROOT/path).read_bytes()).hexdigest(), sha)
        verify()
        with patch.object(socket, 'socket', side_effect=AssertionError('network forbidden')) as net, \
             patch('os.getenv', side_effect=AssertionError('environment forbidden')) as env:
            for criterion in a.CRITERIA:
                item = reviewed(criterion); before = deepcopy(item)
                a.evaluate(item); self.assertEqual(item, before)
            net.assert_not_called(); env.assert_not_called()
        verify()


if __name__ == '__main__': unittest.main()
