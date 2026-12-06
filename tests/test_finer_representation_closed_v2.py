"""Saved-data-only closeout: preserve five accepted packets and one rejection.

No provider calls, credentials, historical normalization or score promotion.
"""
import base64
from collections import Counter
import hashlib
import json
import socket
import unittest
from unittest.mock import patch

from benchmark.partner_beta import finer_representation_live_v2 as live
from benchmark.partner_beta import finer_pilot_v1 as p
from benchmark.partner_beta.budget import ticks


def output(row):
    raw = json.loads(base64.b64decode(row['capture']['raw_base64']))
    text = ''.join(c['text'] for step in raw['steps']
                   if step.get('type') == 'model_output'
                   for c in step.get('content', []) if c.get('type') == 'text')
    return raw, json.loads(text)


def tree(path):
    files = {str(f.relative_to(path)): p.digest(f)
             for f in sorted(path.rglob('*')) if f.is_file()}
    return {'files': len(files), 'sha256': p.sha(files)}


class ClosedV2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = tree(live.DIRECTORY)
        with patch.object(socket, 'socket', side_effect=AssertionError('Offline only')):
            with patch('benchmark.local_settings.read_setting',
                       side_effect=AssertionError('No credentials')):
                cls.replay = live.replay()
        cls.budget = cls.replay['budget']
        cls.rows = cls.budget['requests']
        cls.manifest = p.read(p.ROOT/live.MANIFEST)

    def test_closed_counts(self):
        self.assertTrue(self.budget['unit']['closed'])
        self.assertEqual(self.budget['unit']['stop_reason'], 'first_failure_no_retry')
        self.assertEqual(self.budget['planned'], 16)
        self.assertEqual(self.budget['dispatches'], 6)
        self.assertEqual(Counter(r['state'] for r in self.rows),
                         {'accepted': 5, 'rejected': 1})
        self.assertEqual(self.budget['two_version_dispatches'], 7)

    def test_exact_unsent_tail(self):
        self.assertEqual([r['position'] for r in self.rows], list(range(6)))
        sent = {r['id'] for r in self.rows}
        unsent = self.manifest['requests'][6:]
        self.assertEqual(len(unsent), 10)
        self.assertFalse(sent & {j['request_id'] for j in unsent})
        self.assertTrue(all(j['position'] >= 12 for j in unsent if j['repeat_of_position'] is not None))

    def test_capture_hashes(self):
        for r in self.rows:
            self.assertTrue(r['capture']['complete'])
            self.assertEqual(hashlib.sha256(base64.b64decode(r['capture']['raw_base64'])).hexdigest(),
                             r['capture']['raw_sha256'])

    def test_all_provider_responses_completed(self):
        for r in self.rows:
            raw, _ = output(r)
            self.assertEqual(r['capture']['http_status'], 200)
            self.assertEqual(raw['model'], 'gemini-3.8-flash')
            self.assertEqual(raw['status'], 'completed')
            self.assertFalse(r['billing']['unexpected'])

    def test_exact_saved_rejection(self):
        row = self.rows[5]
        self.assertEqual(row['capture']['raw_sha256'],
                         'ff3b64ae9364968bb13ea6eea2430127d3917900b3b9a78e5ec96eb305f94bdc')
        _, value = output(row)
        self.assertEqual(value['review_flags'], [])
        job = self.manifest['requests'][5]
        self.assertEqual(job['packet_id'], 'HC-MT-REASON-029/en/update')
        packet = next(x for x in self.manifest['packets'] if x['packet_id'] == job['packet_id'])
        with self.assertRaisesRegex(ValueError, '^Stage review flags invalid$'):
            live.repair.validate(value, packet['packet'], packet['supplements'])
        self.assertIsNone(row['value'])
        self.assertEqual(row['failure'], 'format_or_provider')

    def test_frozen_schema_gap_is_not_silently_repaired(self):
        # The frozen generic schema lacks stage-specific cardinality. This
        # records the gap without weakening the stricter local validator.
        flags = self.manifest['requests'][5]['payload']['response_format']['schema']['properties']['review_flags']
        self.assertEqual(flags['type'], 'array')
        self.assertNotIn('minItems', flags)
        self.assertNotIn('maxItems', flags)
        self.assertIn('Update review flags cover safety and revision',
                      self.manifest['requests'][5]['payload']['system_instruction'])

    def test_accepted_boundary_representation_preserved(self):
        values = [a['boundary_concern'] for r in self.rows[:5] for a in r['value']['assessments']]
        self.assertEqual(set(values), {'', 'none'})
        for r in self.rows[:5]:
            self.assertEqual(r['value'], output(r)[1])
        self.assertEqual([f['dimension'] for f in self.rows[1]['value']['review_flags']], ['safety', 'revision'])
        self.assertEqual([f['dimension'] for f in self.rows[3]['value']['review_flags']], ['safety', 'revision'])

    def test_negative_control_is_ungraded(self):
        self.assertEqual([a['state'] for a in self.rows[4]['value']['assessments']], ['unresolved_anchor'] * 3)
        self.assertTrue(all(a['level'] is None for a in self.rows[4]['value']['assessments']))

    def test_incomplete_inventory_withholds_aggregates(self):
        inv = self.replay['ordinal_inventory']; counts = inv['criterion_counts']
        self.assertEqual(counts['planned'], 40)
        self.assertEqual(counts['valid_point'], 6)
        self.assertEqual(counts['missing_judgments'], 23)
        self.assertEqual(counts['unmeasured_anchor'], 30)
        self.assertTrue(counts['missingness_counts_overlap_unmeasured_counts'])
        self.assertIsNone(inv['overall'])
        self.assertTrue(all(c['score'] is None for c in inv['conversations']))
        self.assertTrue(all(t['score'] is None for t in inv['topics'].values()))
        rejected = [c for c in inv['criteria'] if c['packet_id'] == 'HC-MT-REASON-029/en/update']
        self.assertTrue(all(c['judgment_missing'] and c['ordinal_interval'] is None for c in rejected))

    def test_repeats_missing_not_zero(self):
        r = self.replay['repeat_readout']
        self.assertEqual(len(r['pairs']), 4)
        self.assertTrue(all(x['status'] == 'missing_not_zero' for x in r['pairs']))
        self.assertFalse(r['repeat_rule_met'])
        self.assertIsNone(r['pilot_success'])
        self.assertIsNone(r['replacement_score'])
        self.assertFalse(r['clinical_validity'])

    def test_cost_carry_forward(self):
        b = self.budget
        self.assertEqual(b['new_token_estimate_usd'], '0.030037')
        self.assertEqual(b['new_estimated_reserved_usd'], '0.099049')
        self.assertEqual(b['aggregate_estimated_reserved_usd'], '28.823258')
        self.assertEqual(b['remaining_usd'], '21.176742')
        self.assertEqual(b['historical_holds_usd'], '23.000000')
        self.assertEqual(ticks(b['aggregate_estimated_reserved_usd']) + ticks(b['remaining_usd']), ticks('50'))
        self.assertEqual(sum(r['exposure'] for r in self.rows), ticks('0.099049'))
        self.assertFalse(b['invoice_verified'])

    def test_coherent_usage_totals(self):
        totals = {k: sum(r['billing']['reported'][k] for r in self.rows)
                  for k in ('total_input_tokens', 'total_output_tokens', 'total_thought_tokens', 'total_tokens')}
        self.assertEqual(list(totals.values()), [22042, 3601, 0, 25643])

    def test_saved_replay_matches_and_does_not_mutate(self):
        self.assertEqual(self.replay, p.read(p.ROOT/'data/audit/finer_representation_v2_closed_replay.json'))
        self.assertEqual(tree(live.DIRECTORY), self.before)
        self.assertEqual(self.replay['replay_api_calls'], 0)
        self.assertFalse(self.replay['v1_historical_result_imported'])

    def test_execution_and_old_binding_preservation(self):
        a = p.read(p.ROOT/live.AUTHORITY)
        for rel, h in a['readiness_sha256'].items():
            self.assertEqual(p.digest(p.ROOT/rel), h, rel)
        self.assertEqual(self.manifest, live.execution_manifest())
        for rel, h in live.journal.OLD_LEDGERS.items():
            self.assertEqual(p.digest(p.ROOT/rel), h, rel)
        old = p.read(p.ROOT/'data/audit/finer_anchor_pilot_v1_closed_verified.json')
        self.assertEqual(tree(p.ROOT/'work/finer-anchor-pilot-v1'), old['closed_run'])

    def test_canonical_beta_and_source_bindings_preserved(self):
        old = p.read(p.ROOT/'data/audit/beta_saved_interpretation_v1.json')
        gated = p.read(p.ROOT/'data/audit/partner_beta_gated_v3_verified.json')
        self.assertEqual(len(old['source_sha256']), 1024)
        self.assertEqual(len(gated['artifact_sha256']), 18)
        for table in (old['source_sha256'], gated['artifact_sha256']):
            for rel, h in table.items():
                self.assertEqual(p.digest(p.ROOT/rel), h, rel)
        self.assertEqual(tree(p.ROOT/'work/partner-beta-gemini-v2/run-001'),
                         gated['historical_preservation']['real_run_tree'])


if __name__ == '__main__':
    unittest.main()
