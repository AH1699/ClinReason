from copy import deepcopy
import json
import unittest
from unittest.mock import patch

from benchmark.partner_beta import unified_five_level_panel_v1 as panel
from benchmark.partner_beta import unified_scoring_v1 as s, unified_collector_v1 as c


class UnifiedFiveLevelPanelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.value = panel.build()

    def test_fixed_scope_preserves_every_original_requirement(self):
        v = self.value
        self.assertEqual((v['family_count'], v['authored_trajectories'], v['target_answers'], v['planned_requests']), (1, 6, 12, 24))
        for item in v['plans']:
            plan = item['plan']; self.assertEqual(len(plan['criteria']), 14)
            self.assertEqual(len(item['packets']), 8)
            for language in ('en', 'zh-Hans'):
                counts = {stage: len([r for r in plan['criteria'] if r['language'] == language and r['stage_id'] == stage]) for stage in ('initial', 'update')}
                self.assertEqual(counts, {'initial': 3, 'update': 4})
            self.assertTrue(all(r['applicable'] for r in plan['criteria']))
            self.assertEqual(len(item['empty_projection']['result']['unreviewable_criteria']), 8)

    def test_reviewing_all_gradeable_criteria_still_withholds_incomplete_aggregates(self):
        with (patch('socket.socket', side_effect=AssertionError('No network')),
              patch('sqlite3.connect', side_effect=AssertionError('No ledger'))):
            v = panel.authored_rehearsal()
        self.assertEqual((v['numeric_fixture_observations'], v['planned_observations'], v['unreviewable_observations_preserved']), (36, 84, 48))
        for item in v['plans']:
            r = item['replay']
            self.assertEqual((r['planned_review_requests'], r['received_receipts']), (8, 8))
            self.assertEqual((r['numeric_criterion_observations'], r['planned_criterion_observations']), (12, 28))
            self.assertIsNone(r['result']['eligible_overall']); self.assertIsNone(r['result']['raw_overall']['score'])
            self.assertTrue(all(x['score'] is None for x in r['result']['six_groups'].values()))
            self.assertFalse(r['result']['measured_model_performance'])

    def test_unresolved_anchor_cannot_be_graded_even_as_an_accepted_null(self):
        item = self.value['plans'][0]; plan = item['plan']; sources = item['sources']
        r = next(r for r in plan['criteria'] if sources['anchors'][r['anchor_sha256']]['boundary_mode'] == 'unresolved')
        for level in (None, 0, 2, 4):
            j = {**deepcopy(r), 'level': level}
            with self.assertRaisesRegex(ValueError, 'unresolved anchor'): s.score(plan, [j], sources)

    def test_unresolved_anchor_cannot_shrink_the_denominator_or_gain_levels(self):
        item = self.value['plans'][0]
        for mode in ('not_applicable', 'invent_levels', 'blank_reason', 'coarse_mode'):
            plan = deepcopy(item['plan']); sources = deepcopy(item['sources'])
            r = next(r for r in plan['criteria'] if sources['anchors'][r['anchor_sha256']]['boundary_mode'] == 'unresolved')
            anchor = deepcopy(sources['anchors'][r['anchor_sha256']])
            if mode == 'not_applicable': r.update(applicable=False, inapplicability_reason='Not allowed to hide missing anchors')
            elif mode == 'invent_levels': anchor['levels'] = {'0': 'Absent', '4': 'Present'}
            elif mode == 'blank_reason': anchor['unresolved_reason'] = ''
            else: anchor['boundary_mode'] = 'binary'
            r['anchor_sha256'] = s.sha(anchor); sources['anchors'][r['anchor_sha256']] = anchor; plan = s.bind_plan(plan)
            with self.assertRaises(ValueError): c.packets(plan, sources)

    def test_expected_grades_controls_and_unreviewable_anchors_do_not_leak_into_payloads(self):
        for item in self.value['plans']:
            for packet in item['packets']:
                text = json.dumps(packet['payload'], ensure_ascii=False)
                for forbidden in ('development_expectations', 'control-a', 'control-b', 'control-c', 'unresolved_reason'):
                    self.assertNotIn(forbidden, text)
                for criterion in packet['payload']['criteria'].values():
                    self.assertEqual(criterion['anchor']['boundary_mode'], 'five_levels')
                self.assertNotIn('candidate_id', packet['payload'])

    def test_user_prompts_original_anchors_and_own_prior_answer_stay_bound(self):
        material = panel.load(); original = json.loads((panel.ROOT / panel.CONTEXTS).read_text())['packets']
        for item in self.value['plans']:
            for r in item['plan']['criteria']:
                sources = item['sources']; stage = r['stage_id']; language = r['language']
                old = next(p['packet'] for p in original if p['family_id'] == material['family_id'] and p['language'] == language and p['stage'] == stage)
                transcript = json.loads(sources['contexts'][r['context_sha256']])
                self.assertEqual([m for m in transcript if m['role'] == 'user'], [m for m in old['transcript'] if m['role'] == 'user'])
                anchor = sources['anchors'][r['anchor_sha256']]
                self.assertIn(anchor['original_anchor'], old['criterion_anchors'])
                if stage == 'update':
                    sample = next(x for x in material['samples'] if x['control_id'] == item['control_id'] and x['language'] == language)
                    self.assertEqual(transcript[1]['content'], sample['initial_answer'])

    def test_all_unresolved_stage_generates_no_paid_packet_but_retains_missingness(self):
        item = deepcopy(self.value['plans'][0]); plan = item['plan']; sources = item['sources']
        # Synthetic behavior test only; does not mutate the fixed real material.
        for r in plan['criteria']:
            anchor = deepcopy(sources['anchors'][r['anchor_sha256']])
            anchor.update(boundary_mode='unresolved', levels={}, unresolved_reason='Software-only unresolved material test')
            r['anchor_sha256'] = s.sha(anchor); sources['anchors'][r['anchor_sha256']] = anchor
        plan = s.bind_plan(plan)
        self.assertEqual(c.packets(plan, sources), [])
        out = c.project(plan, sources, [])
        self.assertEqual(out['planned_criterion_observations'], 28)
        self.assertEqual(out['numeric_criterion_observations'], 0)
        self.assertIsNone(out['result']['eligible_overall'])
        self.assertTrue(out['result']['missing_safety_reviews'])
