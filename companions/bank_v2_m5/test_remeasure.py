"""Offline synthetic lifecycle and saved-input selection, without grading saved replies."""
from copy import deepcopy
import unittest
from unittest.mock import patch
from . import remeasure as r


def fixtures():
 return [{'id':str(i),'body':{'synthetic':i},'payload_sha256':r.sha({'synthetic':i}),
          'request_bytes_base64':str(i)} for i in range(24)]
def result(state='accepted',**kw):return {'state':state,'complete':True,'cost_micro':100,'simulation_only':True,'level':4,**kw}

class RemeasureTests(unittest.TestCase):
 def test_exact_saved_selection_counts_languages_and_score_blind_controls(self):
  rows,reports,first=r._selected_sources(r.ROOT)
  self.assertEqual(len(rows),24);self.assertEqual(len({x['source_request_id'] for x in rows}),24)
  self.assertEqual(r.Counter(x['stratum'] for x in rows),{'round1_first_reject':13,'round3_first_reject':4,'accepted_control':7})
  controls=rows[17:]
  self.assertEqual([x['language'] for x in controls],[first if i%2==0 else ('en' if first=='zh-Hans' else 'zh-Hans') for i in range(7)])
  for lang in ('en','zh-Hans'):
   hashes=[x['source_request_hash'] for x in controls if x['language']==lang];self.assertEqual(hashes,sorted(hashes))
  for x in rows[:17]:self.assertNotIn('historical_accepted_level',x)
 def test_one_reject_replacement_wire_identical_and_pass_gate(self):
  h=r.OfflineRemeasure(fixtures(),{'0':4,'1':3},simulation_only=True);q=h.next_request()
  h.complete(q['id'],result('format_reject',failure_type='observation_fields'))
  replacement=h.next_request();self.assertNotEqual(q['id'],replacement['id'])
  self.assertEqual(q['body'],replacement['body']);self.assertEqual(q['request_bytes_base64'],replacement['request_bytes_base64'])
  h.complete(replacement['id'],result())
  while (q:=h.next_request()) is not None:h.complete(q['id'],result())
  report=h.report();self.assertTrue(report['gate_pass']);self.assertEqual(report['replacements'],1)
  self.assertEqual(report['control_agreement']['equal'],1);self.assertTrue(report['control_agreement']['descriptive_only'])
 def test_two_first_rejects_fail_even_when_replacements_succeed(self):
  h=r.OfflineRemeasure(fixtures(),simulation_only=True)
  while (q:=h.next_request()) is not None:
   h.complete(q['id'],result('format_reject',failure_type='duplicate_field') if q['id'] in ('0','1') else result())
  self.assertFalse(h.report()['gate_pass']);self.assertEqual(h.report()['first_rejects'],2)
 def test_terminal_or_unknown_never_replaced_and_holds_kept(self):
  for state in ('unknown','provider_content_block','transport_unknown'):
   h=r.OfflineRemeasure(fixtures(),simulation_only=True);q=h.next_request();h.complete(q['id'],result(state,cost_micro=None))
   self.assertIsNone(h.next_request());self.assertEqual(h.report()['replacements'],0)
   self.assertTrue(h.events[-1]['retained_full_reserve']);self.assertFalse(h.report()['gate_pass'])
 def test_incomplete_or_unknown_charge_is_not_E8(self):
  for change in ({'complete':False},{'cost_micro':None}):
   h=r.OfflineRemeasure(fixtures(),simulation_only=True);q=h.next_request();h.complete(q['id'],result('format_reject',**change))
   self.assertIsNone(h.next_request());self.assertEqual(h.replacement_count,0)
 def test_new_failure_type_and_residual_E7(self):
  h=r.OfflineRemeasure(fixtures(),simulation_only=True)
  while (q:=h.next_request()) is not None:h.complete(q['id'],result('format_reject',failure_type='observation_ids'))
  self.assertEqual(h.report()['stop_reason'],'E7 five residual format failures');self.assertEqual(h.report()['residual_failures'],5)
  self.assertIn('observation_ids',h.report()['new_failure_types']);self.assertFalse(h.report()['gate_pass'])
 def test_missing_first_cannot_pass_and_inflight_never_reissued(self):
  h=r.OfflineRemeasure(fixtures(),simulation_only=True);q=h.next_request()
  with self.assertRaises(ValueError):h.next_request()
  self.assertFalse(h.report()['gate_pass']);self.assertEqual(h.report()['completed_first'],0)
  with self.assertRaises(ValueError):h.complete('wrong',result())
  h.complete(q['id'],result())
  with self.assertRaises(ValueError):h.complete(q['id'],result())
 def test_raw_review_uses_strict_decoder_and_never_extracts_rejected_level(self):
  import json
  from .test_contract import fixture
  from . import keyed_contract as contract
  packet,flat=fixture();requests=fixtures()
  for request in requests:request['compiled_review']={'compact_packet':packet}
  h=r.OfflineRemeasure(requests,simulation_only=True);q=h.next_request()
  keyed=contract.encode(flat,packet['parent']);keyed['observations'].pop('o0')
  h.complete_review(q['id'],json.dumps(keyed).encode(),complete=True,cost_micro=1)
  self.assertEqual(h.events[-1]['state'],'format_reject');self.assertNotIn('level',h.events[-1]);self.assertFalse(h.selected)
  q=h.next_request();h.complete_review(q['id'],json.dumps(contract.encode(flat,packet['parent'])).encode(),complete=True,cost_micro=1)
  self.assertEqual(h.selected['0'],4);self.assertIn('review_sha256',h.events[-1])
 def test_host_drift_is_prechecked_before_decode_and_never_E8(self):
  from .test_contract import fixture
  from . import keyed_contract as contract
  for drift in ('parent','packet'):
   packet,flat=fixture();requests=fixtures()
   if drift=='parent':packet['parent']['host']['answer']='Drifted host answer.'
   else:packet['instruction']+='Drifted host instruction.'
   for request in requests:request['compiled_review']={'compact_packet':packet}
   h=r.OfflineRemeasure(requests,simulation_only=True);q=h.next_request()
   with patch.object(contract,'validate') as decode:
    with self.assertRaises(ValueError):h.complete_review(q['id'],b'{"invalid":"not reached"}',complete=True,cost_micro=1)
    decode.assert_not_called()
   self.assertEqual(h.pending['id'],q['id']);self.assertIsNone(h.next_request())
   self.assertEqual(h.first_rejects,0);self.assertEqual(h.replacement_count,0)
   self.assertTrue(h.events[-1]['retained_full_reserve']);self.assertFalse(h.report()['gate_pass'])
 def test_adapter_faults_remain_unresolved_then_stop_without_E8(self):
  from .test_contract import fixture
  from . import keyed_contract as contract
  faults=[contract.ContractError(code,'Synthetic host fault') for code in ('binding','roundtrip','level_repair','unclassified','new_host_code')]
  faults.extend([ValueError('Synthetic host fault'),RuntimeError('Synthetic host fault'),KeyError('Synthetic host fault')])
  for fault in faults:
   with self.subTest(fault=type(fault).__name__,code=getattr(fault,'code',None)):
    packet,flat=fixture();requests=fixtures()
    for request in requests:request['compiled_review']={'compact_packet':packet}
    h=r.OfflineRemeasure(requests,simulation_only=True);q=h.next_request()
    with patch.object(contract,'validate',side_effect=fault),self.assertRaises(type(fault)):
     h.complete_review(q['id'],b'{}',complete=True,cost_micro=1)
    self.assertEqual(h.pending['id'],q['id']);self.assertIsNone(h.replacement);self.assertIsNone(h.next_request())
    self.assertEqual(h.first_rejects,0);self.assertEqual(h.replacement_count,0);self.assertFalse(h.selected)
    self.assertEqual(h.report()['stop_reason'],'unresolved host review failure')
    self.assertTrue(h.events[-1]['retained_full_reserve']);self.assertFalse(h.events[-1]['resend'])
    with self.assertRaises(ValueError):h.complete_review(q['id'],b'{}',complete=True,cost_micro=1)
 def test_precheck_cannot_unlock_E8_even_for_model_named_exception(self):
  from .test_contract import fixture
  from . import keyed_contract as contract
  packet,flat=fixture();requests=fixtures()
  for request in requests:request['compiled_review']={'compact_packet':packet}
  h=r.OfflineRemeasure(requests,simulation_only=True);q=h.next_request()
  with patch.object(contract,'check_binding',side_effect=contract.ContractError('evidence','Synthetic precheck fault')):
   with self.assertRaises(contract.ContractError):h.complete_review(q['id'],b'{}',complete=True,cost_micro=1)
  self.assertEqual(h.pending['id'],q['id']);self.assertEqual(h.replacement_count,0);self.assertEqual(h.first_rejects,0)
 def test_synthetic_host_reject_code_does_not_unlock_E8(self):
  h=r.OfflineRemeasure(fixtures(),simulation_only=True);q=h.next_request()
  with self.assertRaises(ValueError):h.complete(q['id'],result('format_reject',failure_type='binding'))
  self.assertEqual(h.pending['id'],q['id']);self.assertEqual(h.replacement_count,0);self.assertIsNone(h.next_request())
 def test_no_paid_entry_or_implicit_fallback(self):
  with self.assertRaises(RuntimeError):r.launch_paid(go='anything')
  with self.assertRaises(ValueError):r.OfflineRemeasure(fixtures(),simulation_only=False)
  self.assertEqual(len(r.OWNER_FAILURE_OPTIONS),4)
  self.assertFalse(r.OfflineRemeasure(fixtures(),simulation_only=True).report()['automatic_fallback'])
if __name__=='__main__':unittest.main()
