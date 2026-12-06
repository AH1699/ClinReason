"""Isolated offline tests. No provider access, production writes or credentials."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import socket
import sqlite3
import unittest
import io
from contextlib import redirect_stdout

from benchmark.partner_beta import practical_v2 as u, mock_http


class PracticalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old=u.runner.digest(u.runner.ROOT/'work/partner-beta-v1/budget.sqlite')

    @classmethod
    def tearDownClass(cls):
        assert cls.old==u.runner.digest(u.runner.ROOT/'work/partner-beta-v1/budget.sqlite')

    def setUp(self):
        t=TemporaryDirectory(prefix='clinreason-practical-');self.addCleanup(t.cleanup)
        self.d=Path(t.name).resolve()/'run'
        u.prepare(directory=self.d,fixture=True)
        self.m=u.runner.read(self.d/'manifest.json');self.ledger=u.Exposure(self.d/'exposure.sqlite')

    def execute(self,fault=None,position=0):
        def factory(cur,m):
            faults={m['rows'][position]['id']:fault} if fault else {}
            return mock_http.factory(cur,{**m,'mock_faults':faults})
        with patch.object(socket.socket,'connect',side_effect=AssertionError('No network')), \
             patch.object(u,'read_setting',side_effect=AssertionError('No credential reads')):
            with redirect_stdout(io.StringIO()):return u.run(directory=self.d,test_factory=factory)

    def launch(self):
        with self.ledger.tx() as db:db.execute("UPDATE meta SET value='true' WHERE key='launched'")

    def test_complete_30_preserves_history_and_separates_scores(self):
        r=self.execute();self.assertEqual(r['terminal_reason'],'complete_bounded_traversal')
        self.assertEqual(r['new_outcomes'],{'accepted':30});self.assertEqual(r['historical_accepted_preserved'],6)
        self.assertEqual(r['recorded_new_jobs'],30);self.assertIsNone(r['measured_model_scores'])
        self.assertLess(u.ticks(r['budget']['new_estimated_reserved_usd']),u.UNIT_CAP)
        self.assertEqual(r['budget']['old_retained_usd'],'23.000000')
        for c in r['fixture_arithmetic_only']:
            self.assertEqual(sum(x['eligible'] for x in c['case_cells']),6)
        self.assertEqual(u.report(directory=self.d),r)

    def test_no_retry_or_reprepare_after_completion(self):
        self.execute()
        with self.assertRaises(ValueError):self.execute()
        with self.assertRaises(ValueError):u.prepare(directory=self.d,fixture=True)

    def test_timeout_keeps_full_reserve_and_consumes_id(self):
        r=self.execute('timeout');self.assertEqual(r['terminal_reason'],'guard_or_transport_stop_no_retry')
        q=r['budget']['requests'][0];self.assertEqual(q['state'],'unknown');self.assertEqual(q['bound'],q['exposure'])
        self.assertEqual(r['recorded_new_jobs'],0)
        with self.assertRaises(ValueError):self.execute()

    def test_interrupt_never_resumes(self):
        r=self.execute('interrupt');self.assertEqual(r['terminal_reason'],'interrupted_no_resume')
        with self.assertRaises(ValueError):self.execute()

    def test_missing_usage_keeps_accepted_result_but_stops(self):
        r=self.execute('missing_usage');self.assertEqual(r['terminal_reason'],'unresolved_or_unexpected_usage')
        self.assertEqual(r['new_outcomes'],{'accepted':1})
        q=r['budget']['requests'][0];self.assertEqual(q['bound'],q['exposure']);self.assertIsNone(q['estimate'])

    def test_provider_error_stops_no_fallback(self):
        r=self.execute('rate_limit');self.assertEqual(r['terminal_reason'],'provider_error_no_retry')
        self.assertEqual(r['new_outcomes'],{'rejected':1})

    def test_invalid_candidate_stops_dependent_dispatch(self):
        r=self.execute('malformed');self.assertEqual(r['terminal_reason'],'dependency_not_accepted')
        self.assertEqual(r['new_outcomes'],{'rejected':1})

    def test_invalid_judge_preserved_missing_score_not_zero(self):
        r=self.execute('malformed',1);self.assertEqual(r['new_outcomes'],{'accepted':29,'rejected':1})
        cards=r['fixture_arithmetic_only'];eligible=sum(x['eligible'] for c in cards for x in c['case_cells'])
        self.assertEqual(eligible,11)
        self.assertTrue(all(x['score'] is None for c in cards for x in c['case_cells'] if not x['eligible']))

    def test_atomic_duplicate_claim(self):
        self.launch();q={'maximum_usd':'0.1','payload_sha256':'x'}
        def reserve(_):
            try:self.ledger.reserve('id',0,q);return True
            except (ValueError,sqlite3.IntegrityError):return False
        with ThreadPoolExecutor(2) as ex:self.assertEqual(sum(ex.map(reserve,range(2))),1)

    def test_cap_blocks_before_dispatch(self):
        self.launch()
        with self.assertRaises(ValueError):self.ledger.reserve('id',0,{'maximum_usd':'2.000001','payload_sha256':'x'})
        self.assertEqual(self.ledger.snapshot()['requests'],[])

    def test_active_unknown_blocks_new_claim(self):
        self.launch();q={'maximum_usd':'0.1','payload_sha256':'x'};self.ledger.reserve('a',0,q)
        self.ledger.dispatched('a');self.ledger.unknown('a','fixture')
        with self.assertRaises(ValueError):self.ledger.reserve('b',1,q)

    def test_no_repeated_dispatch(self):
        self.launch();self.ledger.reserve('a',0,{'maximum_usd':'0.1','payload_sha256':'x'})
        self.ledger.dispatched('a')
        with self.assertRaises(ValueError):self.ledger.dispatched('a')

    def test_excess_usage_retains_more_and_stops(self):
        q={'maximum_usd':'0.10','input_scenario':200,'output_scenario':100}
        b=u.usage({'usage':{'prompt_tokens':1000000,'completion_tokens':1000000,'total_tokens':2000000}},'MiniMax-M3',q)
        self.assertTrue(b['unexpected']);self.assertEqual(b['token_estimate_usd'],'3.000000')
        self.launch();self.ledger.reserve('a',0,{**q,'payload_sha256':'x'});self.ledger.dispatched('a');self.ledger.unknown('a','captured')
        self.ledger.finish('a','accepted',b)
        self.assertGreater(u.ticks(self.ledger.snapshot()['new_estimated_reserved_usd']),u.UNIT_CAP)
        with self.assertRaises(ValueError):self.ledger.reserve('b',1,{'maximum_usd':'0.1','payload_sha256':'x'})

    def test_usage_bool_negative_incoherent_rejected(self):
        q={'maximum_usd':'1','input_scenario':999,'output_scenario':999}
        for vals in [(True,20,21),(-1,20,19),(10,20,100)]:
            with self.assertRaises(ValueError):u.usage({'usage':dict(zip(('prompt_tokens','completion_tokens','total_tokens'),vals))},'MiniMax-M3',q)

    def test_google_thinking_counted_once_no_cache_discount(self):
        q={'maximum_usd':'1','input_scenario':9999,'output_scenario':9999}
        b=u.usage({'usage':{'total_input_tokens':1000,'total_output_tokens':1000,'total_thought_tokens':1000,'total_tokens':3000}},'gemini-3.8-flash',q)
        self.assertEqual(b['token_estimate_usd'],'0.008250');self.assertFalse(b['invoice_verified'])

    def test_exact_selection_ids_exclude_consumed(self):
        self.assertEqual(len(self.m['logical_ids']),30);self.assertNotIn(u.capture_import.REQUEST,self.m['logical_ids'])
        self.assertEqual(self.m['original_indices'],list(u.INDICES))
        self.assertEqual({self.m['cells'][r['cell_id']]['family_id'] for r in self.m['rows']},
                         {'HC-MT-MEDSAFE-013','HC-MT-REASON-014','HC-MT-TRIAGE-017'})

    def test_payload_guard_exact_frozen_settings(self):
        bundle=u.runner.panel();bundle['models']['MiniMax-M3.1-Flash']={'provider':'minimax'}
        ctx=u.runner.wire.context(u.runner.ROOT,bundle,self.m['cells'],self.m['rows'][0],{})
        q=u.envelope(ctx['payload'],ctx['model']);self.assertLess(u.ticks(q['maximum_usd']),u.UNIT_CAP)
        ctx['payload']['max_completion_tokens']=32769
        with self.assertRaises(ValueError):u.envelope(ctx['payload'],ctx['model'])

    def test_event_chain_tamper_detected(self):
        self.launch();self.ledger.reserve('a',0,{'maximum_usd':'0.1','payload_sha256':'x'})
        with self.ledger.tx() as db:db.execute("UPDATE events SET action='fake'")
        with self.assertRaises(ValueError):self.ledger.snapshot()

    def test_manifest_tamper_refuses(self):
        with patch.object(u.runner,'digest',return_value='wrong'):
            with self.assertRaises(ValueError):u.verify(u.runner.ROOT,self.d)

    def test_history_change_refuses_before_launch(self):
        with patch.object(u,'old_guard',side_effect=ValueError('Changed historical liability')):
            with self.assertRaises(ValueError):self.execute()
        self.assertEqual(self.ledger.snapshot()['meta']['launched'],'false')

    def test_expiry_refuses_without_credential_access(self):
        original=u.policy
        def expired(root,current=False):
            if current:raise ValueError('Expired')
            return original(root)
        with patch.object(u,'policy',side_effect=expired):
            with self.assertRaises(ValueError):self.execute()
        self.assertEqual(self.ledger.snapshot()['dispatches'],0)

    def test_report_detects_understated_exposure(self):
        self.execute()
        with self.ledger.tx() as db:db.execute('UPDATE requests SET exposure=0 WHERE position=0')
        with self.assertRaises(ValueError):u.report(directory=self.d)

    def test_duplicate_manifest_copy_cannot_dispatch(self):
        with self.ledger.tx() as db:db.execute("UPDATE meta SET value='bad' WHERE key='manifest'")
        with self.assertRaises(ValueError):self.execute()

    def test_report_does_not_change_old_or_new_journals(self):
        self.execute();before=u.runner.digest(self.d/'exposure.sqlite')
        u.report(directory=self.d)
        self.assertEqual(before,u.runner.digest(self.d/'exposure.sqlite'))


if __name__=='__main__':unittest.main()
