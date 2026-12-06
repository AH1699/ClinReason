import hashlib,tempfile,unittest
from pathlib import Path
from .source_verification import digest,verify_sources

class SourceVerificationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name).resolve();self.file=self.root/'source';self.file.write_bytes(b'a'*3000000);self.h=hashlib.sha256(self.file.read_bytes()).hexdigest()
    def tearDown(self):self.tmp.cleanup()
    def test_full_byte_hash_and_deduplication(self):
        seen=[]
        def count(p):seen.append(p);return digest(p)
        self.assertEqual(verify_sources(self.root,{str(self.file):self.h},{'source':self.h},hash_file=count),1)
        self.assertEqual(seen,[self.file]);self.assertEqual(digest(self.file),self.h)
    def test_every_call_rehashes_and_detects_same_length_mutation(self):
        verify_sources(self.root,{}, {'source':self.h})
        self.file.write_bytes(b'b'*3000000)
        with self.assertRaisesRegex(ValueError,'source changed'):verify_sources(self.root,{}, {'source':self.h})
    def test_conflicting_alias_hashes_rejected(self):
        with self.assertRaisesRegex(ValueError,'Conflicting'):verify_sources(self.root,{str(self.file):self.h},{'source':'0'*64})
    def test_path_escape_rejected(self):
        with self.assertRaisesRegex(ValueError,'escapes'):verify_sources(self.root,{}, {'../outside':self.h})
    def test_sqlite_journal_rejected(self):
        db=self.root/'closed.sqlite';db.write_bytes(b'closed');Path(str(db)+'-journal').write_bytes(b'open')
        with self.assertRaisesRegex(ValueError,'journal'):verify_sources(self.root,{str(db):digest(db)}, {})

if __name__=='__main__':unittest.main()
