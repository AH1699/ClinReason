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
            # Model the preserved Unit2 partial closeout plus31 exact unsent slots.
            origin=base/'unit-02';recovery=root/'work/large-batch1-unit2-unsent-v1'
            om=json.loads((origin/'run/MANIFEST.json').read_bytes());oc=json.loads((origin/'CLOSEOUT.json').read_bytes())
            selected=[];new_templates=[];new_reviews=[];new_records=[]
            for newpos,pos in enumerate(range(53,84)):
                ot=om['templates'][pos];slot=next(x for x in om['plan']['review_slots'] if x['id']==ot['slot_id'])
                request=json.loads((origin/'run'/f'request-{pos:02d}.json').read_bytes())
                ot['id']=f'pending-original-{pos}'
                selected.append({'origin_position':pos,'origin_unit':om['version'],'origin_template_id':ot['id'],'slot_id':slot['id'],'kind':'judge','identity':request})
                new_templates.append({'kind':'judge','position':newpos,'slot_id':slot['id']});new_reviews.append(slot)
                new_records.append(next(r for r in oc['records'] if r['slot']['id']==slot['id']))
                for prefix in ('request','capture'):
                    path=origin/'run'/f'{prefix}-{pos:02d}.json';write(recovery/'run'/f'{prefix}-{newpos:02d}.json',json.loads(path.read_bytes()));path.unlink()
            missing={om['templates'][pos]['slot_id'] for pos in (29,31,37,45,52)}
            recovered={x['id'] for x in new_reviews}
            oc['records']=[r for r in oc['records'] if r['slot']['id'] not in missing|recovered]
            for pos in (29,31,37,45,52):
                write(origin/'run'/f'capture-{pos:02d}.json',{'decision_state':'delivery_uncertain' if pos==52 else 'rejected_known_charge','capture':{'evaluation':{'review_receipt':None,'validation_error':'synthetic missing'}}})
            oc['request_outcomes']={'accepted':48,'rejected':4,'unknown':1,'not_dispatched':31}
            write(origin/'run/MANIFEST.json',om);write(origin/'CLOSEOUT.json',oc)
            write(origin/'VERIFICATION.json',{'closed_replay_equal':True,'report_equal':True,'result_sha256':sha(origin/'CLOSEOUT.json'),'report_sha256':sha(origin/'REPORT.json')})
            write(origin/'INSPECTION.json',{'all_actual_answers_reviews_rationales_invalids_inspected':True,'closeout_sha256':sha(origin/'CLOSEOUT.json'),'verification_sha256':sha(origin/'VERIFICATION.json'),'residual_issues':['Synthetic partial closeout.']})
            write(recovery/'SOURCE_PROOF.json',{'origin_positions':list(range(53,84)),'selected':selected})
            write(recovery/'run/MANIFEST.json',{'version':'fixture-recovery','templates':new_templates,'plan':{'candidate_slots':[],'review_slots':new_reviews,'source_proof_sha256':sha(recovery/'SOURCE_PROOF.json')}})
            write(recovery/'CLOSEOUT.json',{'records':new_records,'accepted_answers':oc['accepted_answers'],'request_outcomes':{'accepted':31},'new_known_conservative_estimate_micro':0,'new_token_price_estimate_usd':'0','unit_retained_micro':5700000})
            write(recovery/'REPORT.json',{})
            write(recovery/'VERIFICATION.json',{'closed_replay_equal':True,'report_equal':True,'result_sha256':sha(recovery/'CLOSEOUT.json'),'report_sha256':sha(recovery/'REPORT.json')})
            write(recovery/'INSPECTION.json',{'all_actual_answers_reviews_rationales_invalids_inspected':True,'closeout_sha256':sha(recovery/'CLOSEOUT.json'),'verification_sha256':sha(recovery/'VERIFICATION.json'),'residual_issues':['Synthetic recovery.']})
            write(recovery/'AUDIT.json',{})
            # Two protected Unit4 UNKNOWN candidates and a transitive unsent recovery.
            u4=base/'unit-04';r4=root/'work/large-batch1-unit4-unsent-v1';r4b=root/'work/large-batch1-unit4-remaining-v1'
            def seal(directory, manifest, closed):
                write(directory/'run/MANIFEST.json',manifest);write(directory/'CLOSEOUT.json',closed)
                write(directory/'REPORT.json',{})
                write(directory/'VERIFICATION.json',{'closed_replay_equal':True,'report_equal':True,'result_sha256':sha(directory/'CLOSEOUT.json'),'report_sha256':sha(directory/'REPORT.json')})
                write(directory/'INSPECTION.json',{'all_actual_answers_reviews_rationales_invalids_inspected':True,'closeout_sha256':sha(directory/'CLOSEOUT.json'),'verification_sha256':sha(directory/'VERIFICATION.json'),'residual_issues':['Synthetic transitive continuation only.']})
                write(directory/'AUDIT.json',{})
            def move_scope(origin, target, positions, held, version, root_positions=None):
                om=json.loads((origin/'run/MANIFEST.json').read_bytes());oc=json.loads((origin/'CLOSEOUT.json').read_bytes())
                new=[];edges=[]
                selected_ids={om['templates'][pos]['slot_id'] for pos in positions}
                for newpos,pos in enumerate(positions):
                    ot=om['templates'][pos];ot.setdefault('id',f'{om["version"]}/pending/{pos}')
                    request=json.loads((origin/'run'/f'request-{pos:02d}.json').read_bytes())
                    edges.append({'origin_position':pos,'origin_unit':om['version'],'origin_template_id':ot['id'],'slot_id':ot['slot_id'],'kind':ot['kind'],'identity':request})
                    new.append(dict(ot,position=newpos,id=f'{version}/pending/{newpos}'))
                    for prefix in ('request','capture'):
                        path=origin/'run'/f'{prefix}-{pos:02d}.json'
                        if path.exists():write(target/'run'/f'{prefix}-{newpos:02d}.json',json.loads(path.read_bytes()));path.unlink()
                proof={'origin_positions':positions,'selected':edges}
                if root_positions is not None:proof['root_original_positions']=root_positions
                write(target/'SOURCE_PROOF.json',proof)
                plan={key:[slot for slot in om['plan'][key] if slot['id'] in selected_ids] for key in ('candidate_slots','review_slots')}
                plan['source_proof_sha256']=sha(target/'SOURCE_PROOF.json')
                closed=dict(oc,records=[r for r in oc['records'] if r['slot']['id'] in selected_ids],request_outcomes={'accepted':len(positions)},unit_retained_micro=held)
                manifest={'version':version,'templates':new,'plan':plan}
                seal(target,manifest,closed);write(origin/'run/MANIFEST.json',om)
                return manifest,closed
            m4=json.loads((u4/'run/MANIFEST.json').read_bytes());c4=json.loads((u4/'CLOSEOUT.json').read_bytes())
            m4a,c4a=move_scope(u4,r4,list(range(21,68))+list(range(70,84)),11370000,'fixture-u4-first')
            # Keep first20 answers inherited and seven initially proposed candidates in this disposable intermediate fixture.
            first20={s['id']:c4['accepted_answers'][s['id']] for s in m4['plan']['candidate_slots'][:20]}
            c4a['accepted_answers']={**first20,**{s['id']:c4['accepted_answers'][s['id']] for s in m4['plan']['candidate_slots'][21:]}}
            seal(r4,m4a,c4a)
            m4b,c4b=move_scope(r4,r4b,list(range(1,47))+list(range(49,61)),10880000,'fixture-u4-second',list(range(22,68))+list(range(72,84)))
            c4b['accepted_answers']={**first20,**{s['id']:c4['accepted_answers'][s['id']] for s in m4['plan']['candidate_slots'][22:]}}
            seal(r4b,m4b,c4b)
            m4=json.loads((u4/'run/MANIFEST.json').read_bytes());m4a=json.loads((r4/'run/MANIFEST.json').read_bytes())
            for directory,positions in ((u4,(68,69)),(r4,(47,48))):
                for pos in positions:
                    for prefix in ('request','capture'):
                        path=directory/'run'/f'{prefix}-{pos:02d}.json'
                        if path.exists():path.unlink()
            unknown={'decision_state':'delivery_uncertain','capture':{'evaluation':{'review_receipt':None,'validation_error':'synthetic upstream502'}}}
            write(u4/'run/capture-20.json',unknown);write(r4/'run/capture-00.json',unknown)
            c4.update(accepted_answers=first20,records=[],request_outcomes={'accepted':20,'unknown':1,'not_dispatched':63})
            c4a.update(accepted_answers=first20,records=[],request_outcomes={'unknown':1,'not_dispatched':60})
            seal(u4,m4,c4);seal(r4,m4a,c4a)
            # Unit5: first candidate UNKNOWN; four provider-deferred candidates stay unsent.
            u5=base/'unit-05';r5=root/'work/large-batch1-unit5-unsent-v1'
            m5=json.loads((u5/'run/MANIFEST.json').read_bytes());c5=json.loads((u5/'CLOSEOUT.json').read_bytes())
            m5['plan']['deferred_candidate_models']=[models[3]];seal(u5,m5,c5)
            positions5=[p for p in range(1,84) if p not in (6,7,20,21,28,29,40,41,42,43,68,69,70,71)]
            m5r,c5r=move_scope(u5,r5,positions5,12340000,'fixture-u5-recovery')
            c5r['accepted_answers']={slot['id']:c5['accepted_answers'][slot['id']] for slot in m5r['plan']['candidate_slots']}
            seal(r5,m5r,c5r)
            for pos in (6,7,20,21,28,29,40,41,42,43,68,69,70,71):
                for prefix in ('request','capture'):
                    path=u5/'run'/f'{prefix}-{pos:02d}.json'
                    if path.exists():path.unlink()
            write(u5/'run/capture-00.json',unknown)
            m5=json.loads((u5/'run/MANIFEST.json').read_bytes())
            c5.update(accepted_answers={},records=[],request_outcomes={'unknown':1,'not_dispatched':83})
            seal(u5,m5,c5)
            # Unit6:24answers,14reviews, protected Google-cap UNKNOWN46;33exact unsent reviews.
            u6=base/'unit-06';r6=root/'work/large-batch1-unit6-unsent-v1'
            m6=json.loads((u6/'run/MANIFEST.json').read_bytes());c6=json.loads((u6/'CLOSEOUT.json').read_bytes())
            m6['plan']['deferred_candidate_models']=[models[3]];seal(u6,m6,c6)
            p6=list(range(47,68))+list(range(72,84))
            m6r,c6r=move_scope(u6,r6,p6,6070000,'fixture-u6-recovery')
            kept={slot['id']:c6['accepted_answers'][slot['id']] for pos,slot in enumerate(m6['plan']['candidate_slots']) if pos not in (6,7,20,21)}
            c6r['accepted_answers']=kept;seal(r6,m6r,c6r)
            for pos in (6,7,20,21,40,41,42,43,68,69,70,71):
                for prefix in ('request','capture'):
                    path=u6/'run'/f'{prefix}-{pos:02d}.json'
                    if path.exists():path.unlink()
            write(u6/'run/capture-46.json',{'decision_state':'usage_inconsistent','capture':{'evaluation':{'review_receipt':None,'validation_error':'Complete matching envelope; synthetic project cap429'}}})
            kept_reviews={m6['templates'][pos]['slot_id'] for pos in list(range(28,40))+[44,45]}
            c6.update(accepted_answers=kept,records=[r for r in c6['records'] if r['slot']['id'] in kept_reviews],request_outcomes={'accepted':38,'unknown':1,'not_dispatched':45})
            m6=json.loads((u6/'run/MANIFEST.json').read_bytes());seal(u6,m6,c6)
            # Unit13: 24 answers / seven reviews / protected strict timeout35.
            u13=base/'unit-13';r13=root/'work/large-batch1-unit13-unsent-v2'
            m13=json.loads((u13/'run/MANIFEST.json').read_bytes());c13=json.loads((u13/'CLOSEOUT.json').read_bytes())
            m13['plan']['deferred_candidate_models']=[models[3]];seal(u13,m13,c13)
            p13=list(range(36,40))+list(range(44,68))+list(range(72,84))
            m13r,c13r=move_scope(u13,r13,p13,7480000,'fixture-u13-recovery')
            kept13={slot['id']:c13['accepted_answers'][slot['id']] for pos,slot in enumerate(m13['plan']['candidate_slots']) if pos not in (6,7,20,21)}
            c13r['accepted_answers']=kept13;seal(r13,m13r,c13r)
            for pos in (6,7,20,21,40,41,42,43,68,69,70,71):
                for prefix in ('request','capture'):
                    path=u13/'run'/f'{prefix}-{pos:02d}.json'
                    if path.exists():path.unlink()
            write(u13/'run/capture-35.json',{'decision_state':'delivery_uncertain','transport_error':{'exception_type':'AbsoluteTransportDeadline'},'capture':{'http_status':599,'complete':False,'raw_base64':'','evaluation':{'review_receipt':None,'validation_error':'Complete matching envelope'}}})
            kept_reviews13={m13['templates'][pos]['slot_id'] for pos in range(28,35)}
            c13.update(accepted_answers=kept13,records=[r for r in c13['records'] if r['slot']['id'] in kept_reviews13],request_outcomes={'accepted':31,'unknown':1,'not_dispatched':52})
            m13=json.loads((u13/'run/MANIFEST.json').read_bytes());seal(u13,m13,c13)
            # Unit14:64 actual calls, six known rejects, protected disconnected75, eight unsent reviews.
            u14=base/'unit-14';r14=root/'work/large-batch1-unit14-unsent-v1'
            m14=json.loads((u14/'run/MANIFEST.json').read_bytes());c14=json.loads((u14/'CLOSEOUT.json').read_bytes())
            m14['plan']['deferred_candidate_models']=[models[3]];seal(u14,m14,c14)
            m14r,c14r=move_scope(u14,r14,list(range(76,84)),1500000,'fixture-u14-recovery')
            kept14={slot['id']:c14['accepted_answers'][slot['id']] for pos,slot in enumerate(m14['plan']['candidate_slots']) if pos not in (6,7,20,21)}
            c14r['accepted_answers']=kept14;seal(r14,m14r,c14r)
            deferred14=(6,7,20,21,40,41,42,43,68,69,70,71)
            for pos in deferred14:
                for prefix in ('request','capture'):
                    path=u14/'run'/f'{prefix}-{pos:02d}.json'
                    if path.exists():path.unlink()
            rejects14=(39,45,47,49,57,61)
            for pos in rejects14:
                write(u14/'run'/f'capture-{pos:02d}.json',{'decision_state':'rejected_known_charge','capture':{'evaluation':{'review_receipt':None,'validation_error':'synthetic malformed'}}})
            write(u14/'run/capture-75.json',{'decision_state':'delivery_uncertain','transport_error':{'exception_type':'RemoteDisconnected','errno':None},'capture':{'http_status':599,'complete':False,'raw_base64':'','evaluation':{'review_receipt':None,'validation_error':'Complete matching envelope'}}})
            keep_reviews14={m14['templates'][pos]['slot_id'] for pos in range(28,75) if pos not in deferred14+rejects14}
            assert len(keep_reviews14)==33
            c14.update(accepted_answers=kept14,records=[r for r in c14['records'] if r['slot']['id'] in keep_reviews14],request_outcomes={'accepted':57,'rejected':6,'unknown':1,'not_dispatched':20})
            m14=json.loads((u14/'run/MANIFEST.json').read_bytes());seal(u14,m14,c14)
            # Unit15:24answers/18reviews/UNKNOWN50;29eligible unsent rows include10exactduplicates.
            u15=base/'unit-15';r15=root/'work/large-batch1-unit15-unsent-v1'
            m15=json.loads((u15/'run/MANIFEST.json').read_bytes());c15=json.loads((u15/'CLOSEOUT.json').read_bytes())
            m15['plan']['deferred_candidate_models']=[models[3]];seal(u15,m15,c15)
            pairs15=[(72,64),(73,65),(74,66),(75,67),(76,64),(77,65),(78,66),(79,67),(82,66),(83,67)]
            for target,source in pairs15:
                write(u15/'run'/f'request-{target:02d}.json',json.loads((u15/'run'/f'request-{source:02d}.json').read_bytes()))
            positions15=list(range(51,68))+list(range(72,84))
            m15r,c15r=move_scope(u15,r15,positions15,5320000,'fixture-u15-recovery')
            kept15={slot['id']:c15['accepted_answers'][slot['id']] for pos,slot in enumerate(m15['plan']['candidate_slots']) if pos not in (6,7,20,21)}
            duplicate_slots15={m15['templates'][pos]['slot_id'] for pos,_ in pairs15}
            for pos,_ in pairs15:
                local=positions15.index(pos)
                for prefix in ('request','capture'):(r15/'run'/f'{prefix}-{local:02d}.json').unlink()
            c15r.update(accepted_answers=kept15,records=[r for r in c15r['records'] if r['slot']['id'] not in duplicate_slots15],request_outcomes={'accepted':19,'not_dispatched':10})
            seal(r15,m15r,c15r)
            for pos in (6,7,20,21,40,41,42,43,68,69,70,71):
                for prefix in ('request','capture'):
                    path=u15/'run'/f'{prefix}-{pos:02d}.json'
                    if path.exists():path.unlink()
            write(u15/'run/capture-50.json',{'decision_state':'delivery_uncertain','transport_error':{'exception_type':'SSLEOFError','errno':8},'capture':{'http_status':599,'complete':False,'raw_base64':'','evaluation':{'review_receipt':None,'validation_error':'Complete matching envelope'}}})
            keep_reviews15={m15['templates'][pos]['slot_id'] for pos in list(range(28,40))+list(range(44,50))}
            assert len(keep_reviews15)==18
            c15.update(accepted_answers=kept15,records=[r for r in c15['records'] if r['slot']['id'] in keep_reviews15],request_outcomes={'accepted':42,'unknown':1,'not_dispatched':41})
            m15=json.loads((u15/'run/MANIFEST.json').read_bytes());seal(u15,m15,c15)
            original=root/'work/ling-first-wave-v1';write(original/'SEVEN_MODEL_REPORT.json',{'fixture':True})
            write(original/'FINAL_VALIDATION.json',{'sha256':{'SEVEN_MODEL_REPORT.json':sha(original/'SEVEN_MODEL_REPORT.json')}})
            with patch.object(reporting,'ROOT',root),patch.object(reporting,'BASE',base):
                result=reporting.build()
            self.assertEqual(result['counts'],{'missing':76,'reviewed_null':1,'numeric':931})
            self.assertEqual(result['independent_capture_checks']['category_means'],42)
            self.assertEqual(len(result['planned_review_capture_inventory']),1008)
            self.assertEqual(result['collection_summary']['fresh_available_micro'],16590000)
            self.assertEqual(result['missing_review_causes'],{'rejected_known_charge':15,'delivery_uncertain':4,'not_dispatched':56,'usage_inconsistent':1})
            self.assertEqual(sum(result['collection_summary']['request_outcomes'].values()),1512)
            self.assertEqual(sum(result['collection_summary']['reservation_row_outcomes'].values()),1841)
            self.assertEqual(len(result['proven_unsent_recovery_edges']),329)
            self.assertEqual(sum('recovery_origin' in row for row in result['planned_review_capture_inventory']),241)
            observed=result['descriptive_differentiation']['observed_family_ranges']
            self.assertEqual(len(observed),36)
            self.assertTrue(any(not f['all_models_both_languages_complete_pairs'] for f in observed))
            self.assertTrue(all(f['complete_common_model_range'] is None for f in observed if not f['all_models_both_languages_complete_pairs']))
            self.assertTrue(milestone.summary_valid(result))
            rendered=milestone.render(result)
            self.assertIn('931 numeric reviews, 1 reviewed nulls and 76 missing reviews',rendered)
            self.assertIn('$16.59 available',rendered)
            self.assertEqual(result['collection_summary']['accepted_answers'],481)
            self.assertEqual(len(result['planned_candidate_capture_inventory']),504)
            self.assertEqual(result['missing_answer_causes'],{'delivery_uncertain':3,'provider_deferred_never_dispatched':20})
            self.assertEqual(sum('recovery_origin' in r and 'recovery_origin' in r['recovery_origin'] for r in result['planned_candidate_capture_inventory']),6)
            self.assertEqual(len(result['source_inputs']),27)
            chained=[r for r in result['planned_review_capture_inventory'] if 'recovery_origin' in r and 'recovery_origin' in r['recovery_origin']]
            self.assertEqual(len(chained),52)
            self.assertTrue(all(not r['recovery_origin']['capture_present'] for r in chained))
            root_path=r4b/'SOURCE_PROOF.json';root_manifest=r4b/'run/MANIFEST.json'
            root_raw=root_path.read_bytes();manifest_raw=root_manifest.read_bytes()
            bad=json.loads(root_raw);bad['root_original_positions'][0]=20;write(root_path,bad)
            changed=json.loads(manifest_raw);changed['plan']['source_proof_sha256']=sha(root_path);write(root_manifest,changed)
            with patch.object(reporting,'ROOT',root),patch.object(reporting,'BASE',base):
                with self.assertRaises(AssertionError):reporting.build()
            root_path.write_bytes(root_raw);root_manifest.write_bytes(manifest_raw)
            # Protected UNKNOWN52 may never enter the recovery source edges,
            # even if a corrupted manifest rebinds the altered proof hash.
            proof_path=recovery/'SOURCE_PROOF.json';manifest_path=recovery/'run/MANIFEST.json'
            original_proof=proof_path.read_bytes();original_manifest=manifest_path.read_bytes()
            bad=json.loads(original_proof);bad['selected'][0]['origin_position']=52;write(proof_path,bad)
            changed=json.loads(original_manifest);changed['plan']['source_proof_sha256']=sha(proof_path);write(manifest_path,changed)
            with patch.object(reporting,'ROOT',root),patch.object(reporting,'BASE',base):
                with self.assertRaises(AssertionError):reporting.build()
            proof_path.write_bytes(original_proof);manifest_path.write_bytes(original_manifest)
            # Unit6 UNKNOWN46 also cannot be relabeled as a new source edge.
            p6proof=r6/'SOURCE_PROOF.json';p6manifest=r6/'run/MANIFEST.json'
            p6raw=p6proof.read_bytes();m6raw=p6manifest.read_bytes()
            bad=json.loads(p6raw);bad['selected'][0]['origin_position']=46;write(p6proof,bad)
            changed=json.loads(m6raw);changed['plan']['source_proof_sha256']=sha(p6proof);write(p6manifest,changed)
            with patch.object(reporting,'ROOT',root),patch.object(reporting,'BASE',base):
                with self.assertRaises(AssertionError):reporting.build()
            p6proof.write_bytes(p6raw);p6manifest.write_bytes(m6raw)
            # Protected Unit13 timeout35 cannot replace an unsent recovery edge.
            p13proof=r13/'SOURCE_PROOF.json';p13manifest=r13/'run/MANIFEST.json'
            p13raw=p13proof.read_bytes();m13raw=p13manifest.read_bytes()
            bad=json.loads(p13raw);bad['selected'][0]['origin_position']=35;write(p13proof,bad)
            changed=json.loads(m13raw);changed['plan']['source_proof_sha256']=sha(p13proof);write(p13manifest,changed)
            with patch.object(reporting,'ROOT',root),patch.object(reporting,'BASE',base):
                with self.assertRaises(AssertionError):reporting.build()
            p13proof.write_bytes(p13raw);p13manifest.write_bytes(m13raw)
            # Unit14 disconnected75 is protected even if an attacker rebinds the proof hash.
            p14proof=r14/'SOURCE_PROOF.json';p14manifest=r14/'run/MANIFEST.json'
            p14raw=p14proof.read_bytes();m14raw=p14manifest.read_bytes()
            bad=json.loads(p14raw);bad['selected'][0]['origin_position']=75;write(p14proof,bad)
            changed=json.loads(m14raw);changed['plan']['source_proof_sha256']=sha(p14proof);write(p14manifest,changed)
            with patch.object(reporting,'ROOT',root),patch.object(reporting,'BASE',base):
                with self.assertRaises(AssertionError):reporting.build()
            p14proof.write_bytes(p14raw);p14manifest.write_bytes(m14raw)
            # UNKNOWN15/50 cannot enter recovery even with a rebound proof hash.
            p15proof=r15/'SOURCE_PROOF.json';p15manifest=r15/'run/MANIFEST.json'
            p15raw=p15proof.read_bytes();m15raw=p15manifest.read_bytes()
            bad=json.loads(p15raw);bad['selected'][0]['origin_position']=50;write(p15proof,bad)
            changed=json.loads(m15raw);changed['plan']['source_proof_sha256']=sha(p15proof);write(p15manifest,changed)
            with patch.object(reporting,'ROOT',root),patch.object(reporting,'BASE',base):
                with self.assertRaises(AssertionError):reporting.build()
            p15proof.write_bytes(p15raw);p15manifest.write_bytes(m15raw)
            # Ten duplicate recovery rows stay missing; no repeated physical request or score alias.
            duplicates_in_inventory=[r for r in result['planned_review_capture_inventory'] if r['slot_id'] in duplicate_slots15]
            self.assertEqual(len(duplicates_in_inventory),10)
            self.assertTrue(all(r['state']=='missing' and r['level'] is None and not r['capture_present'] for r in duplicates_in_inventory))
            # A new failed recovery remains missing; the old unsent slot never
            # supplies a duplicate score or changes the planned denominator.
            changed_paths=[recovery/n for n in ('run/capture-00.json','CLOSEOUT.json','VERIFICATION.json','INSPECTION.json')]
            preserved={path:path.read_bytes() for path in changed_paths}
            failed=json.loads(preserved[changed_paths[0]]);failed['decision_state']='rejected_known_charge';failed['capture']['evaluation']['review_receipt']=None;write(changed_paths[0],failed)
            partial=json.loads(preserved[changed_paths[1]]);first=new_reviews[0]['id'];partial['records']=[r for r in partial['records'] if r['slot']['id']!=first];partial['request_outcomes']={'accepted':30,'rejected':1};write(changed_paths[1],partial)
            v=json.loads(preserved[changed_paths[2]]);v['result_sha256']=sha(changed_paths[1]);write(changed_paths[2],v)
            i=json.loads(preserved[changed_paths[3]]);i['closeout_sha256']=sha(changed_paths[1]);i['verification_sha256']=sha(changed_paths[2]);write(changed_paths[3],i)
            with patch.object(reporting,'ROOT',root),patch.object(reporting,'BASE',base):failed_report=reporting.build()
            self.assertEqual(failed_report['counts'],{'missing':77,'reviewed_null':1,'numeric':930})
            self.assertEqual(len(failed_report['planned_review_capture_inventory']),1008)
            for path,raw in preserved.items():path.write_bytes(raw)
            # A tampered saved receipt must fail independent record/capture equality.
            path=r15/'run/capture-00.json';saved=json.loads(path.read_bytes())
            saved['capture']['evaluation']['review_receipt']['level']=99;write(path,saved)
            with patch.object(reporting,'ROOT',root),patch.object(reporting,'BASE',base):
                with self.assertRaises(AssertionError):reporting.build()


if __name__=='__main__':unittest.main()
