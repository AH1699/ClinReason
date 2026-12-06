"""Fresh synthetic fixtures only: no consumed receipt conversion."""
import copy
import unittest
from benchmark.partner_beta import prospective_evidence_catalog_v1 as e


class EvidenceCatalogueTests(unittest.TestCase):
    def setUp(self):
        self.sources = {'a': '甲e\u0301🧪乙。', 'b': '甲e\u0301🧪乙。'}
        self.catalog = e.build(self.sources, {'a': [(0, 6), (1, 4)], 'b': [(0, 6)]})
        self.pinned = e.digest(self.catalog)
        self.ids = [r['id'] for r in self.catalog['entries']]

    def resolve(self, ids, catalog=None, sources=None):
        return e.resolve(catalog or self.catalog, self.pinned,
                         sources or self.sources, 'a', ids)

    def test_combining_and_supplementary_characters_are_exact_codepoints(self):
        result = self.resolve([self.ids[1]])[0]
        self.assertEqual((result['start'], result['end'], result['text']), (1, 4, 'e\u0301🧪'))
        self.assertEqual(self.resolve([self.ids[0]])[0]['text'], self.sources['a'])

    def test_normalization_and_character_correction_are_not_allowed(self):
        for changed in ('甲é🧪乙。', '甲e\u0301🧪丙。'):
            with self.assertRaises(ValueError):
                self.resolve([self.ids[0]], sources={**self.sources, 'a': changed})

    def test_identical_text_does_not_permit_cross_example_selection(self):
        with self.assertRaisesRegex(ValueError, 'cross-example'):
            self.resolve([self.ids[2]])

    def test_unknown_duplicate_or_excess_selections_fail(self):
        for ids in (['unknown'], [self.ids[0]] * 2, ['x'] * 5):
            with self.assertRaises(ValueError): self.resolve(ids)

    def test_empty_selection_is_no_evidence_not_a_score(self):
        self.assertEqual(self.resolve([]), [])

    def test_altered_catalogue_cannot_replace_pinned_digest(self):
        altered = copy.deepcopy(self.catalog)
        altered['entries'][0]['text'] = 'changed'
        with self.assertRaisesRegex(ValueError, 'altered'):
            self.resolve([self.ids[0]], catalog=altered)

    def test_self_consistent_digest_still_requires_exact_span_text(self):
        altered = copy.deepcopy(self.catalog)
        altered['entries'][0]['end'] = 3
        with self.assertRaisesRegex(ValueError, 'spans'):
            e.resolve(altered, e.digest(altered), self.sources, 'a', [self.ids[0]])

    def test_invalid_offsets_and_duplicate_spans_fail(self):
        for spans in ([(-1, 2)], [(0, 99)], [(2, 2)], [(True, 3)], [(0, 2), (0, 2)]):
            with self.assertRaises(ValueError): e.build({'a': 'abc'}, {'a': spans})

    def test_reordered_catalogue_does_not_match_frozen_identity(self):
        altered = copy.deepcopy(self.catalog)
        altered['entries'].reverse()
        with self.assertRaises(ValueError): self.resolve([self.ids[0]], catalog=altered)


if __name__ == '__main__':
    unittest.main()
