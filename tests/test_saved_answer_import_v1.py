"""Finite offline import/compatibility tests; no fictional grade is admitted."""
from copy import deepcopy
from contextlib import redirect_stdout
import io
import json
import unittest
from unittest.mock import patch

from benchmark.partner_beta import saved_answer_import_v1 as s
from benchmark.partner_beta import matched_comparison_v1 as old_matcher
from scripts import saved_answer_import_v1 as cli


class SavedAnswerImportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with s.offline_only():
            cls.before = s.preservation(); cls.source = s.source_binding()
            cls.snapshot = s.load_saved(); cls.bundle = s.r.panel()
            cls.baseline_snapshot = s.partial.load_saved()
            cls.baseline = s.partial.report(cls.baseline_snapshot)
            cls.view = s._report(cls.snapshot, cls.baseline)

    @classmethod
    def tearDownClass(cls):
        assert s.preservation() == cls.before
        assert s.source_binding() == cls.source

    def event(self, index=0):
        material = self.snapshot['candidates'][index]
        trace = deepcopy(material['source']['trace'])
        event = trace['event'].rsplit('/', 1)[1]
        files = s._read_event(self.source, event)
        row = {k: v for k, v in material['row'].items() if k != 'model'}
        return files, trace, deepcopy(material['context']), row

    def verify(self, values):
        return s._verify_event(*values)

    def rebind_fixture(self, values):
        """Coherent in-memory tampering tests semantic checks, never disk sources."""
        files, trace, _, _ = values
        result = s._json(files['result.json'])
        result['capture_hashes'] = {p[len('transport/'):]: s._hash(b) for p, b in files.items() if p.startswith('transport/')}
        files['result.json'] = json.dumps(result).encode()
        reservation = s._json(files['reservation.json'])
        trace['reservation_sha256'] = s._hash(files['reservation.json'])
        trace['settlement_sha256'] = s._hash(files['result.json'])
        trace['outcome'] = result['outcome']
        trace['payload_file_sha256'] = reservation['payload_sha256']
        trace['accepted_file_sha256'] = s._hash(files['transport/0001.accepted.json'])
        return values

    def test_exact_real_scope_and_consumed_sources(self):
        snap = self.snapshot
        self.assertEqual(len(snap['candidates']), 12)
        self.assertEqual(len({m['request_identity'] for m in snap['candidates']}), 12)
        self.assertEqual({m['context']['model'] for m in snap['candidates']}, {s.MODEL})
        self.assertTrue(all(m['historical_state'] == 'accepted_consumed' and not m['resend_permitted'] for m in snap['candidates']))
        self.assertFalse(snap['fixture_only'])

    def test_file_bytes_and_canonical_hashes_are_separate(self):
        for material in self.snapshot['candidates']:
            self.assertNotEqual(material['source']['reserved_payload_file_sha256'], material['source']['payload_canonical_sha256'])
        values = self.event(); files, _, ctx, _ = values
        reservation = s._json(files['reservation.json'])
        reservation['payload_sha256'] = s.history.sha(ctx['payload'])
        files['reservation.json'] = json.dumps(reservation).encode()
        with self.assertRaisesRegex(ValueError, 'file bytes'):self.verify(self.rebind_fixture(values))

    def test_whitespace_only_payload_tamper_is_rejected(self):
        values = self.event(); values[0]['payload.json'] += b'\n'
        self.assertEqual(s._json(values[0]['payload.json']), values[2]['payload'])
        with self.assertRaises(ValueError):self.verify(values)

    def test_source_manifest_digest_tamper(self):
        original = s.r.digest
        def digest(path):return '0'*64 if str(path).endswith(s.SOURCES) else original(path)
        with patch.object(s.r, 'digest', side_effect=digest):
            with self.assertRaisesRegex(ValueError, 'source binding'):s.source_binding()

    def test_bound_request_and_capture_tampering(self):
        for name in ('reservation.json', 'result.json', 'transport/0001.raw.bin', 'transport/0001.capture.json',
                     'transport/0001.attempt.json', 'transport/0001.accepted.json'):
            with self.subTest(name=name):
                values = self.event(); values[0][name] += b' '
                with self.assertRaises(ValueError):self.verify(values)

    def test_capture_eof_status_and_live_semantics(self):
        for key, bad in (('body_eof', False), ('status', 403), ('mode', 'offline_fixture_only'),
                         ('fixture_only', True), ('bytes_saved', 0)):
            with self.subTest(key=key):
                values = self.event(); files = values[0]
                cap = s._json(files['transport/0001.capture.json']); cap[key] = bad
                files['transport/0001.capture.json'] = json.dumps(cap).encode()
                with self.assertRaises(ValueError):self.verify(self.rebind_fixture(values))

    def test_unknown_rejected_and_fixture_candidates_cannot_import(self):
        for status in ('unknown', 'rejected', 'not_dispatched'):
            values = self.event(); result = s._json(values[0]['result.json'])
            result['outcome']['status'] = status; values[0]['result.json'] = json.dumps(result).encode()
            with self.assertRaises(ValueError):self.verify(self.rebind_fixture(values))
        values = self.event(); reservation = s._json(values[0]['reservation.json'])
        reservation['simulation_only'] = True; values[0]['reservation.json'] = json.dumps(reservation).encode()
        with self.assertRaises(ValueError):self.verify(self.rebind_fixture(values))

    def test_original_update_context_and_dependencies(self):
        for first, update in zip(self.snapshot['candidates'][::2], self.snapshot['candidates'][1::2]):
            self.assertEqual(first['dependency_source_identities'], [])
            self.assertEqual(update['dependency_source_identities'], [first['request_identity']])
            self.assertEqual(update['row']['dependencies'], [first['row']['id']])
            self.assertIn(first['result']['text'], json.dumps(update['context']['payload'], ensure_ascii=False).replace('\\n', '\n'))
        values = self.event(1); values[3]['dependencies'] = []
        with self.assertRaisesRegex(ValueError, 'dependency'):self.verify(values)

    def test_reconstructed_payload_changes_fail(self):
        values = self.event(1); values[2]['payload']['input'] += '\nNot the accepted initial answer'
        with self.assertRaisesRegex(ValueError, 'context changed'):self.verify(values)

    def test_coherently_rebound_wrong_model_response_still_rejected(self):
        values = self.event(); files, trace, _, _ = values
        raw = s._json(files['transport/0001.raw.bin']); raw['model'] = 'gemini-other'
        files['transport/0001.raw.bin'] = json.dumps(raw).encode()
        digest = s._hash(files['transport/0001.raw.bin'])
        cap = s._json(files['transport/0001.capture.json'])
        cap.update(body_sha256=digest, bytes_saved=len(files['transport/0001.raw.bin']))
        files['transport/0001.capture.json'] = json.dumps(cap).encode()
        accepted = s._json(files['transport/0001.accepted.json']); accepted['raw_sha256'] = digest
        files['transport/0001.accepted.json'] = json.dumps(accepted).encode(); trace['raw_reply_sha256'] = digest
        with self.assertRaisesRegex(ValueError, 'model mismatch'):self.verify(self.rebind_fixture(values))

    def test_decoder_visible_answer_is_exact_and_reasoning_not_forwarded(self):
        for material in self.snapshot['candidates']:
            files, _, ctx, _ = self.event(self.snapshot['candidates'].index(material))
            raw = s._json(files['transport/0001.raw.bin'])
            self.assertEqual(s.r.wire.workflow.decode_candidate(raw, ctx['provider'], ctx['model']), material['result'])
            self.assertEqual(set(material['result']), {'text'})
        for request in self.snapshot['prospective_judges']:
            packet = request['context']['packet']; row = request['row']
            materials = [m for m in self.snapshot['candidates'] if m['row']['cell_id'] == row['cell_id']]
            visible = [t['content'] for t in packet['transcript'] if t['role'] == 'assistant']
            self.assertEqual(visible, [m['result']['text'] for m in materials[:1 if row['stage'] == 'initial' else 2]])

    def test_true_model_specific_settings_not_relabeling(self):
        g, m3, flash = [s.expected_candidate_settings(self.bundle, model) for model in s.MODELS]
        self.assertEqual(g['wire'], 'interactions'); self.assertEqual(g['generation']['generation_config']['thinking_level'], 'medium')
        self.assertEqual(m3['wire'], 'chat_completions'); self.assertNotIn('reasoning_effort', m3['generation'])
        self.assertEqual(flash['generation']['reasoning_effort'], 'max')
        self.assertNotEqual(m3, flash)
        with self.assertRaises(ValueError):s.expected_candidate_settings(self.bundle, 'fixture-model')

    def test_explicit_new_compatibility_and_unchanged_old_matcher(self):
        info = self.view['comparison_conditions']
        self.assertTrue(info['model_specific_candidate_settings_compatible'])
        self.assertFalse(info['candidate_settings_identical'])
        self.assertFalse(info['numeric_comparison_eligible'])
        other = deepcopy(self.baseline); other['protocol'] = deepcopy(self.snapshot['protocol'])
        with self.assertRaisesRegex(ValueError, 'Exact judge, settings'):
            old_matcher._compare_reports(self.baseline, other)

    def test_wrong_judge_settings_or_candidate_profile_fails(self):
        left = self.baseline['protocol']; right = self.snapshot['protocol']
        ls = s.expected_candidate_settings(self.bundle, left['candidate_model']); rs = self.snapshot['candidate_settings']
        for field in ('version', 'judge', 'judge_settings_sha256', 'scorer_sha256', 'candidate_settings_sha256'):
            with self.subTest(field=field):
                bad = deepcopy(right); bad[field] = 'wrong'
                with self.assertRaises(ValueError):s.comparison_conditions(left, bad, ls, rs, self.bundle)
        bad_settings = deepcopy(rs); bad_settings['generation']['generation_config']['thinking_level'] = 'low'
        with self.assertRaises(ValueError):s.comparison_conditions(left, right, ls, bad_settings, self.bundle)

    def test_exact_new_judge_contract_and_offline_decoder_fixture(self):
        for request in self.snapshot['prospective_judges']:
            ctx = request['context']; packet = ctx['packet']; payload = ctx['payload']
            self.assertEqual(payload, s.refs.payload(s.r.ROOT, packet))
            self.assertEqual(payload['generation_config'], {'max_output_tokens': 32768, 'thinking_level': 'medium'})
            self.assertFalse(payload['store']); self.assertEqual(payload['service_tier'], 'standard')
            value = s.refs.fixture(packet)  # Fictional validation ONLY; never put into report.
            raw = {'model': s.refs.MODEL, 'status': 'completed', 'steps': [{'type': 'model_output',
                'content': [{'type': 'text', 'text': json.dumps(value)}]}]}
            s.refs.decode(raw, packet)
            self.assertIsNone(request['measured_judgment'])
        bad = deepcopy(value); bad['criterion_assessments'][0]['response_evidence_ref'] = {'first': 'invented', 'last': 'invented'}
        raw['steps'][0]['content'][0]['text'] = json.dumps(bad)
        with self.assertRaises(ValueError):s.refs.decode(raw, packet)

    def test_independent_existing_primary_constructor_all_twelve(self):
        from benchmark.partner_beta import gemini_primary_v2 as primary
        b = deepcopy(self.bundle); b['models'][s.MODEL] = {'provider': 'gemini'}
        cells, _ = s.r.schedule(b, s.MODEL)
        expected_hashes = {
            ('HC-MT-MEDSAFE-015', 'en', 'initial'): 'b0618137f4d43a29dafe5a102e520933e19ae0038a8e257b7310ca90a14ecf06',
            ('HC-MT-REASON-019', 'zh-Hans', 'update'): '84386b546e28b0f7a506f9acae4c5219ff8654316eb3a5c8c0b3f05556aa68ea',
            ('HC-MT-TRIAGE-024', 'zh-Hans', 'update'): '0ac789b3e9b4df747f97fb4c281e7caa0f826216f20ecfda41d70cea8b166167'}
        for request in self.snapshot['prospective_judges']:
            row = request['row']; cell = cells[row['cell_id']]
            materials = [m for m in self.snapshot['candidates'] if m['row']['cell_id'] == row['cell_id']]
            answers = {m['row']['stage']: m['result']['text'] for m in materials
                       if row['stage'] == 'update' or m['row']['stage'] == 'initial'}
            with s.offline_only():expected = primary.context(s.r.ROOT, {'cells': cells}, b, row, answers)
            self.assertEqual(request['context'], expected)
            key = (cell['family_id'], cell['language'], row['stage'])
            if key in expected_hashes:self.assertEqual(s.r.sha(expected['payload']), expected_hashes[key])

    def test_no_fixture_snapshot_or_fabricated_grade_admission(self):
        bad = deepcopy(self.snapshot); bad['fixture_only'] = True
        with self.assertRaises(ValueError):s.report(bad)
        bad = deepcopy(self.snapshot); bad['prospective_judges'][0]['measured_judgment'] = {'point_score': 100}
        with self.assertRaises(ValueError):s.report(bad)

    def test_consumed_unknown_and_duplicate_prospective_identity_refused(self):
        ids = [x['prospective_id'] for x in self.snapshot['prospective_judges']]
        self.assertFalse(s.check_unconsumed(ids, {})['dispatch_permitted'])
        for state in ('accepted', 'unknown', 'reserved', 'dispatched', 'rejected', 'not_sent'):
            with self.subTest(state=state):
                with self.assertRaises(ValueError):s.check_unconsumed(ids, {ids[0]: state})
        with self.assertRaises(ValueError):s.check_unconsumed(ids+[ids[0]], {})

    def test_full_denominators_and_missing_scores_not_zero(self):
        v = self.view
        self.assertEqual(v['full_denominators'], {'families': 34, 'conversations': 68, 'criterion_language_units': 446})
        self.assertEqual(v['descriptive_slice']['conversations'], 6)
        self.assertEqual(v['descriptive_slice']['new_v2_judgments'], 0)
        self.assertEqual(v['imported_full_panel_v2']['conversations_missing_scores'], 68)
        self.assertIsNone(v['imported_full_panel_v2']['overall_score'])
        self.assertIsNone(v['ranking']); self.assertFalse(v['coverage_policy_adopted'])
        self.assertEqual(v['canonical_baseline']['headline']['point_display'], '96.65')
        self.assertEqual(len(v['slice_records']), 6)
        self.assertTrue(all(x['imported_primary_v2_score'] is None for x in v['slice_records']))

    def test_historical_scores_retain_original_source_and_contract(self):
        for row in self.view['slice_records']:
            old = row['historical_s99']
            path, pointer = old['original_score_pointer'].split('#')
            source = s.r.reporting.scope.pointer(s.r.read(s.r.ROOT/path), pointer)
            self.assertEqual(old['score'], source['first']['score'])
            self.assertEqual(old['protocol'], 'historical_S65_not_primary_v2')
            self.assertIsNone(row['comparison_difference'])

    def test_public_cli_and_bilingual_rendering_offline(self):
        stream = io.StringIO()
        with s.offline_only(), redirect_stdout(stream):cli.main(['report'])
        self.assertEqual(json.loads(stream.getvalue()), self.view)
        for lang in ('en', 'zh'):
            text = cli.render(self.view, lang)
            self.assertIn('96.65', text); self.assertIn('35.923258', text); self.assertIn('14.076742', text)
            for fid, language, _, _ in self.source['pairs']:self.assertIn(f'| {fid} | {language} |', text)

    def test_public_request_export_only_prospective(self):
        stream = io.StringIO()
        with s.offline_only(), redirect_stdout(stream):cli.main(['requests'])
        out = json.loads(stream.getvalue())
        self.assertEqual(out['requests'], self.snapshot['prospective_judges'])
        self.assertFalse(out['admitted']); self.assertEqual(out['new_calls'], 0)

    def test_production_denies_without_io(self):
        with patch.object(s, 'preservation', side_effect=AssertionError('No I/O')):
            with self.assertRaises(PermissionError):s.run_authorized()


if __name__ == '__main__':unittest.main()
