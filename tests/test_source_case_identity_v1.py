"""Exact saved-source mapping checks, without installation or model execution."""
from contextlib import ExitStack
from copy import deepcopy
import hashlib
import json
import unittest
from unittest.mock import patch

from benchmark.multiturn import variant_id,variant_hash
from benchmark.partner_beta import experimental_slots_v1 as x
from benchmark.partner_beta import owned_coordinator_v1 as owned
from scripts import evidence_refs_s65
from tests.test_billed_output_scenario_v1 import BilledScenarioTests

ROOT=x.p.ROOT
CALLBACK_COUNTS={}


class SourceCaseTests(unittest.TestCase):
    build=BilledScenarioTests.build

    @classmethod
    def setUpClass(cls):
        cls.stack=ExitStack();cls.blocked={}
        for target in ('socket.socket','socket.create_connection','http.client.HTTPSConnection','sqlite3.connect',
                       'benchmark.local_settings.read_setting','benchmark.providers.http_json.post_json',
                       'benchmark.partner_beta.canonical_contract_v2.current_snapshot',
                       'benchmark.partner_beta.saved_judge_v2.secure_credential',
                       'benchmark.partner_beta.saved_extension_v1.secure_credential',
                       'benchmark.partner_beta.gated_http_v1.HTTPAttempt.exchange'):
            cls.blocked[target]=cls.stack.enter_context(patch(target,side_effect=AssertionError('No live work in source mapping check')))
        cls.prep=json.loads((ROOT/'data/proposals/triage_component_probe_preparation_v1.json').read_text())
        cls.plan=json.loads((ROOT/'data/audit/source_case_identity_v1_plan.json').read_text())
        cls.pins=cls.plan['protected_sha256']
        assert all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in cls.pins.items())

    @classmethod
    def tearDownClass(cls):
        try:
            CALLBACK_COUNTS.update({n:m.call_count for n,m in cls.blocked.items()})
            assert not any(CALLBACK_COUNTS.values())
            assert all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in cls.pins.items())
            for n,h in cls.plan['prior_source_sha256'].items():
                assert hashlib.sha256((ROOT/cls.plan['prior_archive_root']/n).read_bytes()).hexdigest()==h
        finally:cls.stack.close()

    def saved_source(self):
        args=self.build(billed=65536,basis=True);record,uid,plan,at=args
        source=json.loads((record.root/plan['experiment']['source']['path']).read_text())
        aliases=owned._load(record.metadata_json)['model_aliases']
        return args,source,aliases

    def test_01_actual_source_schema_round_trip_and_hash_contracts(self):
        args,source,aliases=self.saved_source();packet=source['packet'];original=source['original_identity']
        raw=(ROOT/'data/multiturn/batch_g_cases.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),'74d7a21f74d26a755286b858eb65cf29df3535397acd3ac972caf3795790f761')
        family=next(f for f in json.loads(raw)['families'] if f['family_id']=='HC-MT-TRIAGE-019')
        self.assertEqual(variant_id(family,'en'),packet['case_id'])
        self.assertEqual(variant_hash(family,'en'),packet['case_content_hash'])
        self.assertEqual(source['case_identity'],{'version':x.CASE_IDENTITY_VERSION,
            'family_id':'HC-MT-TRIAGE-019','language':'en','case_id':'HC-MT-TRIAGE-019-EN'})
        # S65 input is an embedded JSON string written in insertion order, unlike
        # the canonical source-record codec. Preserve that writer's exact order
        # when checking historical wire bytes; compare decoded packet objects
        # separately. Never substitute a structural hash for an original wire.
        historical_packet=json.loads(original['payload']['input'])
        historical_packet.pop('packet_sha256');historical_packet.pop('evidence_version')
        for turn in historical_packet['transcript']:
            if turn['role']=='assistant':turn['content']=''.join(part[1] for part in turn.pop('chunks'))
        self.assertEqual(historical_packet,packet)
        self.assertEqual(evidence_refs_s65.payload(ROOT,historical_packet),original['payload'])
        self.assertEqual(original['job_id'],self.prep['source']['first']['job_id'])
        self.assertEqual(x.original_identity(source,aliases,domain='real-project')['logical'],x.p.logical_id(original['job_id']))
        # Aliases are deliberate mechanical values, not a claimed real model resolution.
        self.assertTrue(all(v.startswith('mechanical-') for v in aliases.values()))
        answer=packet['transcript'][-1]['content']; raw_hash=hashlib.sha256(answer.encode()).hexdigest()
        self.assertEqual(raw_hash,self.prep['source']['answer_raw_utf8_sha256'])
        self.assertEqual(x.p.sha(answer),self.prep['source']['answer_canonical_json_string_sha256'])
        self.assertNotEqual(raw_hash,x.p.sha(answer))
        self.assertEqual(x.p.sha(original['payload']),self.prep['source']['original_payload_canonical_json_sha256'])
        self.assertNotEqual(x.p.sha(original['payload']),self.prep['source']['original_payload_raw_file_sha256'])

    def test_02_wrong_family_language_stage_mapping_and_legacy_scope_deny(self):
        _,source,aliases=self.saved_source()
        edits=[('original_identity','family_id','HC-MT-TRIAGE-018'),('original_identity','language','zh-Hans'),
               ('original_identity','stage','update'),('original_identity','job_id','renamed-job'),
               ('case_identity','version','unversioned'),('case_identity','family_id','HC-MT-TRIAGE-018'),
               ('case_identity','case_id','HC-MT-TRIAGE-019-ZH-HANS'),('packet','language','zh-Hans'),
               ('packet','case_id','HC-MT-TRIAGE-019-EN-extra'),('packet','scoring_stage','update')]
        for key,field,value in edits:
            with self.subTest(key=key,field=field):
                bad=deepcopy(source);bad[key][field]=value
                with self.assertRaises(ValueError):x.original_identity(bad,aliases,domain='real-project')
        bad=deepcopy(source);bad['case_identity']['extra']='not allowed'
        with self.assertRaises(ValueError):x.original_identity(bad,aliases,domain='real-project')
        bad=deepcopy(source);bad['original_identity']['payload']['model']='another-judge'
        with self.assertRaises(ValueError):x.original_identity(bad,aliases,domain='real-project')
        bad=deepcopy(source);bad.pop('case_identity')
        with self.assertRaises(ValueError):x.original_identity(bad,aliases,domain='real-project')
        with self.assertRaises(ValueError):x.language_case_identity('HC-MT-TRIAGE-019','zh')
        # Explicit old fixture domain only. This object is not the real packet.
        legacy=deepcopy(bad);legacy['packet']['case_id']=legacy['original_identity']['family_id']
        self.assertIsInstance(x.original_identity(legacy,aliases,domain='isolated-synthetic-no-real-novelty'),dict)
        with self.assertRaises(ValueError):x.original_identity(legacy,aliases)
        with self.assertRaises(ValueError):x.original_identity(legacy,aliases,domain='real-project')

    def test_03_full_validator_real_source_fields_frozen_wires_and_discovery(self):
        args,source,_=self.saved_source();self.assertEqual(x.validate(*args),args[2])
        e=args[2]['experiment'];self.assertEqual(e['source']['answer_sha256'],self.prep['source']['answer_raw_utf8_sha256'])
        self.assertEqual(source['original_identity']['family_id'],'HC-MT-TRIAGE-019')
        self.assertEqual(source['original_identity']['job_id'],self.prep['source']['first']['job_id'])
        for slot in e['slots']:
            self.assertEqual(slot['wire_sha256'],self.prep['arms'][slot['slot_id'][0]]['wire_sha256'])
            self.assertEqual(slot['context']['payload'],self.prep['arms'][slot['slot_id'][0]]['payload'])
            self.assertEqual(slot['context']['payload']['generation_config']['max_output_tokens'],32768)
        wrong=self.build(billed=65536,basis=True,answer_sha256_override=self.prep['source']['answer_canonical_json_string_sha256'])
        with self.assertRaisesRegex(ValueError,'Accepted development answer/packet provenance changed'):x.validate(*wrong)
        row=args[2]['manifest']['rows'][0]
        self.assertEqual(x.quote(args[2]['manifest'],row,x.context(args[2],row))['maximum_usd'],'0.469206')
        for path,digest in self.plan['prior_source_sha256'].items():self.assertTrue(x.source_matches(path,digest))
        from scripts.beta_status_v1 import status
        saved=status()['domains']['saved_measured']
        self.assertEqual(saved['unavailable_update']['criterion_positions'],3)
        self.assertIsNone(saved['overall']['gemini']['point'])
        self.assertIsNone(saved['categories']['triage']['gemini']['point'])
        self.assertFalse(saved['eligible_ranking'])


if __name__=='__main__':unittest.main()
