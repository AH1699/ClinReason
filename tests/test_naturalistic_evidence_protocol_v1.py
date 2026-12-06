"""Prospective wire/source checks; no provider calls or historic receipt migration."""
from copy import deepcopy
import unittest
from benchmark.partner_beta import naturalistic_review_native_v1 as n
from benchmark.partner_beta import naturalistic_review_bridge_v1 as b
from tests.test_naturalistic_review_v1 import alter_reply

class ProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.bundle=n.read(n.WORK/'PREPARATION.json')['bundles'][0]
    def evaluation(self,r,change):
        return b.capture(self.bundle,r['id'],200,b.encoded(alter_reply(r,b.software_envelope(r),change)))['evaluation']
    def test_schema_enums_and_local_resolution_share_exact_catalogue(self):
        for r in self.bundle['requests']:
            catalog=r['packet']['payload']['evidence_catalogue'];schema=r['packet']['output_schema']
            self.assertEqual(schema['properties']['catalogue_sha256']['enum'],[b.evidence.digest(catalog)])
            for k,item in schema['properties']['examples']['properties'].items():
                self.assertNotIn('quotes',item['properties'])
                self.assertEqual(item['properties']['evidence_ids']['items']['enum'],[e['id'] for e in catalog['entries'] if e['example_id']==k])
            cap=b.capture(self.bundle,r['id'],200,b.encoded(b.software_envelope(r)))
            receipt=cap['evaluation']['review_receipt']
            self.assertEqual(set(receipt['resolved_evidence']),set(r['packet']['payload']['examples']))
            for key,rows in receipt['resolved_evidence'].items():
                self.assertEqual(rows[0]['text'],r['packet']['payload']['examples'][key])
    def test_cross_example_duplicate_stale_ids_and_catalog_digest_rejected(self):
        r=self.bundle['requests'][0];entries=r['packet']['payload']['evidence_catalogue']['entries']
        first=next(e['id'] for e in entries if e['example_id']=='e0')
        other=next(e['id'] for e in entries if e['example_id']=='e1')
        for fn in (lambda v:v['examples']['e0'].update(evidence_ids=[other]),
                   lambda v:v['examples']['e0'].update(evidence_ids=[first,first]),
                   lambda v:v['examples']['e0'].update(evidence_ids=['ev-stale']),
                   lambda v:v.update(catalogue_sha256='stale')):
            self.assertEqual(self.evaluation(r,fn)['outcome'],'rejected')
    def test_old_quote_receipt_is_not_migrated(self):
        r=self.bundle['requests'][0]
        def old(v):
            for item in v['examples'].values():item['quotes']=[];item.pop('evidence_ids')
        self.assertEqual(self.evaluation(r,old)['outcome'],'rejected')
    def test_negative_critique_and_non_target_grade_are_accepted(self):
        r=self.bundle['requests'][0]
        def disagree(v):
            v['verdict']='needs_revision'
            for item in v['critique'].values():item['status']='needs_revision'
            for item in v['examples'].values():item['level']=1
        e=self.evaluation(r,disagree)
        self.assertEqual(e['outcome'],'accepted')
        self.assertEqual(e['review_receipt']['review']['verdict'],'needs_revision')
    def test_ids_do_not_automatically_validate_semantic_support(self):
        r=self.bundle['requests'][0]
        def arbitrary(v):
            v['examples']['e0']['level']=4
        e=self.evaluation(r,arbitrary)
        self.assertEqual(e['outcome'],'accepted')
        self.assertNotIn('semantic_support_verified',e['review_receipt'])
    def test_exact_rubric_and_hidden_authorship(self):
        from companions.three_to_five_v2 import checks
        self.assertEqual(self.bundle['config']['drafts'],checks.build()['material']['drafts'])
        for r in self.bundle['requests']:
            wire=b.encoded(r['body']).decode()
            for key in ('expected_draft_level','hypothesis_not_gold','fresh_authored_naturalistic_not_model_output'):
                self.assertNotIn('"'+key+'"',wire)
            self.assertNotIn('declared_features',wire)
    def test_complete_context_stays_available_when_short_span_selected(self):
        for r in self.bundle['requests']:
            examples=r['packet']['payload']['examples'];cat=r['packet']['payload']['evidence_catalogue']
            self.assertEqual(cat['sources'],examples)
            for k,text in examples.items():
                self.assertTrue(any(x['example_id']==k and x['text']==text and x['start']==0 and x['end']==len(text) for x in cat['entries']))

if __name__=='__main__':unittest.main()

class ReportingTests(unittest.TestCase):
    def test_missing_null_and_numeric_preserve_all_planned_rows(self):
        from benchmark.partner_beta import naturalistic_review_analysis_v1 as a
        bundle=n.read(n.WORK/'PREPARATION.json')['bundles'][0]
        for level,count in ((None,'reviewed_null'),(0,'reviewed_numeric')):
            cs=[b.capture(bundle,r['id'],200,b.encoded(b.software_envelope(r,level))) for r in bundle['requests']]
            result=a.summarize(bundle,cs)
            self.assertEqual(result['observation_counts'],{count:80})
            self.assertEqual(len(result['comparisons']),32)
            self.assertEqual(len(result['judge_pairs']),40)
            self.assertEqual(len(result['language_pairs']),40)
            self.assertIsNone(result['category_score']);self.assertIsNone(result['overall_score'])
        self.assertEqual(a.summarize(bundle,[])['observation_counts'],{'missing_review':80})
