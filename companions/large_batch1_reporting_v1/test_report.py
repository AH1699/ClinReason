"""Offline checks for descriptive strata; no provider or ledger access."""
import unittest
import tempfile,json,hashlib
from pathlib import Path
from unittest.mock import patch
from . import report as reporting
from . import milestone
from .report import differentiation


class DifferentiationTests(unittest.TestCase):
    def setUp(self):
        self.bank={'families':[
            {'id':name,'category':'reasoning','batch':1,'topic_index':index,
             'subskill':name,'difficulty_band':'hard' if index==1 else 'very_hard',
             'difficulty_is_design_target_not_observed_discrimination':True}
            for index,name in enumerate(('first','next','third'),1)]}
        self.report={'models':{'model':{'categories':{'reasoning':{'families':[
            {'family':'first','available_language_balanced_mean':3.,'complete_pair_language_balanced_mean':3.},
            {'family':'next','available_language_balanced_mean':2.,'complete_pair_language_balanced_mean':None},
            {'family':'third','available_language_balanced_mean':1.,'complete_pair_language_balanced_mean':1.},
        ]}}}},'pair_inventory':[
            {'model':'model','family':'first','judges':{'g':{'state':'numeric','level':2},'m':{'state':'numeric','level':4}},'complete_numeric_pair':True,'pair_gap':2},
            {'model':'model','family':'next','judges':{'g':{'state':'numeric','level':2},'m':{'state':'missing','level':None}},'complete_numeric_pair':False,'pair_gap':None},
            {'model':'model','family':'next','judges':{'g':{'state':'reviewed_null','level':None},'m':{'state':'missing','level':None}},'complete_numeric_pair':False,'pair_gap':None},
            {'model':'model','family':'third','judges':{'g':{'state':'numeric','level':0},'m':{'state':'numeric','level':2}},'complete_numeric_pair':True,'pair_gap':2},
        ]}

    def group(self, label):
        return next(r for r in differentiation(self.report,self.bank)['strata'] if r['label']==label)

    def test_family_balance_is_not_numeric_review_pooling(self):
        row=self.group('remaining_batch1')
        self.assertEqual(row['available_family_balanced_mean'],1.5)
        self.assertEqual(row['complete_pair_sensitivity'],1.)
        self.assertNotEqual(row['available_family_balanced_mean'],4/3)

    def test_missing_and_null_stay_distinct_with_fixed_planned_count(self):
        row=self.group('remaining_batch1')
        self.assertEqual((row['planned_reviews'],row['numeric_reviews'],row['missing_reviews'],row['reviewed_null']),(6,3,2,1))
        self.assertEqual(row['numeric_grade_counts'],{'2':2,'0':1})
        self.assertEqual(row['numeric_fraction_at_4'],0.)

    def test_two_level_gap_is_retained_and_not_excluded(self):
        row=self.group('first_wave')
        self.assertEqual(row['complete_pair_gap_counts'],{'2':1})
        self.assertEqual(row['available_family_balanced_mean'],3.)

    def test_design_labels_remain_design_labels(self):
        result=differentiation(self.report,self.bank)
        self.assertTrue(result['family_metadata']['next']['difficulty_is_design_target_not_observed_discrimination'])
        self.assertIn('not causal',result['interpretation'])
        self.assertEqual(self.group('very_hard')['families'],['next','third'])

    def test_scope_groups_do_not_pool_first_wave_with_remaining(self):
        self.assertEqual(self.group('first_wave')['families'],['first'])
        self.assertEqual(self.group('remaining_batch1')['families'],['next','third'])


class CompleteReportFixtureTests(unittest.TestCase):
    """Full 1,512-slot disposable fixture, including rejected, null and split pairs."""
    def test_capture_arithmetic_and_milestone_on_complete_fixed_shape(self):
        bank=json.loads((reporting.ROOT/'work/broader-bank-v1/BANK.json').read_bytes())
        families=[f for f in bank['families'] if f['batch']==1]
        initial=[f for f in families if f['topic_index']==1]
        remaining=[f for f in families if f['topic_index']!=1]
        models=[f'fixture-model-{i}' for i in range(7)]
        with tempfile.TemporaryDirectory(prefix='clinreason-report-fixture-') as tmp:
            root=Path(tmp);base=root/'work/large-batch1-v1'
            def write(path,value):
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_text(json.dumps(value,ensure_ascii=False))
            def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
            write(root/'work/broader-bank-v1/BANK.json',bank)
            directories=[root/'work'/n for n in ('broader-wave-a-v1','broader-wave-b-v1','broader-wave-c-v1','ling-first-wave-v1')]
            scopes=[(initial[i:i+2],models[:6]) for i in range(0,6,2)]+[(initial,models[6:])]
            directories += [base/f'unit-{i:02d}' for i in range(1,16)]
            scopes += [(remaining[i:i+2],models) for i in range(0,30,2)]
            ordinal=0
            for unit,(directory,(selected,roster)) in enumerate(zip(directories,scopes)):
                candidates=[];reviews=[];templates=[];records=[];answers={};outcomes={}
                for family in selected:
                    for model in roster:
                        for language in ('en','zh-Hans'):
                            slot=f"{family['id']}/{model}/{language}"
                            candidates.append({'id':slot,'family':family['id'],'candidate_model':model,'language':language,'group':family['category']})
                            answers[slot]={'text':'Synthetic fixture, not purchased data.'}
                            for judge in ('google','minimax'):
                                reviews.append({'id':slot+'/'+judge,'answer_slots':[slot],'judge':judge})
                for position,slot in enumerate(candidates+reviews):
                    identity=f'fixture/{unit}/{position}'
                    write(directory/'run'/f'request-{position:02d}.json',{field:identity+'/'+field for field in ('id','logical','semantic','payload_sha256')})
                    kind='candidate' if position<len(candidates) else 'judge'
                    templates.append({'kind':kind,'position':position,'slot_id':slot['id']})
                    state='accepted'
                    if kind=='judge':
                        level=(ordinal%5);receipt={'level':level}
                        if ordinal<5:state='rejected_known_charge';receipt=None
                        elif ordinal==5:level=None;receipt={'level':None}
                        write(directory/'run'/f'capture-{position:02d}.json',{'decision_state':state,'capture':{'evaluation':{'review_receipt':receipt,'validation_error':'fixture invalid' if receipt is None else None}}})
                        if receipt is not None:
                            candidate=next(c for c in candidates if c['id']==slot['answer_slots'][0])
                            family=next(f for f in selected if f['id']==candidate['family'])
                            critical={k:{'state':'absent','evidence':[]} for k in family['rubric']['critical_definitions']}
                            records.append({'slot':slot,'assessment':{'level':level,'critical':critical}})
                        ordinal+=1
                    outcomes[state]=outcomes.get(state,0)+1
                manifest={'version':f'fixture-{unit}','templates':templates,'plan':{'candidate_slots':candidates,'review_slots':reviews}}
                closeout={'records':records,'accepted_answers':answers,'request_outcomes':outcomes,'new_known_conservative_estimate_micro':0,'new_token_price_estimate_usd':'0','unit_retained_micro':14850000 if unit>=4 else 0}
                write(directory/'run/MANIFEST.json',manifest);write(directory/'CLOSEOUT.json',closeout);write(directory/'REPORT.json',{})
                write(directory/'VERIFICATION.json',{'closed_replay_equal':True,'report_equal':True,'result_sha256':sha(directory/'CLOSEOUT.json'),'report_sha256':sha(directory/'REPORT.json')})
                write(directory/'INSPECTION.json',{'all_actual_answers_reviews_rationales_invalids_inspected':True,'closeout_sha256':sha(directory/'CLOSEOUT.json'),'verification_sha256':sha(directory/'VERIFICATION.json'),'residual_issues':['Synthetic fixture only.']})
                write(directory/'AUDIT.json',{})
            original=root/'work/ling-first-wave-v1';write(original/'SEVEN_MODEL_REPORT.json',{'fixture':True})
            write(original/'FINAL_VALIDATION.json',{'sha256':{'SEVEN_MODEL_REPORT.json':sha(original/'SEVEN_MODEL_REPORT.json')}})
            with patch.object(reporting,'ROOT',root),patch.object(reporting,'BASE',base):
                result=reporting.build()
            self.assertEqual(result['counts'],{'missing':5,'reviewed_null':1,'numeric':1002})
            self.assertEqual(result['independent_capture_checks']['category_means'],42)
            self.assertEqual(len(result['planned_review_capture_inventory']),1008)
            self.assertEqual(result['collection_summary']['fresh_available_micro'],77250000)
            self.assertEqual(result['missing_review_causes'],{'rejected_known_charge':5})
            observed=result['descriptive_differentiation']['observed_family_ranges']
            self.assertEqual(len(observed),36)
            self.assertTrue(any(not f['all_models_both_languages_complete_pairs'] for f in observed))
            self.assertTrue(all(f['complete_common_model_range'] is None for f in observed if not f['all_models_both_languages_complete_pairs']))
            self.assertTrue(milestone.summary_valid(result))
            rendered=milestone.render(result)
            self.assertIn('1002 numeric reviews, 1 reviewed nulls and 5 missing reviews',rendered)
            self.assertIn('$77.25 available',rendered)
            # A tampered saved receipt must fail independent record/capture equality.
            path=directories[-1]/'run/capture-83.json';saved=json.loads(path.read_bytes())
            saved['capture']['evaluation']['review_receipt']['level']=99;write(path,saved)
            with patch.object(reporting,'ROOT',root),patch.object(reporting,'BASE',base):
                with self.assertRaises(AssertionError):reporting.build()


if __name__=='__main__':unittest.main()
