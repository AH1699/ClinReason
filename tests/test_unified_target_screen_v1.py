import json
import unittest
from benchmark.partner_beta import unified_target_screen_v1 as screen
from benchmark.partner_beta.unified_scoring_v1 import text_sha


class UnifiedTargetScreenTests(unittest.TestCase):
    def test_nested_json_strings_unicode_and_whitespace_cannot_hide_existing_target(self):
        text = 'An authored answer with café and multiple clinically relevant observations.'
        target = {'text': text, 'answer_sha256': text_sha(text)}
        variant = text.upper().replace('É', 'E\u0301').replace(' ', '\n  ')
        wrapped = {'input': json.dumps({'target': variant}, ensure_ascii=True)}
        self.assertEqual(screen.matching_targets(wrapped, [target]), [target['answer_sha256']])

    def test_context_reuse_does_not_match_a_distinct_whole_target(self):
        target = {'text': 'This deliberately different full target answer has no prior exact text match.', 'answer_sha256': 'a' * 64}
        self.assertEqual(screen.matching_targets({'context': 'A reused synthetic question', 'answer': 'A different old answer'}, [target]), [])

    def test_short_and_excessively_nested_inputs_fail_closed(self):
        with self.assertRaisesRegex(ValueError, 'too short'):
            screen.matching_targets({'answer': 'yes'}, [{'text': 'yes', 'answer_sha256': 'a' * 64}])
        value = 'a sufficiently long source text used only for an offline nesting test'
        for _ in range(26): value = [value]
        with self.assertRaisesRegex(ValueError, 'nesting'): list(screen.strings(value))
