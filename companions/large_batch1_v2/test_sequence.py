import os,subprocess,sys,tempfile,unittest

class SequenceTests(unittest.TestCase):
    def test_v1_closed_predecessor_then_v2_compact_append(self):
        with tempfile.TemporaryDirectory() as directory:
            for index, runtime in ((1,'v1'),(2,'v2')):
                result=subprocess.run([sys.executable,'-m','companions.large_batch1_v2.fixture_sequence',directory,runtime],
                    env=dict(os.environ,CLINREASON_BATCH1_UNIT=str(index)),capture_output=True,text=True)
                self.assertEqual(result.returncode,0,result.stderr)
                self.assertIn('"prior_preserved": true',result.stdout)

if __name__=='__main__':unittest.main()
