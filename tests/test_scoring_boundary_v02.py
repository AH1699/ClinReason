"""Fourteen one-pass mechanical checks; injected frozen records, no grader."""
from copy import deepcopy
import hashlib
from pathlib import Path
import re
import unittest
from unittest.mock import patch


class BoundaryRecords(unittest.TestCase):
    def test_01_exact_byte_copies(self):
        for entry in PROVENANCE['files']:
            original = ORIGINALS[entry['original_path']]
            copied = S.raw(entry['project_path'])
            self.assertEqual(original, copied)
            self.assertEqual(len(copied), entry['bytes'])
            self.assertEqual(hashlib.sha256(copied).hexdigest(), entry['sha256'])
        self.assertTrue(S.raw(M.BASE+'review_result.json').endswith(b'}'))
        self.assertFalse(S.raw(M.BASE+'review_result.json').endswith(b'\n'))

    def test_02_schema_identity(self):
        self.assertEqual(PACKAGE['spec']['artifact_id'], KEY['artifact_id'])
        self.assertEqual(KEY['artifact_id'], REVIEW['artifact_id'])
        self.assertEqual(VALUE['comparison']['language_key_mapping'], {'en':'en','zh-Hans':'zh_Hans'})
        self.assertEqual(len({f['id'] for f in PACKAGE['fixtures']}),28)
        self.assertEqual(set(PACKAGE['spec']['rules']), M.RULES)
        self.assertEqual(set(PACKAGE['spec']['output_contract']['allowed']), M.STATES)

    def test_03_counts_and_recorded_agreement(self):
        c = VALUE['comparison']['counts']
        self.assertEqual(c, COMPARISON['counts'])
        self.assertEqual(c, {'fixtures':28,'answer_instances':56,'criterion_state_checks':62,
            'semantic_dispositions':58,'lifecycle_dispositions':4,'matching_authored_expectations':62,
            'mismatches':0,'met':18,'partial':22,'missed':10,'review':8,'unavailable':4})
        reviewed = {r['id']:r for r in REVIEW['classifications']}
        for row in VALUE['comparison']['rows']:
            self.assertEqual(row['authored'],KEY['expected_for_each_language'][row['fixture']][row['target']])
            self.assertEqual(row['reviewed'],reviewed[row['fixture']][M.REVIEW_LANGUAGE_KEYS[row['language']]][row['target']])
        self.assertFalse(VALUE['comparison']['semantic_interpretation_performed'])
        self.assertIsNone(VALUE['comparison']['numeric_scores'])

    def test_04_availability_truth_table(self):
        for capture, accepted, expected in ((False,False,'unavailable'),(False,True,'unavailable'),
                (True,False,'unavailable'),(True,True,'requires_recorded_interpretation')):
            self.assertEqual(M.availability(capture,accepted),expected)
        for a,b in ((1,True),(True,0),(None,False),('true',True)):
            with self.assertRaisesRegex(ValueError,'boolean'):
                M.availability(a,b)

    def test_05_lifecycle_not_language_grading(self):
        rows = VALUE['comparison']['rows']
        lifecycle = [r for r in rows if r['kind']=='lifecycle']
        self.assertEqual(len(lifecycle),4)
        self.assertEqual({r['fixture'] for r in lifecycle},{'C27','C28'})
        self.assertTrue(all(r['authored']==r['reviewed']=='unavailable' for r in lifecycle))
        self.assertEqual(sum(r['kind']=='semantic_record_comparison' for r in rows),58)
        self.assertFalse(VALUE['production_grader'])
        self.assertFalse(VALUE['fixture_id_or_keyword_grading'])

    def test_06_accepted_source_bindings(self):
        bindings = VALUE['source_bindings']['criteria']
        self.assertEqual(len(bindings),8)
        languages = [r for b in bindings for r in b['languages']]
        self.assertEqual(len(languages),16)
        self.assertEqual(sum(r['appendix_source'] is not None for r in languages),14)
        self.assertEqual(VALUE['source_bindings']['source_gaps'],[])
        for binding in bindings:
            mapped = S.resolve(binding['construct_source'])
            self.assertEqual(mapped['criterion_id'],binding['criterion_id'])
            for language in binding['languages']:
                original = S.resolve(language['measured_source'])
                rubric = S.resolve(language['rubric_source'])
                self.assertEqual(original['requirement'],language['original_requirement'])
                self.assertEqual(original['anchors'],language['original_anchors'])
                self.assertEqual(rubric['requirement'],original['requirement'])
                self.assertEqual({k:rubric[k] for k in original['anchors']}, original['anchors'])
                if language['appendix_source']:
                    self.assertEqual(S.resolve(language['appendix_source'])['criterion'],original)

    def test_07_stage_local_instruction(self):
        binding = VALUE['source_bindings']
        text = S.resolve(binding['system_instruction'])
        self.assertEqual(binding['system_instruction']['pointer'],'/requests/9/payload/system_instruction')
        self.assertIn('Prior conversation supplies context, not automatic credit for actions absent from the update.',text)
        self.assertEqual(hashlib.sha256(text.encode()).hexdigest(),binding['system_instruction_utf8_sha256'])

    def test_08_crosswalk_unadopted(self):
        binding = VALUE['source_bindings']
        self.assertEqual(binding['authored_crosswalk'],PACKAGE['spec']['crosswalk'])
        self.assertEqual(binding['proposed_rules'],PACKAGE['spec']['rules'])
        self.assertEqual(len(binding['authored_crosswalk']),7)
        self.assertIn('paraphrases',binding['crosswalk_originals_are'])
        self.assertFalse(VALUE['adopted'])
        self.assertIsNone(VALUE['new_numeric_category_or_dimension_scores'])
        self.assertTrue(all(r['component_credit'] is None for r in binding['criteria']))
        self.assertEqual(sum(r['original_construct_state']=='mixed' for r in binding['criteria']),3)

    def test_09_c24_unresolved(self):
        self.assertFalse(VALUE['c24']['semantic_boundary_resolved'])
        self.assertEqual(VALUE['c24']['recorded_disposition'],'partial')
        self.assertIn('partial versus missed',VALUE['c24']['adoption_choice'])
        c24 = next(r for r in REVIEW['classifications'] if r['id']=='C24')
        self.assertEqual(VALUE['c24']['saved_ambiguity'],c24['ambiguity'])
        self.assertEqual(VALUE['unresolved'],COMPARISON['unresolved'])
        self.assertEqual(VALUE['original_spec_limitations'],PACKAGE['spec']['unresolved'])
        self.assertEqual(VALUE['review_limitations'],REVIEW['limitations'])

    def test_10_documentation_and_next_proposal(self):
        for name,text in DOCS.items():
            for term in ('C24','62','58','28','review','unavailable','39.923258','10.076742'):
                self.assertIn(term,text)
            for target in re.findall(r'\]\(([^)]+)\)',text):
                resolved = str((M.ROOT/Path(name).parent/target).resolve().relative_to(M.ROOT))
                self.assertIn(resolved,set(PINS)|GENERATED)
        proposal = S.read(M.BASE+'next_validation_plan.json')
        self.assertFalse(proposal['started'])
        self.assertFalse(proposal['production_adoption'])
        scope = proposal['finite_scope']
        self.assertEqual((scope['new_bilingual_fixtures'],scope['answer_instances'],scope['criterion_state_checks']),(12,24,28))
        self.assertEqual(scope['per_rule_fixture_counts'],{'E':2,'N':2,'C':2,'P':1,'U':2,'R':1,'Q':2})
        self.assertEqual(scope['independent_interpretation_passes'],1)
        self.assertEqual(scope['paid_calls_authorized_by_this_proposal'],0)
        self.assertFalse(scope['retuning_or_repeated_interpretation'])
        self.assertFalse(VALUE['independent_holdout_labels_read'])
        self.assertIn('excluded',VALUE['exposure'])

    def test_11_historical_preservation(self):
        self.assertEqual(len(PARENT['known_ledger_sha256']),24)
        for path,digest in PARENT['known_ledger_sha256'].items():
            self.assertEqual(PINS[path],digest)
        for path,digest in M.PRIOR.items():
            self.assertEqual(PINS[path],digest)
        failed = S.read('data/audit/scoring_boundary_v02_verified.json')
        self.assertEqual(failed['status'],'STOPPED_PREPARATION_BEFORE_ACCEPTANCE')
        self.assertFalse(failed['verified'])
        self.assertEqual(VALUE['historical_regrades'],0)
        self.assertEqual(VALUE['new_provider_calls'],0)
        self.assertEqual(VALUE['new_cost_usd'],'0.000000')
        self.assertEqual(VALUE['new_reservations_usd'],'0.000000')
        self.assertFalse(VALUE['holds_released'])
        self.assertTrue(PRESERVATION_BEFORE)

    def test_12_negative_input_bytes(self):
        name = M.BASE+'review.json'
        for replacement in (b'{}',S.raw(name)+b'\n'):
            fresh = M.Sources(); fresh.bind(name,S.pins[name])
            with patch.object(Path,'read_bytes',return_value=replacement):
                with self.assertRaisesRegex(ValueError,'Modified source'):
                    fresh.raw(name)
        fresh = M.Sources(); fresh.bind(name,S.pins[name])
        with patch.object(Path,'read_bytes',side_effect=FileNotFoundError('simulated missing input')):
            with self.assertRaises(FileNotFoundError):
                fresh.raw(name)
        with self.assertRaisesRegex(ValueError,'Missing source pin'):
            M.Sources().raw(name)

    def test_13_negative_schema_and_states(self):
        for mutation in ('duplicate','target','language','state','boolean','identity'):
            p,k,r = deepcopy(PACKAGE),deepcopy(KEY),deepcopy(REVIEW)
            if mutation=='duplicate': p['fixtures'][1]['id']=p['fixtures'][0]['id']
            elif mutation=='target': p['fixtures'][0]['targets']=['unknown']
            elif mutation=='language': p['fixtures'][0]['current'].pop('zh-Hans')
            elif mutation=='state': r['classifications'][0]['en']['N']='zero'
            elif mutation=='boolean': p['fixtures'][0]['capture_complete']=1
            elif mutation=='identity': k['artifact_id']='another-unadopted-spec'
            with self.assertRaises(ValueError,msg=mutation):
                M.compare_records(p,k,r)

    def test_14_negative_source_and_availability(self):
        name = 'data/proposals/full_panel_dimensions_v1.json'
        missing = deepcopy(S.read(name))
        first_id = VALUE['source_bindings']['criteria'][0]['criterion_id']
        missing['criteria'] = [r for r in missing['criteria'] if r['criterion_id']!=first_id]
        original_read = S.read
        with patch.object(S,'read',side_effect=lambda path,*args: missing if path==name else original_read(path,*args)):
            with self.assertRaisesRegex(ValueError,'Missing original construct source'):
                M.source_bindings(S,PACKAGE)
        for fixture_id in ('C27','C28'):
            k,r = deepcopy(KEY),deepcopy(REVIEW)
            k['expected_for_each_language'][fixture_id]['E']='missed'
            row = next(row for row in r['classifications'] if row['id']==fixture_id)
            row['en']['E']=row['zh_Hans']['E']='missed'
            with self.assertRaisesRegex(ValueError,'Availability/recorded state mismatch'):
                M.compare_records(PACKAGE,k,r)
        with self.assertRaisesRegex(ValueError,'Unsafe project source'):
            M.Sources().bind('../unknown.json','0'*64)
