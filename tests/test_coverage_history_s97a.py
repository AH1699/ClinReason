"""Bounded historical request verification, with all scores unchanged."""
from collections import Counter
from pathlib import Path
import socket
import tempfile
import unittest
from unittest.mock import patch

from scripts import coverage_history_s97a as s


class HistoryAddendumTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result=s.generate()

    def test_named_scope_and_counts(self):
        self.assertEqual(set(self.result['histories']),{'S83','S63'})
        self.assertEqual(len(self.result['verified_named_journal_trees']),6)
        for name,n,usable,calls in [('S83',216,211,867),('S63',64,39,168)]:
            count=self.result['histories'][name]['counts']
            self.assertEqual((count['conversations'],count['usable_first_scores_preserved'],count['physical_requests_checked']),(n,usable,calls))

    def test_request_bindings_and_no_grade(self):
        for history in self.result['histories'].values():
            for trace in history['request_traces']:
                self.assertEqual(trace['historical_request_binding'],'verified')
                self.assertFalse(trace['judge_decoded_or_graded'])
                self.assertEqual(len(trace['context_sha256']),64)
                self.assertEqual(len(trace['raw_reply_sha256']),64)
                self.assertIn(trace['settings_sha256'],history['settings_profiles'])

    def test_accepted_candidate_raw_identity(self):
        self.assertEqual(self.result['histories']['S83']['counts']['candidate_visible_texts_bound_to_raw'],432)
        self.assertEqual(self.result['histories']['S63']['counts']['candidate_visible_texts_bound_to_raw'],83)

    def test_first_scores_unchanged_exact_hashes(self):
        for name,path in [('S83',s.prior.OLD_REPORT),('S63',s.prior.STANDALONE_RUN+'/report.json')]:
            expected={r['cell_id']:s.sha(r['first']['score']) for r in s.read(s.ROOT/path)['conversations']}
            self.assertEqual({r['cell_id']:r['saved_first_score_sha256'] for r in self.result['histories'][name]['records']},expected)

    def test_missing_histories_not_repaired(self):
        for name,missing,nocall in [('S83',5,0),('S63',25,88)]:
            h=self.result['histories'][name]
            self.assertEqual(h['counts']['incomplete_accepted_histories'],missing)
            self.assertEqual(h['counts']['no_call_stage_jobs'],nocall)
            for row in h['records']:
                self.assertEqual(row['historical_score_available'],row['complete_accepted_answer_and_first_judge_history'])

    def test_v1_retained_and_partition_selection(self):
        self.assertEqual(len(self.result['preserved_S97_v1_sha256']),10)
        p=self.result['decision_partition']
        self.assertEqual(p['before'],{'future_policy_only':163,'historical_provenance_unproven':130,'older_history_check':101})
        self.assertEqual(p['after'],{'future_policy_only':241,'historical_provenance_unproven':153})
        self.assertEqual(Counter(r['after'] for r in p['cells'] if r['before']=='older_history_check'),{'future_policy_only':78,'historical_provenance_unproven':23})
        self.assertEqual(len(p['cells']),394)
        self.assertTrue(all(not r['future_score_certified'] for r in p['cells']))

    def test_settings_correction_verified_for_all_minimax_profiles(self):
        for name,limit in [('S83',32768),('S63',8192)]:
            profiles=self.result['histories'][name]['settings_profiles'].values()
            minimax=[p for p in profiles if p['model'].startswith('MiniMax')]
            self.assertEqual(len(minimax),2)
            for p in minimax:
                self.assertEqual(p['thinking'],{'type':'adaptive'})
                self.assertEqual(p['max_completion_tokens'],limit)
                if p['model']=='MiniMax-M3.1-Flash':self.assertEqual(p['reasoning_effort'],'max')

    def test_provenance_existence_is_not_execution_binding(self):
        self.assertEqual(len(self.result['provenance']),3)
        for p in self.result['provenance']:
            self.assertTrue(p['repository_history']['matches_current'])
            self.assertEqual(p['execution_freeze_bindings_in_named_packages'],[])
            self.assertTrue(p['historical_existence_is_not_execution_binding'])

    def test_no_admission_overall_ranking_or_paid_change(self):
        self.assertIsNone(self.result['proposed_34_family_overall'])
        self.assertFalse(self.result['future_contract_adopted'])
        self.assertFalse(self.result['new_overall_arithmetic'])
        self.assertIsNone(self.result['rankings'])
        self.assertEqual(self.result['new_paid_calls'],0)
        self.assertEqual(self.result['rescored_answers'],0)
        self.assertEqual(self.result['spending_unchanged'],s.read(s.ROOT/s.prior.LIST)['spending'])
        self.assertEqual(self.result['v1_frame_states_unchanged'],{'unaudited':394,'incompatible':16,'missing':270})

    def test_execution_network_and_scoring_tripwires(self):
        with s.evidence_only():
            for method in ['prepare','decode','consume','report']:
                with self.assertRaises(AssertionError):getattr(s.broad.Engine,method)(None)
            with self.assertRaises(AssertionError):s.standalone.score.combine(None,None,None,None)
            with self.assertRaises(AssertionError):socket.create_connection(('example.com',443))

    def test_reproduction(self):
        self.assertEqual(self.result,s.generate())

    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); target=root/s.OUTPUT;target.parent.mkdir(parents=True);target.touch()
            with patch.object(s,'ROOT',root),patch.object(s,'generate',return_value=self.result),patch('sys.argv',['audit','--save']):
                with self.assertRaises(FileExistsError):s.main()
            self.assertEqual(target.read_bytes(),b'')

    def test_v1_tamper_fails(self):
        real=s.digest
        with patch.object(s,'digest',side_effect=lambda p:'0'*64 if str(p).endswith('s97_tested_models.json') else real(p)):
            with self.assertRaisesRegex(ValueError,'S97 v1 changed'):s.v1_binding(s.ROOT)

    def test_saved_payload_tamper_fails(self):
        real=s.read
        def changed(path):
            result=real(path)
            if str(path).endswith('events/0097/reservation.json'):result['payload_sha256']='0'*64
            return result
        with patch.object(s,'read',side_effect=changed):
            with self.assertRaisesRegex(ValueError,'Reserved bytes changed'):s.scan(s.ROOT,[s.prior.STANDALONE_RUN])

    def test_no_missing_timestamp_invention(self):
        self.assertIsNone(self.result['histories']['S63']['first_observed_reserved_at'])
        self.assertTrue(self.result['histories']['S63']['missing_event_timestamp_not_inferred'])
        self.assertIsNotNone(self.result['histories']['S83']['first_observed_reserved_at'])


if __name__=='__main__':unittest.main()
