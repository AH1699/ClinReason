"""Finite offline metadata fixtures: no real credential, enrollment or network."""
from contextlib import ExitStack
from copy import deepcopy
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from benchmark.partner_beta import exact_file_metadata_v1 as m

OBSERVED = 1792205069195102812
ROUNDED_LEAF = 1792205069195102700


class ExactMetadataTests(unittest.TestCase):
    def setUp(self):
        self.stack=ExitStack();self.addCleanup(self.stack.close)
        self.root=Path(self.stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        self.root.chmod(0o700);self.path=self.root/'credential-placeholder'
        self.path.write_text('fictional placeholder, never an API key');self.path.chmod(0o600)
        self.stack.enter_context(patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No key callback')))
        self.stack.enter_context(patch('socket.create_connection',side_effect=AssertionError('No network')))
        self.stack.enter_context(patch('http.client.HTTPSConnection',side_effect=AssertionError('No provider')))

    def native(self):return m.existing.credential_identity(self.path)

    def test_persisted_transport_roundtrip_above_two_to_53(self):
        for value in ((1<<53)+1,OBSERVED,(1<<63)-1,m.MAX_INTEGER):
            with self.subTest(value=value):
                native=self.native();native['mtime_ns']=value
                archive=self.root/'metadata.json';archive.write_bytes(m.dumps(native))
                envelope=json.loads(archive.read_bytes(),parse_int=float,parse_float=float)
                self.assertTrue(all(type(x) is str for x in envelope['stat_decimal'].values()))
                self.assertEqual(m.unpack(envelope),native)
                self.assertEqual(m.loads(archive.read_bytes()),native)

    def test_actual_temporary_metadata_persists_and_compares_exactly(self):
        raw=m.capture(self.path);archive=self.root/'metadata.json';archive.write_bytes(raw)
        expected=self.native();self.assertEqual(m.verify(self.path,archive.read_bytes()),expected)
        # The final future-leaf hop must remain wholly in Python, not JS Number.
        future_leaf=self.root/'fictional-leaf.json'
        future_leaf.write_text(json.dumps({'credential_file':m.verify(self.path,archive.read_bytes())}))
        self.assertEqual(json.loads(future_leaf.read_text())['credential_file'],expected)

    def test_observed_112_nanosecond_mismatch_is_never_tolerated(self):
        os.utime(self.path,ns=(OBSERVED,OBSERVED))
        native=self.native();self.assertEqual(native['mtime_ns'],OBSERVED)
        self.assertEqual(m.verify(self.path,m.dumps(native)),native)
        bad=deepcopy(native);bad['mtime_ns']=ROUNDED_LEAF
        self.assertEqual(OBSERVED-ROUNDED_LEAF,112)
        with self.assertRaises(ValueError):m.verify(self.path,m.dumps(bad))
        self.assertEqual(self.native(),native)

    def test_genuine_mtime_drift_is_rejected(self):
        raw=m.capture(self.path);before=self.path.stat()
        os.utime(self.path,ns=(before.st_atime_ns,before.st_mtime_ns+1000000))
        with self.assertRaises(ValueError):m.verify(self.path,raw)

    def test_genuine_size_or_inode_drift_is_rejected(self):
        for change in ('size','inode'):
            with self.subTest(change=change):
                raw=m.capture(self.path)
                if change=='size':self.path.write_text('a different sized fictional placeholder')
                else:
                    replacement=self.root/'replacement';replacement.write_text('placeholder');replacement.chmod(0o600)
                    replacement.replace(self.path)
                with self.assertRaises(ValueError):m.verify(self.path,raw)

    def test_native_floats_booleans_negative_and_overflow_refused(self):
        for bad in (float(OBSERVED),True,False,-1,m.MAX_INTEGER+1,'1792205069195102812',None):
            with self.subTest(bad=bad):
                native=self.native();native['mtime_ns']=bad
                with self.assertRaises(ValueError):m.dumps(native)

    def test_malformed_or_numeric_transport_fields_refused(self):
        for bad in (OBSERVED,float(OBSERVED),True,None,'','00','01','+1','-1',' 1','1 ','1.0','1e3','１２','9'*21,str(m.MAX_INTEGER+1)):
            with self.subTest(bad=bad):
                value=m.pack(self.native());value['stat_decimal']['mtime_ns']=bad
                with self.assertRaises(ValueError):m.unpack(value)

    def test_schema_and_path_changes_refused(self):
        for kind in ('extra','missing','version','stat_extra','stat_missing','relative','parent_alias','nul'):
            with self.subTest(kind=kind):
                value=m.pack(self.native())
                if kind=='extra':value['extra']=True
                elif kind=='missing':del value['path']
                elif kind=='version':value['version']='other'
                elif kind=='stat_extra':value['stat_decimal']['extra']='1'
                elif kind=='stat_missing':del value['stat_decimal']['size']
                elif kind=='relative':value['path']='relative'
                elif kind=='parent_alias':value['path']=str(self.root)+'/../file'
                else:value['path']=str(self.path)+'\0'
                with self.assertRaises(ValueError):m.unpack(value)

    def test_invalid_duplicate_nonfinite_oversize_json_refused(self):
        raw=m.dumps(self.native())
        duplicate=raw.replace(b'{',b'{"version":"exact-file-metadata-v1",',1)
        for value in (b'{bad',b'\xff',duplicate,b'{"x":NaN}',b' '*8193,raw.decode()):
            with self.subTest(value_type=type(value).__name__):
                with self.assertRaises(ValueError):m.loads(value)

    def test_capture_does_not_read_contents_or_modify_file(self):
        before=self.path.stat()
        with patch('pathlib.Path.read_bytes',side_effect=AssertionError('No content read')), \
             patch('pathlib.Path.read_text',side_effect=AssertionError('No content read')), \
             patch('builtins.open',side_effect=AssertionError('No content open')):
            raw=m.capture(self.path);m.verify(self.path,raw)
        after=self.path.stat()
        self.assertEqual((before.st_ino,before.st_mtime_ns,before.st_size,before.st_mode),
                         (after.st_ino,after.st_mtime_ns,after.st_size,after.st_mode))

    def test_unstable_capture_rejected(self):
        original=m.existing.credential_identity;calls=[]
        def drifting(path):
            value=original(path);calls.append(True)
            if len(calls)==2:value['mtime_ns']+=1
            return value
        with patch.object(m.existing,'credential_identity',side_effect=drifting):
            with self.assertRaises(ValueError):m.capture(self.path)
        self.assertEqual(len(calls),2)

    def test_symlink_insecure_file_or_wrong_target_refused(self):
        raw=m.capture(self.path);link=self.root/'link';link.symlink_to(self.path)
        with self.assertRaises(ValueError):m.capture(link)
        other=self.root/'other';other.write_text('placeholder');other.chmod(0o600)
        with self.assertRaises(ValueError):m.verify(other,raw)
        self.path.chmod(0o644)
        with self.assertRaises(ValueError):m.capture(self.path)


if __name__=='__main__':unittest.main()
