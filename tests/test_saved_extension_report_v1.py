"""Private synthetic closed records: no measurements or provider requests."""
from copy import deepcopy
import base64,hashlib,json,unittest
from benchmark.partner_beta import saved_extension_report_v1 as report
e=report.e


class ReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan=e.p.read(e.p.ROOT/e.PLAN)
        cls.old=e.p.read(e.p.ROOT/'data/audit/saved_judge_live_v3_ready.json')['record']['plan']
        cls.former=e.p.read(e.p.ROOT/'data/audit/saved_judge_live_v3_terminal.json')
        cls.baseline=e.old.saved.partial.report(e.old.saved.partial.load_saved())
        rows=[]
        for pos,job in enumerate(cls.plan['requests']):
            raw={'model':e.old.refs.MODEL,'status':'completed','usage':{'total_input_tokens':1000,
                'total_output_tokens':200,'total_thought_tokens':50,'total_tokens':1250},
                'steps':[{'type':'model_output','content':[{'type':'text','text':json.dumps(e.old.refs.fixture(job['packet']))}]}]}
            body=json.dumps(raw).encode();value,bill,issue=e.old.decode(cls.plan,job,200,body);assert issue is None
            rows.append({'position':pos,'id':job['prospective_request_id'],'state':'accepted',
                'payload_sha256':job['payload_sha256'],'value':value,'billing':bill,
                'exposure':e.old.ticks(bill['estimated_reserved_usd']),
                'capture':{'complete':True,'status':200,'raw_base64':base64.b64encode(body).decode(),
                    'raw_sha256':hashlib.sha256(body).hexdigest()}})
        # Production-shaped flags exercise the reporting gate, in private memory
        # only. No fixture is persisted as a measured run or publication.
        cls.terminal={'unit_id':'fictional-report-extension','test_only':False,'terminal_reason':'fixture_only',
            'snapshot':{'unit':{'closed':True,'manifest_sha256':e.p.sha(cls.plan)},'planned':24,
                'requests':rows,'dispatches':24,'estimated_reserved_total_usd':'39.923258','remaining_usd':'10.076742',
                'outer_retained_reserve_usd':'2.000000','child_estimated_reserved_usd':'1.252656',
                'child_excess_usd':'0.000000','child_counted_twice':False}}
    def analyze(self,terminal=None):
        return report.analyze(self.plan,terminal or self.terminal,self.baseline,self.old,self.former)
    def test_full_extension_and_cumulative_denominators(self):
        v=self.analyze()
        self.assertEqual(v['extension']['complete_conversations'],12)
        self.assertEqual(v['cumulative']['complete_conversations'],18)
        self.assertEqual(v['coverage']['extension_valid_criterion_language_units'],72)
        self.assertEqual(v['coverage']['cumulative_valid_criterion_language_units'],108)
        self.assertEqual(v['full_panel']['headline']['missing_cells'],50)
        self.assertIsNone(v['full_panel']['headline']['point']);self.assertIsNone(v['ranking'])
        for lang in ('en','zh'):
            text=report.render(v,lang);self.assertIn('39.923258',text);self.assertIn('10.076742',text)
        self.assertFalse(v['missing_is_zero']);self.assertFalse(v['tuning'])
    def test_partial_not_zero_or_replaced(self):
        terminal=deepcopy(self.terminal);terminal['snapshot']['requests']=terminal['snapshot']['requests'][:7]
        terminal['snapshot']['dispatches']=7
        v=self.analyze(terminal)
        self.assertEqual(v['extension']['complete_conversations'],3)
        self.assertEqual(v['cumulative']['complete_conversations'],9)
        self.assertEqual(v['coverage']['extension_missing_judgments'],17)
        self.assertEqual(v['execution_counts']['unreached'],17)
        self.assertIsNone(v['extension']['overall']['gemini']['point'])
        self.assertTrue(any(x['new_score'] is None for x in v['extension']['records']))
    def test_active_tampered_or_duplicate_rejected(self):
        for fault in ('active','grade','duplicate'):
            terminal=deepcopy(self.terminal)
            if fault=='active':terminal['snapshot']['unit']['closed']=False
            elif fault=='grade':terminal['snapshot']['requests'][0]['value']={}
            else:terminal['snapshot']['requests'].append(terminal['snapshot']['requests'][0])
            with self.subTest(fault=fault),self.assertRaises(ValueError):self.analyze(terminal)
    def test_unlike_protocol_not_combined(self):
        other=deepcopy(self.old);other['import_snapshot']['protocol']['candidate_model']='wrong'
        with self.assertRaises(ValueError):report.analyze(self.plan,self.terminal,self.baseline,other,self.former)


if __name__=='__main__':unittest.main()
