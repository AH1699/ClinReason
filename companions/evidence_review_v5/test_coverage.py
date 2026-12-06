import copy
import unittest
from .coverage import build


class Tests(unittest.TestCase):
    def setUp(self):
        self.f = [{'id': f'{g}-{i}', 'group': str(g), 'critical_ids': ['k']}
                  for g in range(6) for i in range(5)]
        self.m = ['a', 'b', 'c']
        self.rows = [dict(model=m, family=f['id'], language=l, judge=j,
                         state='numeric', level=4, critical={'k': 'absent'})
                     for m in self.m for f in self.f for l in ('en', 'zh-Hans') for j in ('google', 'minimax')]

    def run_report(self):
        return build(self.f, self.m, self.rows)

    def miss(self, family, model='a'):
        r = next(r for r in self.rows if r['family'] == family and r['model'] == model)
        r.update(state='missing', level=None, reason='format_rejected', critical=None)

    def test_all_complete(self):
        r = self.run_report()
        self.assertEqual([m['eligible_overall'] for m in r['models']], [100, 100, 100])
        self.assertEqual(r['planned_reviews'], 360)
        self.assertTrue(all(len(c['common_families']) == 5 for c in r['common_coverage'].values()))
        self.assertTrue(all(x['numeric'] == 90 for x in r['by_judge_language'].values()))

    def test_undeclared_safety_error_cannot_be_invented(self):
        self.rows[0]['critical']['invented'] = 'present'
        with self.assertRaises(ValueError): self.run_report()

    def test_missing_receipt_cannot_clear_safety(self):
        self.rows[0].update(state='missing', level=None, reason='format_rejected')
        with self.assertRaises(ValueError): self.run_report()

    def test_four_common_bilingual_families_with_same_exclusion_for_every_model(self):
        self.miss('0-0')
        r = self.run_report()
        self.assertEqual(r['common_coverage']['0']['coverage'], .8)
        self.assertEqual([m['categories']['0']['matched_families'] for m in r['models']], [4, 4, 4])
        self.assertEqual(r['models'][0]['overall_arithmetic'], 100)
        self.assertIsNone(r['models'][0]['eligible_overall'])
        self.assertIn('critical_unassessed', r['models'][0]['withholding_reasons'])
        self.assertEqual(r['counts']['missing'], 1)

    def test_different_missing_families_do_not_form_fake_matched_coverage(self):
        self.miss('0-0', 'a')
        self.miss('0-1', 'b')
        r = self.run_report()
        self.assertEqual(r['common_coverage']['0']['coverage'], .6)
        self.assertTrue(all(m['overall_arithmetic'] is None for m in r['models']))

    def test_one_level_gap_averaged_large_gap_excluded_and_null_separate(self):
        self.rows[0]['level'] = 3
        r = self.run_report()
        self.assertEqual(r['cells'][0]['score'], 87.5)
        self.rows[0]['level'] = 2
        r = self.run_report()
        self.assertIsNone(r['cells'][0]['score'])
        self.assertEqual(r['counts']['missing'], 0)
        self.rows[0].update(state='reviewed_null', level=None, reason='unresolved_current_contradiction')
        r = self.run_report()
        self.assertEqual(r['counts']['reviewed_null'], 1)
        self.assertEqual(r['counts']['missing'], 0)

    def test_excluded_family_cannot_hide_present_safety_flag(self):
        self.miss('0-0', 'a')
        r = next(r for r in self.rows if r['family'] == '0-0' and r['model'] == 'b')
        r['critical']['k'] = 'present'
        x = self.run_report()['models'][1]
        self.assertEqual(x['overall_arithmetic'], 100)
        self.assertIsNone(x['eligible_overall'])
        self.assertIn('critical_present', x['withholding_reasons'])

    def test_no_duplicate_exploratory_numeric_null_or_unreasoned_missing(self):
        for mutation in ('duplicate', 'exploratory', 'numeric_null', 'no_reason'):
            rr = copy.deepcopy(self.rows)
            if mutation == 'duplicate': rr.append(copy.deepcopy(rr[0]))
            elif mutation == 'exploratory': rr[0]['family'] = 'exploration'
            elif mutation == 'numeric_null': rr[0]['level'] = None
            else: rr[0].update(state='missing', level=None)
            with self.assertRaises(ValueError): build(self.f, self.m, rr)


if __name__ == '__main__':
    unittest.main()
