"""Additive saved-only full Batch 1 report, with independent capture arithmetic."""
from collections import Counter, defaultdict
from itertools import combinations
from fractions import Fraction
from pathlib import Path
import hashlib, json, time
from companions.broader_wave_reporting_v1 import report as scoring
ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'work/large-batch1-v1'
def read(p): return json.loads(p.read_bytes())
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()


def recovery_designs(root, base):
    first = root/'work/large-batch1-unit4-unsent-v1'
    return {
        root/'work/large-batch1-unit2-unsent-v1': (base/'unit-02', list(range(53,84)), 0, 28),
        first: (base/'unit-04', list(range(21,68))+list(range(70,84)), 7, 20),
        root/'work/large-batch1-unit5-unsent-v1': (base/'unit-05', [p for p in range(1,84) if p not in (6,7,20,21,28,29,40,41,42,43,68,69,70,71)], 23, 0),
        root/'work/large-batch1-unit4-remaining-v1': (first, list(range(1,47))+list(range(49,61)), 6, 20),
        root/'work/large-batch1-unit13-unsent-v2': (base/'unit-13', list(range(36,40))+list(range(44,68))+list(range(72,84)), 0, 24),
        root/'work/large-batch1-unit15-unsent-v1': (base/'unit-15', list(range(51,68))+list(range(72,84)), 0, 24),
        root/'work/large-batch1-unit14-unsent-v1': (base/'unit-14', list(range(76,84)), 0, 24),
        root/'work/large-batch1-unit6-unsent-v1': (base/'unit-06', list(range(47,68))+list(range(72,84)), 0, 24),
    }


def validate_recovery(w, origin, positions, candidate_count, inherited_count, manifest, closeout, answers):
    """Validate each physical edge; transitive edges retain their parent history."""
    om = read(origin/'run/MANIFEST.json'); proof = read(w/'SOURCE_PROOF.json')
    assert manifest['plan']['source_proof_sha256'] == digest(w/'SOURCE_PROOF.json')
    assert proof['origin_positions'] == positions
    assert len(manifest['templates']) == len(proof['selected']) == len(positions)
    assert [e['origin_position'] for e in proof['selected']] == positions
    assert [t['position'] for t in manifest['templates']] == list(range(len(positions)))
    assert len(manifest['plan']['candidate_slots']) == candidate_count
    slots = {s['id']:s for s in manifest['plan']['candidate_slots']+manifest['plan']['review_slots']}
    originals = {s['id']:s for s in om['plan']['candidate_slots']+om['plan']['review_slots']}
    inherited = read(origin/'CLOSEOUT.json')['accepted_answers']
    assert len(inherited) == inherited_count
    assert all(answers[k] == closeout['accepted_answers'][k] == value for k,value in inherited.items())
    new = {k:v for k,v in closeout['accepted_answers'].items() if k not in inherited}
    assert not set(new)&set(answers)
    assert set(new) <= {s['id'] for s in manifest['plan']['candidate_slots']}
    for t,edge in zip(manifest['templates'],proof['selected']):
        pos=edge['origin_position'];ot=om['templates'][pos]
        assert edge['origin_unit']==om['version'] and edge['origin_template_id']==ot['id']
        assert t['slot_id']==ot['slot_id']==edge['slot_id']
        assert t['kind']==ot['kind']==edge['kind']
        assert slots[t['slot_id']]==originals[t['slot_id']]
        assert not any((origin/'run'/f'{prefix}-{pos:02d}.json').exists() for prefix in ('request','capture'))
        assert 'identity' in edge or (t['kind']=='judge' and edge['identity_binding']=='after_new_answer_before_dispatch')
    if w.name == 'large-batch1-unit4-remaining-v1':
        parent_proof=read(origin/'SOURCE_PROOF.json')
        root_positions=[parent_proof['selected'][pos]['origin_position'] for pos in positions]
        assert proof['root_original_positions']==root_positions==list(range(22,68))+list(range(72,84))
    return proof,new


def differentiation(report, bank):
    """Describe fixed design strata without treating them as validated difficulty."""
    metadata={f['id']:{k:f[k] for k in ('id','category','batch','topic_index','subskill','difficulty_band',
                'difficulty_is_design_target_not_observed_discrimination')} for f in bank['families'] if f['batch']==1}
    groups=defaultdict(list)
    for model, result in report['models'].items():
        for category, details in result['categories'].items():
            for family in details['families']:
                meta=metadata[family['family']]
                for dimension,label in (('difficulty_design_target',meta['difficulty_band']),
                        ('collection_scope','first_wave' if meta['topic_index']==1 else 'remaining_batch1')):
                    groups[(model,category,dimension,label)].append(family)
    strata=[]
    for (model,category,dimension,label),families in sorted(groups.items()):
        selected={f['family'] for f in families}
        pairs=[p for p in report['pair_inventory'] if p['model']==model and p['family'] in selected]
        reviews=[r for p in pairs for r in p['judges'].values()]
        numeric=[r['level'] for r in reviews if type(r['level']) is int]
        strata.append({'model':model,'category':category,'dimension':dimension,'label':label,
            'families':sorted(selected),'planned_families':len(families),'planned_reviews':len(reviews),
            'numeric_reviews':sum(type(r['level']) is int for r in reviews),
            'missing_reviews':sum(r['state']=='missing' for r in reviews),
            'reviewed_null':sum(r['state']=='reviewed_null' for r in reviews),
            'available_family_balanced_mean':scoring.avg([f['available_language_balanced_mean'] for f in families]),
            'complete_pair_sensitivity':scoring.avg([f['complete_pair_language_balanced_mean'] for f in families]),
            'numeric_grade_counts':dict(Counter(str(level) for level in numeric)),
            'numeric_fraction_at_4':numeric.count(4)/len(numeric) if numeric else None,
            'complete_pair_gap_counts':dict(Counter(str(p['pair_gap']) for p in pairs if p['complete_numeric_pair']))})
    observed=[]
    for family,meta in sorted(metadata.items()):
        per_model={}
        for model,result in report['models'].items():
            rows=[f for f in result['categories'].get(meta['category'],{}).get('families',[]) if f['family']==family]
            if rows:per_model[model]=rows[0]['available_language_balanced_mean']
        values=[value for value in per_model.values() if value is not None]
        pairs=[p for p in report['pair_inventory'] if p['family']==family]
        complete=(len(pairs)==len(report['models'])*2 and all(p['complete_numeric_pair'] for p in pairs))
        observed.append({'family':family,'category':meta['category'],'difficulty_design_target':meta['difficulty_band'],
            'available_means_by_model':per_model,'models_with_numeric_means':len(values),
            'available_model_range':max(values)-min(values) if values else None,
            'all_models_both_languages_complete_pairs':complete,
            'complete_common_model_range':max(values)-min(values) if complete else None})
    return {'family_metadata':metadata,'strata':strata,'observed_family_ranges':observed,
            'interpretation':'Frozen design labels and observed scores only. Different families have different content; scope differences are not causal difficulty effects, model changes, or clinical validation.'}


def build():
    original=ROOT/'work/ling-first-wave-v1'
    validation=read(original/'FINAL_VALIDATION.json')
    for name,expected in validation['sha256'].items():
        assert digest(original/name)==expected, 'Preserved seven-model milestone changed'
    directories=[ROOT/'work'/name for name in ('broader-wave-a-v1','broader-wave-b-v1','broader-wave-c-v1','ling-first-wave-v1')]
    directories += [BASE/f'unit-{i:02d}' for i in range(1,16)]
    recoveries=recovery_designs(ROOT,BASE)
    directories.extend(recoveries)
    recovery_edges=[]; reservation_outcomes=Counter()
    candidates=[]; reviews=[]; records=[]; answers={}; outcomes=Counter(); inputs={}; ids={k:set() for k in ('id','logical','semantic','payload_sha256')}
    capture_levels={}; capture_states={}; review_capture_inventory=[]; candidate_capture_inventory=[]; known=0; costs=[]
    from decimal import Decimal
    token=Decimal(0)
    for w in directories:
        m=read(w/'run/MANIFEST.json'); c=read(w/'CLOSEOUT.json'); v=read(w/'VERIFICATION.json'); inspection=read(w/'INSPECTION.json')
        assert v['closed_replay_equal'] and v['report_equal'] and inspection['all_actual_answers_reviews_rationales_invalids_inspected']
        assert v['result_sha256']==digest(w/'CLOSEOUT.json') and v['report_sha256']==digest(w/'REPORT.json')
        assert inspection['closeout_sha256']==digest(w/'CLOSEOUT.json') and inspection['verification_sha256']==digest(w/'VERIFICATION.json')
        inputs[str(w.relative_to(ROOT))]={name:digest(w/name) for name in ('run/MANIFEST.json','CLOSEOUT.json','VERIFICATION.json','REPORT.json','INSPECTION.json','AUDIT.json')}
        is_recovery=w in recoveries
        if is_recovery:
            proof,new_answers=validate_recovery(w,*recoveries[w],m,c,answers)
            answers.update(new_answers)
            recovery_edges.extend(dict(edge,recovery_unit=m['version']) for edge in proof['selected'])
            inputs[str(w.relative_to(ROOT))]['SOURCE_PROOF.json']=digest(w/'SOURCE_PROOF.json')
            assert outcomes['not_dispatched']>=len(m['templates'])
            outcomes['not_dispatched']-=len(m['templates'])
        else:
            candidates.extend(m['plan']['candidate_slots']);reviews.extend(m['plan']['review_slots'])
            assert not set(answers)&set(c['accepted_answers']);answers.update(c['accepted_answers'])
        assert not {r['slot']['id'] for r in records}&{r['slot']['id'] for r in c['records']}
        records.extend(c['records']);outcomes.update(c['request_outcomes']);reservation_outcomes.update(c['request_outcomes'])
        known+=c['new_known_conservative_estimate_micro']; token+=Decimal(c['new_token_price_estimate_usd'])
        costs.append({'unit':m['version'],'held_micro':c['unit_retained_micro'],'token_estimate_usd':c['new_token_price_estimate_usd'],'conservative_estimate_micro':c['new_known_conservative_estimate_micro']})
        for t in m['templates']:
            rp=w/'run'/f"request-{t['position']:02d}.json"; cp=w/'run'/f"capture-{t['position']:02d}.json"
            if rp.exists():
                r=read(rp)
                if is_recovery and 'identity' in proof['selected'][t['position']]:
                    assert all(r[f]==proof['selected'][t['position']]['identity'][f] for f in ids)
                for field in ids:
                    assert r[field] not in ids[field], 'Repeated main request identity'
                    ids[field].add(r[field])
            if t['kind']=='candidate':
                detail={'slot_id':t['slot_id'],'unit':m['version'],'position':t['position'],
                        'capture_present':cp.exists(),'outcome':'not_dispatched',
                        'provider_deferred':next(s for s in m['plan']['candidate_slots'] if s['id']==t['slot_id'])['candidate_model'] in m['plan'].get('deferred_candidate_models',[])}
                if cp.exists():
                    saved=read(cp);detail.update(outcome=saved['decision_state'],capture_sha256=digest(cp))
                if is_recovery:
                    previous=next(x for x in candidate_capture_inventory if x['slot_id']==t['slot_id'])
                    assert previous['outcome']=='not_dispatched' and not previous['capture_present']
                    detail['recovery_origin']=dict(previous)
                    detail['source_recovery_edge']=proof['selected'][t['position']]
                    candidate_capture_inventory[candidate_capture_inventory.index(previous)]=detail
                else:candidate_capture_inventory.append(detail)
            if t['kind']=='judge':
                capture_levels[t['slot_id']]=None
                capture_states[t['slot_id']]='missing'
                detail={'slot_id':t['slot_id'],'unit':m['version'],'position':t['position'],
                        'capture_present':cp.exists(),'outcome':'not_dispatched','validation_error':None}
                if cp.exists():
                    saved=read(cp);receipt=saved['capture']['evaluation']['review_receipt']
                    detail.update(outcome=saved['decision_state'],validation_error=saved['capture']['evaluation']['validation_error'],
                                  capture_sha256=digest(cp))
                    if saved['decision_state']=='accepted' and receipt is not None:
                        capture_levels[t['slot_id']]=receipt['level']
                        capture_states[t['slot_id']]='numeric' if type(receipt['level']) is int else 'reviewed_null'
                detail.update(state=capture_states[t['slot_id']],level=capture_levels[t['slot_id']])
                if is_recovery:
                    previous=next(x for x in review_capture_inventory if x['slot_id']==t['slot_id'])
                    assert previous['outcome']=='not_dispatched' and not previous['capture_present']
                    detail['recovery_origin']=dict(previous)
                    detail['source_recovery_edge']=proof['selected'][t['position']]
                    review_capture_inventory[review_capture_inventory.index(previous)]=detail
                else:
                    review_capture_inventory.append(detail)
    assert len(candidates)==504 and len(reviews)==1008 and len(capture_levels)==1008
    assert len({s['id'] for s in candidates})==504 and len({(s['family'],s['candidate_model'],s['language']) for s in candidates})==504
    bank=read(ROOT/'work/broader-bank-v1/BANK.json')
    assert {s['family'] for s in candidates}=={f['id'] for f in bank['families'] if f['batch']==1}
    plan={'candidate_slots':candidates,'review_slots':reviews}
    combined={'records':records,'accepted_answers':answers}
    report=scoring.build(combined,plan,bank)
    assert Counter(capture_states.values())==Counter(report['counts'])
    report['version']='large-batch1-seven-model-report-v9'
    for row in report['rows']: assert row['level']==capture_levels[row['slot_id']]
    for pair in report['pair_inventory']:
        slots=[s for s in reviews if s['answer_slots']==[pair['candidate_slot']]]
        values=[capture_levels[s['id']] for s in slots if type(capture_levels[s['id']]) is int]
        assert pair['available_judge_mean']==(sum(values)/len(values) if values else None)
    exact_answers={}
    for candidate in candidates:
        values=[capture_levels[s['id']] for s in reviews if s['answer_slots']==[candidate['id']] and type(capture_levels[s['id']]) is int]
        exact_answers[(candidate['candidate_model'],candidate['group'],candidate['family'],candidate['language'])]=Fraction(sum(values),len(values)) if values else None
    checked_categories=0
    for model_name,model in report['models'].items():
        exact_categories=[]
        for category_name,category in model['categories'].items():
            family_values=[]
            for family in category['families']:
                values=[exact_answers[(model_name,category_name,family['family'],language)] for language in ('en','zh-Hans')]
                values=[value for value in values if value is not None]
                if values: family_values.append(sum(values)/len(values))
            expected=float(sum(family_values)/len(family_values)) if family_values else None
            actual=category['available_point_estimate']
            assert expected==actual or expected is not None and actual is not None and abs(expected-actual)<1e-12
            checked_categories+=1;exact_categories.append(sum(family_values)/len(family_values) if family_values else None)
        if all(x is not None for x in exact_categories):
            assert abs(float(sum(exact_categories)/6)-model['six_category_arithmetic_mean'])<1e-12
    for model in report['models'].values():
        for category in model['categories'].values():
            assert category['planned_families']==6 and category['planned_reviews']==24
            category['provisional_small_first_wave']=False
            category['intermediate_batch']=True
            category['interval_reason']='Six frozen families per category; no interval or equivalence claim is introduced in this descriptive intermediate report.'
        model['withholding_reasons']=[x for x in model['withholding_reasons'] if x!='first_wave_only_one_family_per_category_not_a_validated_overall']
        model['withholding_reasons'].insert(0,'intermediate_batch_descriptive_composite_not_certified_eligible_overall')
    buckets=defaultdict(list)
    for pair in report['pair_inventory']:
        for judge, assessment in pair['judges'].items():
            buckets[(pair['model'],pair['category'],pair['language'],judge)].append(assessment)
    report['by_model_category_language_judge']=[{'model':key[0],'category':key[1],'language':key[2],'judge':key[3],
        'planned':len(values),'numeric':sum(type(v['level']) is int for v in values),
        'missing':sum(v['state']=='missing' for v in values),'reviewed_null':sum(v['state']=='reviewed_null' for v in values),
        'available_mean':scoring.avg([v['level'] for v in values])} for key,values in sorted(buckets.items())]
    contrast=[]
    for category, families in report['common_matched_families'].items():
        for left,right in combinations(sorted(report['models']),2):
            deltas=[]
            for family in families:
                values={model:scoring.avg([p['numeric_pair_mean'] for p in report['pair_inventory'] if p['model']==model and p['family']==family]) for model in (left,right)}
                deltas.append({'family':family,'left_minus_right':values[left]-values[right]})
            contrast.append({'category':category,'left':left,'right':right,'complete_common_bilingual_families':len(families),
                             'mean_difference':scoring.avg([x['left_minus_right'] for x in deltas]),'family_differences':deltas})
    report['paired_model_contrasts']=contrast
    report['descriptive_differentiation']=differentiation(report,bank)
    report['planned_review_capture_inventory']=review_capture_inventory
    assert len(candidate_capture_inventory)==504
    for row in candidate_capture_inventory:row['answer_present']=row['slot_id'] in answers
    assert sum(row['answer_present'] for row in candidate_capture_inventory)==len(answers)
    report['planned_candidate_capture_inventory']=candidate_capture_inventory
    report['missing_answer_causes']=dict(Counter('provider_deferred_never_dispatched' if x['provider_deferred'] and not x['capture_present'] else x['outcome'] for x in candidate_capture_inventory if not x['answer_present']))
    report['missing_review_causes']=dict(Counter(x['outcome'] for x in review_capture_inventory if x['state']=='missing'))
    report['collection_summary']={'planned_calls':1512,'planned_answers':504,'accepted_answers':len(answers),'planned_reviews':1008,
                                  'request_outcomes':{k:v for k,v in outcomes.items() if v},'reservation_row_outcomes':dict(reservation_outcomes),
                                  'reservation_rows':1841,'proven_unsent_origin_rows_continued_once':329,'recovery_hold_micro':60660000,
                                  'counting_policy':'1512 original planned calls;329 proven-unsent physical reservation edges across eight scopes, including58 transitive Unit4 edges.1841 reservation rows. Each planned answer/review counted once; original records, UNKNOWNs and holds unchanged.','token_estimate_usd':str(token),'conservative_estimate_micro':known,
                                  'main_cohort_holds_micro':sum(x['held_micro'] for x in costs),'unit_costs':costs,
                                  'fresh_cap_micro':300000000,'fresh_holds_micro':sum(x['held_micro'] for x in costs[4:]),
                                  'fresh_available_micro':300000000-sum(x['held_micro'] for x in costs[4:]),
                                  'separate_prior_retained_micro':710910000,'older_separate_liabilities_usd':'81.253258',
                                  'actual_charges_unknown':True,'smokes_excluded':True}
    assert sum(outcomes.values())==1512 and sum(reservation_outcomes.values())==1841 and len(recovery_edges)==329
    report['proven_unsent_recovery_edges']=recovery_edges
    report['candidate_settings_source']='Exact per-unit manifest profiles; both judges retain native settings. Ling has enabled reasoning, without an effort-equivalence claim.'
    report['residual_inspection_issues']={str(w.relative_to(ROOT)):read(w/'INSPECTION.json').get('residual_issues', 'See complete source-bound inspection') for w in directories}
    report['source_inputs']=inputs
    report['preserved_first_wave_report_sha256']=validation['sha256']['SEVEN_MODEL_REPORT.json']
    report['independent_capture_checks']={'planned_slots':1008,'answer_means':504,'category_means':checked_categories,
                                          'all_equal_with_float_tolerance':1e-12,'semantic_accuracy_certification':False}
    return report


if __name__=='__main__':
    result=build()
    with (BASE/'BATCH1_REPORT.json').open('x') as f:json.dump(result,f,ensure_ascii=False,indent=2)
    with (BASE/'BATCH1_REPORT_INPUTS.json').open('x') as f:json.dump(result['source_inputs'],f,indent=2)
    print(json.dumps({'counts':result['counts'],'collection':result['collection_summary']},indent=2))
