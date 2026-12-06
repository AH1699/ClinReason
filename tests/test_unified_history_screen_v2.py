import json
import unittest
from benchmark.partner_beta import unified_history_screen_v2 as h


class HistoryScreenV2Tests(unittest.TestCase):
    def test_reconstructs_one_ordered_message_in_nested_provider_json(self):
        text = 'A natural answer has more than forty characters and two distinct parts.'
        value = {'input':json.dumps({'transcript':[{'role':'assistant','chunks':[['a',text[:30]],['b',text[30:]]]}]})}
        result = h.matches(value,[{'answer_sha256':'x','text':text}])
        self.assertEqual(result['x']['representation'],'ordered_assistant_chunks')
        self.assertIn('/$decoded_json/transcript/0/chunks',result['x']['pointer'])
    def test_never_joins_separate_messages_or_unordered_quote_collections(self):
        text='A natural answer has more than forty characters and two distinct parts.'
        targets=[{'answer_sha256':'x','text':text}]
        value={'transcript':[{'role':'assistant','chunks':[['a',text[:30]]]},{'role':'assistant','chunks':[['b',text[30:]]]}]}
        self.assertEqual(h.matches(value,targets),{})
        self.assertEqual(h.matches({'evidence':[text[:30],text[30:]]},targets),{})
    def test_malformed_or_duplicate_chunk_ids_fail_closed(self):
        for chunks in ([['a','first'],['a','second']], [{'id':'a','text':'unknown dialect'}], []):
            with self.assertRaises(ValueError):list(h.passages({'role':'assistant','chunks':chunks}))
    def test_normalization_keeps_whole_answer_and_does_not_use_keyword_overlap(self):
        text='This answer has enough characters. It preserves the full target meaning.'
        self.assertIn('x',h.matches({'content':text.upper().replace(' ','\n')},[{'answer_sha256':'x','text':text}]))
        self.assertEqual(h.matches({'content':'answer target meaning'},[{'answer_sha256':'x','text':text}]),{})
