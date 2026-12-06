"""Read-only acceptance of this unsealed preparation; no historical grading."""
from pathlib import Path
import unittest
from unittest.mock import patch
from . import measurement_runtime as m
from .test_revision import EN_ARRAY, ZH_ARRAY, EN_LEVEL, ZH_LEVEL
from companions.bank_v2_m5 import measurement_prices as p
from companions.bank_v2_m5 import keyed_contract as old


class PreparationTests(unittest.TestCase):
    def test_same24_gate_settings_and_only_authorized_text_changes(self):
        prepared=m.WORK/'prepared'; manifest=m.read(prepared/'MANIFEST.json')
        previous=m.WORK.parent/'remeasure-preparation-r1-fix1'
        before=m.read(previous/'MANIFEST.json')
        self.assertEqual(len(manifest['entries']),24)
        for key in ('gate','selection_rule','previously_observed_failure_types','E7','E8','by_language','by_lane','strata'):
            self.assertEqual(manifest[key],before[key],key)
        for new,prior in zip(manifest['entries'],before['entries']):
            with self.subTest(index=new['index']):
                for key in ('index','source_request_id','parent_sha256','answer_sha256','rubric_sha256','context_sha256','settings_sha256'):
                    self.assertEqual(new[key],prior[key],key)
                nr=m.read(prepared/new['prepared_request_path'])
                pr=m.read(previous/prior['prepared_request_path'])
                a=nr['compiled_review']['compact_packet'];b=pr['compiled_review']['compact_packet']
                self.assertNotEqual(nr['id'],pr['id']);self.assertNotEqual(nr['payload_sha256'],pr['payload_sha256'])
                self.assertEqual(nr['compiled_review']['settings'],pr['compiled_review']['settings'])
                for key in ('parent','payload','output_schema'):self.assertEqual(a[key],b[key],key)
                self.assertEqual(nr['body']['messages'][1],pr['body']['messages'][1])
                text=a['instruction']
                for sentence in (EN_ARRAY,ZH_ARRAY,EN_LEVEL,ZH_LEVEL):text=text.replace(sentence+'\n','')
                head=text.rsplit('\n',1)[0]
                self.assertEqual(head,b['instruction'].rsplit('\n',1)[0])
                # Google still renders the same semantic prefix and decision ladder.
                flat=old.flat.upgrade(a['parent'])
                self.assertEqual(a['instruction'].split('RESPONSE CONTRACT',1)[0],flat['instruction'].split('RESPONSE CONTRACT',1)[0])
                self.assertEqual(a['payload'],flat['payload'])

    def test_pins_bounds_protection_and_unconsumed_state(self):
        prep,plan=m.verify_preparation(m.ROOT,m.WORK)
        m.verify_protection(m.ROOT)
        self.assertEqual(prep['protected_before_micro'],279803668)
        self.assertEqual(prep['maximum_protected_after_future_admission_micro'],283964212)
        self.assertEqual(prep['uncommitted_after_future_admission_micro'],16035788)
        self.assertEqual(sum(2*s['quote_micro'] for s in plan['slots']),4160544)
        bounds=m.read(m.WORK/'BOUNDS.json')
        self.assertEqual(bounds['maximum_physical_attempts'],48)
        self.assertTrue(all(r['serialized_bytes']+r['padding']<=65536 for r in bounds['rows']))
        self.assertFalse((m.WORK/'OWNER_GO.json').exists());self.assertFalse((m.WORK/'execution').exists())
        with patch.object(p,'observe') as network:
            with self.assertRaisesRegex(ValueError,'go record does not exist'):m.launch(m.WORK/'OWNER_GO.json')
            network.assert_not_called()

    def test_consumed_revision1_and_all_its_pins_unchanged(self):
        guard=m.read(m.WORK/'HISTORY_GUARD.json')['sha256']
        for path,sha in guard.items():self.assertEqual(p.file_hash(m.ROOT/path),sha,path)
        r1=m.WORK.parent/'revision-1'
        self.assertEqual({str(p.relative_to(m.ROOT)) for p in r1.rglob('*') if p.is_file()},
                         {name for name in guard if name.startswith(str(r1.relative_to(m.ROOT))+'/')})


if __name__=='__main__':unittest.main()
