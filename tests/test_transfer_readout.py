import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from benchmark.partner_beta import natural_transfer_readout_v1 as r
class TransferReadoutTests(unittest.TestCase):
 def test_active_or_missing_records_do_not_claim_complete(self):
  with tempfile.TemporaryDirectory() as d,patch('socket.socket',side_effect=AssertionError('No network')):
   with self.assertRaisesRegex(ValueError,'not available'):r.load(d)
 def test_failed_flags_and_changed_hash_refused(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);(p/'VERIFICATION.json').write_text('{}')
   with self.assertRaisesRegex(ValueError,'did not pass'):r.load(p)
   v={k:True for k in ('closed_replay_equal','report_equal','source_pins_equal','prior_rows_and_audit_prefix_equal')};v['report_sha256']='0'*64;(p/'REPORT.json').write_text('{}');(p/'VERIFICATION.json').write_text(json.dumps(v))
   with self.assertRaisesRegex(ValueError,'hash changed'):r.load(p)
if __name__=='__main__':unittest.main()
