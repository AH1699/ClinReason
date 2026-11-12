"""Runnable offline behavior tests; fixture outputs are never model evidence."""
from copy import deepcopy
import json
import unittest

from benchmark.partner_beta import source_fidelity as f


def plan():
    return {'manifest': {'rows': f.rows(), 'prices': {'roles': {
        role: f.design()['cost_scenario']['prices_per_million'][model]
        for role, (_, model) in f.ROLES.items()}}}}


def envelope(row, text, *, overflow=False):
    if f.ROLES[row['kind']][0] == 'google':
        out = 9000 if overflow else 30
        raw = {'model': row['model'], 'status': 'completed',
               'usage': {'total_input_tokens': 100, 'total_output_tokens': out,
                         'total_thought_tokens': 20, 'total_tokens': 120 + out},
               'steps': [{'type': 'model_output', 'content': [{'type': 'text', 'text': text}]}]}
    else:
        out = 9000 if overflow else 50
        raw = {'model': row['model'], 'object': 'chat.completion',
               'usage': {'prompt_tokens': 100, 'completion_tokens': out, 'total_tokens': 100 + out},
               'choices': [{'finish_reason': 'stop', 'message': {'role': 'assistant', 'content': text,
                                                             'reasoning_content': 'invisible fixture'}}]}
    return f.wire.encoded(raw)


def review(ctx, status):
    fields = ctx['visible_context']['input']
    return {'status': status, 'record_quote': fields['source_record'], 'answer_quote': fields['answer'],
            'reason': 'Offline authored fixture only.'}


def claim(p, row, status):
    ctx = f.context(p, row)
    raw = envelope(row, f.wire.encoded(review(ctx, status)).decode())
    value, bill, failure, _ = f.evaluate(p['manifest'], row, ctx, {'raw': raw, 'http_status': 200})
    assert value is not None and failure is None and not bill['unexpected']
    return {'job_id': row['id'], 'state': 'accepted', 'value': value}


class SourceFidelityTests(unittest.TestCase):
    def test_finite_balanced_blind_context_and_original_replicates(self):
        p = plan(); d = f.design(); rows = p['manifest']['rows']
        self.assertEqual(len(rows), 16)
        payloads = [f.context(p, r)['payload'] for r in rows]
        self.assertEqual(len({f.sha(x) for x in payloads}), 8)
        for group in range(0, 16, 4):
            a, b, b2, a2 = payloads[group:group + 4]
            self.assertEqual(a, a2); self.assertEqual(b, b2); self.assertNotEqual(a, b)
        for row in rows:
            ctx = f.context(p, row); body = ctx['payload']
            data = json.loads(body['input'] if ctx['provider'] == 'google' else body['messages'][1]['content'])
            self.assertEqual(data, d['judge_contexts'][row['item']['context_key']]['input'])
            self.assertEqual(set(data), {'source_record', 'question', 'answer'})
            self.assertNotIn('author_key_never_sent', f.wire.encoded(body).decode())
            self.assertNotIn('expected_status', f.wire.encoded(body).decode())
            if ctx['provider'] == 'google':
                self.assertEqual(body['response_format']['schema']['properties']['status']['enum'],
                                 ['supported', 'contradicted', 'unresolved'])
        for record in d['records'].values():
            a, b = record['answers']['A'], record['answers']['B']
            self.assertEqual(len(a), len(b)); self.assertEqual(sum(x != y for x, y in zip(a, b)), 1)

    def test_quote_format_does_not_imply_correctness(self):
        p = plan(); row = p['manifest']['rows'][0]
        wrong = claim(p, row, 'contradicted')
        self.assertTrue(wrong['value']['quote_format_valid'])
        r = f.analyze([wrong]); self.assertFalse(r['observations'][0]['matches_supplied_facts'])
        self.assertEqual(r['outcome'], 'inconclusive'); self.assertIsNone(r['canonical_score'])

    def test_supplied_accepted_records_are_independently_rechecked(self):
        p = plan(); row = p['manifest']['rows'][0]
        valid = claim(p, row, 'supported'); valid['context'] = f.context(p, row)
        self.assertTrue(f.analyze([valid])['observations'][0]['quote_format_valid'])
        variants = []
        missing = deepcopy(valid); del missing['value']['review']['record_quote']; variants.append(missing)
        wrong = deepcopy(valid); wrong['value']['review']['answer_quote'] = 'invented'; variants.append(wrong)
        altered = deepcopy(valid); altered['value']['canonical_score'] = 100; variants.append(altered)
        context = deepcopy(valid); context['context'] = f.context(p, p['manifest']['rows'][1]); variants.append(context)
        for index, value in enumerate(variants):
            with self.subTest(variant=index), self.assertRaises(ValueError): f.analyze([value])

    def test_no_repair_of_fences_duplicate_keys_wrong_quote_or_extra_fields(self):
        p = plan(); row = p['manifest']['rows'][0]; ctx = f.context(p, row)
        good = review(ctx, 'supported'); text = f.wire.encoded(good).decode()
        variants = ['```json\n' + text + '\n```', text[:-1] + ',"status":"supported"}',
                    f.wire.encoded({**good, 'record_quote': 'invented'}).decode(),
                    f.wire.encoded({**good, 'score': 100}).decode()]
        for text in variants:
            value, bill, failure, _ = f.evaluate(p['manifest'], row, ctx, {
                'raw': envelope(row, text), 'http_status': 200})
            self.assertIsNone(value); self.assertIsNotNone(bill); self.assertIsNotNone(failure)

    def test_usage_thought_limits_and_unattributed_charge(self):
        p = plan()
        for row in (p['manifest']['rows'][0], p['manifest']['rows'][4]):
            ctx = f.context(p, row); text = f.wire.encoded(review(ctx, 'supported')).decode()
            raw = envelope(row, text)
            _, bill, _, _ = f.evaluate(p['manifest'], row, ctx, {'raw': raw, 'http_status': 200})
            self.assertFalse(bill['unexpected'])
            _, bill, _, _ = f.evaluate(p['manifest'], row, ctx, {'raw': envelope(row, text, overflow=True), 'http_status': 200})
            self.assertTrue(bill['unexpected'])
            broken = json.loads(raw); broken['usage']['total_tokens'] += 1
            value, bill, _, _ = f.evaluate(p['manifest'], row, ctx, {'raw': f.wire.encoded(broken), 'http_status': 200})
            self.assertIsNone(value); self.assertIsNone(bill)

    def test_strata_repeat_disagreement_and_missing_are_separate(self):
        p = plan(); rows = p['manifest']['rows']
        claims = [claim(p, row, 'supported' if row['item']['condition'] == 'A' else 'contradicted') for row in rows]
        result = f.analyze(claims)
        self.assertEqual(result['determinate'], 16)
        self.assertTrue(all(s['outcome'] == 'stable_correct_separation' for s in result['strata']))
        changed = deepcopy(claims); changed[3] = claim(p, rows[3], 'contradicted')
        self.assertEqual(f.analyze(changed)['strata'][0]['outcome'], 'within_condition_disagreement')
        changed[0] = claim(p, rows[0], 'contradicted')
        self.assertEqual(f.analyze(changed)['strata'][0]['outcome'], 'stable_incorrect_or_mixed_separation')
        changed[0] = claim(p, rows[0], 'unresolved')
        self.assertIsNone(f.analyze(changed)['observations'][0]['matches_supplied_facts'])
        result = f.analyze(claims[:5])
        self.assertEqual((result['absent_records'], result['missing_or_unresolved']), (11, 11))
        self.assertIsNone(result['delivery_count'])
        self.assertEqual(result['observations'][-1]['state'], 'not_supplied')
        self.assertEqual(result['strata'][0]['outcome'], 'stable_correct_separation')
        self.assertEqual(result['outcome'], 'inconclusive')
        with self.assertRaises(ValueError): f.analyze([claims[0], claims[0]])
        with self.assertRaises(ValueError): f.analyze([{'job_id': rows[0]['id'], 'state': 'sent'}])

    def test_published_authored_examples_match_the_checked_readout(self):
        p = plan(); rows = p['manifest']['rows']
        saved = json.loads((f.ROOT / 'reports/source_fidelity_offline_example/example.json').read_text())
        cases = {'faithful_and_correct': [(0, 'supported')],
                 'valid_quote_but_wrong_status': [(1, 'supported')],
                 'same_answer_disagreement': [(0, 'supported'), (3, 'contradicted')],
                 'unresolved': [(0, 'unresolved')], 'missing': []}
        self.assertEqual(saved['design_sha256'], f.SOURCE_SHA)
        for name, statuses in cases.items():
            with self.subTest(example=name):
                claims = [claim(p, rows[slot], status) for slot, status in statuses]
                self.assertEqual(saved['examples'][name], f.analyze(claims))


if __name__ == '__main__': unittest.main()
