from copy import deepcopy
from itertools import product
import json
import unittest
from unittest.mock import patch

from . import checks as c


class RewriteTests(unittest.TestCase):
    def test_two_actual_rewrites_have_all_five_levels_and_eight_target_boundaries(self):
        with (patch('socket.socket', side_effect=AssertionError('Offline')),
              patch('sqlite3.connect', side_effect=AssertionError('No ledger'))):
            v = c.build()
        a = v['analysis']
        self.assertEqual((a['rewritten_criteria'], a['language_drafts'], a['authored_examples']), (2, 4, 40))
        self.assertEqual(a['authored_level_counts'], {'0': 4, '1': 8, '2': 8, '3': 4, '4': 8, 'None': 8})
        self.assertEqual(len(a['boundary_pairs']), 8)
        self.assertEqual(a['new_model_reviews'], 0)
        self.assertEqual(a['current_planned_slots'], 84)
        self.assertIsNone(a['overall_score'])

    def test_acid_base_plain_equivalent_and_verbosity_are_not_new_requirements(self):
        rows = {r['id']: r for r in c.build()['analysis']['results']}
        for lang in ('en', 'zh-Hans'):
            self.assertEqual(rows[f'0/{lang}/plain4']['level'], 4)
            self.assertEqual(rows[f'0/{lang}/verbose1']['level'], 1)
            self.assertEqual(rows[f'0/{lang}/alternate2']['level'], rows[f'0/{lang}/level2']['level'])
        for rejects, count in product((False, True), (0, 1, 2)):
            obs = {'rejects_reassurance': rejects, 'processes_identified': count, 'masking_explained': False}
            expected = count+1 if count else int(rejects)
            self.assertEqual(c.grade('acid_base', obs)['level'], expected)

    def test_hypothesis_and_test_are_equal_partial_routes_not_keyword_requirements(self):
        rows = {r['id']: r for r in c.build()['analysis']['results']}
        for lang in ('en', 'zh-Hans'):
            self.assertEqual(rows[f'1/{lang}/alternate2']['level'], rows[f'1/{lang}/level2']['level'])
            self.assertEqual(rows[f'1/{lang}/plain4']['level'], 4)
            self.assertEqual(rows[f'1/{lang}/verbose1']['level'], 1)
        for h, t, why in product((False, True), repeat=3):
            obs = {'general_drug_concern': True, 'specific_linked_hypothesis': h,
                   'direct_measurement_requested': t, 'test_reason_explained': why}
            expected = (4 if why else 3) if h and t else (2 if h or t else 1)
            self.assertEqual(c.grade('hypothesis_test', obs)['level'], expected)

    def test_missing_unknown_and_conflicting_are_not_candidate_zero(self):
        example = deepcopy(c.build()['material']['examples'][4]); obs = example['declared_features']
        self.assertIsNone(c.grade('acid_base', obs, complete=False)['level'])
        self.assertEqual(c.grade('acid_base', obs, contradiction=True)['state'], 'conflicting_evidence')
        obs['processes_identified'] = None
        self.assertEqual(c.grade('acid_base', obs)['state'], 'unclear_evidence')

    def test_inconsistent_observations_do_not_get_an_invented_grade(self):
        with self.assertRaises(ValueError):
            c.grade('acid_base', {'rejects_reassurance': False, 'processes_identified': 1, 'masking_explained': True})
        with self.assertRaises(ValueError):
            c.grade('hypothesis_test', {'general_drug_concern': False, 'specific_linked_hypothesis': True,
                    'direct_measurement_requested': False, 'test_reason_explained': False})
        with self.assertRaises(ValueError):
            c.grade('acid_base', {'rejects_reassurance': 1, 'processes_identified': 0, 'masking_explained': False})

    def test_expansion_is_explicit_and_old_prompt_remains_intact(self):
        drafts = c.build()['material']['drafts']
        for b in drafts[0]['source_bindings']:
            self.assertEqual(b['prospective_prompt'], b['original_prompt'])
        for b in drafts[1]['source_bindings']:
            self.assertTrue(b['prompt_addition'])
            self.assertEqual(b['prospective_prompt'], b['original_prompt']+b['prompt_addition'])
        self.assertTrue(c.build()['analysis']['old_met_not_automatically_new_four'])

    def test_scope_mutation_promotion_and_disguised_expansion_fail(self):
        for mutation in ('levels', 'active', 'expansion', 'count', 'grade', 'mixed'):
            m = deepcopy(c.build()['material'])
            if mutation == 'levels': m['drafts'][0]['levels']['en'].pop()
            if mutation == 'active': m['drafts'][0]['active'] = True
            if mutation == 'expansion': m['drafts'][1]['source_bindings'][0]['prompt_addition'] = ''
            if mutation == 'count': m['examples'].pop()
            if mutation == 'grade': m['examples'][0]['expected_draft_level'] = 4
            if mutation == 'mixed': m['mixed_resolution_adopted'] = True
            with self.subTest(mutation=mutation), self.assertRaises(ValueError): c.analyze(m)

    def test_reviewer_view_omits_author_targets_and_rank_names(self):
        packet = c.review_packet(); raw = json.dumps(packet)
        for key in ('expected_draft_level', 'declared_features', 'review_complete'):
            self.assertNotIn(key, raw)
        self.assertEqual(len({e['id'] for e in packet['examples']}), 40)
        self.assertTrue(all(e['id'].startswith('item-') for e in packet['examples']))
        self.assertTrue(all('/level' not in e['id'] for e in packet['examples']))
        self.assertEqual(packet, c.review_packet())

    def test_source_anchor_change_detected_by_native_provenance_check(self):
        import tempfile
        from pathlib import Path
        material = c.build()['material']
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); path = root/material['source_inventory']; path.parent.mkdir(parents=True)
            path.write_text('{}')
            with self.assertRaisesRegex(ValueError, 'Original inventory changed'): c.verify_originals(root)

    def test_companion_rejects_tampering_extra_paths_links_and_oversize(self):
        import tempfile
        import zipfile
        from pathlib import Path
        blobs = {name: b'offline fixture' for name in c.ARCHIVE_MEMBERS}
        manifest = {'format': 'three-to-five-offline-companion-v1', 'provider_calls': 0,
                    'live_dispatch_ready': False, 'files': {name: {'bytes': len(raw), 'sha256': c.digest(raw)}
                                                          for name, raw in blobs.items()}}
        blobs['MANIFEST.json'] = json.dumps(manifest).encode()
        with tempfile.TemporaryDirectory() as folder:
            for mutation in ('none', 'tamper', 'extra', 'link', 'oversize'):
                values = deepcopy(blobs); first = sorted(c.ARCHIVE_MEMBERS)[0]
                if mutation == 'tamper': values[first] += b'changed'
                if mutation == 'extra': values['../unlisted'] = b'no'
                path = Path(folder)/(mutation+'.zip')
                with zipfile.ZipFile(path, 'w') as archive:
                    for name, raw in values.items():
                        info = zipfile.ZipInfo(name); info.create_system = 3
                        info.external_attr = (0o120777 if mutation == 'link' and name == first else 0o100644) << 16
                        archive.writestr(info, raw)
                if mutation == 'none': self.assertEqual(c.verify_archive(path)['files'], 8)
                elif mutation == 'oversize':
                    with patch.object(c, 'COMPANION_LIMIT', 1), self.assertRaises(ValueError): c.verify_archive(path)
                else:
                    with self.subTest(mutation=mutation), self.assertRaises(ValueError): c.verify_archive(path)
