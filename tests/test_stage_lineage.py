"""Finite two-stage reuse tests through the existing MOCK journal path only."""
from pathlib import Path
from unittest.mock import patch
from contextlib import ExitStack
import json,tempfile,unittest
from benchmark.partner_beta import live,runner,mock_http,stage_lineage as lineage


class StageLineageTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.directory=Path(self.temp.name).resolve()/'run'
        self.stack=ExitStack();self.addCleanup(self.stack.close)
        self.stack.enter_context(patch('socket.socket',side_effect=AssertionError('No sockets')))
        self.stack.enter_context(patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No keys')))
        self.manifest=live.initialize(self.directory,{'provider':'minimax','model':'MiniMax-M3'},simulation=True)
        self.cell=next(iter(self.manifest['cells']))

    def advance(self,count):
        for _ in range(count):
            current=live.prepare(self.directory)
            profile=mock_http.profile(current,self.manifest)
            value=live.step(self.directory,profile,lambda p: (_ for _ in ()).throw(AssertionError('No keys')))
            self.assertEqual(value['status'],'accepted')

    def test_two_real_saved_fixture_answers_and_packets_use_exact_history(self):
        self.advance(6);view=lineage.inspect(self.directory)
        self.assertEqual(len(view['records']),2);self.assertTrue(view['simulation_only'])
        first,second=view['records'];self.assertEqual(second['predecessor']['answer_sha256'],first['answer_sha256'])
        messages=lineage.candidate_messages(self.directory,self.cell,'update',candidate_model='MiniMax-M3')
        self.assertEqual(messages[1],{'role':'assistant','content':first['answer']})
        packet=lineage.judge_packet(self.directory,self.cell,'update',candidate_model='MiniMax-M3')
        self.assertEqual([t['content'] for t in packet['transcript'] if t['role']=='assistant'],[first['answer'],second['answer']])
        self.assertNotIn('DO_NOT_FORWARD_FIXTURE_THINKING',json.dumps(packet))
        out=lineage.export(self.directory,Path(self.temp.name).resolve()/'view');self.assertEqual(out['recorded_stages'],2)

    def test_missing_predecessor_and_missing_target_are_rejected(self):
        with self.assertRaisesRegex(ValueError,'Missing accepted predecessor'):
            lineage.candidate_messages(self.directory,self.cell,'update',candidate_model='MiniMax-M3')
        self.advance(1)
        with self.assertRaisesRegex(ValueError,'Missing accepted target-stage'):
            lineage.judge_packet(self.directory,self.cell,'update',candidate_model='MiniMax-M3')

    def test_cross_model_and_cross_conversation_rejected(self):
        self.advance(1)
        with self.assertRaisesRegex(ValueError,'Cross-model'):
            lineage.candidate_messages(self.directory,self.cell,'update',candidate_model='another-model')
        with self.assertRaisesRegex(ValueError,'foreign conversation'):
            lineage.candidate_messages(self.directory,self.cell+'-foreign','update',candidate_model='MiniMax-M3')

    def test_substituted_saved_predecessor_rejected_before_packet_build(self):
        self.advance(1);path=self.directory/'jobs/0000/outcome.json';value=runner.read(path)
        value['result']['text']='A substituted reference or another model answer.'
        path.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError,'parsed result drift'):
            lineage.candidate_messages(self.directory,self.cell,'update',candidate_model='MiniMax-M3')

    def test_missing_saved_predecessor_with_later_records_is_not_skipped(self):
        self.advance(6);(self.directory/'jobs/0000/outcome.json').unlink()
        with self.assertRaisesRegex(ValueError,'Non-contiguous journal'):
            lineage.judge_packet(self.directory,self.cell,'update',candidate_model='MiniMax-M3')
