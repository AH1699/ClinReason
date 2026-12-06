import os,subprocess,sys,unittest
from companions.large_batch1_unit2_unsent_v1.test_recovery import RecoveryTests

class SequenceTests(unittest.TestCase):
 def test_recovery_then_all13_original_units_unchanged(self):
  RecoveryTests.setUpClass();fixture=RecoveryTests()
  try:
   fixture.setUp()
   c=fixture.execute();self.assertEqual(c['fresh_retained_micro'],35400000)
   for index in range(3,16):
    result=subprocess.run([sys.executable,'-m','companions.large_batch1_v3.fixture_sequence',str(fixture.case)],env=dict(os.environ,CLINREASON_BATCH1_UNIT=str(index)),capture_output=True,text=True)
    self.assertEqual(result.returncode,0,result.stderr)
    self.assertIn('"prior_preserved": true',result.stdout);self.assertIn('"all84_requests_equal_original_v2": true',result.stdout)
    print(result.stdout.strip(),flush=True)
  finally:
   fixture.tearDown();RecoveryTests.tearDownClass()
if __name__=='__main__':unittest.main()
