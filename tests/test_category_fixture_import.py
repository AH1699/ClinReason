"""Portable import example: authored fixtures stay separate from real coverage."""
from copy import deepcopy
import unittest
from benchmark.partner_beta import category_fixture_import as c, broader_preparation

class CategoryFixtureImportTests(unittest.TestCase):
    def test_exact_authored_round_trip_and_missing_reviews(self):
        value=c.build();s=c.summary(value)
        self.assertEqual((s['authored_answers_imported'],s['unfilled_answer_slots'],s['unfilled_review_slots']),(16,8,48))
        self.assertEqual((s['real_model_answers'],s['real_judge_reviews'],s['provider_calls']),(0,0,0))
        self.assertIsNone(value['report']['overall_score']);self.assertIsNone(value['report']['category_score'])
        self.assertTrue(all(row['review'] is None for row in value['documents']['reviews.json']['reviews']))

    def test_wrong_case_version_or_substituted_text_rejected(self):
        original=broader_preparation.export_documents()['CATEGORY_AUTHORED_CONTRASTS.json']
        for field in ('binding','text'):
            changed=deepcopy(original);v=changed['families'][2]['variants'][0]
            if field=='binding':v['binding']['payload_packet_sha256']='0'*64
            else:v['answers'][0]['text']='Substituted fixture'
            with self.assertRaises(ValueError):c.build(changed)
