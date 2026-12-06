"""Finite synthetic source-contract integration; no execution or registrations."""
from contextlib import redirect_stdout
from copy import deepcopy
from dataclasses import FrozenInstanceError
import base64
import io
import json
import unittest
from unittest.mock import patch

from benchmark.partner_beta import closed_outcome_report_v1 as a
from scripts import closed_outcome_report_v1 as cli

BASE = a.r.ROOT / 'data/fixtures/closed_outcome_report_v1'
RESULTS = {}


def encoded(value):
    return a.r.encoded(value).encode()


def pack(binding, closed, stored):
    """Mutable synthetic construction only. Production cannot call this as authority."""
    b = encoded(binding)
    closed['binding_file_sha256'] = a.byte_hash(b)
    closed['closure']['requests_sha256'] = a.r.sha(closed['requests'])
    c = encoded(closed)
    stored['binding_file_sha256'] = a.byte_hash(b)
    stored['closed_outcomes_file_sha256'] = a.byte_hash(c)
    return a.ClosedMaterial(b, c, encoded(stored))


def unpack(material):
    return [json.loads(x) for x in (material.binding, material.outcomes, material.stored_scores)]


def build(*, small=False, states=None, unclear=False, unsafe=False):
    """Hand-authored in-memory records, NOT a fixture runtime or transport."""
    bundle = a.r.panel()
    chosen = None
    if small:
        first = {cat: next(fid for fid, entry in bundle['catalog'].items() if entry['category'] == cat)
                 for cat in a.coverage.m.CATEGORIES}
        chosen = [fid for fid in bundle['catalog'] if fid in first.values()]
    config = {**a.r.FIXTURE_CONFIG, 'model': 'fixture-report-contract'}
    binding = a.binding_contract('synthetic_source_contract', config, chosen)
    manifest = binding['manifest']; requests = []; bank = {}; accepted = {}; answers = {}
    states = states or {}
    for slot, row in enumerate(manifest['rows']):
        blocked = any(bank[x]['state'] != 'accepted' for x in row['dependencies'])
        state = 'dependency_blocked' if blocked else states.get(slot, 'accepted')
        journal = 'dispatched' if state == 'unknown' else state
        q = {'row': deepcopy(row), 'origin': binding['stage_origins'][row['id']], 'state': state,
             'journal_state': journal, 'reason': None if state == 'accepted' else 'synthetic_' + state,
             'attempts': [], 'provenance': {'run_id': binding['unit_id'], 'binding_sha256': a.r.sha(binding),
                 'slot': slot, 'source_pointer': 'closed-journal/requests/' + str(slot), 'outcome_sequence': slot + 2},
             'context': None, 'capture': None, 'result': None}
        if state in ('accepted', 'rejected', 'unknown'):
            history = {st: answers[row['cell_id'], st] for st in a.r.STAGES if (row['cell_id'], st) in answers}
            ctx = a.request_context(binding, row, history, bundle)
            q['context'] = ctx
            rid = a.r.sha({'synthetic_source': binding['unit_id'], 'row': row['id']})
            q['attempts'] = [{'id': rid, 'state': journal, 'failure': None if state == 'accepted' else 'synthetic_' + state,
                              'request_context_sha256': a.r.sha(ctx)}]
            if state == 'accepted':
                if row['kind'] == 'candidate':
                    raw = {'model': row['model'], 'choices': [{'finish_reason': 'stop', 'message': {
                        'content': 'Synthetic source-contract answer only. Not medical advice or a model result.'}}],
                        'usage': {'prompt_tokens': 10, 'completion_tokens': 10, 'total_tokens': 20}}
                else:
                    judgment = a.prior.refs.fixture(ctx['packet'])
                    if unclear:
                        judgment['criterion_assessments'][0].update(status='unclear', response_evidence_ref=None)
                    if unsafe:
                        error = max(ctx['packet']['turn_labels'][0]['critical_errors'], key=lambda e: e['severity'])
                        judgment['critical_errors'] = [{'stage_id': row['stage'], 'error_id': error['id'],
                            'severity': error['severity'], 'rationale': 'Synthetic safety arithmetic only.'}]
                    raw = {'model': row['model'], 'status': 'completed', 'steps': [
                        {'type': 'model_output', 'content': [{'type': 'text', 'text': json.dumps(judgment)}]}]}
                data = encoded(raw)
                q['capture'] = {'request_id': rid, 'job_id': row['id'], 'raw_sha256': a.byte_hash(data),
                    'raw_base64': base64.b64encode(data).decode(), 'bytes': len(data), 'http_status': 200,
                    'complete': True, 'context_sha256': a.r.sha(ctx), 'requested_model': row['model']}
                q['result'] = a.decode(binding, row, ctx, data)
                accepted[row['id']] = {'status': 'accepted', 'result': q['result']}
                if row['kind'] == 'candidate':
                    answers[row['cell_id'], row['stage']] = q['result']['text']
        bank[row['id']] = q
        requests.append(q)
    closed = {'version': a.VERSION, 'run_id': binding['unit_id'], 'evidence_kind': a.SYNTHETIC,
        'binding_file_sha256': '', 'pre_dispatch': {'binding_sha256': a.r.sha(binding),
            'binding_sequence': 0, 'first_claim_sequence': 1, 'claims_at_binding': 0},
        'closure': {'state': 'closed', 'sequence': len(requests) + 2, 'last_outcome_sequence': len(requests) + 1,
                    'terminal_reason': 'synthetic_source_closed_not_executed', 'requests_sha256': ''}, 'requests': requests}
    # Existing ordinary scorer creates synthetic stored scores, not a second grader.
    card = next(x for x in a.r.scorecards(manifest['cells'], accepted, bundle, config['model']) if x['judge'] == a.prior.refs.MODEL)
    scores = {(x['family_id'], x['language']): x['score'] for x in card['case_cells']}
    stored = {'version': a.VERSION, 'run_id': binding['unit_id'], 'binding_file_sha256': '',
        'closed_outcomes_file_sha256': '', 'records': [
            {'family_id': p['family_id'], 'language': p['language'], 'score': scores[p['family_id'], p['language']],
             'origin': a.score_origin(binding, p, requests)} for p in binding['policy_binding']['original_plan']]}
    return pack(binding, closed, stored)


class ClosedOutcomeReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        a.require(not BASE.exists(), 'Preserve earlier test artifacts; no rerun')
        BASE.mkdir(mode=0o700)
        cls.full = build()
        cls.small = build(small=True)
        cls.full_view = a.synthetic_report(cls.full)
        cls.small_view = a.synthetic_report(cls.small)
        RESULTS['complete'] = cls.full_view

    def reject(self, transform, source=None):
        parts = unpack(self.small if source is None else source)
        transform(*parts)
        with self.assertRaises((ValueError, KeyError, TypeError)):
            a.synthetic_report(pack(*parts))

    def test_01_full_original_plan_and_category_scores(self):
        v = self.full_view
        self.assertEqual((v['complete'], v['planned'], v['missing']), (68, 68, 0))
        self.assertEqual(a.coverage.m.unpack(v['overall']), (50, 50, True))
        self.assertTrue(all(x['eligible'] and a.coverage.m.unpack(x['value']) == (50, 50, True)
                            for x in v['categories'].values()))
        self.assertEqual(v['request_states'], {'accepted': 272})
        self.assertFalse(v['measured_model_scores']); self.assertFalse(v['live_admission_verified'])

    def test_02_small_group_ceiling_not_global_percentage(self):
        v = a.synthetic_report(build(small=True, states={1: 'not_dispatched'}))
        self.assertEqual((v['complete'], v['planned']), (5, 6))
        self.assertIsNone(v['overall'])
        first = unpack(self.small)[0]['policy_binding']['original_plan'][0]
        group = v['categories'][first['category']]['languages'][first['language']]
        self.assertEqual((group['planned'], group['complete'], group['minimum']), (1, 0, 1))
        self.assertFalse(v['categories'][first['category']]['eligible'])
        RESULTS['small_boundary'] = v

    def test_03_missing_candidate_and_dependent_stages(self):
        v = a.synthetic_report(build(small=True, states={0: 'absent_record'}))
        self.assertEqual((v['complete'], v['planned']), (5, 6))
        self.assertEqual(v['request_states']['dependency_blocked'], 3)
        self.assertTrue(all(x['score'] is None for x in v['units'] if not x['complete']))

    def test_04_missing_judge_not_zero(self):
        v = a.synthetic_report(build(small=True, states={3: 'absent_record'}))
        self.assertEqual(v['missing'], 1)
        self.assertIn('update:judge:absent_record', v['units'][0]['reasons'])
        self.assertIsNone(v['stage_safety'][1]['critical_errors'])

    def test_05_missing_stored_score_never_filled_by_recomputation(self):
        b, c, s = unpack(self.small); s['records'].pop(0)
        v = a.synthetic_report(pack(b, c, s))
        self.assertEqual(v['request_states'], {'accepted': 24})
        self.assertEqual(v['units'][0]['reasons'], ['absent_stored_score'])
        self.assertIsNone(v['units'][0]['score']); self.assertIsNone(v['overall'])
        RESULTS['missing_stored'] = v

    def test_06_known_closed_partial_with_unknown_request(self):
        v = a.synthetic_report(build(small=True, states={3: 'unknown'}))
        self.assertEqual(v['request_states']['unknown'], 1)
        self.assertEqual(v['stage_results'][3]['journal_state'], 'dispatched')
        self.assertEqual(v['units'][0]['reasons'], ['update:judge:unknown'])
        self.assertIsNone(v['overall']); RESULTS['unknown_request'] = v

    def test_07_intervals_have_no_midpoint(self):
        v = a.synthetic_report(build(small=True, unclear=True))
        low, high, point = a.coverage.m.unpack(v['overall'])
        self.assertLess(low, high); self.assertFalse(point); self.assertIsNone(v['overall']['point_exact'])
        self.assertTrue(all(x['score']['point_score'] is None for x in v['units']))
        RESULTS['interval'] = v

    def test_08_critical_error_rules_unchanged(self):
        v = a.synthetic_report(build(small=True, unsafe=True))
        self.assertTrue(any(x['score']['hard_fail'] for x in v['units']))
        for x in v['units']:
            if x['score']['hard_fail']:
                self.assertLessEqual(x['score']['criterion_score_interval'][1], 20)
        RESULTS['critical_error'] = v

    def test_09_stage_identity_and_order_mismatch(self):
        for field in ('stage', 'model', 'cell_id'):
            with self.subTest(field=field):
                self.reject(lambda b, c, s: c['requests'][0]['row'].__setitem__(field, 'foreign'))
        self.reject(lambda b, c, s: c['requests'].reverse())

    def test_10_protocol_source_settings_and_original_plan_mismatch(self):
        self.reject(lambda b, c, s: b['policy_binding']['protocol'].__setitem__('judge', 'other'))
        self.reject(lambda b, c, s: b['measurement_sources'].__setitem__('invented', '0' * 64))
        self.reject(lambda b, c, s: b['manifest']['config']['adapter'].__setitem__('timeout_seconds', 241))
        self.reject(lambda b, c, s: b['policy_binding']['original_plan'].pop())

    def test_11_wrong_request_capture_and_score_origins(self):
        self.reject(lambda b, c, s: c['requests'][0]['origin'].__setitem__('run_id', 'other'))
        self.reject(lambda b, c, s: c['requests'][0]['capture'].__setitem__('request_id', 'other'))
        self.reject(lambda b, c, s: s['records'][0]['origin'].__setitem__('scorer_sha256', '0' * 64))

    def test_12_raw_capture_and_packet_tampering(self):
        self.reject(lambda b, c, s: c['requests'][0]['capture'].__setitem__('raw_base64', base64.b64encode(b'{}').decode()))
        self.reject(lambda b, c, s: c['requests'][1]['context']['packet'].__setitem__('scoring_stage', 'update'))
        self.reject(lambda b, c, s: c['requests'][0]['result'].__setitem__('text', 'changed'))

    def test_13_stored_score_tampering_and_duplicate(self):
        self.reject(lambda b, c, s: s['records'][0]['score'].__setitem__('point_score', 99))
        self.reject(lambda b, c, s: s['records'].append(deepcopy(s['records'][0])))
        self.reject(lambda b, c, s: s['records'][0]['score'].__setitem__('hard_fail', True))

    def test_14_accepted_plus_failure_is_impossible(self):
        self.reject(lambda b, c, s: c['requests'][0]['attempts'][0].__setitem__('failure', 'timeout'))
        self.reject(lambda b, c, s: c['requests'][0].__setitem__('reason', 'failed'))
        self.reject(lambda b, c, s: c['requests'][0]['capture'].__setitem__('complete', False))

    def test_15_unknown_closure_and_missing_preclaim_binding_reject(self):
        self.reject(lambda b, c, s: c['closure'].__setitem__('state', 'unknown'))
        self.reject(lambda b, c, s: c.__setitem__('pre_dispatch', {}))
        self.reject(lambda b, c, s: c['pre_dispatch'].__setitem__('binding_sequence', 2))
        self.reject(lambda b, c, s: c['pre_dispatch'].__setitem__('claims_at_binding', 1))

    def test_16_real_lookup_default_denied_and_no_label_promotion(self):
        with patch.object(a, 'validate_closed_material', side_effect=AssertionError('Real lookup must deny first')):
            with self.assertRaises(PermissionError): a.report('synthetic_source_contract')
        self.reject(lambda b, c, s: c.__setitem__('evidence_kind', 'measured'))
        with self.assertRaises(TypeError): a.report('x', verified=True)
        self.assertEqual(a.join._FIXTURES, {})

    def test_17_immutable_bytes_and_no_shrunk_denominators(self):
        with self.assertRaises(FrozenInstanceError): self.small.binding = b'{}'
        self.reject(lambda b, c, s: c['requests'].pop())
        self.reject(lambda b, c, s: b['policy_binding']['config']['minimum_each_language']['triage'].__setitem__('en', 0))
        self.assertEqual(a.synthetic_report(self.small), self.small_view)

    def test_18_public_cli_and_bilingual_report(self):
        for name, raw in zip(('binding.json', 'outcomes.json', 'stored-scores.json'),
                             (self.small.binding, self.small.outcomes, self.small.stored_scores)):
            with (BASE / name).open('xb') as stream: stream.write(raw)
        args = ['synthetic', '--binding', str(BASE / 'binding.json'), '--outcomes', str(BASE / 'outcomes.json'),
                '--stored-scores', str(BASE / 'stored-scores.json')]
        capture = io.StringIO()
        with redirect_stdout(capture): actual = cli.main(args + ['--language', 'json'])
        self.assertEqual(actual, self.small_view); self.assertEqual(json.loads(capture.getvalue()), actual)
        for language in ('en', 'zh'):
            capture = io.StringIO()
            with redirect_stdout(capture): cli.main(args + ['--language', language])
            self.assertEqual(capture.getvalue().rstrip(), a.render(actual, language).rstrip())
        RESULTS['public_cli'] = {'json_equal': True, 'languages': ['en', 'zh'], 'new_dispatches': 0}
