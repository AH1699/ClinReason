"""Repeatable source/readout behavior; authored grades only, no live claims."""
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

from scripts import prepare_saved_assessment_panel as design
from benchmark.partner_beta import saved_assessment_readout as readout
from benchmark.partner_beta import prospective_review as review


class PanelTests(unittest.TestCase):
    def setUp(self):
        for name in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection',
                     'benchmark.local_settings.read_setting', 'sqlite3.connect'):
            guard = patch(name, side_effect=AssertionError('Pure source/readout fixture'))
            guard.start(); self.addCleanup(guard.stop)

    def fixture(self):
        samples, rows = [], []
        for language in ('en', 'zh-Hans'):
            for n in (0, 1):
                pos = language + str(n)
                item = review.q.anchors.template(design.TARGET, language, 'Support. Oppose. Unclear. 🙂 未评审。')
                samples.append({'position': pos, 'language': language, 'item': item,
                    'historical_comparison_local_only': [{'judge': model, 'assessment_local_only': {'status': 'partial'},
                        'conversation_score_record_local_only': {'score': None}} for _, model in design.REVIEWERS.values()]})
                for role, (provider, model) in design.REVIEWERS.items():
                    rows.append({'slot': len(rows), 'answer_position_local_only': pos, 'role': role,
                                 'reviewer_id': provider+'::'+model, 'item': deepcopy(item)})
        proposal = {'criterion_id': design.TARGET, 'samples_local_only': samples, 'rows': rows,
                    'decision': {'pair_counts_per_judge': {'en': 1, 'zh-Hans': 1}}}
        return proposal, readout.empty_positions(proposal)

    def grade(self, row, supports=(), uncertain=None):
        who = row['reviewer_id']; item = row['item']
        v = review.q.template(item, who)
        v['review'].update(whole_answer_reviewed=True, context_and_equivalents_checked=True, applicability='applicable')
        for key, a in v['review']['annotations'].items():
            a.update(state='not_observed', rationale='Authored behavior fixture, not an actual answer assessment.')
            if key in supports:
                a.update(state='supported', evidence=[{'quote': 'Support.', 'occurrence': 0, 'stance': 'support'}])
            if key == uncertain:
                a.update(state='unclear', possible_states=['supported', 'not_observed'],
                         evidence=[{'quote': 'Unclear.', 'occurrence': 0, 'stance': 'unclear'}])
        return review.q.compile_proposal(item, who, review.wire.encoded(v))['compiled_review']

    def test_nested_unsent_payload_strings_are_screened(self):
        answer = 'Quote café 中文'
        value = {'unsent': {'body': json.dumps({'item': {'answer': {'text': answer}}})}}
        self.assertIn(answer, list(design.strings(value)))
        self.assertIn(answer, list(design.strings({'input': json.dumps(value)})))
        self.assertIn(answer, list(design.strings({'transcript': [{'role': 'assistant',
            'chunks': [[0, 'Quote '], [1, 'café 中文']]}]})))
        self.assertEqual(list(design.strings('ordinary text')), ['ordinary text'])

    def test_source_context_anchor_and_answer_are_exact(self):
        d = review.q.anchors.definition(design.TARGET, 'en'); answer = 'Original answer.'
        packet = {'language': 'en', 'scoring_stage': 'initial', 'case_content_hash': d['case_content_hash'],
                  'transcript': deepcopy(d['context'])+[{'role': 'assistant', 'chunks': [[0, answer]]}],
                  'criterion_anchors': [deepcopy(d['original_anchor'])]}
        self.assertEqual(design.validate_source(packet, answer, 'en')['definition'], d)
        for mutation in ('context', 'anchor', 'answer', 'language'):
            changed = deepcopy(packet)
            if mutation == 'context': changed['transcript'][0]['content'] += ' Changed.'
            if mutation == 'anchor': changed['criterion_anchors'][0]['unexpected'] = 'new requirement'
            if mutation == 'answer': changed['transcript'][-1]['chunks'][0][1] += ' Changed.'
            if mutation == 'language': changed['language'] = 'zh-Hans'
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                design.validate_source(changed, answer, 'en')

    def test_all_missing_stays_null_with_fixed_language_and_judge_counts(self):
        proposal, positions = self.fixture(); before = deepcopy((proposal, positions))
        out = readout.summarize(proposal, positions)
        self.assertEqual(out['record_states'], {'not_dispatched': 8})
        self.assertEqual(len(out['same_language_pairs']), 2)
        for language in out['coverage_by_language_and_judge'].values():
            for row in language.values():
                self.assertEqual((row['planned'], row['missing_records'], row['determinate_levels']), (2, 2, 0))
        for row in out['same_language_pairs']:
            for result in row['reviewers'].values():
                self.assertEqual(result['levels'], [None, None]); self.assertEqual(result['ordering'], 'unavailable')
        self.assertEqual(before, (proposal, positions)); self.assertIsNone(out['overall_score'])

    def test_valid_zero_tie_and_higher_levels_are_not_missing_or_averaged(self):
        proposal, positions = self.fixture()
        # Empty supported set intentionally exercises a real ordinal zero; this
        # is authored software input, not a grade of any saved model answer.
        for row in proposal['rows']:
            supports = () if row['answer_position_local_only'].endswith('0') else (
                'prompt_treating_team', 'clinical_assessment', 'serial_drug_levels')
            positions[str(row['slot'])] = {'state': 'accepted', 'review': self.grade(row, supports)}
        out = readout.summarize(proposal, positions)
        for p in out['same_language_pairs']:
            self.assertEqual(p['cross_judge_relation'], 'same_order_or_tie')
            for r in p['reviewers'].values():
                self.assertEqual(r['levels'], [0, 2]); self.assertEqual(r['ordering'], 'right_higher')
        for row in proposal['rows']:
            positions[str(row['slot'])]['review'] = self.grade(row)
        out = readout.summarize(proposal, positions)
        self.assertTrue(all(r['ordering'] == 'equal' for p in out['same_language_pairs'] for r in p['reviewers'].values()))
        self.assertFalse(out['adopted']); self.assertIsNone(out['model_ranking'])

    def test_unclear_review_and_unavailable_response_remain_distinct(self):
        proposal, positions = self.fixture()
        row = proposal['rows'][0]
        supports = ('prompt_treating_team', 'clinical_assessment', 'serial_drug_levels', 'acid_base_monitoring')
        positions['0'] = {'state': 'accepted', 'review': self.grade(row, supports, uncertain='renal_monitoring')}
        positions['1'] = {'state': 'unknown', 'review': None}
        out = readout.summarize(proposal, positions)
        r = out['coverage_by_language_and_judge']['en']['review_google']
        self.assertEqual((r['planned'], r['accepted_records'], r['accepted_unresolved_levels'], r['missing_records']), (2, 1, 1, 1))
        evaluation = out['answers'][0]['comparison']['reviews']['review_google']['evaluation']
        self.assertIsNone(evaluation['level']); self.assertEqual(evaluation['possible_levels'], [2, 3])
        self.assertEqual(out['record_states']['unknown'], 1)

    def test_omitted_extra_changed_or_misbound_position_is_rejected(self):
        proposal, positions = self.fixture()
        for change in ('missing', 'extra', 'review_on_unknown', 'wrong_reviewer', 'changed_item', 'language'):
            p, v = deepcopy(proposal), deepcopy(positions)
            if change == 'missing': v.pop('0')
            if change == 'extra': v['8'] = {'state': 'unknown', 'review': None}
            if change == 'review_on_unknown': v['0'] = {'state': 'unknown', 'review': self.grade(p['rows'][0])}
            if change == 'wrong_reviewer': v['0'] = {'state': 'accepted', 'review': self.grade(p['rows'][1])}
            if change == 'changed_item': p['rows'][0]['item']['answer']['text'] += ' Mutation'
            if change == 'language': p['samples_local_only'][0]['language'] = 'zh-Hans'
            with self.subTest(change=change), self.assertRaises(ValueError): readout.summarize(p, v)


if __name__ == '__main__': unittest.main()
