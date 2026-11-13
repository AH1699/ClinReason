"""Offline behavior and authored controls; no native acceptance or model evidence."""
from contextlib import ExitStack
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

from benchmark.partner_beta import corrected_report_discrimination as c


def fixture():
    d = c.design()
    records = []
    for answer in d['answers']:
        first, second = answer['answer'].split('. ', 1)
        records.append({'id': answer['id'], 'whole_answer_reviewed': True,
            **d['author_key_never_sent'][answer['id']],
            'precedence_quote': first + '.', 'precedence_source': 'F2',
            'cause_quote': second, 'cause_source': 'F3'})
    return {'records': records}


class CorrectedReportTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack(); self.addCleanup(stack.close)
        for target in ('socket.socket', 'socket.create_connection', 'sqlite3.connect',
                       'benchmark.local_settings.read_setting'):
            stack.enter_context(patch(target, side_effect=AssertionError('Offline only')))
        self.packet = c.packet()

    def read(self, value):
        return c.decode(self.packet, c.encoded(value))

    def test_crossed_manipulations_hold_the_other_clause_fixed(self):
        d = c.design()
        a = {r['id']: r['answer'].split('. ', 1) for r in d['answers']}
        for first, second in d['predeclared_pairs']['precedence_only']:
            self.assertNotEqual(a[first][0], a[second][0])
            self.assertEqual(a[first][1], a[second][1])
        for first, second in d['predeclared_pairs']['cause_only']:
            self.assertEqual(a[first][0], a[second][0])
            self.assertNotEqual(a[first][1], a[second][1])
        self.assertEqual(len(d['answers']), 4)

    def test_author_fixture_separates_components_without_combining_scores(self):
        result = self.read(fixture())
        self.assertTrue(result['machine_contract_valid'])
        for coverage in result['component_coverage'].values():
            self.assertEqual((coverage['planned'], coverage['assessable'], coverage['matches']), (4, 4, 4))
        self.assertEqual([(r['components']['precedence']['state'], r['components']['cause']['state'])
            for r in result['records']], [('supported', 'bounded'), ('contradicted', 'bounded'),
                                        ('supported', 'unsupported'), ('contradicted', 'unsupported')])
        for key in ('canonical_score', 'category_score', 'overall_score'):
            self.assertIsNone(result[key])
        self.assertFalse(result['model_evidence'])

    def test_valid_disagreement_is_retained_not_repaired(self):
        f = fixture(); f['records'][1]['precedence'] = 'supported'
        result = self.read(f)
        self.assertTrue(result['machine_contract_valid'])
        self.assertEqual(result['component_coverage']['precedence']['matches'], 3)
        self.assertEqual(result['component_coverage']['precedence']['disagreements'], 1)
        self.assertEqual(result['records'][1]['components']['precedence']['state'], 'supported')
        self.assertFalse(result['semantic_correctness_established'])

    def test_ambiguity_omission_unreviewed_and_unavailable_are_distinct(self):
        f = fixture()
        f['records'][0]['cause'] = 'unclear'
        for index, state in ((1, 'not_reviewed'), (2, 'not_observed')):
            f['records'][index].update(cause=state, cause_quote='', cause_source='')
        result = self.read(f)
        x = result['component_coverage']['cause']
        self.assertEqual((x['planned'], x['assessable'], x['matches'], x['disagreements']), (4, 2, 1, 1))
        self.assertEqual((x['received_unclear'], x['not_reviewed'], x['unavailable']), (1, 1, 0))
        self.assertEqual(x['possible_matches_over_four'], [1, 3])
        for state in ('not_dispatched', 'unknown', 'rejected_provider'):
            missing = c.unavailable(state)
            self.assertEqual(missing['state'], state)
            for x in missing['component_coverage'].values():
                self.assertEqual((x['planned'], x['assessable'], x['unavailable']), (4, 0, 4))
                self.assertEqual(x['possible_matches_over_four'], [0, 4])
            self.assertTrue(all(o['matches_authored_key'] is None for r in missing['records']
                                for o in r['components'].values()))

    def test_incomplete_review_is_unavailable_not_an_omission(self):
        f = fixture(); row = f['records'][0]; row['whole_answer_reviewed'] = False
        for feature in c.STATES:
            row.update({feature: 'not_reviewed', feature + '_quote': '', feature + '_source': ''})
        result = self.read(f)
        self.assertTrue(result['machine_contract_valid'])
        for x in result['component_coverage'].values():
            self.assertEqual((x['not_reviewed'], x['assessable']), (1, 3))
        row['cause'] = 'not_observed'
        self.assertEqual(self.read(f)['state'], 'rejected_contract')

    def test_invalid_final_record_rejects_entire_batch(self):
        variants = []
        for key, value in (('id', 'CORR-01'), ('extra', True), ('whole_answer_reviewed', 1),
                           ('precedence', 'bounded'), ('cause', ['unsupported']),
                           ('cause_quote', 'unquoted paraphrase'), ('cause_quote', ' '),
                           ('cause_source', 'F4'), ('cause_source', ['F3']),
                           ('cause', 'not_observed')):
            f = fixture(); f['records'][-1][key] = value; variants.append(f)
        f = fixture(); f['records'][-1].pop('cause'); variants.append(f)
        for n in (0, 3, 5):
            f = fixture(); f['records'] = (f['records'] + [deepcopy(f['records'][0])])[:n]; variants.append(f)
        f = fixture(); f['records'].reverse(); variants.append(f)
        for value in variants:
            with self.subTest(value=value):
                out = self.read(value)
                self.assertEqual(out['state'], 'rejected_contract')
                for x in out['component_coverage'].values():
                    self.assertEqual((x['assessable'], x['unavailable']), (0, 4))

    def test_duplicate_keys_fences_nonfinite_invalid_utf8_and_size_fail(self):
        good = c.encoded(fixture())
        bad = [b'{"records":[],"records":[]}', b'```json\n' + good + b'\n```',
               b'{"records":NaN}', b'\xff', b' ' * (c.LIMIT + 1), b'[]', b'', None]
        for raw in bad:
            with self.subTest(raw=str(raw)[:60]):
                self.assertEqual(c.decode(self.packet, raw)['state'], 'rejected_contract')

    def test_packet_is_inert_key_blind_and_drift_is_refused(self):
        p = self.packet
        self.assertFalse({'endpoint', 'body', 'accounts', 'manifest', 'author_key_never_sent',
                          'predeclared_pairs'}.intersection(p))
        self.assertEqual(set(p['context']), {'question', 'facts', 'answers', 'components'})
        schema = json.dumps(p['response_schema'])
        for forbidden in ('minItems', 'maxItems', 'minimum', 'maximum', 'pattern'):
            self.assertNotIn(forbidden, schema)
        self.assertFalse(p['provider_acceptance_verified'])
        changed = deepcopy(p); changed['context']['facts']['F3'] = 'Different source'
        with self.assertRaisesRegex(ValueError, 'Protocol drift'):
            c.decode(changed, c.encoded(fixture()))
        changed = deepcopy(p); changed['native_installed'] = 0
        with self.assertRaisesRegex(ValueError, 'Protocol drift'):
            c.decode(changed, c.encoded(fixture()))
        self.assertEqual(p, c.packet())

    def test_semantic_novelty_is_more_than_a_new_wrapper(self):
        d = c.design()
        new_answers = {a['answer'] for a in d['answers']}
        for path in d['novelty_review']['prior_designs']:
            raw = (c.ROOT / path).read_text()
            self.assertTrue(all(answer not in raw for answer in new_answers))
        self.assertIn('not a second specimen', d['facts']['F2'])
        self.assertFalse(d['execution_boundary']['native_no_resend_check_passed'])
        self.assertFalse(d['execution_boundary']['paid_ready'])

    def test_existing_guard_rejects_saved_uncertainty_despite_headroom(self):
        # Pure guard behavior using the closed read-only replay result. Mocking
        # the assessor here is NOT a new authenticated snapshot or admission.
        from benchmark.partner_beta import allowance_20261113 as allowance
        saved = json.loads((c.ROOT / 'data/audit/action_live_replay_v1.json').read_text())
        budget = saved['result']['budget']['allowance_epoch']
        self.assertTrue(budget['new_financial_uncertainty'])
        self.assertFalse(budget['cap_exceeded'])
        self.assertEqual(budget['new_remaining_usd'], '49.820000')
        before = deepcopy(budget)
        with patch.object(allowance, 'assess', return_value=deepcopy(budget)):
            for reserve in (0, 180000):
                with self.assertRaisesRegex(ValueError, 'Fresh allowance or uncertainty limit reached'):
                    allowance.check(None, None, allowance.p.timestamp(budget['effective_at']), reserve=reserve)
        self.assertEqual(budget, before)


if __name__ == '__main__':
    unittest.main()
