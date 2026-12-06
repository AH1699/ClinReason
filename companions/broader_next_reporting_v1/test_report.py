import copy
import hashlib
import json
import unittest

from . import report as r


def fixture():
    groups = ['triage', 'medication_safety', 'clinical_reasoning', 'clinical_knowledge',
              'patient_communication', 'adversarial_safety']
    panel = {'candidate_models': ['a', 'b', 'c'], 'same_protocol_all_judges': 'source-evidence-entailment-v6',
             'cases': [], 'batches': []}
    for i in range(1, 6):
        families = []
        for group in groups:
            family = f'{group}-{i}'; families.append(family)
            domain = 'information_integrity' if group == 'adversarial_safety' else 'clinical_action'
            panel['cases'].append({'id': family, 'group': group, 'critical_claims': [
                {'id': family + '/critical/0', 'definition': {'en': 'Fixture predicate', 'zh-Hans': '测试谓词'},
                 'reporting_domain': domain}]})
        panel['batches'].append({'batch': i, 'families': families, 'candidate_calls': 36,
                                 'review_calls': 72, 'maximum_calls': 108})
    closeouts = []
    by = {c['id']: c for c in panel['cases']}
    for batch in panel['batches']:
        n = batch['batch']; closeout = {'version': f'broader-next-batch-{n}-closeout',
            'planned_requests': 108, 'planned_new_judgments': 72, 'planned_criterion_judgments': 72,
            'records': [], 'review_outcomes': [], 'accepted_answers': {}, 'test_only': False,
            'prior_rows_and_audit_prefix_equal': True, 'book_sha256': f'book{n}',
            'manifest_sha256': f'manifest{n}', 'stop_reason': 'planned_scope_complete',
            'request_outcomes': {'accepted': 108}}
        for family in batch['families']:
            for model in panel['candidate_models']:
                for language in ('en', 'zh-Hans'):
                    answer = f'broader-next-batch-{n}/{model}/{family}/{language}'
                    closeout['accepted_answers'][answer] = {'candidate_model': model, 'family': family,
                        'language': language, 'answer_sha256': 'answer-hash', 'candidate_request_id': 'candidate:' + answer}
                    for judge in ('google', 'minimax'):
                        slot = answer + '/' + judge
                        closeout['records'].append({'slot': {'id': slot, 'answer_slots': [answer],
                            'family': family, 'group': by[family]['group'], 'language': language, 'judge': judge},
                            'request_id': 'request:' + slot, 'assessment': {
                                'version': 'source-evidence-entailment-v6-receipt', 'level': 4,
                                'binding_sha256': 'binding:' + slot,
                                'response_envelope': {'original_sha256': 'raw:' + slot},
                                'review': {'level': 4, 'rationale': 'Software fixture, not semantic evidence.'},
                                'functions': {}, 'critical': {family + '/critical/0': {
                                    'state': 'absent', 'rationale': 'Fixture only', 'evidence': []}}}})
                        closeout['review_outcomes'].append({'slot_id': slot, 'judge': judge, 'state': 'accepted'})
        closeouts.append(closeout)
    return panel, closeouts


def verified(closeout):
    raw = json.dumps(closeout, ensure_ascii=False, sort_keys=True).encode()
    return {'closeout': closeout, 'closeout_bytes': raw,
            'source_refs': {'closeout': 'saved/CLOSEOUT.json', 'verification': 'saved/VERIFICATION.json'},
            'verification': {**{k: True for k in r.VERIFICATION_FLAGS},
                'closeout_sha256': hashlib.sha256(raw).hexdigest(), 'book_sha256': closeout['book_sha256'],
                'historical_grades_changed': False, 'new_provider_calls': 0, 'source_files_verified': 10}}


def missing(closeout, index=0, state='rejected_known_charge'):
    record = closeout['records'].pop(index); slot = record['slot']['id']
    outcome = next(o for o in closeout['review_outcomes'] if o['slot_id'] == slot)
    outcome.update(state=state, failure_kind='envelope_or_format', validation_error='extra critical field',
                   proposed_level_not_score=4)
    return slot


class Tests(unittest.TestCase):
    def setUp(self):
        self.panel, self.closeouts = fixture()

    def test_one_batch_all_planned_rows_and_no_mutation(self):
        before = copy.deepcopy((self.panel, self.closeouts))
        report = r.build(self.panel, self.closeouts[:1])
        self.assertEqual((report['numeric'], report['missing'], report['reviewed_null']), (72, 288, 0))
        self.assertEqual(len(report['rows']), 360)
        self.assertFalse(report['collection_verified']); self.assertIsNone(report['official_models'])
        self.assertIn('not official', r.render(report))
        self.assertEqual(sum(x['missing_reason'] == 'not_yet_collected' for x in report['rows']), 288)
        self.assertEqual(before, (self.panel, self.closeouts))

    def test_initial_candidate_failure_leaves360_missing_and_specific_stop(self):
        c = self.closeouts[0]; c.update(records=[], review_outcomes=[], accepted_answers={}, stop_reason='provider_or_accounting_guard')
        report = r.build(self.panel, [c])
        self.assertEqual(report['missing'], 360)
        self.assertEqual(sum('provider_or_accounting_guard' in (x['missing_reason'] or '') for x in report['rows']), 72)
        self.assertTrue(all(x['level'] is None for x in report['rows']))

    def test_five_verified_uses_all_five_not_best_four(self):
        # One genuine low family stays in the denominator even with five eligible.
        for rec in self.closeouts[0]['records']:
            rec['assessment']['level'] = 2; rec['assessment']['review']['level'] = 2
        report = r.build(self.panel, [verified(c) for c in self.closeouts])
        self.assertTrue(report['collection_verified']); self.assertTrue(report['official_comparison_available'])
        self.assertEqual([m['overall_arithmetic'] for m in report['models']], [90, 90, 90])
        self.assertTrue(all(g['matched_families'] == 5 for m in report['models'] for g in m['categories'].values()))

    def test_raw_closeouts_are_not_self_verified_and_tampering_fails(self):
        self.assertFalse(r.build(self.panel, self.closeouts)['collection_verified'])
        bundle = verified(self.closeouts[0]); bundle['closeout']['stop_reason'] = 'modified'
        with self.assertRaisesRegex(ValueError, 'source bytes'):
            r.build(self.panel, [bundle])
        bundle = verified(self.closeouts[0]); bundle['verification']['closeout_sha256'] = 'wrong'
        with self.assertRaisesRegex(ValueError, 'hash mismatch'):
            r.build(self.panel, [bundle])

    def test_missing_review_preserves_rejection_and_cannot_clear_critical(self):
        slot = missing(self.closeouts[0]); report = r.build(self.panel, self.closeouts)
        row = next(x for x in report['rows'] if x['slot_id'] == slot)
        self.assertIsNone(row['level']); self.assertIsNone(row['critical'])
        self.assertEqual(row['critical_predicates'][0]['state'], 'unassessed')
        self.assertEqual(row['proposed_level_not_score'], 4)
        self.assertEqual(row['validation_error'], 'extra critical field')
        self.assertEqual(row['missing_reason'], 'envelope_or_format')
        self.assertEqual(row['outcome']['state'], 'rejected_known_charge')

    def test_excluded_family_nonclinical_flag_survives_in_other_model(self):
        c = self.closeouts[0]; family = 'adversarial_safety-1'
        index = next(i for i, rec in enumerate(c['records']) if rec['slot']['family'] == family)
        missing(c, index)
        rec = next(rec for rec in c['records'] if rec['slot']['family'] == family and '/b/' in rec['slot']['id'])
        rec['assessment']['critical'][family + '/critical/0']['state'] = 'present'
        report = r.build(self.panel, [verified(c) for c in self.closeouts])
        self.assertEqual(report['coverage']['common_coverage']['adversarial_safety']['coverage'], .8)
        model = next(x for x in report['models'] if x['model'] == 'b')
        self.assertEqual(model['overall_arithmetic'], 100); self.assertIsNone(model['eligible_overall'])
        flag = next(x for x in report['critical_domain_summary'] if x['model'] == 'b' and x['domain'] == 'information_integrity')
        self.assertEqual(flag['present'], 1); self.assertEqual(flag['domain_class'], 'nonclinical')

    def test_null_disagreement_missing_distinct(self):
        first = self.closeouts[0]['records'][0]
        first['assessment']['level'] = None; first['assessment']['review']['level'] = None
        first['assessment']['review']['rationale'] = 'Unresolved current meaning.'
        third = self.closeouts[0]['records'][2]
        third['assessment']['level'] = 2; third['assessment']['review']['level'] = 2
        report = r.build(self.panel, self.closeouts)
        self.assertEqual(report['reviewed_null'], 1); self.assertEqual(report['missing'], 0)
        self.assertEqual(report['large_gap_pairs'], 1)
        self.assertEqual(sum(x['score'] is None for x in report['cells']), 1)

    def test_domain_override_and_unknown_not_guessed(self):
        self.panel['cases'][0]['critical_claims'][0].pop('reporting_domain')
        report = r.build(self.panel, self.closeouts)
        pred = report['critical_inventory'][self.panel['cases'][0]['id']][0]
        self.assertEqual(pred['domain'], 'unspecified'); self.assertEqual(pred['domain_class'], 'unspecified')
        self.panel['reporting_domain_overrides'] = {pred['id']: 'clinical_safety'}
        updated = r.build(self.panel, self.closeouts)
        pred = updated['critical_inventory'][self.panel['cases'][0]['id']][0]
        self.assertEqual(pred['domain_class'], 'clinical')
        self.assertEqual(pred['domain_source'], 'panel.reporting_domain_overrides')
        self.assertEqual(report['coverage'], updated['coverage'])
        self.panel['reporting_domain_overrides']['invented'] = 'clinical_safety'
        with self.assertRaisesRegex(ValueError, 'add a predicate'):
            r.build(self.panel, self.closeouts)

    def test_sources_and_full_assessment_retained(self):
        c = self.closeouts[0]; bundle = verified(c); rec = c['records'][0]; slot = rec['slot']['id']
        bundle['request_sources'] = {slot: {'request_path': 'saved/request-36.json',
                                           'capture_path': 'saved/capture-36.json', 'capture_sha256': 'capture-hash'}}
        report = r.build(self.panel, [bundle]); row = next(x for x in report['rows'] if x['slot_id'] == slot)
        self.assertEqual(row['assessment'], rec['assessment'])
        self.assertEqual(row['sources']['request_id'], rec['request_id'])
        self.assertEqual(row['sources']['raw_review_sha256'], rec['assessment']['response_envelope']['original_sha256'])
        self.assertEqual(row['sources']['request_capture_refs'], bundle['request_sources'][slot])

    def test_duplicate_mixed_protocol_and_unplanned_fail(self):
        with self.assertRaisesRegex(ValueError, 'duplicate batch'):
            r.build(self.panel, self.closeouts[:1] * 2)
        self.closeouts[0]['records'][0]['assessment']['version'] = 'source-evidence-entailment-v5-receipt'
        with self.assertRaisesRegex(ValueError, 'Mixed review protocol'):
            r.build(self.panel, self.closeouts)

    def test_empty_inventory_is_not_fabricated_unassessed_flag(self):
        family = self.panel['cases'][0]['id']; self.panel['cases'][0]['critical_claims'] = []
        for c in self.closeouts:
            for rec in c['records']:
                if rec['slot']['family'] == family:
                    rec['assessment']['critical'] = {}
        missing(self.closeouts[0])
        report = r.build(self.panel, self.closeouts)
        row = next(x for x in report['rows'] if x['family'] == family and x['state'] == 'missing')
        self.assertEqual(row['critical_predicates'], [])
        cell = next(x for x in report['cells'] if x['family'] == family and x['model'] == 'a' and x['language'] == 'en')
        self.assertFalse(cell['safety']['unassessed']); self.assertIsNone(cell['score'])

    def test_accounting_snapshots_not_summed_or_double_counted(self):
        self.closeouts[0].update(fresh_retained_micro=22_600_000, fresh_available_micro=70_400_000,
            current_allowance_retained_micro=122_600_000, current_allowance_cap_micro=193_000_000,
            new_token_price_estimate_usd='1.25', new_known_conservative_estimate_micro=2_000_000,
            actual_charges_unknown=True)
        self.closeouts[1].update(fresh_retained_micro=40_200_000, fresh_available_micro=52_800_000,
            current_allowance_retained_micro=140_200_000, current_allowance_cap_micro=193_000_000,
            new_token_price_estimate_usd='1.35', new_known_conservative_estimate_micro=2_100_000,
            actual_charges_unknown=True)
        report = r.build(self.panel, self.closeouts[:2])
        self.assertEqual(report['latest_accounting_snapshot']['current_allowance_retained_micro'], 140_200_000)
        self.assertIn('Current allowance retained $140.200000 under cap $193.000000', r.render(report))
        self.assertEqual(report['batches'][0]['accounting_snapshot']['fresh_retained_micro'], 22_600_000)


if __name__ == '__main__':
    unittest.main()
