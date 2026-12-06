"""Exercise the public successor entrypoint, not a parallel fixture runner."""
from contextlib import ExitStack, redirect_stdout, redirect_stderr
from copy import deepcopy
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import http.client
import json
import socket
import unittest

from benchmark.partner_beta import controller_gemini_v2 as u
from benchmark.partner_beta import partner_gemini_v2_mock as fixture
from scripts.partner_beta_gemini_v2 import main


class EntrypointTests(unittest.TestCase):
    def setUp(self):
        t=TemporaryDirectory(prefix='clinreason-gemini-v2-cli-');self.addCleanup(t.cleanup)
        self.parent=Path(t.name).resolve();self.d=self.parent/'run'
        self.config=u.runner.read(u.ROOT/u.EXAMPLE)

    def call(self,args):
        output=StringIO()
        with redirect_stdout(output),ExitStack() as stack:
            for obj,name in [(socket.socket,'connect'),(http.client.HTTPSConnection,'request'),(u.v2,'read_setting')]:
                stack.enter_context(patch.object(obj,name,side_effect=AssertionError('No live/credential path')))
            main(args)
        return output.getvalue()

    def test_public_plan_pins_shared_route_and_fresh_inventory(self):
        r=json.loads(self.call(['plan','--candidate-config',str(u.ROOT/u.EXAMPLE)]))
        self.assertEqual(r['controller'],u.VERSION)
        self.assertEqual(r['judge_contract'],u.refs.VERSION)
        self.assertEqual((r['planned_cells'],r['planned_primary_jobs']),(68,272))
        self.assertEqual(r['saved_candidate_answers_imported'],0)
        self.assertFalse(r['live_admission_enabled']);self.assertFalse(r['partner_live_pricing_known'])
        self.assertFalse(self.d.exists())

    def test_public_run_and_replay_use_common_payload_decode_accounting_and_report(self):
        before=u.runner.digest(u.ROOT/u.v2.REGISTRY)
        with patch.object(u,'context',wraps=u.context) as context,patch.object(u,'decode',wraps=u.decode) as decode,patch.object(u,'quote',wraps=u.quote) as quote:
            r=json.loads(self.call(['run-mock','--directory',str(self.d),'--candidate-config',str(u.ROOT/u.EXAMPLE)]))
        self.assertEqual(r['mock_dispatches'],272)
        self.assertEqual(r['shared_controller'],u.VERSION)
        self.assertGreaterEqual(context.call_count,272);self.assertGreaterEqual(decode.call_count,272)
        self.assertGreaterEqual(quote.call_count,272)
        replay=json.loads(self.call(['report','--directory',str(self.d)]));self.assertEqual(replay,r)
        exported=json.loads(self.call(['export','--directory',str(self.d)]))
        self.assertEqual(exported['fixture_scorecard']['headline']['point_cells'],68)
        self.assertIn('仅为机械模拟',self.call(['analysis','--directory',str(self.d),'--language','zh']))
        self.assertEqual(u.runner.digest(u.ROOT/u.v2.REGISTRY),before)

    def test_fixture_harness_delegates_to_same_controller(self):
        with patch.object(u,'prepare',wraps=u.prepare) as prepare,patch.object(u,'run',wraps=u.run) as run:
            r=fixture.rehearse(self.d,self.config,simulation_unit_limit='0.01')
        prepare.assert_called_once();run.assert_called_once_with(self.d)
        self.assertEqual(r['shared_controller'],u.VERSION);self.assertEqual(r['mock_dispatches'],0)

    def test_no_legacy_or_alternate_judge_selection(self):
        for key,value in [('judge_protocol','s85'),('controller','legacy')]:
            c=deepcopy(self.config);c[key]=value
            with self.assertRaises(ValueError):u.plan(c)

    def test_live_config_fails_before_preparation_or_credential_lookup(self):
        for key,value in [('endpoint','https://partner.invalid/v1/chat/completions'),('credentials_env','DO_NOT_READ')]:
            c=deepcopy(self.config);c['adapter'][key]=value
            f=self.parent/(key+'.json');u.runner.write(f,c)
            with self.assertRaises(ValueError):self.call(['run-mock','--directory',str(self.d),'--candidate-config',str(f)])
            self.assertFalse(self.d.exists())

    def test_live_resume_and_injected_transport_not_exposed(self):
        for command in ('live','resume','run-paid'):
            with redirect_stderr(StringIO()),self.assertRaises(SystemExit):self.call([command])
        with redirect_stderr(StringIO()),self.assertRaises(SystemExit):self.call(['plan','--transport','custom'])

    def test_saved_replay_cannot_replace_frozen_configuration(self):
        with redirect_stderr(StringIO()),self.assertRaises(SystemExit):
            self.call(['report','--directory',str(self.d),'--candidate-config',str(u.ROOT/u.EXAMPLE)])

    def test_price_profile_is_explicitly_fixture_only(self):
        m=u.prepare(self.d,self.config);_,_,bundle=u.verify(self.d);row=m['rows'][0]
        q=u.quote(row,u.context(m,bundle,row,{}))
        self.assertTrue(q['simulation_only']);self.assertFalse(q['live_bound_available'])
        self.assertFalse(m['partner_live_pricing_known'])


if __name__=='__main__':unittest.main()
