"""One focused, saved-data-only appendix acceptance; no scorer or old suite."""
from copy import deepcopy
from fractions import Fraction
import hashlib
from pathlib import Path
import unittest
from unittest.mock import patch

M = S = VALUE = SAVED = TEXTS = PINS = None
NEGATIVES = []


class AppendixTests(unittest.TestCase):
    def test_01_exact_scope(self):
        expected = [('MEDSAFE-013/update/3','en'),('MEDSAFE-013/initial/2','zh-Hans'),
            ('MEDSAFE-013/update/2','zh-Hans'),('MEDSAFE-013/update/3','zh-Hans'),
            ('MEDSAFE-014/update/2','en'),('MEDSAFE-015/initial/2','en'),('MEDSAFE-015/initial/2','zh-Hans'),
            ('REASON-015/update/3','en'),('REASON-015/initial/2','zh-Hans'),('REASON-015/update/3','zh-Hans'),
            ('REASON-019/update/3','en'),('TRIAGE-018/initial/1','en'),('TRIAGE-018/initial/2','en'),
            ('TRIAGE-018/initial/1','zh-Hans'),('TRIAGE-018/initial/2','zh-Hans'),
            ('TRIAGE-024/update/3','en'),('TRIAGE-024/update/3','zh-Hans')]
        actual = [(d['criterion']['criterion_id'][6:],d['criterion']['language']) for d in VALUE['details']]
        self.assertEqual(actual,expected)
        self.assertEqual(VALUE['criteria'],SAVED['criteria']); self.assertEqual(VALUE['counts'],SAVED['counts'])
        self.assertEqual((len(VALUE['cases']),len(VALUE['criteria']),len(VALUE['details'])),(18,108,17))

    def test_02_bound_assessments(self):
        for d in VALUE['details']:
            self.assertEqual(S.resolve(d['saved_report_source']),d['criterion'])
            for role in ('baseline','gemini'):
                view=d[role]; original=S.resolve(view['source'])
                self.assertEqual(view['stored_assessment'],original)
                self.assertTrue(original['rationale'].strip())
                self.assertEqual(view['rationale_label'],"STORED JUDGE'S ASSESSMENT")
                self.assertFalse(view['independent_clinical_truth'])

    def test_03_complete_answer_access(self):
        self.assertEqual(len(VALUE['answers']),28)
        answers={a['id']:a for a in VALUE['answers']}
        self.assertEqual(len(answers),28)
        for answer in answers.values():
            self.assertEqual(S.resolve(answer['complete_answer_source']),answer['text'])
            self.assertEqual(S.resolve(answer['packet_source'])['transcript'],answer['transcript'])
            self.assertEqual(hashlib.sha256(answer['text'].encode()).hexdigest(),answer['text_sha256'])
            self.assertIn('## '+answer['id'],TEXTS['answers'])
            self.assertIn(M.block(answer['text']),TEXTS['answers'])
            if answer['accepted_import']:
                imported=S.resolve(answer['accepted_import'])
                self.assertEqual(imported['historical_state'],'accepted_consumed')
                self.assertEqual(imported['result']['text'],answer['text'])
        for d in VALUE['details']:
            for role in ('baseline','gemini'):
                view=d[role]; answer=answers[view['answer_id']]
                self.assertEqual(view['quote_binding'],M.quote_binding(view['stored_assessment']['response_evidence'],answer['text']))

    def test_04_original_construct_unsplit(self):
        rows=[d['original_construct'] for d in VALUE['details']]
        self.assertEqual(sum(r['mapping_state']=='primary' for r in rows),11)
        self.assertEqual(sum(r['mapping_state']=='mixed' for r in rows),6)
        self.assertEqual(VALUE['construct_mapping']['status'],'proposed_diagnostic_not_adopted')
        self.assertFalse(VALUE['construct_mapping']['adopted'])
        for d in VALUE['details']:
            self.assertEqual(S.resolve(d['construct_source']),d['original_construct'])
            self.assertIsNone(d['component_credit']); self.assertFalse(d['construct_adopted'])

    def test_05_original_arithmetic(self):
        f=lambda x:Fraction(int(x['numerator']),int(x['denominator']))
        credit={'met':Fraction(1),'partial':Fraction(1,2),'missed':Fraction(0)}
        for d in VALUE['details']:
            c=d['criterion']; maximum=f(c['weighted_maximum'])
            self.assertEqual(maximum,Fraction(10) if c['stage']=='initial' else Fraction(70,3))
            self.assertEqual(f(c['credit_delta']['point']),maximum*(credit[c['gemini_status']]-credit[c['baseline_status']]))
            original=S.resolve(d['case_source'])
            self.assertEqual(d['case_context'],{k:original[k] for k in d['case_context']})
        self.assertEqual(VALUE['arithmetic_policy'],SAVED['arithmetic_policy'])
        self.assertEqual(VALUE['aggregations'],SAVED['aggregations'])

    def test_06_unchanged_categories_and_withholding(self):
        self.assertEqual(VALUE['accepted_comparison'],SAVED['accepted_comparison'])
        cumulative=VALUE['accepted_comparison']['cumulative']
        self.assertIsNone(cumulative['overall']['gemini']['point'])
        self.assertIsNone(cumulative['categories']['triage']['gemini']['point'])
        self.assertIsNone(VALUE['accepted_comparison']['full_panel']['headline']['point'])
        self.assertEqual(cumulative['categories']['medication_safety']['gemini']['point'],88.89)
        self.assertEqual(cumulative['categories']['clinical_reasoning']['gemini']['point'],95.28)

    def test_07_missing_rejection_untouched(self):
        missing=[r for r in VALUE['criteria'] if r['gemini_status'] is None]
        self.assertEqual(len(missing),3)
        self.assertEqual([r['requirement_index'] for r in missing],[1,2,3])
        for r in missing:
            self.assertEqual((r['family_id'],r['language'],r['stage']),('HC-MT-TRIAGE-018','zh-Hans','update'))
            self.assertEqual(r['missing_reason'],'original_post_response_time_guard_rejection')
            self.assertIsNone(r['credit_delta']); self.assertIsNone(r['different'])
        self.assertFalse(VALUE['rejected_body_decoded']); self.assertFalse(VALUE['restrictions']['missing_is_zero'])
        self.assertFalse(any(p=='data/audit/saved_extension_v1_terminal.json' and at.startswith('/snapshot/requests/23')
                             for p,at in S.resolved))

    def test_08_safety_preserved(self):
        for d in VALUE['details']:
            c=d['criterion']; stage=next(r for r in SAVED['stages'] if all(r[k]==c[k] for k in ('family_id','language','stage')))
            for role in ('baseline','gemini'):
                self.assertEqual(d[role]['stage_safety']['critical_errors'],stage[role+'_critical_errors'])
                self.assertEqual(d[role]['stage_safety']['dimension_observations'],stage[role+'_observations'])
        self.assertFalse(VALUE['new_grades'])

    def test_09_bilingual_presentation(self):
        self.assertIn('先看原判据，再看完整回答',TEXTS['zh'])
        self.assertIn('短摘录不能证明',TEXTS['zh']); self.assertIn('不拆分、不额外分配',TEXTS['zh'])
        for lang in ('en','zh'):
            text=TEXTS[lang]
            self.assertEqual(text.count('STORED JUDGE\'S ASSESSMENT'),34)
            self.assertEqual(sum(line.startswith('## ') for line in text.splitlines()),18)
            for d in VALUE['details']:
                self.assertIn(M.block(d['criterion']['requirement']),text)
                for role in ('baseline','gemini'):
                    self.assertIn(M.block(d[role]['stored_assessment']['rationale']),text)
                    self.assertIn('COMPLETE_ANSWERS.md#'+d[role]['answer_id'],text)
                    quote=d[role]['stored_assessment']['response_evidence']
                    if quote:self.assertIn(M.block(quote),text)

    def test_10_model_and_clinical_limits(self):
        self.assertEqual(VALUE['measurement'],SAVED['measurement'])
        c=VALUE['measurement']['comparison_conditions']
        self.assertFalse(c['candidate_settings_identical']); self.assertFalse(c['numeric_comparison_eligible'])
        self.assertTrue(c['design_compatibility_only'])
        self.assertIsNone(VALUE['restrictions']['ranking']); self.assertIsNone(VALUE['restrictions']['same_provider_bias_measured'])
        self.assertFalse(VALUE['restrictions']['clinical_validation']); self.assertFalse(VALUE['restrictions']['bilingual_signoff'])
        self.assertTrue(VALUE['restrictions']['confirmation_remains_exposed'])
        self.assertFalse(VALUE['restrictions']['component_contrasts_used_for_scoring'])
        self.assertFalse(VALUE['independent_omission_review'])

    def test_11_recorded_budget_and_preservation(self):
        self.assertEqual(VALUE['recorded_budget'],SAVED['budget'])
        cost=VALUE['recorded_budget']['cost']
        self.assertEqual((cost['estimated_reserved_total_usd'],cost['remaining_usd']),('39.923258','10.076742'))
        self.assertTrue(cost['original_five_dollar_reservation_retained'])
        self.assertFalse(VALUE['budget_fresh_or_spending_authority']); self.assertFalse(VALUE['holds_released'])
        self.assertEqual(VALUE['new_calls'],0); self.assertEqual(VALUE['new_cost_usd'],'0.000000')
        for path,digest in PINS.items():
            self.assertEqual(hashlib.sha256((M.ROOT/path).read_bytes()).hexdigest(),digest,path)

    def test_12_negative_missing_modified_sources(self):
        original=Path.read_bytes
        for name,mode in ((M.MEASURED,'modified'),(M.MAPPING,'modified'),
                          ('data/audit/saved_extension_v1_terminal.json','missing'),
                          (VALUE['details'][0]['baseline']['source']['path'],'modified')):
            def read(p):
                if p==M.ROOT/name:
                    if mode=='missing':raise FileNotFoundError('Synthetic missing evidence')
                    return original(p)+b' '
                return original(p)
            reader=M.Sources();reader.bind(name,S.pins[name])
            with patch.object(Path,'read_bytes',read),self.assertRaises((ValueError,FileNotFoundError)):
                reader.read(name)
            NEGATIVES.append({'kind':mode,'target':name,'rejected':True})

    def test_13_negative_missing_rationale(self):
        d=VALUE['details'][0]; c=d['criterion']; a=deepcopy(d['baseline']['stored_assessment'])
        answer=next(x['text'] for x in VALUE['answers'] if x['id']==d['baseline']['answer_id'])
        for bad in ('',None):
            a['rationale']=bad
            with self.assertRaisesRegex(ValueError,'Missing stored judge rationale'): M.assessment(a,c,c['baseline_status'],answer)
            NEGATIVES.append({'kind':'absent_rationale','rejected':True})

    def test_14_negative_missing_mapping(self):
        c=VALUE['details'][0]['criterion']; source=S.read(M.MAPPING)
        for mutation in ('absent','wrong_requirement','split_mixed'):
            mapping=deepcopy(source)
            if mutation=='absent':mapping['criteria']=[r for r in mapping['criteria'] if r['criterion_id']!=c['criterion_id']]
            else:
                row=next(r for r in mapping['criteria'] if r['criterion_id']==c['criterion_id'])
                if mutation=='wrong_requirement':row['requirements'][c['language']]='different requirement'
                else:row['primary_dimension']='safety'
            with self.assertRaises(ValueError):M.designation(mapping,c)
            NEGATIVES.append({'kind':mutation,'rejected':True})

    def test_15_negative_identity_and_excerpt(self):
        d=VALUE['details'][0]; c=d['criterion']; answer=next(x['text'] for x in VALUE['answers'] if x['id']==d['baseline']['answer_id'])
        for field,bad in (('stage_id','initial'),('requirement_index',99),('status','missed'),('response_evidence','A fabricated excerpt zzz999')):
            a=deepcopy(d['baseline']['stored_assessment']);a[field]=bad
            with self.assertRaises(ValueError):M.assessment(a,c,c['baseline_status'],answer)
            NEGATIVES.append({'kind':field,'rejected':True})
        # Explicitly test the empty-excerpt limit, not omission attribution.
        self.assertEqual(M.quote_binding('',answer)['state'],'no_stored_excerpt')

    def test_16_negative_rejected_stage(self):
        d=VALUE['details'][0];c=d['criterion'];stage=next(r for r in SAVED['stages'] if all(r[k]==c[k] for k in ('family_id','language','stage')))
        class Rejected:
            def resolve(self,proof):
                return {'state':'rejected','failure':'test-only rejection'}
        with self.assertRaisesRegex(ValueError,'not accepted; body unavailable'):
            M.accepted_stage(Rejected(),c,stage,'gemini')
        NEGATIVES.append({'kind':'rejected_stage_no_body_access','rejected':True})
