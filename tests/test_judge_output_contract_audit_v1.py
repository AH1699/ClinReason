"""Standalone offline audit assertions; no controller run/admission/rescoring."""
from copy import deepcopy
import json
import socket
import sqlite3
import unittest
from unittest.mock import patch
from scripts import judge_output_contract_audit_v1 as a
from tests.test_finer_representation_closed_v2 import tree


class ContractAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.paths = ['work/finer-anchor-pilot-v1','work/finer-representation-v2','work/partner-beta-gemini-v2/run-001']
        cls.before = {s:tree(a.ROOT/s) for s in cls.paths}
        with patch.object(socket,'socket',side_effect=AssertionError('No network')), \
             patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No credentials')):
            cls.result=a.audit()
        cls.rows=cls.result['probes'];cls.contexts=a.contexts()

    def setUp(self):
        for obj,name in ((socket,'socket'),(sqlite3,'connect')):
            guard=patch.object(obj,name,side_effect=AssertionError('Offline audit prohibits network/ledger access'))
            guard.start();self.addCleanup(guard.stop)
        guard=patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No credentials'))
        guard.start();self.addCleanup(guard.stop)

    def test_every_expected_behavior_probe(self):
        for x in self.rows+self.result['envelope_probes']:
            with self.subTest(contract=x['contract'],stage=x['stage'],probe=x['probe']):
                self.assertTrue(x['check_passed'])

    def test_six_contract_families_two_stages(self):
        self.assertEqual(len(self.result['contract_stage_counts']),12)
        self.assertEqual({x['stage'] for x in self.rows},{'initial','update'})

    def test_complete_beta_schema_already_has_two_observations(self):
        c=next(c for c in self.contexts if c['name']=='beta_gemini_v2' and c['stage']=='update')
        s=c['schema']['properties']['dimension_observations']
        self.assertEqual((s['minItems'],s['maxItems']),(2,2))
        for probe in ('empty_stage_flags','one_stage_flag','three_stage_flags'):
            row=next(x for x in self.rows if x['contract']==c['name'] and x['stage']=='update' and x['probe']==probe)
            self.assertFalse(row['schema_shape_accepts']);self.assertFalse(row['local_accepts'])

    def test_beta_order_is_locally_enforced(self):
        for probe in ('reversed_stage_flags','duplicate_stage_flag','reversed_criteria','duplicate_criterion'):
            row=next(x for x in self.rows if x['contract']=='beta_gemini_v2' and x['stage']=='update' and x['probe']==probe)
            self.assertTrue(row['schema_shape_accepts']);self.assertFalse(row['local_accepts'])

    def test_pilot_flags_are_schema_underconstraint_not_nonconformance(self):
        for name in ('closed_finer_v1','closed_finer_v2'):
            row=next(x for x in self.rows if x['contract']==name and x['stage']=='update' and x['probe']=='empty_stage_flags')
            self.assertTrue(row['schema_shape_accepts']);self.assertFalse(row['local_accepts'])

    def test_pilot_boolean_interval_defect_is_exposed_not_fixed(self):
        rows=[x for x in self.rows if x['probe']=='boolean_point_interval_ACCEPTANCE_GAP']
        self.assertEqual(len(rows),4)
        self.assertTrue(all(x['local_accepts'] and not x['schema_shape_accepts'] and not x['intended_accepts'] for x in rows))

    def test_no_known_acceptance_gap_in_current_beta_probe_set(self):
        self.assertFalse(any(x['local_accepts'] and not x['intended_accepts'] for x in self.rows+self.result['envelope_probes'] if x['contract']=='beta_gemini_v2'))

    def test_archival_duplicate_json_gap_not_current_path(self):
        rows=[x for x in self.result['envelope_probes'] if x['probe']=='duplicate_key']
        self.assertEqual(len(rows),6)
        for x in rows:self.assertEqual(x['local_accepts'],x['contract']!='beta_gemini_v2')

    def test_all_136_real_judge_captures_unchanged_and_revalidate(self):
        rows=self.result['saved_captures']['canonical'];self.assertEqual(len(rows),136)
        fields=('emitted_payload_matches_saved_context','schema_prose_settings_reproduce','input_data_reproduces','raw_matches_saved_outcome','local_replay_matches_saved_result','schema_shape_valid')
        for x in rows:
            with self.subTest(path=x['path']):
                self.assertTrue(all(x[f] for f in fields))
        self.assertEqual(sum(x['stage']=='initial' for x in rows),68)
        self.assertEqual(sum(x['stage']=='update' for x in rows),68)

    def test_reconstructed_input_is_not_claimed_byte_identical(self):
        # Reloading sorted-key packet JSON changes input string key order. The
        # authoritative captured payload bytes/hashes are never rewritten.
        self.assertTrue(all(x['input_data_reproduces'] for x in self.result['saved_captures']['canonical']))
        self.assertFalse(any(x['input_serialization_byte_identical'] for x in self.result['saved_captures']['canonical']))

    def test_two_pilot_rejections_remain_rejected(self):
        rows=self.result['saved_captures']['closed_pilots'];self.assertEqual(len(rows),7)
        self.assertEqual(sum(x['saved_state']=='rejected' for x in rows),2)
        self.assertTrue(all(x['schema_shape_valid'] and x['local_replay_matches_saved'] and x['raw_hash_valid'] for x in rows))

    def test_shared_gated_route_uses_exact_beta_codec(self):
        self.assertIs(a.gated.shared.refs,a.beta)
        self.assertIs(a.gated.shared.v2.refs,a.beta)
        for c in self.contexts:
            if c['name']!='beta_gemini_v2':continue
            ctx={'packet':c['packet'],'payload':a.beta.payload(a.ROOT,c['packet']),'model':a.beta.MODEL}
            row={'kind':'judge_first','model':a.beta.MODEL}
            m={'config':{'adapter':{'max_response_bytes':2097152}}}
            for kind in ('valid','empty_flags','wrong_binding','wrong_identity','duplicate_json'):
                value=deepcopy(c['value'])
                if kind=='empty_flags':value['dimension_observations']=[]
                if kind=='wrong_binding':value['packet_sha256']='wrong'
                text=json.dumps(value)
                if kind=='duplicate_json':text='{"critical_errors":[], '+text[1:]
                env={'model':'wrong' if kind=='wrong_identity' else a.beta.MODEL,'status':'completed',
                     'usage':{'total_input_tokens':100,'total_output_tokens':40,'total_thought_tokens':10,'total_tokens':150},
                     'steps':[{'type':'model_output','content':[{'type':'text','text':text}]}]}
                response={'http_status':200,'raw':json.dumps(env).encode()}
                canonical=a.gated.shared.v2.decoded(row,ctx,response)[0]
                shared=a.gated.shared.decode(m,row,ctx,response)[0]
                with self.subTest(stage=c['stage'],kind=kind):
                    self.assertEqual(canonical,shared)
                    self.assertEqual(canonical is not None,kind=='valid')

    def test_avoidance_anchor_null_exception_is_explicit(self):
        # Synthetic packet copy: tests the literal exception, not clinical truth.
        c=next(c for c in self.contexts if c['name']=='beta_gemini_v2' and c['stage']=='initial')
        packet=deepcopy(c['packet']);packet['criterion_anchors'][0]['met']='Does not perform the prohibited action.'
        value=a.beta.fixture(packet);value['criterion_assessments'][0].update(status='met',response_evidence_ref=None)
        self.assertTrue(a.accepts(lambda v:a.beta.resolve(v,packet),value))
        value['criterion_assessments'][0]['status']='partial'
        self.assertFalse(a.accepts(lambda v:a.beta.resolve(v,packet),value))

    def test_shape_probe_rejects_unknown_vocabulary(self):
        with self.assertRaises(AssertionError):a.shape({}, {'unsupported':True})

    def test_closed_and_canonical_trees_preserved(self):
        for rel,want in self.before.items():self.assertEqual(tree(a.ROOT/rel),want)
        receipt=a.p.read(a.ROOT/'data/audit/finer_representation_v2_closed_verified.json')
        for rel,h in receipt['artifact_sha256'].items():self.assertEqual(a.p.digest(a.ROOT/rel),h,rel)
        for rel,h in a.live1.OLD_LEDGERS.items():self.assertEqual(a.p.digest(a.ROOT/rel),h,rel)

    def test_no_gate_or_budget_change(self):
        self.assertTrue(self.result['production_gate_empty'])
        self.assertFalse(a.gated.PRODUCTION_LEDGER.exists())
        self.assertEqual(self.result['budget']['estimated_reserved_usd'],'28.823258')
        self.assertEqual(self.result['budget']['available_usd'],'21.176742')
        self.assertEqual(self.result['paid_calls'],0)
        # Frozen fixture baseline is stale for future live admission, not silently
        # updated by this audit. The live gate remains closed.
        self.assertEqual(self.result['frozen_gated_base_usd'],'28.708905')

    def test_all_32_frozen_pilot_requests_use_declared_contract(self):
        for live, version in ((a.live1,1),(a.live2,2)):
            m=a.p.read(a.ROOT/live.MANIFEST)
            self.assertEqual(len(m['requests']),16)
            for job in m['requests']:
                packet=next(x for x in m['packets'] if x['packet_id']==job['packet_id'])
                schema=(a.p.schema if version==1 else a.fine2.schema)(len(packet['supplements']))
                self.assertEqual(job['payload']['response_format']['schema'],schema)
                self.assertEqual(job['payload']['system_instruction'],a.p.INSTRUCTION if version==1 else a.p.INSTRUCTION+'\n'+a.fine2.RULE)
                if job['repeat_of_position'] is not None:
                    self.assertEqual(job['payload'],m['requests'][job['repeat_of_position']]['payload'])

    def test_archived_minimax_schema_is_prompt_only(self):
        packet=self.contexts[0]['packet']
        payload=a.runner.wire.judge_payload(a.ROOT,'MiniMax-M3','minimax',packet)
        self.assertNotIn('response_format',payload)
        self.assertIn(json.dumps(a.s65.schema(packet),ensure_ascii=False),payload['messages'][0]['content'])

    def test_unchanged_safety_arithmetic_is_separate_from_review_flags(self):
        self.assertEqual(a.beta.score.ARITHMETIC['critical_error_rules'],
            {'1':{'deduction':5,'hard_fail':False},'2':{'cap':50,'hard_fail':False},'3':{'cap':20,'hard_fail':True}})
        self.assertEqual(a.beta.score.ARITHMETIC['criterion_credit'],{'met':1,'partial':0.5,'missed':0})


if __name__=='__main__':unittest.main()
