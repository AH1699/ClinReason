import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from .common import WORK, save


class FullSizeMemory(unittest.TestCase):
    def test_same_800_attempt_runner_fixture(self):
        rows=[]
        with tempfile.TemporaryDirectory(prefix='clinreason-r4-memory-') as tmp:
            for revision in (3,4):
                path=Path(tmp)/f'r{revision}'/'book.sqlite'
                for mode in ('prepare','measure'):
                    p=subprocess.run([sys.executable,'-m','companions.bank_v2_batch2_r4.memory_fixture',
                         '--version',str(revision),'--mode',mode,'--book',str(path)],capture_output=True,text=True,timeout=300)
                    self.assertEqual(p.returncode,0,p.stderr[-4000:])
                    result=json.loads(p.stdout)
                rows.append(result)
        self.assertEqual(rows[0]['fixture_sha256'],rows[1]['fixture_sha256'])
        self.assertGreaterEqual(rows[1]['attempts'],800)
        report={'same_fixture':True,'runs':rows,'r4_book_target_bytes':50_000_000,'r4_rss_target_bytes':1_000_000_000,
                'r4_book_pass':rows[1]['book_bytes']<50_000_000,'r4_rss_pass':rows[1]['peak_runner_rss_bytes']<1_000_000_000,
                'limitations':'Synthetic real-size payloads; five real snapshot/control/transaction loops, no network or paid calls. Does not prove the CPython crash root cause eliminated.'}
        directory=WORK/'tests';directory.mkdir(exist_ok=True)
        # Unique receipt for every explicit targeted invocation; retain failures.
        import time
        path=directory/('MEMORY-'+str(time.time_ns())+'.json');save(path,report)
        print('\nMEMORY_RESULT '+json.dumps(report),flush=True)
        self.assertTrue(report['r4_book_pass']);self.assertTrue(report['r4_rss_pass'])

if __name__=='__main__':unittest.main()
