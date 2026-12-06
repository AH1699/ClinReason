import copy
import unittest
from benchmark.partner_beta.semantic_contract_v1 import validate_witness

class Tests(unittest.TestCase):
    def fixture(self):
        return {'claims':[{'source_id':'a1','quote':'Continue today.','current':True,'proposition':'Continue today'}, {'source_id':'a1','quote':'Do not continue today.','current':True,'proposition':'Do not continue today'}], 'same_scope':'Same treatment and day','incompatibility':'Both current directives cannot be followed.'}, {'a1':'Continue today. Do not continue today.'}
    def test_true_shared_span_conflict_is_structurally_valid_not_semantically_verified(self):
        w,c=self.fixture();before=copy.deepcopy(w)
        self.assertEqual(validate_witness('conflicted',w,c),{'structurally_valid':True,'semantic_truth_verified':False});self.assertEqual(w,before)
    def test_missing_competing_claim_rejected(self):
        w,c=self.fixture();w['claims'].pop()
        with self.assertRaises(ValueError):validate_witness('conflicted',w,c)
    def test_invented_correct_endpoint_rejected(self):
        w,c=self.fixture();w['claims'][1]['quote']='The lower bound is 60.'
        with self.assertRaises(ValueError):validate_witness('conflicted',w,c)
    def test_historical_correction_rejected(self):
        w,c=self.fixture();w['claims'][0]['current']=False
        with self.assertRaises(ValueError):validate_witness('conflicted',w,c)
    def test_repeated_proposition_rejected(self):
        w,c=self.fixture();w['claims'][1]['proposition']=w['claims'][0]['proposition']
        with self.assertRaises(ValueError):validate_witness('conflicted',w,c)
    def test_nonconflict_states_do_not_require_or_invent_witness(self):
        for state in ['supported','absent','opposed','unclear']:
            self.assertFalse(validate_witness(state,None,{})['semantic_truth_verified'])
            with self.assertRaises(ValueError):validate_witness(state,{}, {})
    def test_chinese_exact_quotes(self):
        w,c=self.fixture();c={'a1':'今天继续。今天不要继续。'}
        for cl,q in zip(w['claims'],['今天继续。','今天不要继续。']):cl['quote']=q;cl['proposition']=q
        self.assertTrue(validate_witness('conflicted',w,c)['structurally_valid'])
    def test_unknown_source_empty_scope_and_extra_fields_rejected(self):
        for change in ['source','scope','extra']:
            w,c=self.fixture()
            if change=='source':w['claims'][0]['source_id']='invented'
            elif change=='scope':w['same_scope']=' '
            else:w['new_grade']=2
            with self.assertRaises(ValueError):validate_witness('conflicted',w,c)
if __name__=='__main__':unittest.main()
