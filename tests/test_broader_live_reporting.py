"""Saved failed-review provenance and missingness; no repair or provider calls."""
from copy import deepcopy
import json,unittest
from benchmark.partner_beta import workflow_views as views,broader_preparation as p


class BroaderLiveReportingTests(unittest.TestCase):
    def test_dispatch_acceptance_and_null_counts_are_distinct(self):
        live=views.checked_view('broader_live')
        self.assertEqual((live['planned'],live['dispatched'],live['accepted'],live['rejected'],live['unsent']),(24,1,0,1,23))
        self.assertEqual(sum(x['planned'] for x in live['slices']),24)
        self.assertEqual(sum(x['rejected'] for x in live['slices']),1)
        self.assertEqual(sum(x['missing_levels'] for x in live['slices']),24)
        self.assertTrue(all(x['level'] is None and x['canonical_score'] is None for x in live['rows']))
        for judge,lang in [('MiniMax-M3','en'),('MiniMax-M3','zh-Hans'),('gemini-3.8-flash','en'),('gemini-3.8-flash','zh-Hans')]:
            group=[r for r in live['slices'] if (r['judge'],r['language'])==(judge,lang)]
            self.assertEqual(sum(r['planned'] for r in group),6)

    def test_actual_rejected_response_remains_rejected_by_frozen_decoder(self):
        live=views.checked_view('broader_live');d=live['diagnostic']
        sample=next(s for s in p.load()['samples'] if s['sample_id']==d['sample_id'])
        with self.assertRaisesRegex(ValueError,'Only unclear observations may carry alternatives'):
            p.decode(sample,'google',json.dumps(d['review'],ensure_ascii=False).encode())
        self.assertTrue(d['capture_complete'] and d['usage_consistent'])
        self.assertEqual(d['http_status'],200)

    def test_current_budget_does_not_double_count_the_known_estimate(self):
        v=views.build();b=v['first_development_attempt']['budget']
        self.assertEqual((b['total_retained_usd'],b['available_usd']),('13.22','36.78'))
        self.assertTrue(b['estimate_included_in_hold']);self.assertFalse(b['holds_released'])
        self.assertEqual(v['budget_snapshot']['retained_usd'],'8.520000')
        self.assertEqual(v['compact']['accepted'],13)
        for lang in ('en','zh-Hans'):
            text=views.render(v,lang)
            self.assertIn('13.22',text);self.assertIn('36.78',text);self.assertIn('0.016449',text)
        self.assertEqual(v['previous_case_preparation']['collected_reviews'],0)

    def test_prospective_authored_format_examples_keep_existing_rules(self):
        # Authored examples only; never transform the actual rejected response.
        sample=p.load()['samples'][0];v=p.template(sample,'google')
        feature=next(iter(v['review']['annotations']));row=v['review']['annotations'][feature]
        row.update(state='supported',rationale='Authored format fixture, not a model result.',
                   evidence=[{'quote':sample['answer']['text'],'occurrence':0,'stance':'support'}])
        self.assertIsInstance(p.decode(sample,'google',json.dumps(v).encode()),dict)
        bad=deepcopy(v);bad['review']['annotations'][feature]['possible_states']=['supported','opposed']
        with self.assertRaisesRegex(ValueError,'Only unclear observations'):
            p.decode(sample,'google',json.dumps(bad).encode())
        row.update(state='unclear',possible_states=['supported','not_observed']);row['evidence'][0]['stance']='unclear'
        self.assertIsInstance(p.decode(sample,'google',json.dumps(v).encode()),dict)
        for wrong in ([],['supported'],['supported','supported']):
            row['possible_states']=wrong
            with self.assertRaisesRegex(ValueError,'distinct, explicit semantic alternatives'):
                p.decode(sample,'google',json.dumps(v).encode())
