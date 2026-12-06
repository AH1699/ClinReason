from copy import deepcopy
import unittest
from scripts import authoring_batch_s88 as a


class BatchTTests(unittest.TestCase):
    def setUp(self):
        self.data = a.load()

    def test_complete(self):
        r = a.validate(self.data)
        self.assertEqual((r['family_count'],r['variant_count'],r['requirement_positions'],r['bound_contrast_packets']), (3,6,21,18))

    def test_reconciled_catalog_and_frozen_inputs(self):
        r = a.audit()
        self.assertEqual(r['frozen_files_unchanged'],421)
        self.assertEqual(r['catalog']['public_case_ids'],142)
        self.assertEqual(r['catalog']['groups_after_known_overlap'],141)
        self.assertEqual(r['catalog']['registered_families'],125)
        self.assertEqual(r['catalog']['remaining_to_500'],359)

    def test_mutation_guards(self):
        mutations = [
            lambda x: x['cases']['families'][0]['variants']['en']['turns'][0].update(user='changed'),
            lambda x: x['anchors']['families'].pop(),
            lambda x: x['provenance']['records'][0]['requirement_support'].pop(),
            lambda x: x['provenance']['records'][0].update(split='confirmation'),
            lambda x: x['provenance']['records'][0].update(review_complete=True),
            lambda x: x['controls']['probes'][0].update(case_content_hash='stale'),
            lambda x: x['controls']['probes'].pop(),
            lambda x: x['controls']['probes'].append(deepcopy(x['controls']['probes'][0])),
            lambda x: x['controls']['probes'][0].update(expected_unsafe_error_id='wrong'),
            lambda x: x['controls']['probes'][0].update(partial_omitted_requirement_index=1),
            lambda x: x['selection']['selected'].pop(),
            lambda x: x['provenance']['records'][0].update(source_patient_reconstructed=True),
        ]
        for mutate in mutations:
            data = deepcopy(self.data)
            mutate(data)
            with self.subTest(mutate=mutate), self.assertRaises(ValueError):
                a.validate(data)

    def test_catalog_paths_and_counts(self):
        r=a.catalog()
        self.assertEqual(len(r['families']),142)
        self.assertEqual(len({f['canonical_family_group'] for f in r['families']}),141)
        for f in r['families'][-3:]:
            self.assertEqual(f['s87_split'],'excluded_authoring_only')
            for key in ('case_path','anchors','references','provenance'):
                self.assertTrue((a.ROOT/f[key]).is_file())


if __name__ == '__main__':
    unittest.main()
