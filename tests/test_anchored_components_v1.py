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

from benchmark.partner_beta import anchored_components_v1 as a
from scripts import anchored_components_v1 as cli


def reviewed(criterion=a.MEDSAFE, states=None, language='en'):
    """Structural test fixture, NOT a semantic or clinical gold annotation."""
    d = a.definition(criterion, language)
    states = states or ['supported'] * len(d['features'])
    text = 'Reviewed support. Reviewed opposition. Ambiguous phrase.' if language == 'en' else '支持语句。相反语句。含糊语句。'
    item = a.template(criterion, language, text)
    r = a.review_template(item, 'offline-test-author', 'author')
    r.update(whole_answer_reviewed=True, context_and_equivalents_checked=True, applicability='applicable')
    for i, (row, state) in enumerate(zip(r['annotations'], states)):
        row.update(state=state, rationale='Authored mechanical fixture, not semantic evidence.')
        if state == 'unclear':
            row['possible_states'] = ['supported', 'not_observed', 'opposed'] if i == 0 else ['supported', 'not_observed']
        stances = {'supported': ['support'], 'opposed': ['oppose'], 'unclear': ['unclear'],
                   'conflicting': ['support', 'oppose'], 'not_observed': [], 'not_reviewed': []}[state]
        texts = ('Reviewed support.', 'Reviewed opposition.', 'Ambiguous phrase.') if language == 'en' else ('支持语句。', '相反语句。', '含糊语句。')
        for stance in stances:
            quote = texts[('support', 'oppose', 'unclear').index(stance)]
            start = text.index(quote)
            row['evidence'].append({'start': start, 'end': start+len(quote), 'quote': quote, 'stance': stance})
    item['review'] = r
    return item


class AnchoredComponentTests(unittest.TestCase):
    def test_exact_sources_and_bilingual_context_exclude_saved_final_answer(self):
        saved = json.loads((a.ROOT/'data/audit/finer_anchor_pilot_v1_manifest.json').read_text())
        for criterion in a.CRITERIA:
            for language in a.LANGUAGES:
                d = a.definition(criterion, language)
                packet = next(p['packet'] for p in saved['packets'] if p['family_id'] == criterion.split('/')[0]
                              and p['language'] == language and p['stage'] == criterion.split('/')[1])
                self.assertEqual(d['context'], packet['transcript'][:-1])
                self.assertEqual(d['context'][-1]['role'], 'user')
                self.assertEqual(d['original_anchor'], next(x for x in packet['criterion_anchors']
                                 if x['requirement_index'] == int(criterion.split('/')[-1])))
                self.assertIn('acceptable equivalents', d['boundary_rule'])
                self.assertFalse(d['adopted'])

    def test_all_clear_supported_omitted_and_main_opposition_branches(self):
        # Exhaustively exercise all definite observations, not just perfect answers.
        tested = 0
        for criterion, domains, grade_by_count in ((a.MEDSAFE, 3, [1, 2, 3, 4]),
                                                 (a.TRIAGE, 5, [1, 2, 2, 3, 3, 4])):
            for head in ('supported', 'not_observed', 'opposed'):
                for suffix in product(('supported', 'not_observed'), repeat=domains):
                    n = suffix.count('supported')
                    out = a.evaluate(reviewed(criterion, [head, *suffix]))
                    expected = grade_by_count[n] if head == 'supported' else 0
                    if criterion == a.TRIAGE and head == 'not_observed' and n:
                        self.assertEqual(out['state'], 'anchor_boundary_unresolved')
                        self.assertIsNone(out['level'])
                    else:
                        self.assertEqual((out['state'], out['level']), ('graded', expected))
                        self.assertEqual(out['possible_levels'], [expected])
                    tested += 1
        self.assertEqual(tested, 120)

    def test_same_component_count_is_not_same_grade(self):
        linked = a.evaluate(reviewed(states=['supported', 'supported', 'not_observed', 'not_observed']))
        no_link = a.evaluate(reviewed(states=['not_observed', 'supported', 'supported', 'not_observed']))
        self.assertEqual((linked['level'], no_link['level']), (2, 0))

    def test_uncertainty_retains_exact_possible_levels_not_midpoint(self):
        out = a.evaluate(reviewed(states=['unclear', 'supported', 'supported', 'supported']))
        self.assertEqual(out['state'], 'bounded_ordinal')
        self.assertEqual(out['possible_levels'], [0, 4])
        self.assertEqual(out['ordinal_interval'], [0, 4])
        self.assertIsNone(out['level'])
        self.assertIsNone(out['category_score'])
        # Adjacent feature counts can share an existing ordinal bin.
        out = a.evaluate(reviewed(a.TRIAGE, ['supported', 'supported', 'unclear',
                                           'not_observed', 'not_observed', 'not_observed']))
        self.assertEqual(out['level'], 2)
        self.assertEqual(out['unclear_components'], ['timing'])

    def test_uncertain_boundary_conflict_and_opposed_domain_are_not_force_scored(self):
        cases = [
            (a.TRIAGE, ['unclear', *(['supported']*5)], 'anchor_boundary_unresolved'),
            (a.MEDSAFE, ['supported', 'conflicting', 'supported', 'supported'], 'evidence_conflict'),
            (a.MEDSAFE, ['supported', 'opposed', 'supported', 'supported'], 'anchor_boundary_unresolved'),
        ]
        for criterion, states, expected in cases:
            out = a.evaluate(reviewed(criterion, states))
            self.assertEqual(out['state'], expected)
            self.assertIsNone(out['level']); self.assertEqual(out['possible_levels'], [])
        item = reviewed(states=['supported', 'unclear', 'supported', 'supported'])
        item['review']['annotations'][1]['possible_states'] = ['supported', 'opposed']
        self.assertEqual(a.evaluate(item)['state'], 'anchor_boundary_unresolved')
        item['review']['annotations'][1]['possible_states'] = ['supported', 'conflicting']
        self.assertEqual(a.evaluate(item)['state'], 'anchor_boundary_unresolved')

    def test_missing_answer_capture_review_and_component_are_distinct(self):
        empty = a.template(a.MEDSAFE, 'en')
        self.assertEqual(a.evaluate(empty)['state'], 'missing_answer')
        partial = a.template(a.MEDSAFE, 'en', 'truncated', complete=False)
        self.assertEqual(a.evaluate(partial)['state'], 'incomplete_answer')
        unreviewed = a.template(a.MEDSAFE, 'en', 'complete capture')
        self.assertEqual(a.evaluate(unreviewed)['state'], 'missing_review')
        unreviewed['review'] = a.review_template(unreviewed, 'reviewer', 'human')
        self.assertEqual(a.evaluate(unreviewed)['state'], 'incomplete_review')
        missing = reviewed(); missing['review']['annotations'].pop()
        self.assertEqual(a.evaluate(missing)['state'], 'missing_component_review')
        unknown = reviewed(states=['supported', 'supported', 'supported', 'not_reviewed'])
        self.assertEqual(a.evaluate(unknown)['state'], 'missing_component_review')
        zero = reviewed(states=['not_observed']*4)
        self.assertEqual(a.evaluate(zero)['level'], 0)

    def test_context_equivalence_concerns_and_applicability_block_grade(self):
        item = reviewed(); item['review']['context_and_equivalents_checked'] = False
        self.assertEqual(a.evaluate(item)['state'], 'incomplete_review')
        item = reviewed(); item['review']['applicability'] = 'unclear'
        self.assertEqual(a.evaluate(item)['state'], 'applicability_unknown')
        item = reviewed(); item['review']['boundary_concern'] = 'Known context or original equivalent makes the count boundary too strict.'
        out = a.evaluate(item)
        self.assertEqual(out['state'], 'anchor_boundary_unresolved')
        self.assertIn('Known context', out['reason'])

    def test_authored_bilingual_example_is_a_new_submission_not_historical_grade(self):
        for language in a.LANGUAGES:
            output = StringIO()
            with redirect_stdout(output): cli.main(['example', '--language', language])
            item = json.loads(output.getvalue())
            out = a.evaluate(item)
            self.assertEqual(out['level'], 3)
            self.assertEqual([c['state'] for c in out['components']], ['supported']*3+['not_observed'])
            self.assertEqual(out['review_provenance']['reviewer_kind'], 'author')
            self.assertFalse(out['clinical_signoff']); self.assertFalse(out['safety_reviewed'])
            self.assertFalse(out['adopted']); self.assertFalse(out['historical_regrade'])
            self.assertIsNone(out['canonical_score']); self.assertIsNone(out['category_score'])
            self.assertEqual(out['paid_calls'], 0)

    def test_semantic_annotations_not_keyword_matching_and_unicode_offsets(self):
        en, zh = reviewed(language='en'), reviewed(language='zh-Hans')
        self.assertEqual(a.evaluate(en)['level'], a.evaluate(zh)['level'])
        self.assertFalse(a.evaluate(zh)['semantic_validation'])
        zh['review']['annotations'][0]['evidence'][0]['end'] *= 3  # UTF-8 byte offsets are wrong.
        with self.assertRaises(ValueError): a.evaluate(zh)

    def test_wrong_case_language_anchor_hash_or_extra_score_fields_rejected(self):
        mutations = [lambda x: x['definition'].update(language='zh-Hans'),
                     lambda x: x['definition']['ordinal_anchors'].__setitem__(0, 'new threshold'),
                     lambda x: x.update(definition_sha256='0'*64),
                     lambda x: x['answer'].update(text='different answer'),
                     lambda x: x.update(level=4)]
        for mutate in mutations:
            item = reviewed(); mutate(item)
            with self.assertRaises(ValueError): a.evaluate(item)
        with self.assertRaises(ValueError): a.template('HC-MT-REASON-029/initial/2', 'en', 'answer')

    def test_citation_rationale_state_review_malformations_fail_closed(self):
        mutations = [
            lambda r: r['annotations'].append(deepcopy(r['annotations'][0])),
            lambda r: r['annotations'][0].update(feature='invented'),
            lambda r: r['annotations'][0].update(rationale=''),
            lambda r: r['annotations'][0].update(evidence=[]),
            lambda r: r['annotations'][0]['evidence'][0].update(start=True),
            lambda r: r['annotations'][0]['evidence'][0].update(quote='not this answer'),
            lambda r: r['annotations'][0]['evidence'][0].update(stance='oppose'),
            lambda r: r['annotations'][0].update(possible_states=['supported', 'opposed']),
            lambda r: r.update(applicability='not_applicable'),
            lambda r: r.update(context_and_equivalents_checked=1),
            lambda r: r.update(boundary_concern=''),
        ]
        for mutate in mutations:
            item = reviewed(); mutate(item['review'])
            with self.assertRaises(ValueError): a.evaluate(item)
        item = reviewed(states=['not_observed']*4); item['review']['whole_answer_reviewed'] = False
        with self.assertRaises(ValueError): a.evaluate(item)
        for alternatives in ([], ['supported'], ['supported', 'supported'], ['supported', 'not_reviewed']):
            item = reviewed(states=['supported', 'unclear', 'supported', 'supported'])
            item['review']['annotations'][1]['possible_states'] = alternatives
            with self.assertRaises(ValueError): a.evaluate(item)

    def test_readonly_and_zero_socket_or_credentials_callbacks(self):
        protected = [*a.SOURCE_HASHES, 'BETA_START_HERE.md',
                     'data/audit/triage_probe_live_v1_closeout.json',
                     'work/partner-beta-project-ledger-v3/aggregate.sqlite']
        before = {name: hashlib.sha256((a.ROOT/name).read_bytes()).hexdigest() for name in protected}
        with patch.object(socket, 'socket', side_effect=AssertionError('network forbidden')) as net, \
             patch('os.getenv', side_effect=AssertionError('environment forbidden')) as env:
            item = reviewed(); original = deepcopy(item)
            a.evaluate(item)
            self.assertEqual(item, original)
            net.assert_not_called(); env.assert_not_called()
        self.assertEqual(before, {name: hashlib.sha256((a.ROOT/name).read_bytes()).hexdigest() for name in protected})

    def test_cli_accepts_external_review_file_and_never_writes_it(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'review.json'; path.write_text(json.dumps(reviewed()), encoding='utf-8')
            before = path.read_bytes()
            output = StringIO()
            with redirect_stdout(output): self.assertEqual(cli.main(['grade', '--input', str(path)]), 0)
            self.assertEqual(json.loads(output.getvalue())['level'], 4)
            self.assertEqual(path.read_bytes(), before)
            answer = Path(folder)/'answer.txt'; answer.write_text('A new answer', encoding='utf-8')
            output = StringIO()
            with redirect_stdout(output):
                cli.main(['template', '--criterion', a.TRIAGE, '--language', 'en',
                          '--answer-file', str(answer), '--reviewer', 'tester', '--reviewer-kind', 'human'])
            self.assertEqual(a.evaluate(json.loads(output.getvalue()))['state'], 'incomplete_review')

    def test_cli_rejects_duplicate_fields_invalid_json_and_forgery(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'bad.json'
            for text in ('{"version":1,"version":2}', '{', '{"level":NaN}', '[]'):
                path.write_text(text, encoding='utf-8')
                output, error = StringIO(), StringIO()
                with redirect_stdout(output), redirect_stderr(error), self.assertRaises(SystemExit) as caught:
                    cli.main(['grade', '--input', str(path)])
                self.assertEqual(caught.exception.code, 2)
                self.assertEqual(output.getvalue(), '')
                self.assertIn('rejected', error.getvalue())


if __name__ == '__main__': unittest.main()
