"""Offline fixed-packet behavior, not a live transaction or clinical test."""
from copy import deepcopy
from decimal import Decimal
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts import prepare_saved_finer_pair as proposal
from tests.test_semantic_quote_provider_v3 import envelope


class SavedFinerPairTests(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads((proposal.ROOT/'data/proposals/saved_finer_pair_v1.json').read_text())
        for name in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection',
                     'benchmark.local_settings.read_setting', 'sqlite3.connect'):
            guard = patch(name, side_effect=AssertionError('Offline packet tests only'))
            guard.start(); self.addCleanup(guard.stop)

    def item(self, row):
        # Reconstruct original feature order after JSON serialization.
        item = proposal.review.q.anchors.template(proposal.TARGET, 'en', row['item']['answer']['text'])
        self.assertEqual(item, row['item'])
        return item

    def test_exact_four_requests_reconstruct_without_original_grades_or_candidate_identity(self):
        self.assertEqual([(r['answer_alias_local_only'],r['role']) for r in self.plan['rows']], list(proposal.ORDER))
        for row in self.plan['rows']:
            req = row['request']; item = self.item(row)
            expected = proposal.review.compose(item, row['reviewer_id'], req['provider'], req['model'],
                mode=req['mode'], max_output_tokens=8192)
            self.assertEqual(req, expected)
            body = req['body']
            inner = json.loads(body['input'] if req['provider'] == 'google' else body['messages'][-1]['content'])
            self.assertEqual(set(inner), {'item', 'output_contract', 'review_template'})
            self.assertIsNone(inner['item']['review'])
            self.assertEqual(inner['item'], item)
            encoded = json.dumps(inner)
            for forbidden in ('candidate_model_local_only', 'historical_comparison_local_only',
                              'conversation_score_for_context_only', 'gemini-3.5-flash-lite'):
                self.assertNotIn(forbidden, encoded)
            self.assertFalse(req['dispatch_authorized'])
            self.assertFalse(req['live_runner_installed'])

    def test_changed_answer_context_stage_or_anchor_is_rejected(self):
        item = self.item(self.plan['rows'][0]); d = item['definition']; answer = item['answer']['text']
        packet = {'language':'en', 'scoring_stage':'initial', 'case_content_hash':d['case_content_hash'],
            'transcript':[*deepcopy(d['context']), {'role':'assistant','content':answer}],
            'criterion_anchors':[deepcopy(d['original_anchor'])]}
        self.assertEqual(proposal.validate_source(packet, answer), item)
        for field in ('answer', 'context', 'stage', 'anchor', 'hash'):
            bad = deepcopy(packet)
            if field == 'answer': bad['transcript'][-1]['content'] += ' altered'
            if field == 'context': bad['transcript'][0]['content'] += ' altered'
            if field == 'stage': bad['scoring_stage'] = 'update'
            if field == 'anchor': bad['criterion_anchors'][0]['met'] += ' altered'
            if field == 'hash': bad['case_content_hash'] = '0'*64
            with self.subTest(field=field), self.assertRaises(ValueError):
                proposal.validate_source(bad, answer)

    def test_unreviewed_fixture_does_not_become_zero_or_a_canonical_grade(self):
        for row in self.plan['rows']:
            req = row['request']; item = self.item(row)
            authored = proposal.review.q.template(item, row['reviewer_id'])
            response = envelope(req['provider'], req['model'], authored)
            out = proposal.review.evaluate(req, item, row['reviewer_id'], 200,
                                          proposal.review.wire.encoded(response))
            self.assertIsNotNone(out['compiled_review'])
            self.assertIsNone(out['finer_evaluation']['level'])
            self.assertEqual(out['finer_evaluation']['possible_levels'], [])
            self.assertIsNone(out['canonical_score']); self.assertIsNone(out['category_score'])
            self.assertFalse(out['provenance_authenticated']); self.assertFalse(out['historical_regrade'])

    def test_fenced_json_and_wrong_binding_remain_rejected_without_repair(self):
        for row in self.plan['rows']:
            req = row['request']; item = self.item(row)
            authored = proposal.review.q.template(item, row['reviewer_id'])
            wrong = deepcopy(authored); wrong['binding']['answer_sha256'] = '0'*64
            for content in (wrong, '```json\n'+json.dumps(authored)+'\n```'):
                raw = proposal.review.wire.encoded(envelope(req['provider'], req['model'], content))
                out = proposal.review.evaluate(req, item, row['reviewer_id'], 200, raw)
                self.assertIsNone(out['compiled_review']); self.assertIsNone(out['finer_evaluation'])
                self.assertEqual(out['failure_layer'], 'review_contract')

    def test_missing_and_unknown_keep_both_planned_positions(self):
        reviewers = {role:{'reviewer_id':provider+'::'+model,'reviewer_kind':'model'}
                     for role,(provider,model) in proposal.REVIEWERS.items()}
        for sample in self.plan['samples_local_only']:
            slots = {'review_google':{'state':'not_dispatched','item':None,'protocol':None},
                     'review_minimax':{'state':'unknown','item':None,'protocol':None}}
            out = proposal.pair.compare(sample['item'], reviewers, slots)
            self.assertEqual(out['review_coverage'], {'planned':2,'accepted_records':0,
                'reviews_present':0,'determinate_ordinal':0,'unresolved_or_missing':2})
            self.assertEqual(out['ordinal_comparison']['levels'], {'review_google':None,'review_minimax':None})
            self.assertIsNone(out['overall_score']); self.assertIsNone(out['category_scores'])

    def test_fixed_envelope_and_exit_do_not_admit_or_replace_old_work(self):
        b = self.plan['budget']; e = self.plan['execution_limits']
        scenario = sum(Decimal(r['conservative_request_exposure_usd']) for r in self.plan['rows'])
        self.assertEqual(scenario, Decimal(b['four_request_scenarios_usd']))
        self.assertLessEqual(scenario, Decimal(b['proposed_outer_reserve_usd']))
        self.assertEqual(Decimal(b['current_retained_exposure_usd'])+Decimal(b['proposed_outer_reserve_usd']),
                         Decimal(b['if_admitted_exposure_usd']))
        self.assertEqual((e['paid_calls'], e['unit_seconds'], e['retries']), (4,3600,0))
        for k in ('resume','refill','fallback','successor'): self.assertFalse(e[k])
        self.assertFalse(self.plan['paid_admission']); self.assertFalse(self.plan['ledger_mutated'])
        self.assertEqual(self.plan['results']['missing'],4)
        self.assertEqual(b['new_reservations_usd'],'0.000000')


if __name__ == '__main__': unittest.main()
