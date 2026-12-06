"""Read-only saved-case CLI checks; no new model judgments or fixtures."""
from contextlib import ExitStack, redirect_stdout, redirect_stderr
import hashlib
import io
import json
import unittest
from unittest.mock import patch

from scripts import beta_status_v1 as beta


class CaseInspectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stack=ExitStack();cls.blocked=[]
        for target in ('socket.socket','socket.create_connection','http.client.HTTPSConnection',
                       'benchmark.local_settings.read_setting','sqlite3.connect'):
            cls.blocked.append(cls.stack.enter_context(patch(target,side_effect=AssertionError('Read-only case inspection'))))
        verification=json.loads((beta.ROOT/'data/audit/source_data_reuse_v1_verification.json').read_text())
        cls.pins=verification['preserved_source_sha256']
        cls.hashes={p:hashlib.sha256((beta.ROOT/p).read_bytes()).hexdigest() for p in cls.pins}
        assert cls.hashes==cls.pins
        cls.measured=json.loads((beta.ROOT/'reports/score_gap_v2/measured.json').read_text())
        cls.report_hash=hashlib.sha256((beta.ROOT/'reports/score_gap_v2/measured.json').read_bytes()).hexdigest()
    @classmethod
    def tearDownClass(cls):
        try:
            assert not any(m.call_count for m in cls.blocked)
            assert {p:hashlib.sha256((beta.ROOT/p).read_bytes()).hexdigest() for p in cls.pins}==cls.hashes
            assert hashlib.sha256((beta.ROOT/'reports/score_gap_v2/measured.json').read_bytes()).hexdigest()==cls.report_hash
        finally:cls.stack.close()
    def test_missing_case_keeps_exact_saved_values_and_full_scope(self):
        v=beta.inspect_family('HC-MT-TRIAGE-018','zh-Hans')
        self.assertEqual(v['cases'],[x for x in self.measured['cases'] if x['family_id']=='HC-MT-TRIAGE-018' and x['language']=='zh-Hans'])
        self.assertIsNone(v['cases'][0]['new_score'])
        self.assertEqual(len(v['criteria']),6)
        missing=[x for x in v['criteria'] if x['gemini_status'] is None]
        self.assertEqual(len(missing),3)
        self.assertTrue(all(x['missing_reason']=='original_post_response_time_guard_rejection' for x in missing))
        self.assertEqual(v['original_scope']['counts'],self.measured['counts'])
        self.assertIsNone(v['original_scope']['overall']['gemini']['point'])
        self.assertFalse(v['measurement_limits']['subset_headline_computed'])
    def test_complete_bilingual_case_is_only_a_filter(self):
        v=beta.inspect_family('HC-MT-MEDSAFE-013')
        self.assertEqual(len(v['cases']),2)
        self.assertEqual(v['criteria'],[x for x in self.measured['criteria'] if x['family_id']=='HC-MT-MEDSAFE-013'])
        self.assertEqual(v['original_scope']['counts']['planned_criterion_positions'],108)
        self.assertFalse(v['original_scope']['eligible_ranking'])
        self.assertEqual(len(v['selection']['available_families']),9)
    def test_cli_json_text_and_unchanged_default(self):
        for args in ([],['--family','HC-MT-TRIAGE-018','--case-language','zh-Hans']):
            stream=io.StringIO()
            with redirect_stdout(stream):self.assertEqual(beta.main(args),0)
            v=json.loads(stream.getvalue())
            self.assertEqual(v['new_calls'],0)
            self.assertEqual(v['version'],'beta-saved-discovery-v1' if not args else 'beta-saved-case-inspection-v1')
        stream=io.StringIO()
        with redirect_stdout(stream):self.assertEqual(beta.main(['--family','HC-MT-TRIAGE-018','--case-language','zh-Hans','--format','text']),0)
        text=stream.getvalue()
        self.assertIn('不提供分数',text);self.assertIn('original_post_response_time_guard_rejection',text)
        self.assertIn('108',text);self.assertIn('JSON指针',text)
    def test_unknown_filters_and_modified_artifact_fail_closed(self):
        with self.assertRaisesRegex(ValueError,'Unknown saved family'):beta.inspect_family('../../.env.local')
        with self.assertRaisesRegex(ValueError,'Unsupported case language'):beta.inspect_family('HC-MT-TRIAGE-018','fr')
        original=beta._read
        def refused(name,sha):
            if name=='reports/score_gap_v2/measured.json':raise ValueError('Required saved evidence hash mismatch')
            return original(name,sha)
        out=io.StringIO();err=io.StringIO()
        with patch.object(beta,'_read',side_effect=refused),redirect_stdout(out),redirect_stderr(err):
            self.assertEqual(beta.main(['--family','HC-MT-TRIAGE-018']),2)
        self.assertEqual(out.getvalue(),'')
        self.assertIn('failed verification',err.getvalue())


if __name__=='__main__':unittest.main()
