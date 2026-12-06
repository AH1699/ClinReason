"""Offline supplier-scope checks. Never read a real secret or send a request."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from benchmark.partner_beta import semantic_suppliers_v1 as s


class SupplierTests(unittest.TestCase):
    def test_preparation_is_stat_only_and_preserves_old_supplier(self):
        with patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No secret')), \
             patch('socket.socket',side_effect=AssertionError('No network')):
            result=s.sources()
        self.assertEqual(set(result),set(s.ROLE_MODELS))
        self.assertTrue(all(not r['credential_value_read'] and not r['cloud_account_identity_known'] for r in result.values()))
        self.assertEqual(len({r['metadata']['path'] for r in result.values()}),1)
        self.assertEqual(s.p.digest(s.p.ROOT/'benchmark/partner_beta/existing_google_supplier_v1.py'),s.READERS['benchmark/partner_beta/existing_google_supplier_v1.py'])

    def test_constructing_handle_is_not_admission_and_call_denies_without_runtime(self):
        with patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No secret')) as read:
            for role,source in s.sources().items():
                handle=s.SemanticSupplier('not-an-installation',role,source)
                with self.assertRaisesRegex(ValueError,'No exact real'):handle(source['profile'])
                self.assertNotIn('ISOLATED',repr(handle))
            read.assert_not_called()
        self.assertFalse(s.op._PRODUCTION_OPERATORS);self.assertFalse(s.op._PRODUCTION_TRANSPORTS)

    def test_wrong_role_or_recipient_refused_before_key_read(self):
        source=s.sources()['candidate']
        with self.assertRaisesRegex(ValueError,'Exact nonsecret'):s.SemanticSupplier('x','review_minimax',source)
        handle=s.SemanticSupplier('x','candidate',source)
        with patch('benchmark.local_settings.read_setting') as read:
            with self.assertRaisesRegex(ValueError,'recipient'):handle({**source['profile'],'model':'MiniMax-M3'})
            read.assert_not_called()

    def fixture(self):
        root=Path(tempfile.mkdtemp(prefix='clinreason-scoped-supplier-test-')).resolve()
        path=root/'synthetic.env';path.write_text('not a real key file');path.chmod(0o600)
        stat=path.stat()
        meta={'path':str(path),'device':stat.st_dev,'inode':stat.st_ino,'mtime_ns':stat.st_mtime_ns,'owner_uid':stat.st_uid,'size':stat.st_size}
        source=deepcopy(s.sources()['candidate']);source['metadata']=s.exact.pack(meta)
        return source,path

    def test_inert_read_seam_has_two_guards_and_no_environment_fallback(self):
        source,path=self.fixture();events=[]
        def guard():events.append('guard')
        def read(actual,setting,**kwargs):
            self.assertEqual(actual,path);self.assertEqual(setting,'MINIMAX_API_KEY')
            self.assertEqual(kwargs,{'environ':{},'secret':True});events.append('read');return 'INERT_TEST_VALUE'
        with patch('benchmark.local_settings.read_setting',side_effect=read):
            self.assertEqual(s._read_claimed(source,source['profile'],guard),'INERT_TEST_VALUE')
        self.assertEqual(events,['guard','read','guard'])

    def test_drift_and_reader_errors_are_safe(self):
        source,path=self.fixture();path.write_text('changed')
        with patch('benchmark.local_settings.read_setting') as read:
            with self.assertRaises(ValueError):s._read_claimed(source,source['profile'],lambda:None)
            read.assert_not_called()
        source,path=self.fixture()
        with patch('benchmark.local_settings.read_setting',side_effect=ValueError('DO_NOT_EXPOSE_THIS_FAKE_VALUE')):
            with self.assertRaisesRegex(ValueError,'unavailable or malformed') as error:
                s._read_claimed(source,source['profile'],lambda:None)
        self.assertNotIn('DO_NOT_EXPOSE',str(error.exception))


if __name__=='__main__':unittest.main()
