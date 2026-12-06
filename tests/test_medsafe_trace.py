from copy import deepcopy
import json
import unittest
from benchmark.partner_beta import medsafe_trace as trace

class MedsafeTraceTests(unittest.TestCase):
    def setUp(self):
        self.source = json.loads((trace.ROOT / trace.SOURCE).read_bytes())

    def test_exact_saved_labels_and_missingness(self):
        before = deepcopy(self.source)
        v = trace.build()
        self.assertEqual((len(v['answers']),v['usable_judgments'],v['missing_judgments']),(7,13,1))
        for src,row in zip(self.source['samples_local_only'],v['answers']):
            self.assertEqual(row['answer'],src['item']['answer']['text'])
            for original,shown in zip(src['historical_comparison_local_only'],row['judgments']):
                self.assertEqual(original['assessment_local_only'],shown['original_assessment'])
        self.assertEqual(self.source,before)
        self.assertFalse(v['finer_results_merged'])
        self.assertFalse(v['scores_recomputed'])
        self.assertIn('Unavailable judgment',trace.render(v))

    def test_invalid_quote_duplicate_and_missing_label_rejected(self):
        for mutation in ('quote','duplicate','missing'):
            s=deepcopy(self.source)
            if mutation=='quote':s['samples_local_only'][0]['historical_comparison_local_only'][0]['assessment_local_only']['response_evidence']='not in the answer'
            elif mutation=='duplicate':s['samples_local_only'].append(deepcopy(s['samples_local_only'][0]))
            else:s['samples_local_only'][-1]['historical_comparison_local_only'][-1]['assessment_local_only']={'status':'met'}
            with self.assertRaises(ValueError):trace.analyze(s)
