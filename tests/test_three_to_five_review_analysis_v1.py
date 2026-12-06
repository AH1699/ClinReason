"""Focused retrospective regression: review state is not answer content."""
from copy import deepcopy
import unittest
from benchmark.partner_beta import three_to_five_review_analysis_v1 as a
from benchmark.partner_beta import three_to_five_review_native_v1 as n


class ReviewAnalysisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.bundle = n.read(n.WORK/'PREPARATION.json')['bundles'][0]

    def captures(self, level=0):
        b = a.bridge
        return [b.capture(self.bundle, r['id'], 200, b.encoded(b.software_envelope(r, level)))
                for r in self.bundle['requests']]

    def test_reviewed_nonanswer_does_not_inherit_administrative_missingness(self):
        result = a.summarize(self.bundle, self.captures(0))
        self.assertEqual(result['observation_counts'], {'reviewed_numeric': 80})
        administrative = [r for r in result['rows'] if r['author_administratively_unreviewed']]
        self.assertEqual(len(administrative), 8)
        self.assertTrue(all(r['level'] == 0 and not r['comparable_to_author_hypothesis'] for r in administrative))

    def test_absent_and_null_reviews_remain_separate_with_full_denominators(self):
        absent = a.summarize(self.bundle, [])
        null = a.summarize(self.bundle, self.captures(None))
        self.assertEqual(absent['observation_counts'], {'missing_review': 80})
        self.assertEqual(null['observation_counts'], {'reviewed_null': 80})
        self.assertEqual(absent['boundary_counts'], {'missing_review': 16})
        self.assertEqual(null['boundary_counts'], {'unresolved': 16})
        self.assertEqual(len(absent['judge_pairs']), 40)

    def test_perfect_agreement_cannot_manufacture_supported_boundaries_or_categories(self):
        result = a.summarize(self.bundle, self.captures(4))
        self.assertEqual(result['judge_pair_counts'], {'numeric_agreement': 40})
        self.assertEqual(result['boundary_counts'], {'collapsed': 16})
        self.assertFalse(result['drafts_adopted']); self.assertFalse(result['clinical_validation'])
        self.assertEqual(result['current_unresolved_slots'], 74)
        self.assertIsNone(result['category_score']); self.assertIsNone(result['overall_score'])

    def test_single_reviewer_loss_is_missing_not_zero_or_denominator_reduction(self):
        result = a.summarize(self.bundle, self.captures()[:1])
        self.assertEqual(result['observation_counts'], {'reviewed_numeric': 10, 'missing_review': 70})
        self.assertEqual(result['planned_observations'], 80)
        self.assertEqual(result['judge_pair_counts'], {'missing_review': 40})

    def test_valid_negative_critique_is_accepted_without_scoring_adoption(self):
        import json
        b = a.bridge; r = self.bundle['requests'][0]; envelope = b.software_envelope(r)
        review = json.loads(b.old.usage.original_wire._text(r['provider'], envelope))
        review['verdict'] = 'needs_revision'
        review['critique']['3_4_boundary'] = {'status': 'needs_revision', 'rationale': 'The boundary collapses in context.'}
        envelope['steps'][0]['content'][0]['text'] = b.encoded(review).decode()
        capture = b.capture(self.bundle, r['id'], 200, b.encoded(envelope))
        self.assertEqual(capture['evaluation']['outcome'], 'accepted')
        result = a.summarize(self.bundle, [capture])
        self.assertEqual(result['slices'][0]['verdict'], 'needs_revision')
        self.assertFalse(result['drafts_adopted'])
