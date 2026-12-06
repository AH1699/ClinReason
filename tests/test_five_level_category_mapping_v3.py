from copy import deepcopy
import unittest
from benchmark.partner_beta import five_level_category_mapping_v3 as a
from benchmark.partner_beta import five_level_boundary_native_v3 as n

class MappingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle=n.read(n.WORK/'PREPARATION.json')['bundles'][0]
        cls.inventory=n.read(n.ROOT/cls.bundle['config']['source_inventory'])
    def test_original_hash_representation_and_exact_four_slots(self):
        value=a.build(self.bundle)
        self.assertEqual(len(value['prospective_slots']),4)
        self.assertEqual(value['new_slots_adopted'],0)
        self.assertEqual(value['current_catalogue']['unresolved_slots'],74)
        self.assertEqual(value['hypothetical_unresolved_if_all_four_later_adopted'],70)
        for slot in value['prospective_slots']:
            row=next(r for r in self.inventory['material']['rows'] if (r['family_id'],r['language'],r['stage'])==(slot['family_id'],slot['language'],slot['stage']))
            self.assertEqual(a.inventory_packet_hash(row['source_packet']),slot['source_packet_sha256'])
            self.assertNotEqual(n.sha(row['source_packet']),slot['source_packet_sha256'])
    def test_renormalized_hash_cannot_be_substituted(self):
        bad=deepcopy(self.inventory)
        for row in bad['material']['rows']:row['source_packet_sha256']=n.sha(row['source_packet'])
        with self.assertRaises(ValueError):a.map_slots(self.bundle['config'],bad)
    def test_source_content_change_cannot_hide_behind_old_or_recomputed_hash(self):
        for rehash in (False,True):
            bad=deepcopy(self.inventory);row=next(r for r in bad['material']['rows'] if r['family_id']=='HC-MT-MEDSAFE-019' and r['stage']=='initial')
            row['source_packet']['criterion_anchors'][1]['acceptable_equivalent']='Now require exact jargon'
            if rehash:row['source_packet_sha256']=a.inventory_packet_hash(row['source_packet'])
            with self.assertRaises(ValueError):a.map_slots(self.bundle['config'],bad)
