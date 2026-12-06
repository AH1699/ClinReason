"""Finite next-unit regression/admission tests; all transport is in-process."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import io
import socket
import sqlite3
import unittest

from benchmark.partner_beta import coverage_v3 as u, mock_http


class CoverageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old=u.prior()[3]
        cls.hashes={p:u.runner.digest(u.runner.ROOT/p) for p in
                    ('work/partner-beta-v1/budget.sqlite',u.old.DIRECTORY+'/exposure.sqlite',u.CLOSEOUT)}

    @classmethod
    def tearDownClass(cls):
        assert all(u.runner.digest(u.runner.ROOT/p)==h for p,h in cls.hashes.items())

    def setUp(self):
        t=TemporaryDirectory(prefix='clinreason-coverage-v3-');self.addCleanup(t.cleanup)
        self.d=Path(t.name).resolve()/'run';u.prepare(directory=self.d,fixture=True)
        self.m,self.reg=u.verify(u.runner.ROOT,self.d)

    def execute(self,fault=None,pos=0):
        def factory(cur,m):return mock_http.factory(cur,{**m,'mock_faults':{m['rows'][pos]['id']:fault} if fault else {}})
        with patch.object(socket.socket,'connect',side_effect=AssertionError('No network')), \
             patch.object(u,'read_setting',side_effect=AssertionError('No credentials')),redirect_stdout(io.StringIO()):
            return u.run(directory=self.d,test_factory=factory)

    def launch(self):
        t=datetime.now(timezone.utc);p=u.policy(u.runner.ROOT)
        u.runner.write(self.d/'admission.json',{'at':t.isoformat(),'deadline':min(t+timedelta(hours=1),datetime.fromisoformat(p['valid_until'])).isoformat(),'maximum_calls':48})
        with self.reg.tx() as db:
            db.execute("UPDATE meta SET value='true' WHERE key='launched'");self.reg.event(db,'launch')

    def q(self,n='0.1'):return {'maximum_usd':n,'payload_sha256':'fixture'}

    def test_complete_48_inherits_all_budget_and_results(self):
        r=self.execute();self.assertEqual(r['terminal_reason'],'complete_bounded_coverage')
        self.assertEqual(r['new_dispatches'],48);self.assertEqual(r['new_outcomes'],{'accepted':48})
        self.assertEqual(r['prior_dispatches_preserved'],36);self.assertEqual(r['prior_rejected_preserved'],1)
        self.assertEqual(r['budget']['base_exposure_usd'],'23.691346')
        self.assertEqual(r['reference_accepted_jobs'],83);self.assertEqual(r['reference_never_dispatched_jobs'],324)
        self.assertIsNone(r['measured_model_scores'])
        self.assertEqual([c['headline']['point_cells'] for c in r['fixture_arithmetic_only']],[18,5])
        self.assertEqual(u.report(directory=self.d),r)

    def test_no_second_launch_or_prepare(self):
        self.execute()
        with self.assertRaises(ValueError):self.execute()
        with self.assertRaises(ValueError):u.prepare(directory=self.d,fixture=True)

    def test_alternate_directory_cannot_rebase_same_registry(self):
        with self.assertRaisesRegex(ValueError,'Aggregate registry'):u.prepare(directory=self.d.parent/'alternate',fixture=True)

    def test_alternate_registry_path_refused(self):
        with self.assertRaises(ValueError):u.Registry(self.d.parent/'another.sqlite',u.runner.ROOT,self.m,self.d)

    def test_old_or_rejected_id_cannot_be_reminted(self):
        self.launch()
        for rid in (self.m['banned_ids'][0],self.old['budget']['requests'][2]['id']):
            with self.assertRaises(ValueError):self.reg.reserve(rid,0,self.q())
        self.assertEqual(self.reg.snapshot()['dispatches'],0)

    def test_prior_claim_removal_is_fatal(self):
        with self.reg.tx() as db:db.execute('DELETE FROM prior_claims WHERE id=?',(self.m['banned_ids'][0],))
        with self.assertRaises(ValueError):self.execute()

    def test_omitting_prior_point691346_is_fatal(self):
        with self.reg.tx() as db:db.execute("UPDATE meta SET value='23000000' WHERE key='base_exposure'")
        with self.assertRaises(ValueError):self.execute()

    def test_atomic_claim_across_workers(self):
        self.launch()
        def claim(_):
            try:self.reg.reserve(self.m['logical_ids'][0],0,self.q());return True
            except (ValueError,sqlite3.IntegrityError):return False
        with ThreadPoolExecutor(2) as ex:self.assertEqual(sum(ex.map(claim,range(2))),1)

    def test_reserve_cap_before_send(self):
        self.launch()
        with self.assertRaises(ValueError):self.reg.reserve(self.m['logical_ids'][0],0,self.q('3.000001'))
        self.assertEqual(self.reg.snapshot()['requests'],[])

    def test_order_and_payload_identity_not_optional(self):
        self.launch()
        with self.assertRaises(ValueError):self.reg.reserve(self.m['logical_ids'][1],1,self.q())
        with self.assertRaises(ValueError):self.reg.reserve('invented',0,self.q())

    def test_no_second_dispatch_intent(self):
        self.launch();rid=self.m['logical_ids'][0];self.reg.reserve(rid,0,self.q());self.reg.dispatched(rid)
        with self.assertRaises(ValueError):self.reg.dispatched(rid)

    def test_unknown_keeps_full_reserve_and_blocks(self):
        r=self.execute('timeout');self.assertEqual(r['terminal_reason'],'guard_or_transport_stop_no_retry')
        self.assertEqual(r['new_dispatches'],1);self.assertEqual(r['never_dispatched_in_unit'],47)
        self.assertEqual(r['dispatched_without_validated_outcome'],1)
        q=r['budget']['requests'][0];self.assertEqual(q['bound'],q['exposure'])
        with self.assertRaises(ValueError):self.execute()

    def test_interrupt_no_resume(self):
        r=self.execute('interrupt');self.assertEqual(r['terminal_reason'],'interrupted_no_resume')
        self.assertEqual(r['new_dispatches'],1)

    def test_missing_usage_preserves_answer_but_halts(self):
        r=self.execute('missing_usage');self.assertEqual(r['terminal_reason'],'usage_uncertain_or_unexpected')
        self.assertEqual(r['new_outcomes'],{'accepted':1})
        self.assertEqual(r['budget']['requests'][0]['bound'],r['budget']['requests'][0]['exposure'])

    def test_provider_error_no_retry(self):
        r=self.execute('rate_limit');self.assertEqual(r['terminal_reason'],'provider_failure_no_retry')
        self.assertEqual(r['new_dispatches'],1)

    def test_invalid_candidate_stops_dependencies(self):
        r=self.execute('malformed');self.assertEqual(r['terminal_reason'],'dependency_not_accepted')
        self.assertEqual(r['new_outcomes'],{'rejected':1})

    def test_invalid_judge_stays_missing_no_normalization(self):
        r=self.execute('malformed',1);self.assertEqual(r['new_outcomes'],{'accepted':47,'rejected':1})
        self.assertEqual([c['headline']['point_cells'] for c in r['fixture_arithmetic_only']],[17,5])

    def test_expired_policy_cannot_launch(self):
        with patch.object(u,'policy',side_effect=ValueError('Expired')):
            with self.assertRaises(ValueError):self.execute()
        self.assertEqual(self.reg.snapshot()['meta']['launched'],'false')

    def test_time_cutoff_cannot_be_extended_by_saved_record(self):
        self.launch();a=u.runner.read(self.d/'admission.json');a['deadline']=(datetime.now(timezone.utc)+timedelta(hours=5)).isoformat()
        with patch.object(u.runner,'read',side_effect=lambda p:a if p==self.d/'admission.json' else self.real_read(p)):
            with self.assertRaises(ValueError):self.reg.reserve(self.m['logical_ids'][0],0,self.q())

    @staticmethod
    def real_read(p):
        import json
        return json.loads(Path(p).read_text())

    def test_prior_ledger_drift_blocks_before_credentials(self):
        with patch.object(u,'source_guard',side_effect=ValueError('Changed prior ledger')):
            with self.assertRaises(ValueError):self.execute()

    def test_registry_row_understatement_detected(self):
        self.launch();self.reg.reserve(self.m['logical_ids'][0],0,self.q())
        with self.reg.tx() as db:db.execute('UPDATE requests SET exposure=0')
        with self.assertRaises(ValueError):self.reg.snapshot()

    def test_excess_usage_retained_not_clamped(self):
        self.launch();rid=self.m['logical_ids'][0];self.reg.reserve(rid,0,self.q())
        self.reg.dispatched(rid);self.reg.unknown(rid,'fixture')
        self.reg.finish(rid,'accepted',{'estimated_and_reserved_usd':'4','token_estimate_usd':'3','unexpected':True})
        self.assertEqual(self.reg.snapshot()['unit_exposure_usd'],'4.000000')
        with self.assertRaises(ValueError):self.reg.reserve(self.m['logical_ids'][1],1,self.q())

    def test_read_only_report_hash_stable(self):
        self.execute();h=u.runner.digest(self.reg.path);u.report(directory=self.d)
        self.assertEqual(h,u.runner.digest(self.reg.path))

    def test_exact_fixed_family_selection_and_deferred_m3(self):
        self.assertEqual({self.m['cells'][r['cell_id']]['family_id'] for r in self.m['rows']},set(u.FAMILIES))
        self.assertEqual(Counter(r['kind'] for r in self.m['rows']),{'candidate':24,'judge_first':24})
        self.assertTrue(all(r['model']=='gemini-3.8-flash' for r in self.m['rows'] if r['kind']=='judge_first'))
        self.assertEqual(self.m['planned_all_jobs'],408)

    def test_null_reference_diagnosis_does_not_repair_result(self):
        d=u.runner.read(u.runner.ROOT/'data/audit/partner_beta_rejection_diagnosis_v3.json')
        self.assertEqual(d['references'][2]['unknown_endpoints'],['last'])
        self.assertTrue(d['references'][0]['null_reference'])
        self.assertEqual(d['status_preserved'],'rejected');self.assertFalse(d['repair_retry_replacement'])


class JudgeSeparationTests(unittest.TestCase):
    def test_full_gemini_with_missing_minimax_yields_only_gemini_headline(self):
        # Mechanical fixtures on all ORIGINAL 68 conversations, not model evidence.
        m=u.runner.read(u.runner.ROOT/u.capture_import.REFERENCE/'manifest.json')
        b=u.runner.panel();b['models'][m['candidate']['model']]={'provider':'minimax'}
        out={};answers={}
        for row in m['rows']:
            if row['kind']=='judge_first' and row['model']!='gemini-3.8-flash':continue
            a={s:answers[row['cell_id'],s] for s in u.runner.STAGES if (row['cell_id'],s) in answers}
            ctx=u.runner.wire.context(u.runner.ROOT,b,m['cells'],row,a)
            raw=mock_http.factory({'row':row,'context':ctx},m)().getresponse().read(2097152)
            value=u.live.decode(row,ctx,u.adapter.strict_json(raw,2097152),m)
            out[row['id']]={'status':'accepted','result':value}
            if row['kind']=='candidate':answers[row['cell_id'],row['stage']]=value['text']
        cards=u.runner.scorecards(m['cells'],out,b,m['candidate']['model'])
        self.assertEqual(cards[0]['headline']['point_cells'],68)
        self.assertEqual(cards[0]['headline']['status'],'complete_point')
        self.assertIsNone(cards[1]['headline']['point_display'])
        self.assertEqual(cards[1]['headline']['planned_cells'],68)
        self.assertEqual(cards[1]['headline']['missing_cells'],68)
        out.pop(next(k for k in out if k.startswith('judge_first')))
        self.assertIsNone(u.runner.scorecards(m['cells'],out,b,m['candidate']['model'])[0]['headline']['point_display'])


from collections import Counter
if __name__=='__main__':unittest.main()
