"""Targeted r2 differences and rejection-only saved-byte regressions; no regrading."""
import base64
from collections import Counter
from copy import deepcopy
import hashlib
import inspect
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
from . import keyed_contract as c, measurement_runtime as m
from .test_contract import fixture
from .test_measurement_runtime import fixture_plan, envelope
from companions.bank_v2_m5 import keyed_contract as old, measurement_prices as p
from companions.bank_v2_m5.admission import digest

EN_ARRAY = 'support and opposition are always present in every observation value, as [] when empty.'
ZH_ARRAY = '每个观察值都必须包含support和opposition，空时使用[]。'
EN_LEVEL = 'Add level as a bare integer 0–4 or null; never a JSON string. It is deliberately omitted from the structural skeleton.'
ZH_LEVEL = '请添加level，其值必须是0–4的裸整数或null，绝不能是JSON字符串；结构骨架刻意省略该字段。'


class InstructionTests(unittest.TestCase):
    def test_template_has_no_string_or_anchored_level(self):
        packet, _ = fixture()
        sample = c.structural_example(packet['parent'])
        self.assertNotIn('level', sample)
        self.assertNotIn('"level":', json.dumps(sample))
        self.assertIn('level', packet['output_schema']['required'])

    def test_english_array_presence_sentence(self):
        self.assertEqual(fixture()[0]['instruction'].count(EN_ARRAY), 1)

    def test_chinese_array_presence_sentence(self):
        self.assertEqual(fixture()[0]['instruction'].count(ZH_ARRAY), 1)

    def test_english_bare_level_sentence(self):
        self.assertEqual(fixture()[0]['instruction'].count(EN_LEVEL), 1)

    def test_chinese_bare_level_sentence(self):
        self.assertEqual(fixture()[0]['instruction'].count(ZH_LEVEL), 1)

    def test_only_authorized_instruction_delta_and_identical_decoder(self):
        packet, _ = fixture(True)
        prior = old.upgrade(packet['parent'])
        text = packet['instruction']
        for sentence in (EN_ARRAY, ZH_ARRAY, EN_LEVEL, ZH_LEVEL):
            text = text.replace(sentence+'\n', '')
        new_skeleton = json.dumps(c.structural_example(packet['parent']), ensure_ascii=False, separators=(',', ':'))
        old_skeleton = json.dumps(old.structural_example(packet['parent']), ensure_ascii=False, separators=(',', ':'))
        self.assertTrue(text.endswith(new_skeleton))
        self.assertEqual(text[:-len(new_skeleton)]+old_skeleton, prior['instruction'])
        for field in ('parent', 'payload', 'output_schema'):
            self.assertEqual(packet[field], prior[field])
        for name in ('schema','_inventory','expand','encode','check_packet_binding','check_binding','inspect','validate'):
            self.assertEqual(inspect.getsource(getattr(c,name)), inspect.getsource(getattr(old,name)), name)
        self.assertEqual(c.MODEL_FORMAT_CODES, old.MODEL_FORMAT_CODES)
        self.assertEqual(c._MODEL_SEMANTIC_MESSAGES, old._MODEL_SEMANTIC_MESSAGES)
        # The Google flat path itself is imported unchanged.
        self.assertIs(c.flat, old.flat)

    def test_all_seven_revision1_reject_bytes_keep_same_codes(self):
        root = Path(__file__).resolve().parents[2]
        base = root/'work/broader-bank-v2/m5-engineering/revision-1'
        rows = json.loads((base/'readout-handoff/ATTEMPTS.json').read_text())
        rejects = [r for r in rows if r['outcome']=='format_reject']
        self.assertEqual(len(rejects),7)
        self.assertEqual(Counter(r['format_error_code'] for r in rejects),
                         {'level_type':2,'conflict_variant':1,'observation_fields':4})
        for row in rejects:
            with self.subTest(slot=row['slot_id'], replacement=row['replacement']):
                folder=base/'execution/remeasure/attempts'/row['id']
                self.assertEqual(p.file_hash(folder/'REQUEST.json'),row['request_file_sha256'])
                self.assertEqual(p.file_hash(folder/'HTTP_CAPTURE.json'),row['http_capture_file_sha256'])
                request=m.read(folder/'REQUEST.json'); cap=m.read(folder/'HTTP_CAPTURE.json')
                raw=base64.b64decode(cap['raw_base64'],validate=True)
                self.assertEqual(hashlib.sha256(raw).hexdigest(),cap['raw_sha256'])
                data=m.wire.strict_json(raw,m.wire.LIMIT)
                reply=m.wire.usage.original_wire._text('minimax',data).encode()
                self.assertEqual(hashlib.sha256(reply).hexdigest(),row['review_raw_sha256'])
                packet=c.upgrade(request['compiled_review']['compact_packet']['parent'])
                # Format rejection must occur before any semantic grading call.
                with patch.object(c.flat,'inspect',side_effect=AssertionError('No historical grading permitted')) as semantic:
                    with self.assertRaises(c.ContractError) as error:
                        c.inspect(packet,reply,expected_binding=packet['binding_sha256'])
                    self.assertEqual(error.exception.code,row['format_error_code'])
                    semantic.assert_not_called()


class LauncherFixTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.plan,self.value,self.price=fixture_plan()
        self.admission={'cap_micro':m.CAP_MICRO,'protected_micro':m.PROTECTED_MICRO,
            'maximum_new_hold_micro':m.MAXIMUM_MICRO,'owner_balance':{'remaining_micro':m.MAXIMUM_MICRO},
            'fresh_prices':{**self.price,'observed_at':time.time()-10,'expires_at':time.time()+3600}}

    def book(self):
        return m.RemeasureRuntime.create_measurement(self.root/'book.sqlite',self.plan,self.admission)

    def test_expired_price_before_claim_no_intent_or_unknown(self):
        self.admission['fresh_prices']['expires_at']=time.time()-1
        book=self.book(); slot=self.plan['slots'][0]
        with book.lease():
            with self.assertRaisesRegex(ValueError,'expired before claim'):
                book.claim(slot['id'],slot['first_request'])
        self.assertEqual(book.snapshot()['attempts'],{})
        self.assertEqual(book.snapshot()['slots'][slot['id']]['state'],'pending')
        self.assertEqual(book.snapshot()['meta']['held_micro'],m.MAXIMUM_MICRO)

    def test_price_expires_during_claim_transaction_rolls_back(self):
        self.admission['fresh_prices'].update(observed_at=1,expires_at=100)
        book=self.book();slot=self.plan['slots'][0]
        with book.lease(),patch.object(m.time,'time',side_effect=[99,101]):
            with self.assertRaisesRegex(ValueError,'expired before claim'):
                book.claim(slot['id'],slot['first_request'])
        self.assertEqual(book.snapshot()['attempts'],{})

    def test_capture_and_settlement_rollback_together_then_unknown(self):
        book=self.book();slot=self.plan['slots'][0];req=slot['first_request']
        def crash():raise RuntimeError('synthetic precommit crash')
        with book.lease():
            book.claim(slot['id'],req)
            with self.assertRaises(RuntimeError):book.settle_http(req['id'],envelope(req),before_commit=crash)
            row=book.snapshot()['attempts'][req['id']]
            self.assertIsNone(row['outcome']);self.assertNotIn('http_capture_sha256',row)
            book.recover_uncertain_intents()
        self.assertEqual(book.snapshot()['attempts'][req['id']]['outcome'],'unknown')
        self.assertEqual(book.report()['held_micro'],m.MAXIMUM_MICRO)

    def test_uncertain_commit_contains_capture_and_settlement_never_resends(self):
        book=self.book();slot=self.plan['slots'][0];req=slot['first_request'];cap=envelope(req)
        def crash():raise RuntimeError('synthetic postcommit crash')
        with book.lease():
            book.claim(slot['id'],req)
            with self.assertRaises(RuntimeError):book.settle_http(req['id'],cap,after_commit=crash)
            row=book.snapshot()['attempts'][req['id']]
            self.assertEqual(row['outcome'],'accepted');self.assertEqual(row['http_capture_sha256'],digest(cap))
            self.assertIn('accounting',row);self.assertIsNotNone(row['accepted_review_receipt'])
            with self.assertRaises(ValueError):book.claim(slot['id'],req)
            self.assertEqual(book.recover_uncertain_intents(),[])
        self.assertTrue(book.verify()['replay_equal'])

    def test_reject_and_missing_final_and_terminal_capture_atomic(self):
        for kind in ('format_reject','final_missing','unknown'):
            with self.subTest(kind=kind),tempfile.TemporaryDirectory() as folder:
                book=m.RemeasureRuntime.create_measurement(Path(folder)/'book',self.plan,self.admission)
                slot=self.plan['slots'][0];req=slot['first_request'];cap=envelope(req,missing=kind=='final_missing',usage=kind!='unknown')
                if kind=='format_reject':
                    data=m.wire.strict_json(base64.b64decode(cap['raw_base64']),m.wire.LIMIT)
                    data['choices'][0]['message']['content']='{}'
                    raw=m.wire.encoded(data);cap.update(raw_base64=base64.b64encode(raw).decode(),raw_sha256=hashlib.sha256(raw).hexdigest())
                with book.lease():
                    book.claim(slot['id'],req)
                    before=book.verify()['events'];book.settle_http(req['id'],cap)
                self.assertEqual(book.verify()['events'],before+1)
                row=book.snapshot()['attempts'][req['id']]
                self.assertEqual(row['outcome'],kind);self.assertEqual(row['http_capture_sha256'],digest(cap))

    def test_caller_judge_reject_cannot_unlock_E8(self):
        book=self.book();slot=self.plan['slots'][0];req=slot['first_request']
        with book.lease():
            book.claim(slot['id'],req)
            with self.assertRaises(ValueError):
                book.settle_known(req['id'],outcome='format_reject',cost_micro=1,capture_sha256='a'*64)
        self.assertEqual(book.snapshot()['slots'][slot['id']]['state'],'inflight')

    def test_free_fetch_failure_does_not_consume_go_or_create_run(self):
        go=self.root/'OWNER_GO.json';p.save(go,{'synthetic':True})
        with patch.object(m,'verify_preparation',return_value=({},self.plan)), \
             patch.object(m,'verify_protection'), patch.object(m,'authorize',return_value=deepcopy(self.admission)), \
             patch('benchmark.local_settings.read_setting',return_value='synthetic-offline-key'), \
             patch.object(p,'observe',side_effect=ValueError('synthetic fetch failure')) as fetch:
            with self.assertRaisesRegex(ValueError,'synthetic fetch failure'):
                m.launch(go,root=self.root,directory=self.root)
            fetch.assert_called_once()
        self.assertFalse((self.root/'execution').exists())
        failure=list((self.root/'launch-preflight').glob('*/PREFLIGHT_FAILED.json'))
        self.assertEqual(len(failure),1);self.assertFalse(m.read(failure[0])['go_consumed'])

    def test_all_free_checks_and_price_before_consumption(self):
        go=self.root/'OWNER_GO.json';p.save(go,{'synthetic':True});events=[]
        def fresh(where):
            self.assertFalse((self.root/'execution').exists());events.append('price')
            return self.admission['fresh_prices']
        def check(*args):
            self.assertFalse((self.root/'execution').exists());events.append('binding')
            return {},self.plan
        def create(*args):
            self.assertTrue((self.root/'execution/remeasure/GO_CONSUMED.json').exists())
            self.assertGreaterEqual(events.count('binding'),2);self.assertEqual(events.count('price'),1)
            raise RuntimeError('synthetic stop before any send')
        with patch.object(m,'verify_preparation',side_effect=check),patch.object(m,'verify_protection'), \
             patch.object(m,'authorize',return_value=deepcopy(self.admission)), \
             patch('benchmark.local_settings.read_setting',return_value='synthetic-offline-key'), \
             patch.object(p,'observe',side_effect=fresh),patch.object(m.RemeasureRuntime,'create_measurement',side_effect=create):
            with self.assertRaisesRegex(RuntimeError,'synthetic stop before any send'):
                m.launch(go,root=self.root,directory=self.root)
        self.assertTrue((self.root/'execution/remeasure/ADMISSION_FAILED.json').exists())

    def test_changed_or_stale_public_price_never_consumes_go(self):
        for kind in ('changed','expired'):
            with self.subTest(kind=kind),tempfile.TemporaryDirectory() as folder:
                root=Path(folder);go=root/'OWNER_GO.json';p.save(go,{'synthetic':True})
                fresh=deepcopy(self.admission['fresh_prices'])
                if kind=='changed':fresh['rates']['minimax']['output_rate_per_million_usd']='2.40'
                else:fresh['expires_at']=time.time()-1
                with patch.object(m,'verify_preparation',return_value=({},self.plan)), \
                     patch.object(m,'verify_protection'),patch.object(m,'authorize',return_value=deepcopy(self.admission)), \
                     patch('benchmark.local_settings.read_setting',return_value='synthetic-offline-key'), \
                     patch.object(p,'observe',return_value=fresh):
                    with self.assertRaises(ValueError):m.launch(go,root=root,directory=root)
                self.assertFalse((root/'execution').exists())

    def test_free_identity_validation_blocks_duplicates_and_predecessor_ids(self):
        for kind in ('duplicate','historical'):
            plan=deepcopy(self.plan)
            if kind=='duplicate':plan['slots'][1]['first_request']['id']=plan['slots'][0]['first_request']['id']
            else:plan['historical_blocked_identities']['id']=[plan['slots'][0]['first_request']['id']]
            with self.subTest(kind=kind),self.assertRaisesRegex(ValueError,'collision'):
                m.validate_plan(plan)


if __name__=='__main__':unittest.main()
