"""Two exact saved banks: maintained binding/join, never old audit acceptance."""
from contextlib import ExitStack
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts import real_history_reconciliation_v1 as history

ROOT=history.ROOT
READOUT={}
CALLBACK_COUNTS={}


class ForwardBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stack=ExitStack();cls.callbacks={}
        for target in ('socket.socket','socket.create_connection','http.client.HTTPSConnection','sqlite3.connect',
                       'benchmark.local_settings.read_setting','benchmark.providers.http_json.post_json',
                       'benchmark.partner_beta.canonical_contract_v2.current_snapshot',
                       'benchmark.partner_beta.saved_extension_v1.secure_credential',
                       'benchmark.partner_beta.saved_judge_v2.secure_credential'):
            cls.callbacks[target]=cls.stack.enter_context(patch(target,side_effect=AssertionError('Forbidden binding callback')))
        for name in ('discover','select','prepare','verify'):
            cls.callbacks['history.'+name]=cls.stack.enter_context(patch.object(history,name,side_effect=AssertionError('No consumed or broad history invocation')))
        cls.plan=json.loads((ROOT/'data/audit/forward_bank_binding_v1_plan.json').read_text())
        cls.pins=cls.plan['protected_sha256']
        assert all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in cls.pins.items())
        cls.original_selection=json.loads((ROOT/'data/audit/real_history_reconciliation_v1_selection.json').read_text())
        cls.original_exclusions=json.loads((ROOT/'data/audit/real_history_protocol_lookup_v1_exclusions.json').read_text())

    @classmethod
    def tearDownClass(cls):
        try:
            CALLBACK_COUNTS.update({n:m.call_count for n,m in cls.callbacks.items()})
            assert not any(CALLBACK_COUNTS.values())
            assert all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in cls.pins.items())
            for n,h in cls.plan['prior_source_sha256'].items():
                assert hashlib.sha256((ROOT/cls.plan['prior_archive_root']/n).read_bytes()).hexdigest()==h
        finally:cls.stack.close()

    def inspector(self,include_recovery=True):
        names={history.QUARANTINE,history.RECOVERY_BANK} if include_recovery else {history.QUARANTINE}
        selection={'sources':[deepcopy(s) for s in self.original_selection['sources'] if s['path'] in names]}
        self.assertEqual(len(selection['sources']),len(names))
        v=history.Inspector(selection,{'caps':{'filename_metadata_entries':2000,'candidate_archive_metadata_objects':10}})
        v.bind_sources();return v

    def join_inputs(self,v):
        return (json.loads((ROOT/history.QUARANTINE/'manifest.json').read_text()),
                json.loads((ROOT/history.RECOVERY_BANK/'manifest.json').read_text()),
                json.loads((ROOT/history.CLOSED_BANK_AUTHORITIES[history.RECOVERY_BANK][0]).read_text()),
                deepcopy(v.records))

    def test_01_actual_maintained_binding_and_consumed_recovery_join(self):
        v=self.inspector();v.extract()
        self.assertEqual(len(v.sources),2);self.assertEqual(len(v.records),10);self.assertEqual(len(v.recovery_links),5)
        self.assertEqual(v.gaps,[])
        self.assertTrue(all(s['byte_membership_authenticated'] and not s['runtime_authority'] for s in v.sources))
        original=[r for r in v.records if r['source']==history.QUARANTINE]
        later=[r for r in v.records if r['source']==history.RECOVERY_BANK]
        self.assertEqual([r['payload_pending_in_original_unit'] for r in original],[False,False,False,True,True])
        self.assertTrue(all(r['canonical_payload_sha256'] is None for r in original))
        self.assertEqual([r['declared_canonical_payload_sha256'] for r in original][-2:],[None,None])
        self.assertTrue(all(r['original_state']=='accepted' for r in later))
        self.assertTrue(all(r['excluded_for_future_dispatch'] and not r['real_send_eligible'] for r in v.records))
        self.assertEqual(len(v.opaque_ids),11)  # five original IDs, five recovery IDs, initial completed ID
        for link in v.recovery_links:
            self.assertIn(link['original_logical_id'],v.opaque_ids);self.assertIn(link['recovery_attempt_id'],v.opaque_ids)
            self.assertNotEqual(link['original_known_not_started_scope'],link['later_execution_scope'])
            self.assertFalse(link['new_measurement']);self.assertFalse(link['real_send_eligible'])
        READOUT.update(version='forward-bank-binding-v1-scoped-readout',sources=v.sources,
            original_declarations=original,recovery_links=v.recovery_links,
            blocked_original_recovery_and_completed_initial_ids=sorted(v.opaque_ids),
            two_source_membership_gaps=v.gaps,project_history_complete=False,runtime_adopted=False,
            real_send_eligible=False,new_calls=0,new_cost_usd='0.000000',new_reservations_usd='0.000000',
            old_incomplete_register_rewritten=False,scope='Two exact saved banks and their original-to-recovery links only; not global history, account binding or financial admission')

    def test_02_wrong_authority_tree_or_missing_recovery_fails_closed(self):
        v=self.inspector();files=v.file_maps[history.QUARANTINE]
        raw=(ROOT/history.CLOSED_BANK_AUTHORITIES[history.QUARANTINE][0]).read_bytes()
        for bad in ({**files,'extra.json':'0'*64},{k:h for k,h in files.items() if k!='terminal.json'},
                    {**files,'manifest.json':'0'*64}):
            with self.assertRaises(AssertionError):history.verify_closed_bank_membership(history.QUARANTINE,bad,raw)
        with self.assertRaises(AssertionError):history.verify_closed_bank_membership(history.QUARANTINE,files,raw+b' ')
        with self.assertRaises(AssertionError):history.verify_closed_bank_membership(history.RECOVERY_BANK,files,raw)
        partial=self.inspector(include_recovery=False);partial.extract()
        self.assertEqual(partial.recovery_links,[])
        self.assertEqual(partial.gaps[0]['reason'],'later_recovery_bank_not_bound_no_global_unsent_inference')
        self.assertTrue(all(not r['real_send_eligible'] for r in partial.records))

    def test_03_recovery_identity_pending_status_and_payload_mismatches_deny(self):
        v=self.inspector();v.extract();original,recovery,closed,records=self.join_inputs(v)
        for field,value in [('logical_id','0'*64),('recovery_attempt_id','0'*64),('transport_request_id','0'*64),
                            ('canonical_payload_sha256','0'*64),('original_state','unknown'),('outcome_raw_sha256','0'*64)]:
            mutated=deepcopy(records);next(r for r in mutated if r['source']==history.RECOVERY_BANK)[field]=value
            with self.subTest(field=field),self.assertRaises(AssertionError):
                history.verify_forward_recovery_links(original,recovery,closed,mutated)
            if field=='original_state':self.assertTrue(any(r['original_state']=='unknown' for r in mutated))
        bad=deepcopy(recovery);bad['plan']['jobs'][3]['payload_pending']=False
        with self.assertRaises(AssertionError):history.verify_forward_recovery_links(original,bad,closed,records)
        bad=deepcopy(recovery);bad['plan']['closed_unit_id']='wrong-unit'
        with self.assertRaises(AssertionError):history.verify_forward_recovery_links(original,bad,closed,records)
        bad=deepcopy(closed);bad['request_records'].pop()
        with self.assertRaises(AssertionError):history.verify_forward_recovery_links(original,recovery,bad,records)
        with self.assertRaises(AssertionError):history.verify_forward_recovery_links(original,recovery,closed,records[:-1])
        self.assertEqual(v.records,records)

    def test_04_other_uncertain_exclusions_and_saved_beta_unchanged(self):
        saved=json.loads((ROOT/'data/audit/real_history_protocol_lookup_v1_requests.json').read_text())
        unknown=next(r for r in saved['records'] if r.get('original_state')=='unknown470_blocked')
        v=self.inspector();v.records.append(deepcopy(unknown))
        old_ids=set(self.original_exclusions['existing_v5_opaque_exclusions']['blocked'])
        old_payloads=set(self.original_exclusions['existing_v5_opaque_exclusions']['payloads'])
        v.opaque_ids.update(old_ids);v.opaque_payloads.update(old_payloads);v.extract()
        self.assertEqual(v.records[0],unknown)
        self.assertTrue(old_ids<=v.opaque_ids);self.assertEqual(old_payloads,v.opaque_payloads)
        self.assertEqual(len(v.recovery_links),5)
        self.assertFalse(self.original_exclusions['project_history_complete'])
        from scripts.beta_status_v1 import status
        report=status();saved=report['domains']['saved_measured']
        self.assertIsNone(saved['overall']['gemini']['point']);self.assertIsNone(saved['categories']['triage']['gemini']['point'])
        self.assertEqual(saved['unavailable_update']['criterion_positions'],3)
        self.assertFalse(saved['eligible_ranking']);self.assertEqual(report['new_cost_usd'],'0.000000')


if __name__=='__main__':unittest.main()
