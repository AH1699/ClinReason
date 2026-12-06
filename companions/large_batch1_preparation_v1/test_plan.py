import unittest
from copy import deepcopy
from . import plan


class RemainingPlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prepared = plan.build()

    def test_complete_balanced_scope_and_stable_ling_ids(self):
        p = self.prepared
        self.assertEqual(p['counts'], {'families': 30, 'answers': 420, 'reviews': 840, 'calls': 1260})
        self.assertEqual(len(p['units']), 15)
        keys = set()
        for unit in p['units']:
            self.assertEqual((len(unit['candidate_slots']), len(unit['review_slots'])), (28, 56))
            self.assertFalse(unit['new_paid_admission_ready'])
            for slot in unit['candidate_slots']:
                self.assertNotIn(plan.task_key(slot), keys)
                keys.add(plan.task_key(slot))
                if slot['candidate_model'].startswith('inclusionai/'):
                    self.assertTrue(slot['id'].startswith('ling-panel-v1/'))

    def test_renaming_a_consumed_task_does_not_allow_resend(self):
        slot = {'id': 'renamed', 'family': 'old', 'candidate_model': 'm', 'language': 'en'}
        request = {field: 'new-'+field for field in plan.FIELDS}
        with self.assertRaisesRegex(ValueError, 'Consumed family/model/language'):
            plan.ensure_new(slot, request, {('old', 'm', 'en')}, {f: set() for f in plan.FIELDS})

    def test_every_identity_class_blocks_even_with_new_task_key(self):
        slot = {'family': 'new', 'candidate_model': 'm', 'language': 'en'}
        request = {field: 'request-'+field for field in plan.FIELDS}
        for field in plan.FIELDS:
            with self.subTest(field=field):
                blocked = {f: set() for f in plan.FIELDS}
                blocked[field].add(request[field])
                with self.assertRaisesRegex(ValueError, 'Consumed or uncertain'):
                    plan.ensure_new(slot, request, set(), blocked)

    def test_partial_family_cannot_be_silently_dropped_or_regenerated(self):
        with self.assertRaisesRegex(ValueError, 'Partial consumed family'):
            plan.select_remaining([{'id': 'f', 'batch': 1}], {('f', 'm', 'en')}, ['m'])

    def test_future_batches_are_excluded(self):
        families = [{'id': 'old', 'batch': 1}, {'id': 'next', 'batch': 1}, {'id': 'later', 'batch': 2}]
        consumed = {('old', 'm', language) for language in ('en', 'zh-Hans')}
        self.assertEqual(plan.select_remaining(families, consumed, ['m']), [families[1]])

    def test_aggregate_cap_cannot_be_evaded_by_small_units(self):
        b = self.prepared['budget']
        self.assertLess(b['unit_hold_micro'], b['available_micro'])
        self.assertEqual(b['aggregate_hold_micro'], 222750000)
        self.assertEqual(b['gap_micro'], 22750000)
        self.assertFalse(b['aggregate_funded'])
        self.assertFalse(plan.budget(14848960, 15, 222749999)['aggregate_funded'])
        self.assertTrue(plan.budget(14848960, 15, 222750000)['aggregate_funded'])

    def test_candidate_settings_and_caps_equal_completed_sources(self):
        sources = {}
        for unit in plan.COMPLETED:
            for slot in plan.read(plan.ROOT/'work'/unit/'run/MANIFEST.json')['plan']['candidate_slots']:
                sources[slot['candidate_model']] = slot['profile']
        mutable_evidence = {'observed_at','expires_at','evidence_file','evidence_sha256','catalog_file','catalog_sha256'}
        for p in plan.read(plan.WORK/'PROFILES.json'):
            original = sources[p['model']]
            self.assertEqual({k:v for k,v in p.items() if k not in mutable_evidence}, {k:v for k,v in original.items() if k not in mutable_evidence})


if __name__ == '__main__':
    unittest.main()
