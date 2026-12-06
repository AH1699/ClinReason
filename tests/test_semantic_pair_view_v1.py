"""Focused read-only pair-view contracts; no provider or secret access."""
from contextlib import ExitStack, redirect_stdout
from copy import deepcopy
from io import StringIO
import json
import unittest
from unittest.mock import patch

from benchmark.partner_beta import semantic_pair_view_v1 as v
from scripts import semantic_pair_view_v1 as cli


class PairTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        for target in ('socket.socket', 'socket.create_connection', 'benchmark.local_settings.read_setting'):
            self.stack.enter_context(patch(target, side_effect=AssertionError('Offline only')))
        self.demo = v.demo()

    def tearDown(self):
        self.stack.close()

    def compare(self, slots, item=None, reviewers=None):
        return v.compare(item or self.demo['input'], reviewers or self.demo['planned_reviewers'], slots)

    def test_examples_keep_two_positions_and_uncertainty_not_midpoint(self):
        d = self.demo['scenarios']
        a = d['matching_annotations']['comparison']
        self.assertEqual(a['ordinal_comparison']['levels'], dict.fromkeys(v.ROLES, 3))
        self.assertEqual(a['component_comparison'], {'planned': 5, 'agreement': 5, 'disagreement': 0, 'unresolved': 0})
        b = d['uncertain_observation']['comparison']
        self.assertEqual(b['reviews'][v.ROLES[1]]['evaluation']['possible_levels'], [3, 4])
        self.assertIsNone(b['ordinal_comparison']['levels'][v.ROLES[1]])
        self.assertEqual(b['component_comparison']['unresolved'], 1)
        c = d['missing_review']['comparison']
        self.assertEqual(c['review_coverage']['planned'], 2)
        self.assertEqual(c['review_coverage']['unresolved_or_missing'], 1)
        self.assertEqual(c['component_comparison']['unresolved'], 5)
        for value in (a, b, c):
            self.assertIsNone(value['overall_score']); self.assertIsNone(value['category_scores'])
            self.assertIsNone(value['ordinal_comparison']['adjudicated_level'])

    def test_explicit_disagreement_is_not_adjudicated_or_averaged(self):
        slots = deepcopy(self.demo['scenarios']['matching_annotations']['slots'])
        row = next(r for r in slots[v.ROLES[1]]['item']['review']['annotations'] if r['feature'] == 'toxicology_input')
        row.update(state='not_observed', evidence=[], rationale='Contrary supplied test annotation, not gold.')
        out = self.compare(slots)
        self.assertEqual(out['component_comparison']['disagreement'], 1)
        self.assertEqual(out['ordinal_comparison']['state'], 'disagreement')
        self.assertIsNone(out['ordinal_comparison']['adjudicated_level'])

    def test_same_unclear_alternatives_are_not_agreement(self):
        slots = deepcopy(self.demo['scenarios']['uncertain_observation']['slots'])
        slots[v.ROLES[0]]['item']['review']['annotations'] = deepcopy(slots[v.ROLES[1]]['item']['review']['annotations'])
        out = self.compare(slots)
        self.assertEqual(out['component_comparison']['unresolved'], 1)
        self.assertEqual(out['review_coverage']['unresolved_or_missing'], 2)
        row = next(r for r in out['features'] if r['feature'] == 'renal_monitoring')
        self.assertEqual(row['possibility_relation'], 'identical_sets')

    def test_context_boundary_or_missing_component_stays_visible(self):
        original = self.demo['scenarios']['matching_annotations']['slots']
        slots = deepcopy(original); slots[v.ROLES[1]]['item']['review']['context_and_equivalents_checked'] = False
        self.assertEqual(self.compare(slots)['component_comparison']['unresolved'], 5)
        slots = deepcopy(original); slots[v.ROLES[1]]['item']['review']['boundary_concern'] = 'Needs interpretation.'
        self.assertEqual(self.compare(slots)['component_comparison']['unresolved'], 5)
        slots = deepcopy(original); slots[v.ROLES[1]]['item']['review']['annotations'].pop()
        out = self.compare(slots)
        self.assertEqual(out['qualifier_comparison']['unresolved'], 1)
        self.assertEqual(out['review_coverage']['unresolved_or_missing'], 1)

    def test_overlapping_disjoint_and_conflicting_evidence_are_distinct(self):
        slots = deepcopy(self.demo['scenarios']['uncertain_observation']['slots'])
        out = self.compare(slots)
        renal = lambda report: next(r for r in report['features'] if r['feature'] == 'renal_monitoring')
        self.assertEqual(renal(out)['possibility_relation'], 'overlapping_sets')
        left = slots[v.ROLES[0]]['item']['review']['annotations']
        row = next(r for r in left if r['feature'] == 'renal_monitoring')
        right = renal(out)['observations'][v.ROLES[1]]['evidence'][0]
        row.update(state='opposed', evidence=[{**right, 'stance': 'oppose'}])
        out = self.compare(slots)
        self.assertEqual(renal(out)['possibility_relation'], 'disjoint_sets')
        self.assertEqual(renal(out)['comparison'], 'unresolved')
        row.update(state='conflicting', evidence=[{**right, 'stance': stance} for stance in ('support', 'oppose')])
        out = self.compare(slots)
        self.assertEqual(renal(out)['possibility_relation'], 'unavailable')
        self.assertEqual(out['reviews'][v.ROLES[0]]['evaluation']['state'], 'evidence_conflict')

    def test_absent_unknown_rejected_never_reuse_annotations(self):
        for state in v.STATES-{'accepted'}:
            slots = deepcopy(self.demo['scenarios']['matching_annotations']['slots'])
            slots[v.ROLES[1]]['state'] = state
            with self.assertRaises(ValueError): self.compare(slots)
            slots[v.ROLES[1]]['item'] = None
            slots[v.ROLES[1]]['protocol'] = None
            out = self.compare(slots)
            self.assertEqual(out['review_coverage']['accepted_records'], 1)
            self.assertEqual(out['component_comparison']['unresolved'], 5)
        slots = deepcopy(self.demo['scenarios']['matching_annotations']['slots']); slots.pop(v.ROLES[1])
        with self.assertRaises(ValueError): self.compare(slots)

    def test_zero_is_determinate_not_missing(self):
        slots = deepcopy(self.demo['scenarios']['matching_annotations']['slots'])
        for slot in slots.values():
            for row in slot['item']['review']['annotations']: row.update(state='not_observed', evidence=[])
        out = self.compare(slots)
        self.assertEqual(out['review_coverage']['unresolved_or_missing'], 0)
        self.assertEqual(out['ordinal_comparison']['levels'], dict.fromkeys(v.ROLES, 0))

    def test_answer_identity_citations_and_reviewer_tampering_rejected(self):
        slots = deepcopy(self.demo['scenarios']['matching_annotations']['slots'])
        item = deepcopy(self.demo['input']); item['answer']['text'] += 'changed'
        with self.assertRaises(ValueError): self.compare(slots, item=item)
        bad = deepcopy(slots); bad[v.ROLES[1]]['item']['review']['annotations'][0]['evidence'][0]['end'] += 1
        with self.assertRaises(ValueError): self.compare(bad)
        bad = deepcopy(slots); bad[v.ROLES[1]]['item']['review']['reviewer_id'] = 'substituted'
        with self.assertRaises(ValueError): self.compare(bad)
        reviewers = deepcopy(self.demo['planned_reviewers']); reviewers[v.ROLES[1]] = reviewers[v.ROLES[0]]
        with self.assertRaises(ValueError): self.compare(slots, reviewers=reviewers)
        bad = deepcopy(slots); changed = bad[v.ROLES[1]]['item']['answer']
        changed['text'] += ' Different answer.'; changed['sha256'] = v.anchors.text_sha(changed['text'])
        with self.assertRaisesRegex(ValueError, 'exact same answer'): self.compare(bad)
        bad = deepcopy(slots); bad[v.ROLES[1]]['protocol']['version'] = 'other-review-instructions'
        with self.assertRaisesRegex(ValueError, 'protocols differ'): self.compare(bad)

    def test_incomplete_or_missing_answer_cannot_have_observations(self):
        slots = deepcopy(self.demo['scenarios']['matching_annotations']['slots'])
        for answer in (None, {**self.demo['input']['answer'], 'complete': False}):
            item = deepcopy(self.demo['input']); item['answer'] = answer
            with self.assertRaises(ValueError): self.compare(slots, item=item)
            empty = {r: {'state': 'absent_record', 'item': None, 'protocol': None} for r in v.ROLES}
            out = self.compare(empty, item=item)
            self.assertEqual(out['review_coverage']['unresolved_or_missing'], 2)

    def test_bilingual_cli_is_stdout_only_and_preserves_input(self):
        original = deepcopy(self.demo)
        for language in ('en', 'zh-Hans'):
            output = StringIO()
            with redirect_stdout(output): self.assertEqual(cli.main(['demo', '--language', language]), 0)
            decoded = json.loads(output.getvalue())
            self.assertTrue(decoded['fixture_only']); self.assertFalse(decoded['model_outputs'])
            self.assertEqual(decoded['scenarios']['matching_annotations']['comparison']['component_comparison']['agreement'], 5)
        self.assertEqual(self.demo, original)

    def test_all_five_current_definitions_in_both_languages(self):
        from tests.test_anchored_components_v2 import reviewed
        for criterion in v.anchors.CRITERIA:
            for language in v.anchors.LANGUAGES:
                source = reviewed(criterion, language=language)
                item = {**deepcopy(source), 'review': None}
                slots = {}
                for role in v.ROLES:
                    supplied = deepcopy(source)
                    supplied['review'].update(self.demo['planned_reviewers'][role])
                    slots[role] = {'state': 'accepted', 'item': supplied, 'protocol': deepcopy(v.PROTOCOL)}
                out = self.compare(slots, item=item)
                self.assertEqual(out['review_coverage']['planned'], 2)
                self.assertEqual(out['component_comparison']['planned'], len(item['definition']['criterion_features']))
                self.assertEqual(out['qualifier_comparison']['planned'], len(item['definition']['qualifier_features']))
                self.assertFalse(out['clinical_validation']); self.assertFalse(out['adopted'])


if __name__ == '__main__': unittest.main()
