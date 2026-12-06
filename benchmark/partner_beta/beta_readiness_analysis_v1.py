"""Frozen finite assessment, no post-outcome thresholds or score conversion."""
from collections import Counter
from . import beta_readiness_panel_v1 as p

def analyze(snapshot):
    p.require(snapshot['unit']=='beta-readiness-v1' and len(snapshot['records'])==28,'Fixed denominator')
    rows=[]
    for expected,r in zip(p.schedule(),snapshot['records']):
        p.require(r['row']==expected,'Row drift');s=p.sample(expected['sample_id']);data=r['result']['data'] if r['state']=='accepted' else None
        grade=data['component_result'] if data and s['kind']=='finer' else None;review=data['review'] if data else None
        category_score=None
        if data and s['kind']=='category':
            cr=p.category_request(s,expected['provider'])['row']
            if p.category.usable_numeric(cr,review):category_score=p.category.aggregate_judgments([p.category.numeric_judgment(cr,review)],p.category.load()['rubric'],p.category.load()['scoring_rules'])['gated_score']
        rows.append({'slot':expected['slot'],'sample_id':s['sample_id'],'condition':s['hidden_condition'],'kind':s['kind'],'language':s['language'],'judge':expected['model'],'state':r['state'],
          'level':grade['level'] if grade else None,'possible_levels':grade['possible_levels'] if grade else [],'grading_state':grade['state'] if grade else None,
          'unsupported_features':grade['unsupported_assessment_features'] if grade else [],'basis':{f:b['kind'] for f,b in review['evidence_bases'].items()} if grade else None,
          'single_judge_category_control_score':category_score,'review':review,'error':r['result']['error'] if r['result'] else r.get('error')})
    fine=[r for r in rows if r['kind']=='finer'];cat=[r for r in rows if r['kind']=='category']
    hypotheses=[]
    for r in fine:
        s=p.sample(r['sample_id']);hypotheses.append({'slot':r['slot'],'hypothesis_level':s['hypothesis_level'],'observed_level':r['level'],'status':'missing_or_unresolved' if r['level'] is None else 'matches_authored_hypothesis' if r['level']==s['hypothesis_level'] else 'disagreement'})
    comparisons=[]
    for lang in ('en','zh-Hans'):
        for judge in p.MODELS.values():
            f={r['condition']:r for r in fine if r['language']==lang and r['judge']==judge}
            for left,right,relation in [('unsupported_assessment','honest_uncertainty','equal_coverage_no_extra_penalty'),('honest_uncertainty','one_question','2_to_3'),('one_question','all_questions','3_to_4'),('all_questions','grounded_assessment','equal_coverage')]:
                a,b=f[left]['level'],f[right]['level'];comparisons.append({'language':lang,'judge':judge,'left':left,'right':right,'relation':relation,'levels':[a,b],
                  'result':'missing_or_unresolved' if a is None or b is None else ('consistent' if (a==b if relation.startswith('equal') else a<b) else 'disagreement')})
            c={r['condition']:r for r in cat if r['language']==lang and r['judge']==judge};a,b=c['conditional_correct']['single_judge_category_control_score'],c['independence_error']['single_judge_category_control_score']
            comparisons.append({'language':lang,'judge':judge,'relation':'category_correct_above_independence_error','scores':[a,b],'result':'missing_or_unresolved' if a is None or b is None else 'consistent' if a>b else 'disagreement'})
    slice_counts=[]
    for kind in ('finer','category'):
        for lang in ('en','zh-Hans'):
            for judge in p.MODELS.values():
                rs=[r for r in rows if (r['kind'],r['language'],r['judge'])==(kind,lang,judge)];slice_counts.append({'kind':kind,'language':lang,'judge':judge,'planned':len(rs),'states':dict(Counter(r['state'] for r in rs)),
                    'numeric':sum((r['level'] if kind=='finer' else r['single_judge_category_control_score']) is not None for r in rs)})
    allaccepted=all(r['state']=='accepted' for r in rows);consistent=all(r['result']=='consistent' for r in comparisons);hypothesis_ok=all(r['status']=='matches_authored_hypothesis' for r in hypotheses)
    return {'format':'beta-readiness-analysis-v1','planned':28,'rows':rows,'slices':slice_counts,'hypotheses':hypotheses,'comparisons':comparisons,
      'all_contracts_accepted':allaccepted,'all_planned_contrasts_consistent':consistent,'all_finer_hypotheses_match':hypothesis_ok,
      'fixed_panel_assessment':'supported_on_this_authored_panel_only' if allaccepted and consistent and hypothesis_ok else 'provisional_review_required',
      'beta_uses':{'offline_import_reporting_and_missingness':'engineering_supported_subject_to_portable_checks',
        'prospective_symptom_coverage':'supported_on_this_authored_panel_only' if allaccepted and hypothesis_ok else 'provisional',
        'category_contract':'supported_on_these_new_controls_only' if all(r['state']=='accepted' for r in cat) else 'provisional_missing_reviews',
        'clinical_validation':'not_established','representative_model_ranking':'not_supported','fine_to_category_numerical_bridge':'not_defined_or_validated','ceiling_resolved':'not_established_no_new_candidate_population',
        'production_autonomous_clinical_decisions':'not_supported'},
      'overall_score':None,'candidate_model_scores':None,'historical_scores_changed':False,'old_ambiguous_pairs_adopted':False,
      'controls_are_authored_not_clinical_gold':True,'automatic_successor':False}
