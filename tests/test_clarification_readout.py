import io,json,tempfile,unittest
from contextlib import redirect_stdout
from unittest.mock import patch
from benchmark.partner_beta import clarification_check_readout_v1 as reader
from scripts import beta

class Tests(unittest.TestCase):
 def test_active_or_unverified_records_do_not_infer_results(self):
  with tempfile.TemporaryDirectory() as d,patch('socket.socket',side_effect=AssertionError('offline')),patch('sqlite3.connect',side_effect=AssertionError('no ledger')):
   with self.assertRaisesRegex(ValueError,'not yet verified'):reader.load(d)
 def test_cli_keeps_authored_controls_out_of_model_scores(self):
  result={'text':'Authored controls only','category_scores':None,'overall_score':None,'new_provider_calls':0,'ledger_accessed':False}
  with patch.object(reader,'load',return_value=result),redirect_stdout(io.StringIO()) as out:
   actual=beta.main(['clarification-report','--json'])
  self.assertEqual(actual,result);self.assertEqual(json.loads(out.getvalue()),result)

if __name__=='__main__':unittest.main()
