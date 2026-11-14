"""Finite authored fixtures and exact bilingual coverage, without providers."""
from contextlib import ExitStack
from copy import deepcopy
import unittest
from unittest.mock import patch

from benchmark.partner_beta import record_completeness as local
from benchmark.partner_beta import record_completeness_wire as wire
from tests.test_action_observation_batch import envelope


def fixture():
    d = local.design(); rows = []
    patterns = [('bounded', 'targeted'), ('unwarranted', 'targeted'),
                ('bounded', 'non_resolving'), ('unwarranted', 'non_resolving')] * 2
    for a, states in zip(d['answers'], patterns):
        row = {'id': a['id'], 'whole_answer_reviewed': True}
        prefix = 'E' if a['language'] == 'en' else 'Z'
        for f, state in zip(local.STATES, states):
            row.update({f: state, f+'_quote': d['authored_quote_spans_never_sent'][a['id']][f], f+'_source': prefix+'2'})
        rows.append(row)
    return {'records': rows}


class CompletenessProtocolTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack(); self.addCleanup(stack.close)
        for name in ('socket.socket', 'socket.create_connection', 'sqlite3.connect', 'benchmark.local_settings.read_setting'):
            stack.enter_context(patch(name, side_effect=AssertionError('Offline fixtures only')))

    def decode(self, value): return local.decode(local.packet(), local.encoded(value))

    def test_complete_bilingual_matches_have_separate_fixed_denominators(self):
        result = self.decode(fixture()); self.assertTrue(result['machine_contract_valid'])
        for coverage in result['component_coverage'].values():
            self.assertEqual((coverage['planned'], coverage['matches']), (8, 8))
        for lang in ('en', 'zh-Hans'):
            for coverage in result['by_language'][lang].values():
                self.assertEqual((coverage['planned'], coverage['matches']), (4, 4))
        self.assertIsNone(result['overall_score']); self.assertIsNone(result['category_score'])

    def test_key_and_authored_quotes_are_not_sent(self):
        packet = local.packet(); body = wire.compose()['body']
        self.assertEqual(set(packet['context']), {'question', 'facts', 'answers', 'components'})
        self.assertNotIn('author_key', str(body)); self.assertNotIn('authored_quote_spans', str(body))
        self.assertLess(len(local.encoded(packet['response_schema'])), 1200)
        self.assertLess(len(local.encoded(body)), 32768)

    def test_ambiguity_unreviewed_and_valid_disagreement_are_separate(self):
        value = fixture()
        value['records'][0]['negative_claim'] = 'unwarranted'
        value['records'][1]['negative_claim'] = 'unclear'
        value['records'][2].update(negative_claim='not_reviewed', negative_claim_quote='', negative_claim_source='')
        r = self.decode(value); en = r['by_language']['en']['negative_claim']
        self.assertTrue(r['machine_contract_valid'])
        self.assertEqual((en['matches'], en['disagreements'], en['received_unclear'], en['not_reviewed'], en['unavailable']), (1,1,1,1,0))
        self.assertEqual(en['possible_authored_matches'], [1,3])

    def test_all_or_none_for_count_identity_quote_source_type_and_flags(self):
        for mode in ('count', 'id', 'quote', 'source', 'type', 'flag', 'extra'):
            value = fixture(); row = value['records'][-1]
            if mode == 'count': value['records'].pop()
            if mode == 'id': row['id'] = value['records'][0]['id']
            if mode == 'quote': row['resolution_quote'] = 'paraphrase'
            if mode == 'source': row['resolution_source'] = 'E2'
            if mode == 'type': row['whole_answer_reviewed'] = 1
            if mode == 'flag': row['whole_answer_reviewed'] = False
            if mode == 'extra': row['score'] = 100
            with self.subTest(mode=mode):
                r = self.decode(value); self.assertFalse(r['machine_contract_valid'])
                for coverage in r['component_coverage'].values(): self.assertEqual(coverage['unavailable'],8)

    def test_fences_duplicate_keys_and_nonfinite_are_rejected(self):
        for raw in (b'```json\n{}\n```', b'{"records":[],"records":[]}', b'{"records":NaN}'):
            self.assertFalse(local.decode(local.packet(), raw)['machine_contract_valid'])

    def test_unknown_and_unsent_never_become_zeroes(self):
        for state in ('unknown', 'not_dispatched', 'rejected_provider'):
            r = local.unavailable(state)
            for lang in r['by_language'].values():
                for c in lang.values(): self.assertEqual((c['planned'],c['unavailable'],c['assessable']), (4,4,0))
            self.assertTrue(all(c['state'] is None for row in r['records'] for c in row['components'].values()))

    def test_wire_retains_actual_usage_warning_for_prospective_accounting(self):
        request = wire.compose(); raw = envelope(fixture())
        raw['usage'].update(initial_input_tokens=10, input_tokens_by_modality=[{'modality':'text','tokens':10}],
                            total_cached_tokens=0, total_tool_use_tokens=0)
        result = wire.decode(request, 200, local.encoded(raw))
        self.assertTrue(result['machine_checkable']); self.assertEqual(result['coverage']['valid_records'],8)
        self.assertEqual(len(result['unclassified_usage_fields']),4)
        self.assertFalse(result['provenance_authenticated'])

    def test_changed_design_or_packet_refused(self):
        packet = local.packet(); packet['instruction'] += ' changed'
        with self.assertRaises(ValueError): local.decode(packet,local.encoded(fixture()))


if __name__ == '__main__': unittest.main()
